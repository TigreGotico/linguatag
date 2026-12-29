# Matching

<!-- agent-hint
covers: how lang_distance measures two tags and how closest_lang picks a tag from a list.
source: linguatag/_matching.py:lang_distance, linguatag/_matching.py:closest_lang, linguatag/_distance.py:tag_distance, linguatag/data/language_matching.json
generated: no, but docs/figures/distance-ladder.png comes from scripts/docs_figures.py. Edit the script, not the PNG
verify: python scripts/docs_figures.py --check && python scripts/check_doc_page.py docs/matching.md
see: dialects.md
-->

This page shows how linguatag decides whether a resource for one tag can serve a request for another.

`lang_distance` gives a number. `closest_lang` uses that number to pick from a list.

## A worked example

You have voices for `en-US` and `en-GB`, and a user asks for `en-AU`:

```python
from linguatag import closest_lang, lang_distance

print(lang_distance("en-AU", "en-US"))            # 5
print(lang_distance("en-AU", "en-GB"))            # 3
print(closest_lang("en-AU", ["en-US", "en-GB"]))  # en-GB
```

CLDR puts Australia in the same English cluster as Britain, so `en-GB` is nearer. With only `en-US` on hand, the answer is `en-US`, because 5 is a usable match:

```python
from linguatag import closest_lang

print(closest_lang("en-AU", ["fr-FR", "en-US"]))  # en-US
```

<!-- agent-hint: lang_distance and lang_matches are one-way. Pass the requested tag first. -->
`ZZ` is the BCP 47 code for an unknown region, so a tag with `ZZ` takes the default region of its language:

```python
from linguatag import closest_lang

print(closest_lang("pt-ZZ", ["pt-BR", "pt-PT"]))  # pt-PT
```

A script that CLDR gives no region of its own takes the CLDR region of the language, not the override region, because each override names one script: `pt-Cyrl` is measured as `pt-Cyrl-BR`. A macro-region such as `001` or `419` is a region, so `pt-001` takes no default region.

## The steps of a match

`closest_lang` calls `lang_distance` once for each candidate. `lang_distance` runs the steps in the diagram, and the first step that ends the walk gives the number.

```mermaid
flowchart TD
    start["desired and supported tag"] --> std["standardize_lang<br/>both tags"]
    std --> empty{"empty subtag?"}
    empty -- yes --> far["distance 100"]
    empty -- no --> prefix["keep the longest<br/>well-formed prefix"]
    prefix --> msa["write each spelling of<br/>Modern Standard Arabic as ar-001"]
    msa --> same{"same tag?"}
    same -- yes --> zero["distance 0"]
    same -- no --> und{"bare und or<br/>private use only?"}
    und -- yes --> far
    und -- no --> likely["add default region<br/>and likely script"]
    likely --> same2{"same tag?"}
    same2 -- yes --> zero
    same2 -- no --> cldr["CLDR 49 rules of UTS 35<br/>tag_distance"]
    cldr --> zh["Sinitic language against<br/>Mandarin: at least 100"]
    zh --> ar["Arabic variety in Arabic script<br/>against Modern Standard Arabic:<br/>at most 5"]
    ar --> number["distance"]
    number --> pick["closest_lang: keep the<br/>distances up to max_distance"]
    pick --> tie["smallest distance wins,<br/>then the tie rules"]
    tie --> result["the candidate as written,<br/>or None"]
```

*Figure: the path of one pair of tags, top to bottom. The steps before the CLDR rules end the walk early for empty, identical and undetermined tags, and the two steps after them are the rules that linguatag adds to CLDR.*

A voice id or a model name often adds a word to a tag. The longest well-formed prefix is the tag. A three-letter subtag after the language that the IANA registry does not list as an extlang counts as such a word, so `pt-foo` is measured as `pt`:

```python
from linguatag import lang_distance

print(lang_distance("zh-HK-HiuMaanNeural", "zh-HK"))  # 0
```

## How the distance works

`lang_distance(desired, supported)` standardizes both tags and gives a tag with no region its default region. Then it adds the likely script, and measures the CLDR 49 matching distance of UTS #35 section 4.4. Each subtag that differs adds the distance of the first CLDR rule that matches it.

```python
from linguatag import lang_distance

print(lang_distance("pt", "pt-PT"))          # 0
print(lang_distance("pt", "pt-BR"))          # 5
print(lang_distance("en-CA", "en-US"))       # 4
print(lang_distance("en-CA", "en-GB"))       # 5
print(lang_distance("en-AU", "en-NZ"))       # 4
print(lang_distance("sr-Latn", "sr-Cyrl"))   # 5
print(lang_distance("zh-Hans", "zh-Hant"))   # 54
print(lang_distance("nb", "no"))             # 1
print(lang_distance("en", "fr"))             # 84
```

