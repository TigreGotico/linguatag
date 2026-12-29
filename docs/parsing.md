# Parsing and normalising tags

<!-- agent-hint
covers: how standardize_lang gives a tag one spelling, and how parse_tag reads the subtags of a tag.
source: linguatag/_standardize.py:standardize_lang, linguatag/_bcp47.py:parse (exported as parse_tag), linguatag/_bcp47.py:standardize
generated: no
verify: python scripts/check_doc_page.py docs/parsing.md
see: likely-subtags.md
-->

This page shows how linguatag gives every way of writing a language tag one spelling. Use `standardize_lang` for this. It is the call that the rest of the package uses before it compares two tags.

## standardize_lang

```python
from linguatag import standardize_lang

print(standardize_lang("en_us"))      # en-US
print(standardize_lang("iw"))         # he
print(standardize_lang("eng"))        # en
print(standardize_lang("zh-hak"))     # hak
print(standardize_lang("ar-arz-EG"))  # arz-EG
print(standardize_lang("ajp-JO"))     # apc-JO
print(standardize_lang("my-BU"))      # my-MM
print(standardize_lang("sh"))         # sr-Latn
print(standardize_lang("en-Latn"))    # en
print(standardize_lang("cmn"))        # cmn
print(standardize_lang("tgl"))        # tl
print(standardize_lang("por-PT-x-porto"))  # pt-PT-x-porto
print(standardize_lang("es-Latn-MX"))      # es-MX
```

Each line applies one rule:

| Input | Output | Rule |
| --- | --- | --- |
| `en_us` | `en-US` | An underscore becomes a hyphen, and each subtag takes its BCP 47 case. |
| `iw`, `ajp-JO`, `my-BU` | `he`, `apc-JO`, `my-MM` | A deprecated subtag becomes its IANA Preferred-Value (RFC 5646 section 4.5). |
| `zh-hak`, `ar-arz-EG` | `hak`, `arz-EG` | A language and its extlang become the extlang. |
| `eng` | `en` | An ISO 639-2 code becomes its two-letter code, from the CLDR alias rules. |
| `sh` | `sr-Latn` | A legacy code becomes its CLDR replacement. |
| `en-Latn` | `en` | A script that the IANA registry suppresses for the language goes (RFC 5646 section 3.1.9). |
| `pa-Guru-PK` | `pa-Guru-PK` | `Guru` stays because the likely script of `pa-PK` is `Arab`. |
| `cmn` | `cmn` | An encompassed language keeps its own code. It does not become its macrolanguage `zh`. |
| `tgl` | `tl` | Tagalog stays `tl`. CLDR replaces it with Filipino, `fil`, and linguatag does not. |
| `por-PT-x-porto` | `pt-PT-x-porto` | The language folds to its two-letter code, and every other subtag stays, the private-use dialect subtag too. |
| `es-Latn-MX` | `es-MX` | The default script of the language goes, and the region stays. |
| `tl-Latn-PH` | `tl-PH` | Tagalog stays `tl` with other subtags too, and `Latn`, its IANA Suppress-Script, goes. |

`standardize_lang(tag, macro=True)` folds an individual language into its macrolanguage with the CLDR 49 macrolanguage rules. CLDR folds only the main member of a macrolanguage, so Mandarin becomes `zh` and Cantonese stays `yue`:

```python
from linguatag import standardize_lang

print(standardize_lang("cmn", macro=True))  # zh
print(standardize_lang("arb", macro=True))  # ar
print(standardize_lang("yue", macro=True))  # yue
```

A private-use subtag names a lect of the member language, and no lect of the macrolanguage. So a fold drops it. A tag that the fold does not change keeps it:

```python
from linguatag import standardize_lang

print(standardize_lang("cmn-x-beijing", macro=True))  # zh
print(standardize_lang("pt-PT-x-porto", macro=True))  # pt-PT-x-porto
```

`standard_tag(tag)` gives the plain ISO tag to choose a resource with, such as a voice or a model. It keeps the canonical language, after the macrolanguage fold, and the script and the region. It drops the private-use, variant and extension subtags. A tag with no language gives `und`:

```python
from linguatag import standard_tag

print(standard_tag("pt-PT-x-porto"))        # pt-PT
print(standard_tag("en-GB-oed"))            # en-GB
print(standard_tag("cmn-x-beijing"))        # zh
print(standard_tag("sr-Latn-RS"))           # sr-Latn-RS
print(standard_tag("zh-HK-HiuMaanNeural"))  # zh-HK
print(standard_tag("x-foo"))                # und
```

`standardize_lang` never raises. A string that is not a well-formed tag gets the extlang and deprecated-language rules and the BCP 47 case of each subtag, and nothing more:

