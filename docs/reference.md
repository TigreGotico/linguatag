# Reference

<!-- agent-hint
covers: the signature, the return value and one example of each name in linguatag.__all__
source: linguatag/__init__.py:__all__, linguatag/_standardize.py, linguatag/_regions.py, linguatag/_matching.py, linguatag/_lects.py, linguatag/_lineage.py, linguatag/_writing_systems.py
generated: no
verify: python scripts/check_doc_page.py docs/reference.md
see: getting-started.md, matching.md
-->

This page gives the signature and one example for each name that `from linguatag import ...` offers. Each name has a page that explains its rules, and the table at the end links it.

## Normalise a tag

`standardize_lang(tag: str, macro: bool = False) -> str` puts a tag in one canonical form. It never raises for a `str`. A tag that is not a `str`, such as `None`, raises `TypeError`, and so do `parse_tag`, `standard_tag`, `default_member`, `default_region`, `language_scope`, `likely_script`, `macrolanguage_members`, `region_members` and every function that measures or matches tags. A script or a region that is not a `str` also raises `TypeError` in `script_features`, `script_distance_by_name` and `region_contains`, and `script_distance` raises `TypeError` for an argument that is not a `dict`. For a string that is not a well-formed tag, it replaces the language and the extlang and gives each subtag its BCP 47 case.

```python
from linguatag import standardize_lang

print(standardize_lang("EN_us"))              # en-US
print(standardize_lang("iw"))                 # he
print(standardize_lang("zh-HK-HiuMaanNeural"))  # zh-HK-hiumaanneural
```

`standard_tag(tag: str) -> str` gives the plain ISO tag: the canonical language after the macrolanguage fold, with its script and region, and no private-use, variant or extension subtag. `pt-PT-x-porto` gives `pt-PT`. It never raises for a `str`; a tag with no language, or with an empty subtag such as `pt-PT-`, gives `und`. The rules are in [Parsing](parsing.md).

```python
from linguatag import standard_tag

print(standard_tag("pt-PT-x-porto"))  # pt-PT
```

`canonical_tag(tag: str) -> tuple` gives the canonical tag and the rule that made it. The rule is one of `renamed`, `deprecated`, `iso639-3`, `macrolanguage` and `lect-fallback`, in this order of precedence. The rule is `None` when the result is the input tag. `renamed` reads `data/renames.tsv`. `deprecated` and `iso639-3` read the CLDR language aliases: a whole grandfathered tag such as `i-klingon`, or an extlang pair such as `zh-cmn`, goes before its first subtag. `lect-fallback` gives the longest RFC 4647 Lookup prefix that is a data key, for a tag with a region, a variant or a private-use subtag that is not a data key.

The result never gets a region that the input does not have: `swc` gives `sw`, not `sw-CD`. The result keeps the script of the input and the script of a CLDR replacement: `sh` gives `sr-Latn`, and `en-Latn` stays `en-Latn`. Only the lect fallback removes subtags, and the reason names the rule with the highest precedence: `iw-IL` gives `he` with `deprecated`. `tl` stays `tl`, as in `standardize_lang`.

```python
from linguatag import canonical_tag

print(canonical_tag("por"))             # ('pt', 'iso639-3')
print(canonical_tag("cmn"))             # ('zh', 'macrolanguage')
print(canonical_tag("es-CL-x-andino"))  # ('es-CL-x-norte', 'renamed')
print(canonical_tag("zh-Hant-TW"))      # ('zh', 'lect-fallback')
print(canonical_tag("swc"))             # ('sw', 'iso639-3')
print(canonical_tag("i-klingon"))       # ('tlh', 'deprecated')
```

## Read the subtags of a tag

`parse_tag(tag: str, strict: bool = True) -> LanguageTag` gives the subtags of a tag and replaces nothing. It reads underscores as hyphens and ignores case. `LanguageTag` has the fields `language`, `extlangs`, `script`, `region`, `variants`, `extensions`, `private` and `whole`. `whole` holds a private-use tag or a grandfathered tag that has no replacement. For a string that is not a well-formed tag, `parse_tag` raises `LanguageTagError`, a `ValueError`. With `strict=False`, it keeps the longest well-formed prefix and an over-long private-use part, and reads a POSIX locale.

