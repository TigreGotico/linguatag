"""The CLDR language matching distance between two language tags.

UTS #35 (revision 79, CLDR 49) section 4.4: maximize each locale with Likely
Subtags, then for each of language, script and region that differs, add the
distance of the first ``languageMatch`` rule that matches, in data order. A
rule may be one-way, and ``*`` matches any field. The rules, the match
variables and the territory containment are read from ``linguatag/data``
(written by ``scripts/extract_cldr.py``).

``und`` is not maximized (section 4.3 allows this). A language with no likely
subtags (``zzz``) keeps the subtags it has. A missing script is ``Zzzz`` and a
missing region ``ZZ``.

A macroregion in a tag (``419``, ``001``) is in each match-variable cluster
that holds one of the regions it contains. Its region distance is the largest
over those clusters, as ICU's ``LocaleDistance`` measures it, so ``ar-001`` is
5 from ``ar-MA``.

Paradigm locales (``en-GB``, ``es-419``) do not change the distance.
:func:`is_paradigm` lets :func:`linguatag.closest_lang` prefer one of two
candidates at the same distance.

Ported from langcodes 3.5.1 (``language_distance.py``), Copyright (C) 2021
Robyn Speer, MIT License; see NOTICE. The rules for ``sh`` match no tag,
because canonical ``sh`` is ``sr-Latn``.
"""
from __future__ import annotations

import re
from functools import lru_cache, reduce
from typing import Dict, FrozenSet, List, Tuple

from linguatag._bcp47 import LanguageTagError, _canonical, _raw_data, maximize, parse

__all__ = ["is_paradigm", "tag_distance"]

_Triple = Tuple[str, str, str]
_Field = Tuple[bool, FrozenSet[str]]

_UNKNOWN = ("und", "Zzzz", "ZZ")
# Holds a loader's pairs: 657 targets against 110 candidates make 72,270.
_CACHE_SIZE = 1 << 17


@lru_cache(maxsize=None)
def _contents(region: str) -> FrozenSet[str]:
    """The leaf regions inside ``region``, or ``region`` itself."""
    contains = _raw_data("territory_containment.json")["contains"]
    if region not in contains:
        return frozenset({region})
    return frozenset().union(*map(_contents, contains[region]))


# "it allows for + for union and - for set difference, but no precedence"
@lru_cache(maxsize=None)
def _variables() -> Dict[str, FrozenSet[str]]:
    return {
        name: reduce(lambda regions, term: (regions - _contents(term[1]) if term[0] == "-"
                                            else regions | _contents(term[1])),
                     re.findall(r"([+-]?)([^+-]+)", value), frozenset())
        for name, value in _raw_data("language_matching.json")["variables"].items()}


def _field(pattern: str) -> _Field:
    """``(negated, values)``: a subtag matches when ``(subtag in values) != negated``."""
    if pattern == "*":
        return (True, frozenset())
    if pattern.startswith("$!"):
        return (True, _variables()["$" + pattern[2:]])
    return (False, _variables().get(pattern, frozenset({pattern})))


# The languageMatch rules by number of fields, each list in data order.
@lru_cache(maxsize=None)
def _rules() -> Dict[int, List[Tuple[Tuple[_Field, ...], Tuple[_Field, ...], int, bool]]]:
    return {
        fields: [(tuple(map(_field, desired.split("-"))), tuple(map(_field, supported.split("-"))),
                  distance, oneway)
                 for desired, supported, distance, oneway in _raw_data("language_matching.json")["rules"]
                 if desired.count("-") + 1 == fields]
        for fields in (1, 2, 3)}


@lru_cache(maxsize=None)
def _named_regions() -> FrozenSet[str]:
    """Regions a rule names as they are, such as ``GB`` in ``en_*_GB``."""
    return frozenset(
        field for rule in _raw_data("language_matching.json")["rules"] for side in rule[:2]
        for field in side.split("-")[2:] if field != "*" and not field.startswith("$"))


def _all_match(fields: Tuple[_Field, ...], subtags: Tuple[str, ...]) -> bool:
    for (negated, values), subtag in zip(fields, subtags):
        if (subtag in values) == negated:
            return False
    return True


