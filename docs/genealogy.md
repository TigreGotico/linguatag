# Genealogy, place and time

<!-- agent-hint
covers: the parent, ancestors, family, place and period of a language tag, the three metrics built on them, and the writing-system distance.
source: linguatag/_lineage.py, linguatag/_writing_systems.py, linguatag/data/genealogy.json, linguatag/data/places.json, linguatag/data/times.json, linguatag/data/lects.json, linguatag/data/scripts.json, scripts/add_nodes.py
generated: no for the page. The data files are the source of truth. scripts/add_nodes.py edits genealogy.json, places.json and times.json.
verify: python scripts/check_doc_page.py docs/genealogy.md
see: dialects.md, data-and-licence.md
-->

This page shows how to ask where a language comes from, where it is spoken and when. It also shows how to measure how far apart two languages or two writing systems are. The data comes from the orthography2ipa spec files at one commit. linguatag never imports orthography2ipa.

## Walk up the tree

Each language and lect has one genealogical parent. `parent` gives it, and `ancestors` follows the parents to the top, nearest first:

```python
from linguatag import ancestors, family, family_path, parent

print(parent("pt-PT-x-porto"))            # pt-PT-x-minho
print(ancestors("pt-PT-x-porto")[:3])     # ['pt-PT-x-minho', 'pt-PT', 'pt-PT-x-medieval']
print(ancestors("ars-SA-x-qassim")[:4])   # ['ars-SA', 'ar-x-peninsul', 'arb', 'xpa']
print(family("pt-PT-x-porto"))            # Indo-European > Italic > Romance > Ibero-Romance
print(family_path("pt-PT-x-porto"))       # ('Indo-European', 'Italic', 'Romance', 'Ibero-Romance')
```

`family_path` lists the clade names above the tag, broadest first. Its first name is the broadest group in the data. That group is a language family, or a Glottolog group that is not a family, such as `Sign Language`, `Bookkeeping` or `Pidgin`. Each later name is a narrower group inside the one before. A tag with a one-name path has no narrower group in the data. `family` is the same names joined with ` > `. A tag with a `family` such as `Isolate`, `Constructed` or `Creole` has an empty path and keeps its own `family` text. A creole that Glottolog places inside a language family has the path of that family:

```python
from linguatag import family, family_path

print(family_path("pt-PT")[0])       # Indo-European
print(family_path("pt-PT")[1])       # Italic
print(len(family_path("pt-PT")))     # 4
print(family("cbk-PH"))              # Indo-European > Italic > Romance > Ibero-Romance
print(family_path("cbk-PH")[-1])     # Ibero-Romance
```

A clade is a node of the classification, such as `x-clade-iberrom`. It is a step in the chain, and it is a language of no phonology. A tag that the data does not hold has no parent, no ancestors and no family:

```python
from linguatag import ancestors, family, parent

print(parent("qqq-x-nothing"))     # None
print(ancestors("qqq-x-nothing"))  # []
print(repr(family("qqq-x-nothing")))  # ''
```

Under the Gallo-Romance clade `x-clade-gallorom`, the Oïl clade `x-clade-oila1234` holds Walloon and Norman, and its Central Oïl clade `x-clade-cent2283` holds French and Picard. Francoprovençal and Occitan stay directly under `x-clade-gallorom`. The Oïl clades add no name to `family_path`. Welsh, Breton and Cornish descend from Common Brittonic, `cel-x-brittoni`, a language node under the Brythonic clade `x-clade-bryt1239`:

```python
from linguatag import ancestors, family_path

print(ancestors("wa")[:2])     # ['x-clade-oila1234', 'x-clade-gallorom']
print(family_path("wa")[-1])   # Gallo-Romance
print(ancestors("cy")[:2])     # ['cel-x-brittoni', 'x-clade-bryt1239']
```

Every function standardizes its tags first, so `PT-pt-X-PORTO` and `pt-PT-x-porto` give the same answer.

A variant, an extension or a private-use subtag that names no known lect does not change the answer. So `de-DE-1996`, `pt-BR-u-nu-latn` and `es-CO-x-zzz` read `de-DE`, `pt-BR` and `es-CO`. A known lect, such as `pt-PT-x-porto`, reads its own node.

A macrolanguage with a region that has no node of its own reads the individual language that most of that region speaks, when CLDR 49 `territoryInfo` gives it 50 percent or more. A member with an ISO 639-1 code, such as Indonesian (`id`) or Norwegian Bokmål (`nb`), is a standard language of its own, so it does not take the tag. Otherwise the tag reads the macrolanguage. The rule applies to every function on this page, the distances included:

```python
from linguatag import catalog_ids

print(catalog_ids("ar-EG")["glottolog_code"])  # egyp1253
print(catalog_ids("zh-HK")["glottolog_code"])  # yuec1235
print(catalog_ids("ar-SA")["glottolog_code"])  # stan1318
```

CLDR gives Egyptian Arabic 64 percent of Egypt and Cantonese 90 percent of Hong Kong. It gives Najdi Arabic 3 percent of Saudi Arabia, so `ar-SA` stays Arabic. `zh-HK` has the start year of `yue`, 1828, the year of the earliest extant Cantonese work.

The other way round, an individual language with no node of its own reads the macrolanguage that CLDR folds it into, as `standardize_lang(tag, macro=True)` does. So Mandarin (`cmn`) reads Chinese, and Iranian Persian (`pes`) reads Persian:

```python
from linguatag import ancestry_similarity, family

print(family("cmn"))                     # Sino-Tibetan > Sinitic
print(ancestry_similarity("pes", "fa"))  # 1.0
```

## Read a collective code

An ISO 639-5 code, such as `roa`, names a group of languages. Some of these codes are nodes of the tree, such as `ine`, `gem` and `sla`. For others the tree holds the same group under a clade key. A code of the second kind reads its clade in every function on this page, so `roa` and `x-clade-roma1334` give the same answer:

```python
from linguatag import ancestry_similarity, family_path, parent

print(parent("roa"))                         # la-x-late
print(family_path("inc"))                    # ('Indo-European', 'Indo-Iranian')
print(round(ancestry_similarity("hi", "inc"), 4))  # 0.5905
```

A code resolves when one of two sources links it to a node. The first source is a Wikidata item that holds both its ISO 639-5 code (P1798) and the Glottolog 5.4 code (P1394) of the node, and that node is a clade of the same group. The second source is for a code whose Wikidata item has no usable Glottolog code, as for `zle`, `zls`, `azc` and `kro`: the IANA description of the code, such as "East Slavic languages", equals the Glottolog 5.4 name of the node, "East Slavic", and the node is a clade of the same group.

The table lists the 39 codes that resolve. The IANA registry has 117 codes of scope `collection`. 25 of them are nodes already. The other 53 have no link to a clade of the same group. `bh` and `bih` read Bhojpuri (`bho`) and `him` reads `srx`, because the CLDR 49 `aliases.json` replaces these codes with a language. The other 50 read no node. For some of them a source gives a node that is not the group. `euq`, `qwe`, `sqj`, `btk`, `kar` and `znd` share a name with a language node (`eu`, `qu`, `sq`, `bya`, `bql`, `zne`). `mun` links to the proto-language `sat-x-proto-munda`. `art` names a clade that holds only one of the artificial languages of the tree. `ijo` names a group that is narrower than its clade, `x-clade-ijoi1239`.

`closest_lang` and `lang_distance` do not read the genealogy, so a collective code gets no special treatment there.