```python
from linguatag import LanguageTagError, parse_tag

tag = parse_tag("pt_latn_pt")
print(tag.language, tag.script, tag.region)   # pt Latn PT
print(parse_tag("x-foo").whole)               # x-foo
try:
    parse_tag("pt--PT")
except LanguageTagError:
    print("not a tag")                        # not a tag
```

## Region and script of a bare tag

`default_region(tag: str) -> Optional[str]` gives the region where the language started and is still spoken. It returns `None` for a language that has none.

`with_default_region(tag: str) -> str` gives the standardized tag with that region inserted. A variant or a private-use subtag stays after the region. A tag with no default region comes back standardized and otherwise unchanged.

`likely_script(tag: str) -> Optional[str]` gives the ISO 15924 script of the tag, or the script that CLDR 49 expects for it. It returns `None` for a string that is not a language tag, for `und` and for an unknown language.

```python
from linguatag import default_region, likely_script, with_default_region

print(default_region("en"))                # GB
print(with_default_region("zh-Hant"))      # zh-Hant-TW
print(with_default_region("gl-x-central")) # gl-ES-x-central
print(with_default_region("xx"))           # xx
print(likely_script("ar"))                 # Arab
print(likely_script("und"))                # None
```

`region_members(group: str) -> frozenset[str]` gives every two-letter region code inside a CLDR territory group, such as `419` (Latin America and the Caribbean), `150` (Europe) or `001` (the world). The codes are the ones that CLDR lists. Most are ISO 3166-1 codes. CLDR also lists `XK` (Kosovo) and the reserved codes `AC`, `CP`, `CQ`, `DG`, `EA`, `IC` and `TA`. The two-letter codes `EU`, `EZ`, `UN` and `QO` are groups too. It reads the CLDR containment data and follows nested groups. It returns an empty set when `group` is not a group. The input is not case-sensitive.

`region_contains(group: str, region: str) -> bool` is true when `region` is inside `group`, directly or through nested groups. A group does not contain itself, and a nested group is not a member.

```python
from linguatag import region_contains, region_members

print(region_contains("419", "MX"))  # True
print(region_contains("019", "CO"))  # True
print(region_contains("419", "ES"))  # False
print(len(region_members("419")))    # 52
print(sorted(region_members("419"))[:5])  # ['AG', 'AI', 'AR', 'AW', 'BB']
print(region_members("PT"))          # frozenset()
```

`language_scope(tag: str) -> Optional[str]` gives the IANA scope of the primary language subtag: `"language"`, `"macrolanguage"`, `"collection"` (a language family), `"special"` (`mul`, `und`, `zxx`, `mis`) or `"private-use"`. It returns `None` for a subtag that the IANA registry does not hold, such as the retired ISO 639-3 code `mol`. Give the subtag as the registry spells it: `pt`, not `por`. A grandfathered or redundant tag gives the scope of its preferred value: `i-klingon` is `tlh`.

```python
from linguatag import language_scope

print(language_scope("itc"))   # collection
print(language_scope("zh"))    # macrolanguage
print(language_scope("en-US")) # language
print(language_scope("mol"))   # None
```

`OVERRIDES` maps a language to the `(script, region)` that linguatag uses in place of the CLDR value. Each entry cites its source in `linguatag/_regions.py`.

```python
from linguatag import OVERRIDES

print(sorted(OVERRIDES))           # ['ar', 'en', 'pt', 'ur', 'yue']
print(OVERRIDES["pt"])             # ('Latn', 'PT')
```