Two regions of one language are 4 apart, or 5 when CLDR puts them in two clusters. Canada is in the US English cluster. Every English region outside that cluster is 3 from `en-GB`, so `en-AU` is 3 from `en-GB` and 4 from `en-NZ`. Two scripts of one language are 50 apart unless a CLDR rule gives less, as for Serbian. Two languages are 80 apart unless a rule gives less, as for Norwegian Bokmål and Norwegian. A differing region adds to the script or language distance, so `zh-Hans` (China) and `zh-Hant` (Taiwan) are 54 apart.

A macroregion in a tag, such as `419` or `001`, is in each CLDR region cluster that holds one of its regions. Its region distance is the largest over those clusters, as ICU `LocaleDistance` measures it. So `ar-001` is 5 from `ar-MA`.

A bare region tag such as `pt-US` matches by the CLDR 49 `$americas` rule: it is 4 from `pt-BR` and 5 from `pt-PT`. That is a match between written locales, not a claim about speech. Use a lect tag, such as `pt-US-x-micaelen`, for a spoken variety ([Dialects](dialects.md)).

The distance is not symmetric. CLDR has one-way rules, so a speaker of Swiss German accepts German, but not the reverse:

```python
from linguatag import lang_distance

print(lang_distance("gsw", "de"))   # 8
print(lang_distance("de", "gsw"))   # 84
```

## The distance ladder

The figure puts 13 pairs on one scale. The dashed line is `DEFAULT_MAX_LANGUAGE_DISTANCE`, 10.

![Horizontal bars of lang_distance for 13 tag pairs, from pt to pt-PT at 0 up to und to en and yue to cmn at 100. The default limit is 10. Pairs at 10 or less: pt to pt-PT 0, nb to no 1, en-AU to en-GB 3, en-CA to en-US 4, arz to ar 5, pt to pt-BR 5, gsw to de 8, yue-HK to zh-HK 10. Pairs above the limit: zh-Hans to zh-Hant 54, de to gsw 84, en to fr 84, und to en 100, yue to cmn 100.](figures/distance-ladder.png)

*Figure: `lang_distance` of 13 pairs. Read the gap: none of these pairs falls between 10 and 54, which fits the rule that a different script is 50 apart and a different language is 80 apart.*

## The max_distance argument

`closest_lang` and `lang_matches` accept a candidate when its distance is `max_distance` or less. The default is `DEFAULT_MAX_LANGUAGE_DISTANCE`, which is 10. UTS #35 puts the threshold above a region difference (4) and below a script difference (50). The bound is inclusive, because CLDR gives 10 for a language against its macrolanguage.

```python
from linguatag import DEFAULT_MAX_LANGUAGE_DISTANCE, closest_lang, lang_matches

print(DEFAULT_MAX_LANGUAGE_DISTANCE)                       # 10
print(closest_lang("pt-BR", ["pt-PT"]))                    # pt-PT
print(closest_lang("pt-BR", ["pt-PT"], max_distance=0))    # None
print(lang_matches("en-AU", "en-US"))                      # True
print(lang_matches("en-AU", "en-US", max_distance=0))      # False
print(lang_matches("arz", "ar"))                           # True
print(lang_matches("ar", "arz"))                           # False
```

Pass `max_distance=0` to accept exact matches only. `lang_matches(a, b)` is `lang_distance(a, b) <= max_distance`, so it is also one-way.

## Fall back to a regional variant

A request for a region that the list lacks gets the nearest regional variant. CLDR groups Mexican Spanish with Latin American Spanish, `es-419`, so `es-419` is at distance 4 and `es` and `es-ES` are at distance 5:

```python
from linguatag import closest_lang, lang_distance

print(lang_distance("es-MX", "es-419"))                  # 4
print(lang_distance("es-MX", "es-ES"))                   # 5
print(closest_lang("es-MX", ["es", "es-419", "es-ES"]))  # es-419
```

## Stay within the requested language

By default a candidate of another language can win over a candidate of the requested language that names another script or region. Pass `within_language=True` to keep the answer in the requested language. With no candidate of the language, the result is the same as without the option.

