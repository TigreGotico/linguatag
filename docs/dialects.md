# Dialects

<!-- agent-hint
covers: how the lects argument orders tags that name a dialect with a private-use subtag.
source: linguatag/_lects.py:lect_places, linguatag/_lects.py:lect_score, linguatag/_lects.py:lect_steps, linguatag/_lects.py:lookup_tags, linguatag/data/genealogy.json, linguatag/data/lects.json
generated: no
verify: python scripts/check_doc_page.py docs/dialects.md
see: matching.md, lects.md, data-and-licence.md
-->

This page shows how to rank tags that differ only in a private-use dialect subtag. A private-use subtag can name a dialect, such as `an-x-cheso` or `pt-PT-x-porto`. BCP 47 gives such a subtag no meaning. By default it adds nothing to the distance, so `an-x-cheso` is as near to `an-x-ansotano` as to `an`.

## Ask for a dialect order

```python
from linguatag import closest_lang

print(closest_lang("an-x-cheso", ["an", "an-x-ansotano"]))                    # an
print(closest_lang("an-x-cheso", ["an", "an-x-ansotano"], lects="dialect"))   # an-x-ansotano
print(closest_lang("an-x-cheso", ["an", "an-x-ansotano"], lects="standard"))  # an
```

With no `lects`, the tie goes to the first candidate. With `lects="dialect"`, the nearest other dialect comes first and the standard language last. With `lects="standard"`, the standard language comes first and the dialects after it.

## The lect score

`lang_distance` takes the same `lects` argument. It adds a lect score from 0 to 4 to the language distance:

```python
from linguatag import LECT_MODES, lang_distance, lect_steps

print(LECT_MODES)                                                  # ('dialect', 'standard')
print(lect_steps("an-x-cheso", "an"))                              # 1
print(lect_steps("an-x-cheso", "an-x-ansotano"))                   # 2
print(lang_distance("an-x-cheso", "an", lects="dialect"))          # 4
print(lang_distance("an-x-cheso", "an-x-ansotano", lects="dialect"))   # 2
print(lang_distance("an-x-cheso", "an", lects="standard"))         # 1
print(lang_distance("an-x-cheso", "an-x-ansotano", lects="standard"))  # 3
```

`lect_steps` counts the steps between two tags in the dialect tree, or returns `None` when they do not meet. A parent is 1 step away and a sibling 2. The score uses these steps as follows:

| Mode | Standard language | Other dialect |
| --- | --- | --- |
| `"dialect"` | 4 | its steps, at most 3 |
| `"standard"` | 1 | its steps plus 1, at most 4 |

Two tags of one language that do not meet in the tree are tried again, and a language tag with no region is read with its default region. `lect_steps`, `lect_places` and `lang_distance` with `lects` give the same result for `pt` as for `pt-PT`:

```python
from linguatag import lang_distance, lect_steps

print(lect_steps("pt", "pt-PT-x-porto"))                           # 2
print(lang_distance("pt", "pt-PT-x-porto", lects="dialect"))       # 3
print(lang_distance("pt-PT", "pt-PT-x-porto", lects="dialect"))    # 3
```

A tag whose region is the default region of its language meets the lects of the bare language in the same way. `fa-IR` meets `fa-x-tehran` as `fa` does. A tag with another region, such as `fa-AF`, does not change:

```python
from linguatag import lect_steps

print(lect_steps("fa", "fa-x-tehran"))     # 1
print(lect_steps("fa-IR", "fa-x-tehran"))  # 1
print(lect_steps("fa-AF", "fa-x-tehran"))  # 3
```

A request for the standard language scores a dialect of it by its steps plus 1, in both modes. `lang_distance` raises `ValueError` for a `lects` value other than `None`, `"dialect"` or `"standard"`. `closest_lang` computes the lect score only for a candidate within `max_distance`, so with no such candidate it returns `None` and does not raise:

```python
from linguatag import closest_lang

print(closest_lang("en", ["fr"], lects="bogus"))  # None
```

The lect score never raises a distance that is 10 or less to a value above 10. So `closest_lang` uses it only to order the candidates that already match.

## The standard lect of a language

The `standards` table in `linguatag/data/lects.json` names the standard lects of a language in a region. Each key is a language tag with its default region, in the form that `with_default_region` gives, such as `fa-IR` or `pt-PT`. Each value holds a list of one or more lects and the source that calls them the standard or the norm, with a quote in «»:

```json
"standards": {
  "fa-IR": {"lects": ["fa-x-tehran"], "source": "Author Year: page «quote»"}
}
```

[Lect tags](lects.md#standard-lects) lists each entry of the table with its lects and its source. The script `scripts/docs_figures.py` writes that list from the data.

With `lects="standard"`, a request with no private-use subtag gives each standard lect of its language in its region the score 1. Every other lect scores 2 or more, and the language tag itself scores 0. So a standard lect wins over the other lects, in every list order and in every shape of the dialect tree. Two standard lects of one key tie, and the first candidate wins ([Matching](matching.md), "Ties"). The request `fa` and the request `fa-IR` read the entry `fa-IR`. The request `fa-AF` reads the entry `fa-AF`. A request for a lect, and the mode `"dialect"`, do not read the table.

## An unknown subtag after a lect

A tag can add a private-use subtag that the data does not know, such as a voice name. The tag then reads as the nearest lect that the data knows, as RFC 4647 section 3.4 (Lookup) removes one subtag at a time from the end:

```python
from linguatag import closest_lang

print(closest_lang("pt-BR-x-sp-foo", ["pt", "pt-BR", "pt-BR-x-sp"], lects="standard"))  # pt-BR-x-sp
```

`lookup_tags` gives the tags that Lookup tries, most specific first. A program with its own alias table looks each tag up in turn:

```python
from linguatag import lookup_tags

print(lookup_tags("pt-PT-x-lisboa-foo"))  # ['pt-PT-x-lisboa-foo', 'pt-PT-x-lisboa', 'pt-PT', 'pt']
```

## The dialect tree

The tree is the genealogy in `linguatag/data/genealogy.json`. Each tag in it has a `parent`. The lects are the tags with a private-use subtag. [Lect tags](lects.md) lists every lect, and [Genealogy](genealogy.md) describes the file.

## Where a lect is spoken

`lect_places` gives the regions, islands, cities and areas of a lect, and the work and page behind each place. A place is in the list only when a primary work names it. [Genealogy](genealogy.md) describes the source rule.

```python
from linguatag import lect_places

places = lect_places("pt-PT-x-terceira")
print(places["islands"])                # ['Terceira']
print(places["refs"]["Terceira"])       # ['Mikołajczak 2014: PDF p. 7']
```

---
[← Matching](matching.md) · [Home](index.md) · [Lect tags →](lects.md)
