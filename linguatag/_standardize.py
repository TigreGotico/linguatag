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


@lru_cache(maxsize=1 << 15)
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


def _parts(tag: str):
    try:
        return parse(tag, strict=False)
    except LanguageTagError:
        return None


def _language_alias(subtags: list) -> Tuple[list, Optional[str]]:
    """The subtags with the longest CLDR language alias prefix replaced, and
    the reason of that alias. A whole grandfathered tag such as
    ``i-klingon``, or an extlang pair such as ``zh-cmn``, wins over the
    first subtag."""
    aliases = _raw_data("aliases.json")["language"]
    for end in range(len(subtags), 0, -1):
        alias = aliases.get("-".join(subtags[:end]).lower())
        if alias is None:
            continue
        replacement, why = alias
        if replacement == "fil":
            # linguatag keeps tl for Filipino; see standardize_lang.
            return ["tl", *subtags[end:]], None if subtags[0].lower() == "tl" else _ALIAS_REASONS[why]
        return [replacement, *subtags[end:]], _ALIAS_REASONS[why]
    return subtags, None


@lru_cache(maxsize=4096)
def canonical_tag(tag: str) -> Tuple[str, Optional[str]]:
    """The canonical tag for ``tag`` and the rule that made it, or ``None``
    when the result is ``tag``. The rules, in order of precedence:

    ``renamed`` (a row of ``data/renames.tsv``), ``deprecated`` (a CLDR
    deprecated or legacy alias, grandfathered tags included), ``iso639-3``
    (a three-letter code with a two-letter code), ``macrolanguage`` (the
    CLDR fold) and ``lect-fallback`` (the longest RFC 4647 Lookup prefix that
    is a data key, for a tag with a region, variant or private-use subtag
    that is not a data key). The result never gets a region that ``tag``
    does not have. It keeps the script of ``tag`` and the script of a CLDR
    replacement; only ``lect-fallback`` drops subtags."""
    require_str(tag)
    from linguatag._lects import lookup_tags  # _lects imports this module
    renamed = renamed_tags().get(tag)
    if renamed is not None:
        return renamed, "renamed"
    raw = _posix_to_tag(tag.strip()).replace("_", "-")
    subtags, reason = _language_alias(raw.split("-"))
    aliased = "-".join(subtags)
    out = standardize_lang(aliased, macro=True)
    if reason is None and out.partition("-")[0] != standardize_lang(aliased).partition("-")[0]:
        reason = "macrolanguage"
    if reason is None and out.partition("-")[0] != subtags[0].lower():
        # An IANA grandfathered tag with a Preferred-Value: sgn-BE-FR is sfb.
        reason = "deprecated"
    before, after = _parts(raw), _parts(out)
    if before is not None and after is not None:
        region = after.region if before.region else None
        script = before.script or after.script
        after = replace(after, script=script, region=region)
        out = str(after)
    if after is not None and (after.region or after.variants or after.private) and not _is_key(out):
        known = next((t for t in lookup_tags(out)[1:] if _is_key(t)), None)
        if known is not None:
            return known, reason or "lect-fallback"
    if out.lower() == raw.lower():
        return out, None
    return out, reason