```python
from linguatag import closest_lang

bosnian = ["bs", "sr", "sr-Latn", "hr", "cnr"]
print(closest_lang("bs-Cyrl", bosnian))                          # None
print(closest_lang("bs-Cyrl", bosnian, within_language=True))    # None
print(closest_lang("bs-Cyrl", ["bs", "bs-Cyrl"], within_language=True))  # bs-Cyrl
print(closest_lang("es-US", ["es-ES", "es-419"], within_language=True))  # es-419
print(closest_lang("zh-TW", ["zh-Hans", "zh-Hant"], within_language=True))  # zh-Hant
print(closest_lang("zh-Hant", ["zh-TW"], within_language=True))  # zh-TW
print(closest_lang("pt-BR", ["pt", "pt-PT"], within_language=True))     # pt
print(closest_lang("pt-BR", ["pt-PT", "pt-BR"], within_language=True))  # pt-BR
print(closest_lang("sr-Latn-RS", ["sr", "sr-Latn", "cnr"], within_language=True))  # sr-Latn
print(closest_lang("als-AL", ["sq"], within_language=True))      # sq
```

The steps, in order:

1. Only the candidates of the language of the request compete. The language is the one after `standardize_lang`, with one exception: a member of a macrolanguage that CLDR folds into another member stays itself. So `cnr` (Montenegrin) is not Serbian here, and `closest_lang("sr-Latn-RS", ["sr-Latn", "cnr"], within_language=True)` is `sr-Latn`.
2. The request has a script: the script it states, else the likely script of its language (`zh-TW` is `Hant`). When at least one candidate has that script, stated or likely, only those candidates compete. When the request states the script and no candidate has it, the result is `None`: `closest_lang("hr-Cyrl", ["hr", "hr-Latn"], within_language=True)` is `None`. A script that the request does not state (`zh-TW` is `Hant`) is only a preference. With no candidate of that script, all candidates of the language compete.
3. A candidate that spells the request wins.
4. When no remaining candidate states the script, the request normally drops it. The script stays if a candidate uses it implicitly and dropping it would change the request's likely script. For example, `zh-TW` implies `Hant`, but bare `zh` implies `Hans`, so `zh-Hant` keeps its script. The region, variants and private-use subtags stay. A candidate that spells the reduced tag wins.
5. Otherwise the smallest distance from the original request wins, as in the default call on the remaining candidates. The request keeps its region, so the region containment of the default call applies. For example, `closest_lang("es-US", ["es-ES", "es-419"], within_language=True)` is `es-419`.

A candidate that wins in step 3, 4 or 5 must also be within `max_distance` of the request as written after step 4. Otherwise the result is `None`. The option reads scripts and regions without raising, so a candidate such as `en-US-JennyNeural` or `eu-x-bizkaiera` is never an error. A `lects` value that is not valid raises `ValueError`, as in the default call. The request is never expanded with likely subtags to find a region.

## Ties

When two candidates have the same distance, `closest_lang` applies these rules in order:

1. A candidate that spells the requested tag itself, after `standardize_lang`, wins: `closest_lang("pt-PT", ["pt", "pt-PT"])` is `pt-PT`.
2. A candidate that writes the language with another code of it (a deprecated code or an extlang form) loses: `closest_lang("hak", ["hak", "zh-hak"])` is `hak`, and `closest_lang("zh-hak", ["hak", "zh-hak"])` is `zh-hak`.
3. A candidate with a language, extlang or region subtag that has an IANA Preferred-Value loses: `closest_lang("ar-apc", ["ajp", "apc"])` is `apc`, and `closest_lang("my-MM", ["my-BU", "my-MM"])` is `my-MM`.
4. A CLDR paradigm locale wins (`en-US`, `en-GB`, `es-ES`, `es-419`, `pt-BR`, `pt-PT`): `closest_lang("es-MX", ["es-CR", "es-419"])` is `es-419`.
5. Otherwise the first candidate in the list wins.

`standardize_lang` turns an ISO 639-2 code such as `fra` into `fr`, so `fra` spells `fr` for rule 1. It has no Preferred-Value, so rules 2 and 3 do not apply to it. The first of the two in the list wins:

```python
from linguatag import closest_lang

print(closest_lang("fr", ["fra", "fr"]))  # fra
print(closest_lang("fr", ["fr", "fra"]))  # fr
```

## A macrolanguage and its members

A listed macrolanguage matches each of its members when the script and the region agree. A member against its macrolanguage costs 4, plus the script and region cost of two tags of one language. So `mve` (Pakistan, Arabic script) is 58 from `mwr` (India, Devanagari), and `rwr` is 4. Two members keep their own distance. The rule covers the macrolanguages in a cited table, `data/default_members.json`. The table lists Marwari (`mwr`), whose members are `dhd`, `mtr`, `mve`, `rwr`, `swv` and `wry`:

```python
from linguatag import closest_lang, lang_distance

print(lang_distance("rwr", "mwr"))                  # 4
print(closest_lang("rwr", ["mwr"]))                 # mwr
print(closest_lang("mwr", ["dhd", "rwr", "hi"]))    # rwr
print(closest_lang("mwr", ["mwr", "rwr"]))          # mwr
```