| Code | Group | Node | Glottolog |
| --- | --- | --- | --- |
| `aav` | Austroasiatic | `x-clade-aust1305` | `aust1305` |
| `aql` | Algic | `x-clade-algi1248` | `algi1248` |
| `auf` | Arawan | `x-clade-araw1282` | `araw1282` |
| `awd` | Arawakan | `x-clade-araw1281` | `araw1281` |
| `azc` | Uto-Aztecan | `x-clade-utoa1244` | `utoa1244` |
| `cba` | Chibchan | `x-clade-chib1249` | `chib1249` |
| `cdd` | Caddoan | `x-clade-cadd1255` | `cadd1255` |
| `csu` | Central Sudanic | `x-clade-cent2225` | `cent2225` |
| `dmn` | Mande | `x-clade-mand1469` | `mand1469` |
| `egx` | Egyptian | `x-clade-egyp1245` | `egyp1245` |
| `esx` | Eskimo-Aleut | `x-clade-eski1264` | `eski1264` |
| `gme` | East Germanic | `x-clade-east2805` | `east2805` |
| `gmq` | North Germanic | `gem-x-north` | `nort3160` |
| `gmw` | West Germanic | `gem-x-west` | `west2793` |
| `grk` | Greek | `x-clade-gree1276` | `gree1276` |
| `hmx` | Hmong-Mien | `x-clade-hmon1336` | `hmon1336` |
| `hyx` | Armenian | `x-clade-arme1241` | `arme1241` |
| `inc` | Indo-Aryan | `x-clade-indo1321` | `indo1321` |
| `iro` | Iroquoian | `x-clade-iroq1247` | `iroq1247` |
| `itc` | Italic | `ine-x-italic` | `ital1284` |
| `kro` | Kru | `x-clade-krua1234` | `krua1234` |
| `map` | Austronesian | `x-clade-aust1307` | `aust1307` |
| `myn` | Mayan | `x-clade-maya1287` | `maya1287` |
| `nub` | Nubian | `x-clade-nubi1251` | `nubi1251` |
| `omq` | Oto-Manguean | `x-clade-otom1299` | `otom1299` |
| `roa` | Romance | `x-clade-roma1334` | `roma1334` |
| `sal` | Salishan | `x-clade-sali1255` | `sali1255` |
| `sgn` | Sign language | `x-clade-sign1238` | `sign1238` |
| `sio` | Siouan | `x-clade-siou1252` | `siou1252` |
| `smi` | Sami | `x-clade-saam1281` | `saam1281` |
| `son` | Songhay | `x-clade-song1307` | `song1307` |
| `tup` | Tupian | `x-clade-tupi1275` | `tupi1275` |
| `tuw` | Tungusic | `x-clade-tung1282` | `tung1282` |
| `wak` | Wakashan | `x-clade-waka1280` | `waka1280` |
| `xnd` | Na-Dene | `x-clade-atha1245` | `atha1245` |
| `zhx` | Sinitic | `x-clade-sini1245` | `sini1245` |
| `zle` | East Slavic | `x-clade-east1426` | `east1426` |
| `zls` | South Slavic | `x-clade-sout3147` | `sout3147` |
| `zlw` | West Slavic | `x-clade-west2792` | `west2792` |

## Find a tag in other catalogs

The tree models regional descent in more depth than Glottolog, so its shape can differ from the Glottolog tree. `catalog_ids` links each node to the other catalogs:

```python
from linguatag import catalog_ids

print(catalog_ids("pt-BR"))          # {'glottolog_code': 'braz1246', 'wikidata_qid': 'Q750553'}
print(catalog_ids("an-x-cheso"))     # {'glottolog_code': None, 'wikidata_qid': 'Q3573993'}
print(catalog_ids("qqq-x-nothing"))  # {}
```

A key with the value `None` means that the catalog has no entry for the variety. A key that is absent means that no one checked.

## Measure two tags

`ancestry_similarity` is 1.0 for the same tag and 0.0 for two tags with no common ancestor. It reads the `parent` field, and the clades count as nodes. A branch point is a node with two or more children.

- A tag and one of its ancestors, `n` parent steps apart, give `0.9 ** n`. A lect has the same value against its language at every depth of the tree.
- Two other tags give `0.75 ** max(1, height - depth)`. The depth is the number of branch points from the root down to their nearest shared ancestor, that ancestor included. The height is one more than the largest number of branch points that a tag of that family has among its ancestors, the root included and the tag itself left out (12 for Indo-European). The value depends on how deep in the family the two lines part, so a well-resolved subtree on one side does not lower it. A chain of nodes with one child, such as a series of historical stages, does not change the value.
- A direct contact link of weight `w` between two such tags (adstrate, superstrate, substrate or lexifier) lifts the value `v` to `v * (1 + w * (1 / 0.75 - 1))`. The result stays at or below `v / 0.75`, the value of the next descent level, so a contact link never lifts a pair past it. An ancestor pair gets no contact step, so no value exceeds 1.0.
- Two tags with no shared ancestor give the weight of their contact link, or 0.0. So `ht` and `fr-FR` give 0.65, the weight of the lexifier link.
- Only the four contact kinds use the weight. The third item of a `parent` (717 links), `ancestor` (59), `related` (15), `proto_language` (10) or `parent_dialect` (9) link is not read. Descent reads only the `parent` field.

When a deeper level is added to a family, the height grows and every value of that family changes by the same factor, so the order stays.

```python
from linguatag import ancestry_similarity

print(round(ancestry_similarity("pt-PT", "pt-PT-x-porto"), 4))  # 0.81
print(round(ancestry_similarity("pt-PT", "es-ES"), 4))           # 0.2373
print(round(ancestry_similarity("pt-PT", "de-DE"), 4))           # 0.0422
print(round(ancestry_similarity("ht", "fr-FR"), 4))              # 0.65
print(ancestry_similarity("pt-PT", "pt-PT"))                   # 1.0
```