`maximize(tag: str) -> Optional[LanguageTag]` adds the likely subtags of CLDR 49 (UTS #35 section 4.3) with no overrides, so `en` gives `US`, not the default region `GB`. It returns `None` for `und` and for a language with no CLDR entry.

```python
from linguatag import maximize

print(maximize("zh-TW"))   # zh-Hant-TW
print(maximize("en"))      # en-Latn-US
print(maximize("und"))     # None
```

## Measure and pick

`lang_distance(desired: str, supported: str, lects: Optional[str] = None) -> int` gives the CLDR 49 matching distance. `0` is identical, and a value above `DEFAULT_MAX_LANGUAGE_DISTANCE` is no usable match. The first argument is the request, because the distance is one-way.

`lang_matches(a: str, b: str, max_distance: int = 10) -> bool` is `lang_distance(a, b) <= max_distance`.

`lookup_tags(tag: str) -> List[str]` gives the tags that RFC 4647 section 3.4 (Lookup) tries for `tag`, most specific first: one subtag goes at a time from the end, and a singleton goes with the subtag after it. See [Dialects](dialects.md).

`closest_lang(target: str, available: Sequence[str], max_distance: int = 10, lects: Optional[str] = None, *, within_language: bool = False) -> Optional[str]` returns the entry of `available` with the smallest distance, as written in the list. It returns `None` when no entry is within `max_distance`. With `within_language=True`, only the candidates of the requested language compete ([Matching](matching.md)). `available` is read once, so an iterator works. A `str` as `available` raises `TypeError`.

```python
from linguatag import DEFAULT_MAX_LANGUAGE_DISTANCE, closest_lang, lang_distance, lang_matches

print(DEFAULT_MAX_LANGUAGE_DISTANCE)                    # 10
print(lang_distance("en-AU", "en-US"))                  # 5
print(lang_matches("arz", "ar"))                        # True
print(closest_lang("en-AU", iter(["fr", "en-GB"])))     # en-GB
print(closest_lang("en", []))                           # None
print(closest_lang("bs-Cyrl", ["bs", "bs-Cyrl"], within_language=True))  # bs-Cyrl
```

`default_member(tag: str) -> Optional[str]` gives the member of a macrolanguage that stands for it, and `None` for any other tag. A cited choice in `data/default_members.json` comes first, then the member that CLDR folds into the macrolanguage.

`macrolanguage_members(tag: str) -> FrozenSet[str]` gives the IANA individual languages of a macrolanguage, and an empty set for any other tag.

```python
from linguatag import default_member, macrolanguage_members

print(default_member("mwr"))                   # rwr
print(default_member("zh"))                    # cmn
print(default_member("pt"))                    # None
print(sorted(macrolanguage_members("mwr")))    # ['dhd', 'mtr', 'mve', 'rwr', 'swv', 'wry']
print(macrolanguage_members("pt"))             # frozenset()
```

The page [Matching](matching.md) gives the steps and the tie rules.

## Dialects

`LECT_MODES` is the tuple of values that the `lects` argument takes besides `None`. `lect_steps(a: str, b: str) -> Optional[int]` counts the steps between two private-use dialect tags in the dialect tree, and returns `None` when they do not meet.

```python
from linguatag import LECT_MODES, lect_steps

print(LECT_MODES)                                  # ('dialect', 'standard')
print(lect_steps("pt-x-central", "pt-x-minhoto"))  # 2
print(lect_steps("pt", "en"))                      # None
```

`lect_places(tag: str) -> Optional[dict]` gives the places where a lect is spoken: `regions` (ISO 3166-2 codes), `islands`, `cities` and `areas` (named areas with no ISO 3166-2 code). `refs` maps each place or region code to its references, as `Author Year: page`. `works` maps each reference key to its full citation. It returns `None` when the tag is not a lect in the data.

```python
from linguatag import lect_places

places = lect_places("pt-BR-x-sul")
print(places["regions"])          # ['BR-RS']
print(places["refs"]["BR-RS"])    # ['Nascentes 1955: 218']
print(lect_places("pt-BR"))       # None
```

## Genealogy, place and time

`parent(tag: str) -> Optional[str]` gives the genealogical parent. `ancestors(tag: str) -> List[str]` gives the chain of parents, nearest first. `family(tag: str) -> str` and `family_path(tag: str) -> Tuple[str, ...]` give the family as text and as clade names. `catalog_ids(tag: str) -> Dict[str, Optional[str]]` gives the `glottolog_code` and `wikidata_qid` of a tag.

`ancestry_similarity(a, b) -> float` (the arguments `max_depth`, `temporal_decay` and `decay_halflife` have no effect and give a `DeprecationWarning`), `geographic_distance(a, b, normalize=True) -> Optional[float]` and `temporal_distance(a, b, reference_year=2025) -> Optional[float]` measure two tags. `script_features(script) -> dict`, `script_distance(a: dict, b: dict) -> float` and `script_distance_by_name(a: str, b: str) -> float` compare writing systems. A script is an ISO 15924 code (`Latn`) or an English name (`Latin`). A script that `scripts.json` has no record for raises `KeyError`, and the message names the script. The Tifinagh (`Tfng`) record describes Neo-Tifinagh, which writes each vowel with a letter, and not the traditional Tuareg script.

```python
from linguatag import ancestors, script_distance_by_name, temporal_distance

print(ancestors("pt-PT-x-porto")[0])                    # pt-PT-x-minho
print(round(script_distance_by_name("Latin", "Greek"), 4))  # 0.0833
print(temporal_distance("la", "qqq"))                   # None
```

## Ask about Arabic

`is_arabic_variety(tag: str) -> bool` tells whether the language subtag of the tag is Arabic or a variety of it. Script and region do not count.

```python
from linguatag import is_arabic_variety

print(is_arabic_variety("arz-EG"))   # True
print(is_arabic_variety("ur"))       # False
```

## Name a language

`language_name(tag: str) -> Optional[str]` is the English name of a tag, with its script and region in parentheses. The names come from CLDR 49. Variants and private-use subtags add nothing. The result is `None` when CLDR has no name for the language, when the tag is `und` or is not a language tag. A script or region with no name is left out. A member with no name of its own takes the name of its macrolanguage.

```python
from linguatag import language_name

print(language_name("pt-BR"))    # Portuguese (Brazil)
print(language_name("sr-Latn"))  # Serbian (Latin)
print(language_name("qaa"))      # None
```

`language_name(tag, in_language)` gives the name of the language, without a script or region, in one of `ar ast bg ca da de es eu fr fy gl hr it kab nl oc pt ro sk`. Another `in_language` gives `None`. A region has its own names where CLDR gives them, and `in_language` with no region takes its default region, so `pt` is `pt-PT`.

`autonym(tag: str) -> Optional[str]` is the name of a language in that language. `find_language(name: str, in_language: str = "en") -> Optional[str]` is the code that a name stands for, with an exact match that ignores letter case and Unicode composition. It finds the names of a parent locale too. `native_name(tag: str) -> Optional[str]` is the autonym with the script and region that the tag gives, in the same language and with the brackets of that language. The data has the regions that CLDR gives the language a locale for. Another region shows its code. `alpha3(tag: str) -> Optional[str]` is the ISO 639-3 code.

```python
from linguatag import alpha3, autonym, find_language, language_name, native_name

print(language_name("de", "es"))     # alemán
print(language_name("pl", "pt"))     # polaco
print(autonym("pt-BR"))              # português
print(native_name("pt-BR"))          # português (Brasil)
print(native_name("sr-Latn-RS"))     # srpski (latinica, Srbija)
print(native_name("pt-ZW"))          # português (ZW)
print(find_language("alemán", "es")) # de
print(alpha3("de-AT"))               # deu
```

## Renamed tags

`renamed_tags() -> Dict[str, str]` maps each data key that linguatag renamed to its current key. It reads `linguatag/data/renames.tsv` and returns a read-only view.

```python
from linguatag import renamed_tags

print(renamed_tags()["pmh-x-apabhram"])  # inc-x-magadhi-apabhram
```

## Where each name is explained

| Names | Page |
| --- | --- |
| `standardize_lang`, `parse_tag`, `LanguageTag`, `LanguageTagError` | [Parsing and normalising tags](parsing.md) |
| `default_region`, `with_default_region`, `likely_script`, `maximize`, `OVERRIDES` | [Likely subtags and default regions](likely-subtags.md) |
| `lang_distance`, `lang_matches`, `closest_lang`, `DEFAULT_MAX_LANGUAGE_DISTANCE` | [Matching](matching.md) |
| `language_name`, `autonym`, `native_name`, `find_language`, `alpha3` | [Name a language](#name-a-language) |
| `is_arabic_variety` | [Getting started](getting-started.md#tell-whether-a-tag-names-arabic) |
| `LECT_MODES`, `lect_steps` | [Dialects](dialects.md) |
| `renamed_tags` | [Data and licence](data-and-licence.md#renamed-tags) |
| `parent`, `ancestors`, `family`, `family_path`, `catalog_ids`, `ancestry_similarity`, `geographic_distance`, `temporal_distance`, `script_features`, `script_distance`, `script_distance_by_name` | [Genealogy, place and time](genealogy.md) |

---
[← Performance](performance.md) · [Home](index.md) · [Leader languages →](leader-languages.md)