A request for a macrolanguage goes to its default member (`default_member`), then to a candidate that spells the request. A candidate that is the macrolanguage code itself wins over every member. Every other macrolanguage keeps its CLDR distances.

## und and private-use tags

A bare `und` names no language (RFC 5646 section 4.1). A script or region added to it says no more, so `und-Zzzz`, `und-ZZ` and `und-PT` all match `und`. Extensions and variants, such as `und-u-co-phonebk` and `und-1995`, are not locations and keep their own distance. A tag of private-use subtags only, such as `x-foo`, names only what its users agree on (section 4.6), and `und-x-foo` keeps its own identity. Surrounding whitespace is ignored. A collapsed tag or a private-use tag is 100 from a language tag:

```python
from linguatag import closest_lang, lang_distance

print(lang_distance("und", "en"))                    # 100
print(lang_distance("x-foo", "x-bar"))               # 100
print(lang_distance("und-ZZ", "und"))                # 0
print(lang_distance("und-Zzzz", "und"))              # 0
print(lang_distance("und-PT", "und"))                # 0
print(lang_distance("und-x-foo", "en"))              # 100
print(lang_distance("und-u-co-phonebk", "und"))      # 100
print(lang_distance("und-1995", "und"))              # 100
print(lang_distance("x-foo", "x-foo"))               # 0
print(closest_lang("und-US", ["und", "en-US"]))      # und
print(closest_lang(" und ", ["en-US", "und"]))       # und
```

## Arabic

An Arabic variety in Arabic script is at most 5 from Modern Standard Arabic (`ar`, `arb` or `ar-001`). The varieties are the individual languages of the `ar` macrolanguage, `ar` with any region, and Hassaniyya (`mey`). The spellings of Modern Standard Arabic are identical to each other:

```python
from linguatag import lang_distance

print(lang_distance("ar", "arb"))       # 0
print(lang_distance("arz", "ar"))       # 5
print(lang_distance("ar-MA", "ar"))     # 5
print(lang_distance("mey", "ar"))       # 5
print(lang_distance("pga", "ar"))       # 64
print(lang_distance("pga-Arab", "ar"))  # 5
```

`is_arabic_variety` tells whether a tag names Arabic. Only the language subtag counts, so a script, region or private-use subtag does not change the answer. A different language in Arabic script is not Arabic:

```python
from linguatag import is_arabic_variety

print(is_arabic_variety("ar-Latn-x-buckwalt"))  # True
print(is_arabic_variety("arz-EG"))              # True
print(is_arabic_variety("pga"))                 # True
print(is_arabic_variety("fa"))                  # False
print(is_arabic_variety("und-Arab"))            # False
```

CLDR alone gives 10 for `arz` against `ar` in one region. CLDR writes Juba Arabic (`pga`), Cypriot Maronite Arabic (`acy`) and Hassaniyya in Senegal (`mey-SN`) in Latin script, so they get the rule only with an explicit `-Arab` subtag. No other macrolanguage gets such a rule.

## Chinese

A spoken member of the `zh` macrolanguage other than Mandarin is a different language from `cmn`, and from `zh` in Simplified script. These members include Cantonese, Hakka, Min Nan, Wu, Gan and Xiang. `zh` in Traditional script keeps the CLDR distance, because a `zh-HK` resource is often Cantonese:

```python
from linguatag import closest_lang, lang_distance

print(lang_distance("yue", "cmn"))       # 100
print(lang_distance("hak", "zh-CN"))     # 100
print(lang_distance("yue-HK", "zh-HK"))  # 10
print(closest_lang("yue", ["zh-CN", "zh-HK"]))  # None
```

Literary Chinese (`lzh`) has no speakers, so this rule leaves it out. CLDR 49 writes it in Traditional script in China:

```python
from linguatag import lang_distance

print(lang_distance("lzh", "zh-Hant-CN"))  # 10
print(lang_distance("lzh-TW", "zh-Hant"))  # 10
print(lang_distance("lzh-Hans", "cmn"))    # 10
print(lang_distance("lzh", "zh-Hant"))     # 14
```

A bare `zh-Hant` is Taiwan, so a bare `lzh` is 14 from it. Fanti (`fat`) and Mandinka (`mnk`) match no other language, Akan (`ak`) and Mandingo (`man`) included. Twi (`tw`) is an alias of Akan, at distance 0.

---
[← Likely subtags and default regions](likely-subtags.md) · [Home](index.md) · [Dialects →](dialects.md)