The rule uses no year. The arguments `max_depth`, `temporal_decay` and `decay_halflife` have no effect and give a `DeprecationWarning`.

The values are coarse. Two relatives that part at the same depth give the same value, so the number does not order them as Glottolog does. A contact link lifts a pair by less than the next descent level, so it never lifts a pair above a pair that meets deeper in the tree. The link of `nb` to `da` puts `da` and `nb` above `da` and `sv`, which meet at the same node, and no further.

`geographic_distance` gives the great-circle distance of the points of two tags. A point stands for an area, so trust the number for dialects of one language and not for a language spoken on several continents. It returns `None` when a tag has no point:

```python
from linguatag import geographic_distance

print(round(geographic_distance("pt-PT", "es-ES", normalize=False)))  # 378
print(round(geographic_distance("pt-PT", "es-ES"), 4))                # 0.0189
print(geographic_distance("pt-PT", "qqq-x-nothing"))                  # None
```

Without `normalize=False`, the distance is a share of half the circumference of the Earth. With it, the distance is in kilometres.

The start year of a tag is the year of the earliest attested distinct variety of that tag. A text from an earlier stage gives its year to the node of that stage, not to the modern language. For example, the Bergakker inscription of about 400 and the Frankish glosses in the Lex Salica, from the period 509-768, are Old Dutch. Thus `odt` starts in 400 and `nl-NL` starts in 1500, the start of Modern Dutch. A year from the first description of a variety is a latest bound, and its source record says so.

`temporal_distance` is one minus the share of time in which two tags are both spoken. A tag with no end year is spoken until `reference_year`, which is 2025 by default. It returns `None` when a tag has no period:

```python
from linguatag import temporal_distance

print(temporal_distance("goh", "pt-PT"))                   # 1.0
print(round(temporal_distance("pt-PT", "es-ES"), 4))       # 0.3527
print(temporal_distance("pt-PT", "qqq-x-nothing"))         # None
```

## Compare writing systems

`script_distance_by_name` compares two of the 60 records of `scripts.json`, which are 59 writing systems and `Qaaa` (the private-use code of the IPA reconstruction), by their type, direction, vowel marking, case and ancestor scripts. A script that the other lists as an ancestor counts as one of its own ancestors. `script_features` gives the typology of one system, and `script_distance` compares two such typologies.

Each call takes the ISO 15924 code of a script (`Deva`) or its English name (`Devanagari`). The result of `likely_script` goes in directly. The code `Kana` (Katakana) reads the record of the two Japanese syllabaries, `Hrkt`.

The codes `Hans` (simplified Chinese) and `Hant` (traditional Chinese) read the Han record, `Hani`. The Unicode Standard 16.0 core specification calls Han one script (section 18.1) with two main varieties of written Chinese (section 18.1.3). Thus `Hans` and `Hant` are at distance 0.0.

The name `Odia` reads the Oriya record, `Orya` (section 12.5.1).

The Gujarati, Oriya, Malayalam, Myanmar and Thaana records cite the Unicode Standard 16.0 core specification for four features. Their case feature comes from the Unicode Character Database 16.0.0.

A script has case when one of its code points has the derived property `Cased`. `scripts/check_script_case.py` counts these code points for each record. The Georgian record has 173 such code points and the Cherokee record has 172, so both say case. Georgian has two case pairings: Mkhedruli with Mtavruli, and Asomtavruli with Nuskhuri. Most Georgian and Cherokee text is still caseless: Georgian case does not extend to title casing, and most existing Cherokee text is caseless. The test suite requires that `has_case` agrees with the count for every record.

Two different scripts are at least 0.05 apart. This floor is the weight of case. An unknown script raises `KeyError`.

Many scripts of `likely_script` have no record, for example `Sinh` and `Cakm`. `test/test_scripts.py` lists them:

```python
from linguatag import likely_script, script_distance, script_distance_by_name, script_features
print(script_distance_by_name("Deva", "Beng"))               # 0.05
print(script_features(likely_script("hi"))["name"])          # Devanagari
print(script_distance_by_name("Hans", "Hant"))               # 0.0
print(script_distance_by_name("Odia", "Orya"))               # 0.0

print(round(script_distance_by_name("Latin", "Greek"), 4))   # 0.0833
print(round(script_distance_by_name("Latin", "Arabic"), 2))  # 0.57
print(round(script_distance_by_name("Latin", "Hanzi"), 2))   # 0.81
print(script_features("Arabic")["type"])                     # abjad
print(script_distance(script_features("Latin"), script_features("Latin")))  # 0.0
```

