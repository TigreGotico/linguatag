"""The default region of a language tag that names none: its motherland.

CLDR 49 likely subtags give the most-populous region; ``OVERRIDES`` replaces
it where the two differ, each with its source. A language that is the standard
of no country defaults to the world region, ``001`` (``docs/likely-subtags.md``)."""
from __future__ import annotations

from functools import lru_cache
from typing import Dict, FrozenSet, Optional, Tuple

from linguatag._bcp47 import LanguageTagError, _raw_data, is_region, is_script, maximize, parse, require_str
from linguatag._distance import _contents
from linguatag._standardize import standardize_lang

__all__ = ["OVERRIDES", "default_region", "likely_script", "region_contains", "region_members",
           "with_default_region"]

#: Language -> (script, region) of its default, where the region is not the
#: CLDR likely region. The script is the one that region writes the language
#: in; a tag that names another script keeps the CLDR region (`yue-Hant` is
#: HK, `en-Dsrt` is US).
OVERRIDES: Dict[str, Tuple[str, str]] = {
    # Rule: the region of the language's historical origin. `ar` is the
    # exception: a bare `ar` is Modern Standard Arabic, the standard of no
    # single country, so it takes `001` (CLDR `ar-001`, "Arabic (world)").
    # Partial support only: Bergstrand Othman 2025, Frontiers in Education,
    # art. 1518728, p. 1: "Modern Standard Arabic is mostly used in formal
    # settings like education and writing, while SpA is naturally acquired".
    "ar": ("Arab", "001"),
    # Origin. Jespersen, Growth and Structure of the English Language, 4th ed.
    # (1923), §20 p. 18: "The existence of the English language as a separate
    # idiom began when Germanic tribes had occupied all the lowlands of Great
    # Britain and when accordingly the invasions from the continent were
    # discontinued".
    "en": ("Latn", "GB"),
    # Origin. J. Leite de Vasconcellos, Lições de philologia portuguesa,
    # Lisboa 1911, p. 16: "Ao mesmo tempo que o latim vulgar se transformava
    # em galleco-português na Lusitania do Norte (tomo a expressão Norte em
    # sentido lato)".
    "pt": ("Latn", "PT"),
    # Origin. Grierson, Linguistic Survey of India IX/1, n.d., p. 42:
    # "Vernacular Hindostani is the language of the Upper Gangetic Doab and
    # of Western Rohilkhand".
    "ur": ("Arab", "IN"),
    # Origin. The source supports Canton (Guangzhou) as the centre of
    # Cantonese, not as its origin. J. Dyer Ball, Cantonese Made Easy, 2nd
    # ed., Hongkong 1888, p. xv: "even in the city of Canton itself, the seat
    # and centre of pure Cantonese, ... the standard, however, being the Sai
    # Kwán wá, or West end speech".
    "yue": ("Hans", "CN"),
}


def _split(tag: str) -> Tuple[str, Optional[str], Optional[str], bool]:
    """`(language, script, region, extended)` of a standardized tag.

    `extended` is true when the second subtag has three letters, as in a
    grandfathered tag (`zh-min-nan`): such a tag has no language subtag of
    its own to give a region to.
    """
    language, *rest = tag.split("-")
    script = region = None
    extended = bool(rest) and len(rest[0]) == 3 and rest[0].isalpha()
    if rest and is_script(rest[0]):
        script = rest.pop(0)
    # ZZ is the BCP 47 code for an unknown region, so it names no region.
    if rest and is_region(rest[0]) and rest[0] != "ZZ":
        region = rest[0]
    return language, script, region, extended


@lru_cache(maxsize=1 << 15)
def default_region(tag: str) -> Optional[str]:
    """The region `tag` names, or the one it defaults to: `pt-BR` is `BR`, `en`
    is `GB`, `zh-Hant` is `TW`, `ar` is `001`, `cmn` is `CN`. The tag is
    standardized first. `None` when no region applies: an unknown language,
    `und` or a string that is not a language tag.
    """
    require_str(tag)
    tag = tag.strip()
    try:
        parse(tag)
    except LanguageTagError:
        return None
    tag = standardize_lang(tag)
    language, script, region, extended = _split(tag)
    if region:
        return region
    if extended or language == "und":
        return None
    if script:
        likely = _raw_data("likely_subtags.json")["likely"].get(f"{language}-{script}")
        if likely is not None:
            return likely.split("-")[-1]
    maximized = maximize(f"{language}-{script}" if script else language)
    for overridden in (language, maximized and maximized.language):
        if overridden in OVERRIDES:
            override_script, override_region = OVERRIDES[overridden]
            if script in (None, override_script):
                return override_region
    return maximized.region if maximized else None


@lru_cache(maxsize=1 << 15)
def with_default_region(tag: str) -> str:
    """`tag`, standardized, with its default region inserted: `en` is `en-GB`,
    `zh-Hant` is `zh-Hant-TW`, `gl-x-central` is `gl-ES-x-central`. A tag with
    no default region is returned standardized.
    """
    tag = standardize_lang(tag)
    _, script, region, _ = _split(tag)
    if region:
        return tag
    region = default_region(tag)
    if region is None:
        return tag
    parts = [part for part in tag.split("-") if part != "ZZ"]
    at = 2 if script else 1
    return "-".join(parts[:at] + [region] + parts[at:])


def likely_script(tag: str) -> Optional[str]:
    """The ISO 15924 script of `tag`: its script subtag, else the CLDR 49 likely
    script of its language in its default region (`zh-TW` is `Hant`, `zh` is
    `Hans`, `pa-PK` is `Arab`). `None` for a string that is not a language tag,
    for `und` and for an unknown language.
    """
    require_str(tag)
    tag = tag.strip()
    try:
        parse(tag)
    except LanguageTagError:
        return None
    tag = with_default_region(tag)
    _, script, _, extended = _split(tag)
    if script or extended:
        return script
    maximized = maximize(tag)
    return maximized.script if maximized else None


def _with_likely_script(tag: str) -> str:
    """`tag` with its default region and its likely script: `mey-DZ` is
    `mey-Arab-DZ`, `lzh-TW` is `lzh-Hant-TW`. A tag that names a script, or has
    no likely script, is returned unchanged.
    """
    _, script, _, extended = _split(tag)
    if script or extended:
        return tag
    likely = likely_script(tag)
    if likely is None:
        return tag
    parts = tag.split("-")
    return "-".join([parts[0], likely, *parts[1:]])


def region_members(group: str) -> FrozenSet[str]:
    """The two-letter region codes inside the CLDR territory group, or an empty
    set. CLDR lists a few codes that ISO 3166-1 does not assign, such as ``XK``."""
    require_str(group)
    group = group.upper()
    if not (group.isascii() and is_region(group)):
        return frozenset()
    leaves = _contents(group)
    if leaves == {group}:
        return frozenset()
    return frozenset(region for region in leaves if len(region) == 2)


def region_contains(group: str, region: str) -> bool:
    """Whether ``region`` is inside the CLDR territory ``group``, at any depth."""
    require_str(region, "region")
    return region.upper() in region_members(group)