```python
from linguatag import standardize_lang

print(standardize_lang("zh-HK-HiuMaanNeural"))  # zh-HK-hiumaanneural
```

A leading, trailing or doubled separator makes an empty subtag, and BCP 47 section 2.1 gives a subtag 1 to 8 characters. So `pt-BR-` is not a tag. `standardize_lang` keeps the separator, `standard_tag` gives `und`, and the matching functions put the string at distance 100 from every tag, so it matches nothing. When the input can contain extra separators, remove the empty subtags before the call. `str.strip` removes only the leading and trailing separators, so split the string and join the parts that are not empty:

```python
from linguatag import closest_lang, standardize_lang

print(standardize_lang("pt_BR_"))                     # pt-BR-
print(closest_lang("pt--BR", ["pt-PT", "pt-BR"]))     # None
parts = "pt--BR".replace("_", "-").split("-")
print(closest_lang("-".join(p for p in parts if p), ["pt-PT", "pt-BR"]))  # pt-BR
```

A POSIX locale string from `LANG` or `locale.getlocale()` reads as its language. The codeset after `.` goes. A modifier after `@` that names a script or a variant becomes that subtag, and any other modifier goes. `C` and `POSIX` name no language:

```python
from linguatag import standardize_lang

print(standardize_lang("ar_SA.UTF-8"))  # ar-SA
print(standardize_lang("sr_RS@latin"))  # sr-Latn-RS
print(standardize_lang("C.UTF-8"))      # und
```

## Read the subtags with parse_tag

```python
from linguatag import LanguageTagError, parse_tag

print(parse_tag("EN-latn-us"))         # en-Latn-US
print(parse_tag("en-latn-us").script)  # Latn
try:
    parse_tag("en-")
except LanguageTagError as error:
    print(error)                       # subtag '' is not 1 to 8 letters and digits
```

`parse_tag` returns a `LanguageTag` with the fields `language`, `extlangs`, `script`, `region`, `variants`, `extensions`, `private` and `whole`. It follows the RFC 5646 section 2.1 grammar, and it replaces nothing. It reads `root` as `und`, and it gives `None` as the language of `und`. `LanguageTagError` is a subclass of `ValueError`.

`standardize_lang` replaces deprecated and extlang subtags, so `standardize_lang("sgn-US")` is `ase`. A tag with an extlang whose IANA `Prefix` is a different language stays as written: `standardize_lang("en-hak")` is `en-hak`. White space around a tag is no part of it (RFC 5646 section 2.1), so `standardize_lang(" pt-br ")` is `pt-BR`. A space inside a tag, as in `pt- BR`, leaves the tag malformed. Only the names in `linguatag.__all__` are the public API. The modules inside the package, such as `linguatag._bcp47`, are internal.

`parse_tag(tag, strict=False)` reads a string that is not well-formed as far as it can. The longest well-formed prefix before `-x-` is the tag, and the private-use part stays, also with a subtag longer than 8 characters. It raises `LanguageTagError` only when no prefix names a language:

```python
from linguatag import parse_tag

print(parse_tag("bs-Cyrl-BA-Latn", strict=False))        # bs-Cyrl-BA
print(parse_tag("an-x-benasques", strict=False).private)  # x-benasques
```

## The standards behind the steps

`parse_tag` follows the RFC 5646 section 2.1 grammar:

```text
langtag  = language ["-" script] ["-" region] *("-" variant) *("-" extension) ["-" privateuse]
language = 2*3ALPHA ["-" extlang] / 4ALPHA / 5*8ALPHA
```

A grandfathered tag has no subtag structure, so `parse_tag` reads it whole.

`standardize_lang` applies the steps of RFC 5646 section 4.5 in this order:

1. It sorts the extensions by their singleton.
2. It replaces a grandfathered or redundant tag with its IANA Preferred-Value.
3. It replaces each subtag with its Preferred-Value. For an extlang, the Preferred-Value replaces the language subtag too.

The replacements are the IANA Preferred-Values and the CLDR 49 alias rules, which apply as UTS #35 Annex C applies them. When the two give different values for one subtag, the IANA value wins. Then the script that the IANA `Suppress-Script` field names for the language goes (RFC 5646 section 3.1.9), unless CLDR gives the language a different likely script in that region. The variants go into alphabetical order (UTS #35 section 5).

UTS #35 Annex C also replaces an individual language with its macrolanguage. `standardize_lang` does this only with `macro=True`. `maximize` always does it, because UTS #35 section 4.3 tells it to. CLDR makes `twi` into `ak` through `tw`, and `bih` into `bho` through `bh`. Without the macrolanguage step, `twi` becomes `tw` and `bih` stays `bih`.

---
[← Getting started](getting-started.md) · [Home](index.md) · [Likely subtags and default regions →](likely-subtags.md)
