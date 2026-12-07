"""One spelling for every way of writing a language tag."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Dict, Optional, Tuple

from linguatag._bcp47 import LanguageTagError, _raw_data, _raw_registry, parse, _posix_to_tag, renamed_tags, require_str, standardize

__all__ = ["standardize_lang"]


@lru_cache(maxsize=None)
def _preferred_values(kind: str) -> Dict[str, str]:
    """The IANA Preferred-Value of each deprecated subtag of ``kind``
    (``language`` or ``region``), lowercase; for ``extlang``, of each
    ``prefix-extlang`` pair."""
    if kind == "extlang":
        return {f"{prefix}-{subtag}".lower(): record["preferred"].lower()
                for subtag, record in _raw_registry("extlang").items()
                for prefix in record.get("prefix", [])}
    return {subtag.lower(): record["preferred"].lower()
            for subtag, record in _raw_registry(kind).items()
            if "deprecated" in record and "preferred" in record}


@lru_cache(maxsize=None)
def _alias_languages() -> frozenset:
    """The language subtags that a CLDR alias names. Each language subtag with
    an IANA Preferred-Value is one, so the language records of the registry
    (a large file) are read only for these."""
    return frozenset(subtag.lower() for subtag in _raw_data("aliases.json")["language"])


def _without_extlang(tag: str) -> str:
    """A language and its extlang replaced by the extlang's IANA
    Preferred-Value (RFC 5646 section 4.5): `zh-hak-TW` is `hak-TW`."""
    parts = tag.replace("_", "-").split("-")
    preferred = _preferred_values("extlang").get("-".join(parts[:2]).lower())
    if preferred is None:
        return tag
    return "-".join([preferred, *parts[2:]])


def _without_deprecated_language(tag: str) -> str:
    """A deprecated language subtag replaced by its IANA Preferred-Value
    (RFC 5646 section 4.5): `ajp-JO` is `apc-JO`."""
    language, sep, rest = tag.replace("_", "-").partition("-")
    if language.lower() not in _alias_languages():
        return tag
    preferred = _preferred_values("language").get(language.lower())
    return tag if preferred is None else preferred + sep + rest


def _fold(tag: str) -> str:
    """BCP-47 case conventions for a string that is not a well-formed tag:
    language and variants lowercase, script titlecase, region uppercase, and
    every subtag after a singleton (an extension or private use) lowercase."""
    out, after_singleton = [], False
    for index, subtag in enumerate(tag.replace("_", "-").split("-")):
        after_singleton = after_singleton or (index > 0 and len(subtag) == 1)
        if index == 0 or after_singleton or not subtag.isalpha():
            out.append(subtag.lower())
        elif len(subtag) == 4:
            out.append(subtag.title())
        elif len(subtag) == 2:
            out.append(subtag.upper())
        else:
            out.append(subtag.lower())
    return "-".join(out)


@lru_cache(maxsize=4096)
def standardize_lang(tag: str, macro: bool = False) -> str:
    """The canonical form of ``tag`` (RFC 5646 section 4.5), from the CLDR 49
    alias rules and the IANA registry. Rules and examples: ``docs/parsing.md``.

    A string that is not a well-formed tag keeps its shape, with its language
    and extlang replaced and each subtag in BCP-47 case. With ``macro``, an
    individual language that CLDR folds into its macrolanguage takes it
    (``cmn`` is ``zh``, ``cmn-x-beijing`` is ``zh``); ``yue`` stays ``yue``."""
    require_str(tag)
    tag = _posix_to_tag(tag.strip())
    language, sep, rest = tag.replace("_", "-").partition("-")
    try:
        if language.lower() in ("tl", "tgl"):
            # CLDR replaces Tagalog with Filipino, `fil`; the tag stays `tl` here,
            # and drops `Latn`, its IANA Suppress-Script.
            canonical = parse(standardize("fil" + sep + rest))
            script = None if canonical.script == "Latn" else canonical.script
            return str(replace(canonical, language="tl", script=script))
        folded = standardize(tag, macrolanguage=macro)
        if macro and folded.partition("-")[0] != standardize(tag).partition("-")[0]:
            # A private-use lect of the member names nothing under the
            # macrolanguage: cmn-x-beijing is zh, not zh-x-beijing.
            return str(replace(parse(folded), private=None))
        return folded
    except LanguageTagError:
        return _fold(_without_deprecated_language(_without_extlang(tag)))


def has_empty_subtag(tag: str) -> bool:
    return "" in tag.split("-")


@lru_cache(maxsize=4096)
def standard_tag(tag: str) -> str:
    """The plain ISO tag to choose a resource for ``tag``: the canonical
    language, with the CLDR macrolanguage fold, plus its script and region.

    Private-use, variant and extension subtags go, so ``pt-PT-x-porto`` is
    ``pt-PT``, ``en-GB-oed`` is ``en-GB`` and ``cmn-x-beijing`` is ``zh``. A
    tag that names no language, such as ``x-foo`` or a malformed string, is
    ``und``, and so is a tag with an empty subtag, such as ``pt-PT-``. A voice
    name such as ``zh-HK-HiuMaanNeural`` keeps its well-formed prefix, ``zh-HK``."""
    standard = standardize_lang(tag, macro=True)
    # RFC 5646 section 2.1: an empty subtag makes a tag that names no language.
    if has_empty_subtag(standard):
        return "und"
    try:
        parsed = parse(standard, strict=False)
    except LanguageTagError:
        return "und"
    if not parsed.language:
        return "und"
    return "-".join(part for part in (parsed.language, parsed.script, parsed.region) if part)


_ALIAS_REASONS = {"overlong": "iso639-3", "bibliographic": "iso639-3",
                  "deprecated": "deprecated", "legacy": "deprecated",
                  "macrolanguage": "macrolanguage"}


def _is_key(tag: str) -> bool:
    return tag in _raw_data("genealogy.json")["nodes"] or tag in _raw_data("lects.json")["lects"]


@lru_cache(maxsize=4096)
def canonical_tag(tag: str) -> Tuple[str, Optional[str]]:
    """The canonical tag for ``tag`` and the rule that made it, or ``None``
    when no rule changed the tag. The rules, in order of precedence:

    ``renamed`` (a row of ``data/renames.tsv``), ``deprecated`` (an IANA
    Preferred-Value), ``iso639-3`` (a three-letter code with a two-letter
    code), ``macrolanguage`` (the CLDR fold) and ``lect-fallback`` (the
    longest RFC 4647 Lookup prefix that is a data key, when the full tag is
    not). The result never gets a subtag that ``tag`` does not have."""
    require_str(tag)
    from linguatag._lects import lookup_tags  # _lects imports this module
    renamed = renamed_tags().get(tag)
    if renamed is not None:
        return renamed, "renamed"
    folded = standardize_lang(tag, macro=True)
    language = _posix_to_tag(tag.strip()).replace("_", "-").partition("-")[0].lower()
    alias = _raw_data("aliases.json")["language"].get(language)
    reason = _ALIAS_REASONS.get(alias[1]) if alias else None
    if reason is None and folded != standardize_lang(tag):
        reason = "macrolanguage"
    if not _is_key(folded):
        known = next((t for t in lookup_tags(folded)[1:] if _is_key(t)), None)
        if known is not None:
            return known, reason or "lect-fallback"
    return folded, reason
