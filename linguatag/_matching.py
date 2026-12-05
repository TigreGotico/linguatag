"""Language-tag distance and closest match.

:func:`lang_distance` holds all the policy: tag standardization, the default
region of a bare tag, the Modern Standard Arabic fallback and the members of
``zh`` that are not Mandarin. :func:`closest_lang` returns the candidate with
the smallest distance.

The distance is the CLDR 49 language matching distance of UTS #35 section 4.4
(:mod:`linguatag._distance`). The ladder, from nearest to farthest: identical
tags (``0``), a bare tag against its default region (``0``), two regions of one
language (4 or 5), a member language against its macrolanguage (``10``, the
threshold itself), and a different language (80 or more, never a usable match).

Add Likely Subtags replaces an encompassed language with its macrolanguage
(CLDR ``languageAlias`` entries with ``reason="macrolanguage"``), so ``tw``
against ``ak`` and ``cmn`` against ``zh`` are ``0``. CLDR 49 has no such entry
for ``fat`` or ``mnk``, so they are a different language from every other.

CLDR gives each of the 18 non-Mandarin members of ``zh`` distance 10 to ``zh``,
mechanically from macrolanguage membership. They are spoken languages that are
not mutually intelligible with Mandarin, so ``_NOT_MANDARIN`` raises that
distance to 100. Literary Chinese (``lzh``) has no speakers and keeps the CLDR
distance; its likely subtags are ``lzh_Hant_CN``.

Tags are compared in canonical form (RFC 5646 section 4.5), so ``ar-apc`` and
``apc`` are one tag. A tag whose language is ``und`` and that adds only a script
or a region matches a bare ``und``. A private-use tag (``x-foo``) names no
language, and ``und-x-foo`` is not ``und``. See ``docs/matching.md``.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional, Sequence, Tuple

from linguatag._bcp47 import LanguageTagError, _raw_registry, is_region, is_script, maximize, parse
from linguatag._distance import is_paradigm, tag_distance
from linguatag._lects import LECT_MODES, lect_score, region_free_lect, without_private_use
from linguatag._macrolanguage import MACRO_MEMBER, _cldr_defaults, cited_default, macro_distance
from linguatag._regions import _with_likely_script, likely_script, with_default_region
from linguatag._standardize import (_preferred_values, _without_deprecated_language,
                                   _without_extlang, standardize_lang)

__all__ = [
    "standardize_lang",
    "lang_distance",
    "lang_matches",
    "closest_lang",
    "is_arabic_variety",
    "DEFAULT_MAX_LANGUAGE_DISTANCE",
]

# UTS #35 section 4.4: "The threshold is implementation-defined, typically set
# to greater than a default region difference, and less than a default script
# difference." CLDR 49 puts a default region difference at 4 and a default
# script difference at 50. This module accepts 10 or less. The bound is
# inclusive because CLDR uses 10 for a specific language against its
# more-commonly-used macrolanguage tag, such as "arz" against "ar".
DEFAULT_MAX_LANGUAGE_DISTANCE = 10

# The IANA language subtags with `Macrolanguage: ar` (ajp and bbz are retired
# codes) and Hassaniyya (`mey`): its IANA record names no macrolanguage, but
# Glottolog 5.4 (hass1238) classifies it as Arabic and CLDR 49 writes it in
# Arabic script. A request for one of them in Arabic script falls back to the
# bare Modern Standard Arabic entry (`ar`, `arb` or `ar-001`) when nothing
# closer is available, since speakers of every variety expect MSA from a voice
# assistant. Other macrolanguages get no such rule.
_ARABIC_VARIETIES = frozenset(
    "ar aao abh abv acm acq acw acx acy adf aeb aec afb ajp apc apd arb arq ars "
    "ary arz auz avl ayh ayl ayn ayp bbz mey pga shu ssh".split())
# `ara` is the ISO 639-2 code of Arabic; standardization reads it as `ar`.
_ARABIC_LANGUAGES = _ARABIC_VARIETIES | {"ara"}
# CLDR likely subtags write these in Latin script (acy_Latn_CY, pga_Latn_SS).
_LATIN_SCRIPT_ARABIC = frozenset({"acy", "pga"})
_MSA = ("ar", "arb", "ar-001")
_ARABIC_FALLBACK_DISTANCE = 5

# Spoken members of `zh` other than Mandarin (Cantonese, Hakka, Min Nan, Wu,
# Gan, Xiang ...). Against `cmn`, and against `zh` in Simplified script, they
# are a different language. `zh` in Traditional script keeps the CLDR
# distance: a `zh-HK` resource is often Cantonese.
_NOT_MANDARIN = frozenset(
    "cdo cjy cnp cpx csp czh czo gan hak hnm hsn luh mnp nan sjc wuu yue".split())
_DIFFERENT_LANGUAGE_DISTANCE = 100


@lru_cache(maxsize=4096)
def _parseable_prefix(tag: str) -> str:
    """The longest leading part of ``tag`` that is a well-formed BCP 47 tag.

    A voice id such as ``zh-HK-HiuMaanNeural`` is not a language tag, but its
    ``zh-HK`` is, and that is what it is measured as. A tag with no
    well-formed prefix is returned unchanged.
    """
    parts = tag.split("-")
    for end in range(len(parts), 0, -1):
        candidate = "-".join(parts[:end])
        try:
            parsed = parse(candidate)
        except LanguageTagError:
            continue
        # standardize_lang replaces each registered extlang, so one that is
        # left is not registered: `pt-foo` is measured as `pt`. A cut that
        # leaves only `und` names no language, so the tag stays whole.
        if not parsed.extlangs:
            return candidate if parsed.language or end == len(parts) else tag
    return tag


def _sinitic_against_mandarin(a: str, b: str) -> bool:
    languages = {a.split("-")[0].lower(): a, b.split("-")[0].lower(): b}
    if _NOT_MANDARIN.isdisjoint(languages):
        return False
    if "cmn" in languages:
        return True
    zh = maximize(languages["zh"]) if "zh" in languages else None
    return zh is not None and zh.script == "Hans"


def lang_distance(desired: str, supported: str, lects: Optional[str] = None) -> int:
    """The CLDR 49 matching distance (UTS #35 section 4.4) between two tags.

    ``0`` is identical, and a value above 10 is no usable match. Both tags are
    standardized, and a tag with no region is measured from its default
    region. White space around a tag is ignored. ``lects`` (``"dialect"`` or
    ``"standard"``) adds a score for private-use lect subtags that reorders
    candidates and never raises a distance. The Arabic, Chinese and
    malformed-tag rules are in ``docs/matching.md``."""
    if lects is not None:
        # A named lect outweighs a region that the data does not hold for it.
        desired = region_free_lect(desired) or desired
    distance = _language_distance(desired, supported)
    if lects is None:
        return distance
    ceiling = max(distance, DEFAULT_MAX_LANGUAGE_DISTANCE)
    return min(distance + lect_score(desired, supported, lects), ceiling)


def _as_world_arabic(tag: str) -> str:
    """Every spelling of Modern Standard Arabic as ``ar-001``, the region the
    default-region rule gives a bare ``ar``. CLDR likely subtags would
    otherwise place ``arb`` in Egypt. A private-use part is kept."""
    base, separator, private = tag.partition("-x-")
    if base.lower() in _MSA:
        return "ar-001" + separator + private
    return tag


def _has_empty_subtag(tag: str) -> bool:
    return "" in tag.split("-")


def _und_without_location(tag: str) -> str:
    """Bare ``und`` when *tag* adds only a script or region to an undetermined language.

    A private-use subtag still carries meaning agreed between the parties, so
    ``und-x-foo`` keeps its own identity. Extensions, variants and other
    subtags also change the identity of a tag, so they are kept.
    """
    parts = tag.split("-")
    if parts[0].lower() != "und":
        return tag
    if not all(is_script(part) or is_region(part) for part in parts[1:]):
        return tag
    return "und"


@lru_cache(maxsize=8192)
def _with_region_and_script(tag: str) -> str:
    """``tag`` with its default region and its likely script: the form that is measured."""
    return _with_likely_script(with_default_region(tag))


def _language_distance(desired: str, supported: str) -> int:
    a, b = standardize_lang(desired), standardize_lang(supported)
    # BCP 47 subtags are 1 to 8 characters long: a leading, trailing or
    # doubled separator makes a tag that names no language.
    if _has_empty_subtag(a) or _has_empty_subtag(b):
        return _DIFFERENT_LANGUAGE_DISTANCE
    a = _as_world_arabic(_parseable_prefix(a))
    b = _as_world_arabic(_parseable_prefix(b))
    if a.lower() == b.lower():
        return 0
    a, b = _und_without_location(a), _und_without_location(b)
    if a.lower() == b.lower():
        return 0
    # A bare und and a private-use-only tag name no language (module docstring).
    if any(tag.lower().partition("-x-")[0] == "und" or tag.lower().startswith("x-")
           for tag in (a, b)):
        return _DIFFERENT_LANGUAGE_DISTANCE
    to_msa = without_private_use(b).lower() in _MSA
    a, b = _with_region_and_script(a), _with_region_and_script(b)
    if a.lower() == b.lower():
        return 0
    distance = tag_distance(a, b)
    if distance > DEFAULT_MAX_LANGUAGE_DISTANCE:
        language_a, language_b = _language_subtag(a), _language_subtag(b)
        macro = macro_distance(language_a, language_b)
        if macro is not None:
            # Script and region count as between two tags of one language. A
            # member with no likely subtags (wry) states no script or region, so
            # the smaller of the two directions charges only what both state.
            subtags = min(tag_distance(language_b + a[len(language_a):], b),
                          tag_distance(a, language_a + b[len(language_b):]))
            distance = min(distance, macro + subtags)
    if _sinitic_against_mandarin(a, b):
        distance = max(distance, _DIFFERENT_LANGUAGE_DISTANCE)
    language = a.split("-")[0].lower()
    if to_msa and language in _ARABIC_VARIETIES:
        scripts = [t.lower() for t in without_private_use(a).split("-")[1:]
                   if len(t) == 4 and t.isalpha()]
        if not scripts:
            scripts = ["latn"] if language in _LATIN_SCRIPT_ARABIC else ["arab"]
        if scripts == ["arab"]:
            distance = min(distance, _ARABIC_FALLBACK_DISTANCE)
    return distance


def lang_matches(a: str, b: str,
                 max_distance: int = DEFAULT_MAX_LANGUAGE_DISTANCE) -> bool:
    """``True`` when two BCP-47 tags are close enough to interchange.

    Args:
        a: the requested BCP-47 tag.
        b: the candidate tag. The relation is not symmetric: a CLDR
            one-way rule and the Modern Standard Arabic fallback count in
            one direction only, so ``arz`` is near ``ar``, but ``ar`` is not
            near ``arz``.
        max_distance: the inclusive upper bound on an acceptable distance.
            Pass ``max_distance=0`` to require an exact match.
    """
    return lang_distance(a, b) <= max_distance


def is_arabic_variety(tag: str) -> bool:
    """``True`` when the language subtag of ``tag`` is Arabic: ``ar``, an
    individual language of the ``ar`` macrolanguage, or Hassaniyya (``mey``).

    Script, region and private-use subtags do not count, and another language
    in Arabic script is ``False``. See ``docs/matching.md``."""
    standard = standardize_lang(tag)
    if _has_empty_subtag(standard):
        return False
    return standard.split("-")[0].lower() in _ARABIC_LANGUAGES


def _language_subtag(tag: str) -> str:
    return tag.replace("_", "-").split("-", 1)[0].casefold()


def _has_preferred_value(tag: str) -> bool:
    return _without_deprecated_language(_without_extlang(tag)) != tag


def _region_subtag(tag: str) -> str:
    """The region subtag of ``tag`` (two letters or three digits), or ``""``."""
    for subtag in tag.replace("_", "-").split("-")[1:]:
        if len(subtag) == 1:
            break
        if is_region(subtag):
            return subtag.lower()
    return ""


def _has_noncanonical_subtag(tag: str) -> bool:
    """Whether canonicalization replaces a subtag of ``tag``: a language,
    extlang or region subtag with an IANA Preferred-Value."""
    return (_has_preferred_value(tag)
            or _region_subtag(tag) in _preferred_values("region"))


def _is_other_code_of_language(target: str, candidate: str) -> bool:
    """Whether ``candidate`` writes the language of ``target`` with another
    code: one of the two has an IANA Preferred-Value that gives the other.

    RFC 5646 section 4.5, step 3: "Subtags are replaced by their
    'Preferred-Value', if there is one. For extlangs, the original primary
    language subtag is also replaced if there is a primary language subtag in
    the 'Preferred-Value'." So a deprecated language subtag and its
    Preferred-Value (``ajp`` and ``apc``) are two codes of one language, and
    so are a language-extlang pair and its Preferred-Value (``zh-hak`` and
    ``hak``). An ISO 639-2 or 639-3 code that standardization reads as a shorter
    subtag (``fra`` as ``fr``) has no Preferred-Value, so it is not another
    code."""
    return (_language_subtag(candidate) != _language_subtag(target)
            and (_has_preferred_value(target) or _has_preferred_value(candidate))
            and _language_subtag(standardize_lang(candidate))
            == _language_subtag(standardize_lang(target)))


def _script_and_region(standard: str) -> Tuple[Optional[str], Optional[str]]:
    """The script and region that a standardized tag states, read without
    raising: subtags after a singleton are ignored."""
    parts = standard.split("-")
    end = next((i for i, part in enumerate(parts) if len(part) == 1), len(parts))
    script = parts[1] if 1 < end and len(parts[1]) == 4 and parts[1].isalpha() else None
    region = next((part for part in parts[1:min(end, 3)]
                   if (len(part) == 2 and part.isalpha()) or (len(part) == 3 and part.isdigit())),
                  None)
    return script, region


def _stated_or_likely_script(tag: str) -> Optional[str]:
    """The script a tag states, else the likely script of its language and
    region; subtags that are not a script or region do not matter."""
    standard = standardize_lang(tag)
    script, region = _script_and_region(standard)
    if script is None:
        script = likely_script("-".join(part for part in (standard.split("-")[0], region) if part))
    return script.casefold() if script else None


def _own_language(tag: str) -> str:
    """The language subtag of ``tag`` for ``within_language``: the standardized
    one, except that a member of a macrolanguage that CLDR folds into another
    member of the same macrolanguage (``cnr`` into ``sr``) stays itself. A
    deprecated code (``in``, ``ajp``) always folds."""
    written = _language_subtag(tag)
    folded = _language_subtag(standardize_lang(tag))
    if written == folded:
        return folded
    record = _raw_registry("language").get(written, {})
    macrolanguage = record.get("macrolanguage")
    if (macrolanguage and "deprecated" not in record
            and _raw_registry("language").get(folded, {}).get("macrolanguage") == macrolanguage):
        return written
    return folded


def _closest_within_language(target: str, available: Sequence[str],
                             max_distance: int, lects: Optional[str]) -> Optional[str]:
    if lects is not None and lects not in LECT_MODES:
        raise ValueError(f"lects must be one of {LECT_MODES} or None, not {lects!r}")
    candidates = list(available)
    standard = standardize_lang(target)
    target = target.strip()
    language = _own_language(target)
    same = [c for c in candidates if _own_language(c.strip()) == language]
    if not same:
        return closest_lang(target, candidates, max_distance, lects)
    wanted_script = _stated_or_likely_script(target)
    in_script = [c for c in same if _stated_or_likely_script(c.strip()) == wanted_script]
    if wanted_script and in_script:
        same = in_script
    elif (_script_and_region(target.replace("_", "-"))[0] or "z").casefold()[0] != "z":
        return None
    script, _ = _script_and_region(standard)
    named = [_script_and_region(standardize_lang(c.strip())) for c in same]
    parts = standard.split("-")
    end = next((i for i, part in enumerate(parts) if len(part) == 1), len(parts))
    if script is None and wanted_script and any(
            (n[0] or "").casefold() == wanted_script for n in named):
        script = wanted_script.title()
        parts.insert(1, script)
        end += 1
    drop = set()
    if script and not any((n[0] or "").casefold() == script.casefold() for n in named):
        drop.add(script.casefold())

    def without(names):
        return "-".join(part for i, part in enumerate(parts)
                        if i == 0 or i >= end or part.casefold() not in names)

    reduced = without(drop)
    for spelled in (without(set()), reduced):
        for candidate in same:
            if (standardize_lang(candidate.strip()).casefold() == spelled.casefold()
                    and lang_distance(reduced, candidate.strip()) <= max_distance):
                return candidate
    best = closest_lang(target, same, max_distance, lects)
    if best is not None and lang_distance(reduced, best.strip()) <= max_distance:
        return best
    return None


def closest_lang(target: str, available: Sequence[str],
                 max_distance: int = DEFAULT_MAX_LANGUAGE_DISTANCE,
                 lects: Optional[str] = None, *,
                 within_language: bool = False) -> Optional[str]:
    """The entry of ``available`` closest to ``target``, verbatim, or ``None``.

    The smallest :func:`lang_distance` at or below ``max_distance`` wins.
    A tie goes, in order, to the candidate that spells ``target``, then to one
    that does not use another code of the same language, then to one with no
    deprecated subtag, then to a CLDR paradigm locale, then to the first
    candidate. ``available`` is iterated once. ``lects`` is as for
    :func:`lang_distance`. With ``within_language=True`` only the candidates
    of the language of ``target`` compete, and a script or region that none of
    them names is dropped from ``target``. Examples are in
    ``docs/matching.md``."""
    if isinstance(available, str):
        raise TypeError(f"available must be a sequence of tags, not the str {available!r}")
    if within_language:
        return _closest_within_language(target, available, max_distance, lects)
    wanted = standardize_lang(target).casefold()
    target = target.strip()
    target_language = _language_subtag(target)
    # Only a macrolanguage of default_members.json has a default member and an
    # alias member (see docs/matching.md).
    default = cited_default(target_language)
    alias = _cldr_defaults().get(target_language) if default else None
    best: Optional[str] = None
    best_rank: Optional[tuple] = None
    for candidate in available:
        standard = standardize_lang(candidate)
        tag = candidate.strip()
        distance = lang_distance(target, tag)
        language = _language_subtag(tag) if default else None
        # CLDR folds the alias member into the macrolanguage at distance 0; the
        # cited default member stands apart from it.
        stands_apart = bool(default) and language == alias and alias != default
        if stands_apart:
            distance = max(distance, MACRO_MEMBER)
        if distance > max_distance:
            continue
        by_lects = distance if lects is None else lang_distance(target, tag, lects)
        if stands_apart:
            by_lects = max(by_lects, MACRO_MEMBER)
        rank = (by_lects,
                bool(default) and language != target_language,
                bool(default) and language != default,
                standard.casefold() != wanted,
                _is_other_code_of_language(target, tag),
                _has_noncanonical_subtag(tag),
                not is_paradigm(_parseable_prefix(standard)))
        if best_rank is None or rank < best_rank:
            best, best_rank = candidate, rank
    return best
