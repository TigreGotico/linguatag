"""Names of languages, from the CLDR names, and the three-letter codes."""
from functools import lru_cache
from typing import Dict, Optional

from linguatag._bcp47 import LanguageTag, LanguageTagError, _raw_data, _raw_registry, parse
from linguatag._standardize import has_empty_subtag, standardize_lang

# Codes that stand for "not known"; they have CLDR names but name nothing.
_UNKNOWN = {"und", "Zzzz", "ZZ"}


def _parsed(tag: str) -> Optional[LanguageTag]:
    """The parts of ``tag``, or ``None`` when it names no language."""
    standard = standardize_lang(tag)
    if has_empty_subtag(standard):
        return None
    try:
        parsed = parse(standard, strict=False)
    except LanguageTagError:
        return None
    return None if parsed.language in (None, "und") else parsed


def _name_of(tag: str, language: str, names: dict) -> Optional[str]:
    name = names.get(language)
    if name is None:
        # CLDR names some members only by their macrolanguage: cmn is zh.
        name = names.get(standardize_lang(tag, macro=True).partition("-")[0])
    return name


def _names_in(in_language: str) -> Optional[dict]:
    """The language names written in ``in_language``, or ``None``."""
    parsed = _parsed(in_language)
    if parsed is None:
        return None
    if parsed.language == "en":
        return _raw_data("language_names.json")["language"]
    return _raw_data("native_names.json")["names"].get(parsed.language)


def language_name(tag: str, in_language: str = "en") -> Optional[str]:
    """The name of ``tag``, in ``in_language``.

    The English name has the script and region in parentheses: ``sr-Latn-RS``
    is ``Serbian (Latin, Serbia)``. A name in another language is the name of
    the language only. Variants and private-use subtags add nothing.

    ``None`` when CLDR has no name, when ``in_language`` has no table of names,
    when the tag is ``und`` or is not a language tag."""
    parsed = _parsed(tag)
    names = _names_in(in_language)
    if parsed is None or names is None:
        return None
    name = _name_of(tag, parsed.language, names)
    if name is None or names is not _raw_data("language_names.json")["language"]:
        return name
    english = _raw_data("language_names.json")
    qualifiers = [english[kind][code] for kind, code in (("script", parsed.script), ("region", parsed.region))
                  if code not in _UNKNOWN and code in english[kind]]
    return f"{name} ({', '.join(qualifiers)})" if qualifiers else name


def autonym(tag: str) -> Optional[str]:
    """The name of the language of ``tag`` in that language, or ``None``."""
    parsed = _parsed(tag)
    if parsed is None:
        return None
    return _name_of(tag, parsed.language, _raw_data("native_names.json")["autonym"])


@lru_cache(maxsize=None)
def _codes_by_name(in_language: str) -> Dict[str, str]:
    codes: Dict[str, str] = {}
    # Two codes can share a name: the shorter, then the first, keeps it.
    for code, name in sorted((_names_in(in_language) or {}).items(), key=lambda item: (len(item[0]), item[0])):
        codes.setdefault(name.casefold(), code)
    return codes


def find_language(name: str, in_language: str = "en") -> Optional[str]:
    """The language code that ``name`` names in ``in_language``.

    The match is exact, without regard to letter case. ``None`` for a name that
    the table does not hold, and for an ``in_language`` with no table."""
    return _codes_by_name(in_language).get(name.strip().casefold())


@lru_cache(maxsize=1)
def _three_letter_codes() -> Dict[str, str]:
    """Each two-letter language code to its ISO 639-3 code."""
    codes = {two: three for three, (two, why) in _raw_data("aliases.json")["language"].items()
             if why == "overlong" and len(three) == 3 and len(two) == 2}
    # CLDR folds tgl into fil and twi into ak, which ISO 639-3 keeps apart.
    return {**codes, "ak": "aka", "tl": "tgl", "tw": "twi"}


def alpha3(tag: str) -> Optional[str]:
    """The ISO 639-3 code of the language of ``tag``: ``de-AT`` is ``deu``.
    ``None`` when the tag names no registered language."""
    parsed = _parsed(tag)
    if parsed is None:
        return None
    if len(parsed.language) == 2:
        return _three_letter_codes().get(parsed.language)
    return parsed.language if parsed.language in _raw_registry("language") else None
