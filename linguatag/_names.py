"""The English name of a language tag, from the CLDR names."""
from typing import Optional

from linguatag._bcp47 import LanguageTagError, _raw_data, parse
from linguatag._standardize import has_empty_subtag, standardize_lang

# Codes that stand for "not known"; they have CLDR names but name nothing.
_UNKNOWN = {"und", "Zzzz", "ZZ"}


def language_name(tag: str) -> Optional[str]:
    """The English name of ``tag``, with its script and region in parentheses:
    ``sr-Latn-RS`` is ``Serbian (Latin, Serbia)``. Variants and private-use
    subtags add nothing.

    ``None`` when CLDR has no name for the language, when the tag is ``und``
    or is not a language tag. A script or region with no name is left out."""
    standard = standardize_lang(tag)
    if has_empty_subtag(standard):
        return None
    try:
        parsed = parse(standard, strict=False)
    except LanguageTagError:
        return None
    if parsed.language in (None, *_UNKNOWN):
        return None
    names = _raw_data("language_names.json")
    languages = names["language"]
    name = languages.get(parsed.language)
    if name is None:
        # CLDR names some members only by their macrolanguage: cmn is zh.
        name = languages.get(standardize_lang(tag, macro=True).partition("-")[0])
    if name is None:
        return None
    qualifiers = [names[kind][code] for kind, code in (("script", parsed.script), ("region", parsed.region))
                  if code not in _UNKNOWN and code in names[kind]]
    return f"{name} ({', '.join(qualifiers)})" if qualifiers else name