def _index(rules: list) -> Tuple[Dict[str, List[int]], List[int]]:
    """The positions of ``rules`` by the languages that their language fields
    name, and the positions of the rules that a negated or a large field can
    match for any language."""
    by_language: Dict[str, List[int]] = {}
    generic: List[int] = []
    for position, (want, have, _, _) in enumerate(rules):
        heads = (want[0], have[0])
        if any(negated or len(values) > 8 for negated, values in heads):
            generic.append(position)
            continue
        for language in set().union(*(values for _, values in heads)):
            by_language.setdefault(language, []).append(position)
    return by_language, generic


@lru_cache(maxsize=None)
def _indexes() -> Dict[int, Tuple[Dict[str, List[int]], List[int]]]:
    return {fields: _index(rules) for fields, rules in _rules().items()}


@lru_cache(maxsize=1 << 16)
def _rules_for(fields: int, language: str) -> tuple:
    """The rules of ``fields`` fields, in data order, with a language field
    that matches ``language``: only these can match a pair that starts with it."""
    by_language, generic = _indexes()[fields]
    rules = _rules()[fields]
    return tuple(rules[position] for position in sorted({*by_language.get(language, ()), *generic})
                 if _all_match(rules[position][0][:1], (language,))
                 or _all_match(rules[position][1][:1], (language,)))


@lru_cache(maxsize=_CACHE_SIZE)
def _rule_distance(desired: Tuple[str, ...], supported: Tuple[str, ...]) -> int:
    """The distance of the first rule that matches, in data order."""
    for want, have, distance, oneway in _rules_for(len(desired), desired[0]):
        if _all_match(want, desired) and _all_match(have, supported):
            return distance
        if not oneway and _all_match(want, supported) and _all_match(have, desired):
            return distance
    raise LookupError(f"no languageMatch rule for {desired} and {supported}")


def _cluster(leaf: str) -> tuple:
    """The match variables and the named region that ``leaf`` falls in. The
    rules cannot tell two leaves of one cluster apart."""
    return (frozenset(name for name, members in _variables().items() if leaf in members),
            leaf if leaf in _named_regions() else None)


@lru_cache(maxsize=None)
def _leaves() -> Dict[tuple, str]:
    """The first leaf of each cluster, so every region measures a cluster with the same leaf."""
    leaves: Dict[tuple, str] = {}
    for leaf in sorted(_contents("001")):
        leaves.setdefault(_cluster(leaf), leaf)
    return leaves


@lru_cache(maxsize=None)
def _clusters(region: str) -> Tuple[str, ...]:
    """One leaf for each cluster that the leaves of ``region`` fall in."""
    return tuple(dict.fromkeys(_leaves().get(_cluster(leaf), leaf) for leaf in sorted(_contents(region))))


@lru_cache(maxsize=8192)
def _triple(tag: str) -> _Triple:
    """``(language, script, region)`` of ``tag`` after Add Likely Subtags,
    with ``und`` and an unknown language as they are."""
    maximized = maximize(tag)
    if maximized is None:
        try:
            maximized = _canonical(parse(tag), macrolanguage=True)
        except LanguageTagError:
            return _UNKNOWN
    if maximized.whole:
        # A private-use tag (x-foo) is a language of its own, not und.
        return (maximized.whole, "Zzzz", "ZZ")
    return (maximized.language or "und", maximized.script or "Zzzz", maximized.region or "ZZ")


@lru_cache(maxsize=_CACHE_SIZE)
def _triple_distance(desired: _Triple, supported: _Triple) -> int:
    (language, script, region), (other_language, other_script, other_region) = desired, supported
    distance = 0
    if language != other_language:
        distance += _rule_distance((language,), (other_language,))
    if script != other_script:
        distance += _rule_distance((language, script), (other_language, other_script))
    if region != other_region:
        distance += max(_rule_distance((language, script, part), (other_language, other_script, other))
                        for part in _clusters(region) for other in _clusters(other_region))
    return distance


def tag_distance(desired: str, supported: str) -> int:
    """The UTS #35 matching distance from ``desired`` to ``supported``.

    It is not symmetric: ``gsw`` is 8 from ``de`` and ``de`` is 84 from ``gsw``.
    """
    return _triple_distance(_triple(desired), _triple(supported))


@lru_cache(maxsize=1)
def _paradigms() -> FrozenSet[_Triple]:
    return frozenset(map(_triple, _raw_data("language_matching.json")["paradigm_locales"]))


def is_paradigm(tag: str) -> bool:
    """Whether ``tag`` maximizes to a CLDR 49 paradigm locale, such as ``en-GB`` or ``es-419``."""
    return _triple(tag) in _paradigms()
