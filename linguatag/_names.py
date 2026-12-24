"""Names of languages and their regions, from the CLDR names, and the three-letter codes."""
import unicodedata
from functools import lru_cache
from typing import Dict, Optional

from linguatag._bcp47 import LanguageTag, LanguageTagError, _raw_data, _raw_registry, maximize, parse
from linguatag._regions import default_region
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


@lru_cache(maxsize=1024)
def _tables(in_language: str) -> tuple:
    """The language names written in ``in_language``: the table of its region,
    then of each CLDR parent, then of the language. Empty when there is none. A
    tag with no region takes its default region, so ``pt`` is ``pt-PT``."""
    parsed = _parsed(in_language)
    if parsed is None:
        return ()
    native = _raw_data("native_names.json")
    language = parsed.language
    base = (_raw_data("language_names.json")["language"] if language == "en"
            else native["names"].get(language))
    if base is None:
        return ()
    tables = []
    region = parsed.region or default_region(language)
    locale = f"{language}-{region}" if region else language
    while locale != language:
        if locale in native["regions"]:
            tables.append(native["regions"][locale])
        locale = native["parents"].get(locale) or locale.rpartition("-")[0]
    return (*tables, base)


@lru_cache(maxsize=1024)
def _names_in(in_language: str) -> Optional[dict]:
    """The names of :func:`_tables` as one table, or ``None``."""
    merged: Dict[str, str] = {}
    for table in reversed(_tables(in_language)):
        merged.update(table)
    return merged or None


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
    if name is None or _parsed(in_language).language != "en":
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
    native = _raw_data("native_names.json")
    if parsed.language in native["names"]:
        return _name_of(tag, parsed.language, _names_in(tag) or {})
    full = maximize(standardize_lang(tag)) or parsed
    return (native["autonym"].get(f"{full.language}-{full.script}")
            or _name_of(tag, parsed.language, native["autonym"]))


def native_name(tag: str) -> Optional[str]:
    """The name of ``tag`` in its own language, with the script and the region
    that ``tag`` gives: ``pt-BR`` is ``português (Brasil)``.

    The brackets and commas are those of the language: ``zh-CN`` is
    ``中文（中国）``. A script or a region with no name in the data shows its
    code. ``None`` when :func:`autonym` gives none."""
    name = autonym(tag)
    if name is None:
        return None
    data = _raw_data("native_regions.json")
    given = _parsed(tag)
    full = maximize(standardize_lang(tag)) or given  # "en-U" has no maximized form
    key = f"{full.language}-{full.script}"
    qualifiers = []
    if given.script and given.script not in _UNKNOWN:
        qualifiers.append(data["script"].get(key, full.script))
    if given.region and given.region not in _UNKNOWN:
        qualifiers.append(data["region"].get(f"{key}-{full.region}", full.region))
    if not qualifiers:
        return name
    brackets, separator = data["pattern"].get(key, ("{0} ({1})", "{0}, {1}"))
    inside = qualifiers[0] if len(qualifiers) == 1 else separator.format(*qualifiers)
    return brackets.format(name, inside)


@lru_cache(maxsize=1024)
def _codes_by_name(in_language: str) -> Dict[str, str]:
    codes: Dict[str, str] = {}
    # The names of the region come first, then the names that it replaces. Two
    # codes can share a name: the shorter, then the first, keeps it.
    for table in _tables(in_language):
        for code, name in sorted(table.items(), key=lambda item: (len(item[0]), item[0])):
            codes.setdefault(unicodedata.normalize("NFC", name).casefold(), code)
    return codes


def find_language(name: str, in_language: str = "en") -> Optional[str]:
    """The language code that ``name`` names in ``in_language``.

    The match is exact, without regard to letter case or Unicode composition.
    A name of a parent locale is found too: ``pt`` finds the ``pt-BR`` form.
    ``None`` for a name that no table holds."""
    return _codes_by_name(in_language).get(unicodedata.normalize("NFC", name.strip()).casefold())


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