## The data files

| File | Holds |
| --- | --- |
| `genealogy.json` | For each tag: its `parent`, its `ancestors` when the spec lists them (each link is `[tag, kind, weight]`, and only adstrate, superstrate, substrate and lexifier links use the weight), its `family`, its `family_path` and `clade` when the tag is a clade node. The `sources` table gives the source of the edge from a tag to its parent, and it can say that a weight is an editorial value; `NOT FOUND` marks an edge that a source check found no source for. A tag that is not in the table has no source check |
| `places.json` | The latitude and longitude of each tag that has a point. `mwr` has no point of its own: it takes the point of its default member `rwr` (Glottolog 5.4 marw1260) |
| `times.json` | The start year and end year of each tag that has a period. The start year is the year of the earliest attested distinct variety. The start year of a node is not earlier than the start year of its nearest ancestor that has one. The test data lists the known exceptions. A living language has `null` as its end year. The `sources` table gives the source of a corrected period; `NOT FOUND` marks a period that no source supports: the period is removed, or the record states that it stays as an editorial estimate, and `WIKIPEDIA-ONLY` marks a year with no primary source |
| `lects.json` | Each private-use lect with its name and the lists `regions`, `islands`, `cities` and `areas` that it covers |
| `scripts.json` | The 60 records by ISO 15924 code, with their English names and their aliases. A record can name its sources in a `source` field. The distance of each pair of script types, and `type_distances_source`, which says that the order follows Unicode 16.0 section 6.1 and that the numbers are editorial |

Each file names the orthography2ipa commit that it comes from in its `source` field. After a first build, people edit these files in linguatag. An orthography2ipa spec states the regions, islands, cities and areas of a lect in prose only, and the build script copies no prose. So people fill the coverage lists of `lects.json` by hand:

- `regions` holds ISO 3166-2 subdivision codes, for example `BR-RS` or `PT-20`. When the lect tag has a region subtag, each code is a subdivision of that country. A tag with no region subtag, such as `de-x-alemanni`, takes the codes of each country where the source places the lect.
- `islands` and `cities` hold place names in the language of the source, in the current official spelling of that language. For example, a 1971 Portuguese source writes "Castelo-Branco", and the list holds "Castelo Branco". An English source keeps its English name, such as "Copenhagen".
- `areas` holds named areas that have no ISO 3166-2 code, such as a historical state, a tract or a doab. A settlement goes in `cities`.
- A place goes in a list only when a primary work names it: a dialect classification, an atlas or a study of speakers from that place.
- The `refs` table gives, for each lect, the works for each place as `Author Year: page`. The `works` table gives the full citation of each work. A page marked `PDF p.` is a page of the PDF file, not a printed page.

The Portuguese lects take their places from the primary works that the `notes` of the orthography2ipa specs cite at commit `35fdb66`, and from Nascentes (1955: 218) for the Brazilian dialect zones. A place that a note names but no primary work supports is not in the lists. The Colombian Spanish, Italian, Dutch, Danish and Alemannic lects take their places from dialect classifications and studies of speakers: Montes Giraldo (1982) for Colombia, the *Enciclopedia dell'Italiano* for Italy, Lameli (2008, after Wiesinger 1983) for Alemannic. The Southern French lect takes its places from Eychenne (2006: 179) and the PFC page on the geographic variation of e caduc. The other Spanish lects take their places from Lipski (2011, 2018), Aleza-Izquierdo (2024), Díaz Alayón (1990) for the Canary Islands, González Salgado (2003) for Extremadura, Coello Vila (2024) for Bolivia, and the zone lists that Lope Blanch (1970), Pato (2023), Wallace (1979), Toranzos (2021) and Lang-Rigal (2015) report for Mexico, Venezuela, Peru and Argentina. Colantoni (2023) gives Córdoba, Virkel (2005) and Sinner (2016) give Chubut, Neuquén and Río Negro for Patagonia, and Miketta López (2021, after Lipski 1994) gives the coastal provinces of Ecuador. A lect with no primary work for a place, and every other lect, has empty lists.

[Data and licence](data-and-licence.md) shows how to rebuild the files.

---
[← Lect tags](lects.md) · [Home](index.md) · [Data and licence →](data-and-licence.md)
