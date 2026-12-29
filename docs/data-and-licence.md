# Data and licence

<!-- agent-hint
covers: the data files that linguatag reads, how to regenerate them, and their licences.
source: linguatag/data/*.json, scripts/extract_cldr.py, scripts/add_nodes.py, NOTICE, LICENSE-CLDR
generated: no for the page. scripts/extract_cldr.py writes the CLDR and IANA files, and scripts/add_nodes.py edits genealogy.json, places.json and times.json, so never edit the JSON by hand. The `mwr` row of `places.json` does not come from the spec files: it copies the point of `rwr`, and `default_members.json` cites it. scripts/docs_figures.py writes docs/figures/data-files.png.
verify: python scripts/docs_figures.py --check && python scripts/check_doc_page.py docs/data-and-licence.md
see: ../NOTICE, ../LICENSE-CLDR
-->

This page lists the data files that linguatag reads, shows how to regenerate them, and gives their licences. linguatag reads all its data from JSON files in `linguatag/data`. It never reads the data of another installed package. Each file names its source in a `source` field.

## The data files

| File | Source | What reads it |
| --- | --- | --- |
| `likely_subtags.json` | CLDR 49 `supplemental/likelySubtags.json` | `maximize`, `default_region` and `likely_script` (UTS #35 section 4.3) |
| `aliases.json` | CLDR 49 `supplemental/aliases.json`: language, script, territory and variant aliases | canonical form (UTS #35 Annex C) |
| `default_members.json` | Glottolog and SIL ISO 639-3: the member that stands for a macrolanguage, with a source for each | `default_member` and the tie rule of `closest_lang` |
| `family_levels.json` | Glottolog 5.4: the names that may start a `family_path`, each a family or a group that is not a family, such as `Sign Language` or `Pidgin` | a test that checks the first name of every `family_path` |
| `alias_rules.json` | `scripts/build_alias_rules.py` compiles `aliases.json` and the IANA Preferred-Values into the UTS #35 alias rules, with and without the macrolanguage rules | canonical form, so that a first call reads the rules and does not build them |
| `subtags.json` | the IANA Language Subtag Registry, without the language records: each extlang, script, region and variant subtag and each grandfathered and redundant tag, with its Deprecated, Preferred-Value, Prefix, Suppress-Script and Macrolanguage fields | parsing and canonical form (RFC 5646) |
| `language_names.json` | CLDR 49 `cldr-localenames-full/main/en`: the English names of languages, scripts and regions. The licence notice `LICENSE-CLDR` is beside it | `language_name` |
| `native_names.json` | CLDR 49 `cldr-localenames-full/main/*/languages.json`: each language's name in itself, the names in 19 languages, and what each region locale of those languages and of English changes against its CLDR parent. The names of Aragonese, Mirandese and Marwari are in `scripts/extract_cldr.py`, each with its source | `autonym`, `native_name`, `language_name`, `find_language` |
| `native_regions.json` | CLDR 49 `cldr-localenames-full/main/*/{territories,scripts,localeDisplayNames}.json`: for each CLDR locale, the name of its region and script in its language, and the brackets and comma when they are not `(`, `)` and `,`. The regions of Aragonese and Mirandese are in `scripts/extract_cldr.py`, each with its source | `native_name` |
| `language_subtags.json` | the language records of the same registry, a file of their own so that a caller who reads no language record does not parse them | `standardize` (Suppress-Script), `closest_lang` and `standardize_lang` (Preferred-Value) |
| `language_matching.json` | CLDR 49 `supplemental/languageMatching.json`, `written-new`: paradigm locales, match variables and `languageMatch` rules | `lang_distance` (UTS #35 section 4.4) |
| `territory_containment.json` | CLDR 49 `supplemental/territoryContainment.json`: the regions in each macroregion | the region clusters of `lang_distance` |
| `territory_members.json` | CLDR 49 `supplemental/territoryInfo.json`: the share of each territory that speaks each individual language of a macrolanguage | the member lect that a macrolanguage with a region reads in `parent`, `ancestors` and `catalog_ids` |
| `genealogy.json` | the same spec files at one commit: the parent, ancestor links (only contact links use their weight), family and clade flag of each tag | `parent`, `ancestors`, `family` and `ancestry_similarity` |
| `places.json` | the same spec files: the latitude and longitude of each tag. The point of `mwr` is the point of its default member `rwr` (Glottolog 5.4 marw1260), cited in `default_members.json` | `geographic_distance` |
| `times.json` | the same spec files: the start and end year of each tag | `temporal_distance` |
| `lects.json` | the same spec files: the name of each private-use lect, with coverage lists that people fill | `lect_places`, which gives the regions, islands, cities and areas of each lect; the `standards` table, which `lang_distance` and `closest_lang` read with `lects="standard"` ([Dialects](dialects.md)) |
| `scripts.json` | the orthography2ipa script typology at the same commit | `script_distance` and `script_distance_by_name` |

The figure shows the size of each file and how many records it holds.

![Horizontal bars of the size and record count of the 18 JSON data files. The largest is genealogy.json, 1143 kB and 7,947 records, and genealogy.json and native_names.json hold 61 percent of the bytes.](figures/data-files.png)

*Figure: the data files by size. `scripts/docs_figures.py` draws it from the files in `linguatag/data`. `genealogy.json` and `native_names.json` are the two largest.*

To see the source of each file:

```
$ python3 -c "import json, pathlib; [print(p.name, '|', json.loads(p.read_text())['source']) for p in sorted(pathlib.Path('linguatag/data').glob('*.json'))]"
aliases.json | CLDR 49, cldr-json cldr-core/supplemental/aliases.json
alias_rules.json | scripts/build_alias_rules.py, from aliases.json, subtags.json and language_subtags.json
default_members.json | Glottolog 5.4 and SIL ISO 639-3 macrolanguage table; CLDR 49 aliases.json is the fallback for default_member
family_levels.json | Glottolog 5.4 top-level families and groups; the first name of each family_path in genealogy.json
language_matching.json | CLDR 49, cldr-json cldr-core/supplemental/languageMatching.json, written-new
language_names.json | CLDR 49, cldr-json cldr-localenames-full/main/en/{languages,scripts,territories}.json
language_subtags.json | IANA Language Subtag Registry, File-Date: 2026-11-18
lects.json | TigreGotico/orthography2ipa@1c30a9d4af3f335653f08ffdd836c4fbb4ff98e5
likely_subtags.json | CLDR 49, cldr-json cldr-core/supplemental/likelySubtags.json
native_names.json | CLDR 49, cldr-json cldr-localenames-full/main/*/languages.json and cldr-core/supplemental/parentLocales.json; CITED_AUTONYMS in scripts/extract_cldr.py for an, mwl and mwr
native_regions.json | CLDR 49, cldr-json cldr-localenames-full/main/*/{territories,scripts,localeDisplayNames}.json; CITED_REGIONS in scripts/extract_cldr.py for an and mwl
genealogy.json | TigreGotico/orthography2ipa@1c30a9d4af3f335653f08ffdd836c4fbb4ff98e5
places.json | TigreGotico/orthography2ipa@1c30a9d4af3f335653f08ffdd836c4fbb4ff98e5
scripts.json | TigreGotico/orthography2ipa@1c30a9d4af3f335653f08ffdd836c4fbb4ff98e5
subtags.json | IANA Language Subtag Registry, File-Date: 2026-11-18
territory_containment.json | CLDR 49, cldr-json cldr-core/supplemental/territoryContainment.json
territory_members.json | CLDR 49, cldr-json cldr-core/supplemental/territoryInfo.json
times.json | TigreGotico/orthography2ipa@1c30a9d4af3f335653f08ffdd836c4fbb4ff98e5
```

Nobody edits these files by hand. `scripts/extract_cldr.py` regenerates the CLDR and IANA files, and then `scripts/build_alias_rules.py` regenerates `alias_rules.json`. The genealogy, place, time and lect files are the source of truth: they were seeded once from the orthography2ipa commit that their `source` field names, and linguatag reads no orthography2ipa file. Change them with `scripts/add_nodes.py`.

## Renamed tags

`linguatag/data/renames.tsv` lists each data key that linguatag renamed. It is a tab-separated file with the header `old`, `new`, `version`. `version` is the first linguatag version that holds the `new` key. A program in any language can read the file. A consumer can apply each rename with a script. Each `new` is a key of the current data: when a key is renamed a second time, each row that points to it takes the newest key. The genealogy lookups (`parent`, `ancestors`, `family_path`, `catalog_ids`, `ancestry_similarity`) and `lang_distance` read an `old` tag as its `new` tag. `renamed_tags()` gives the same rows as a map from `old` to `new`:

```python
from linguatag import renamed_tags

print(renamed_tags()["pmh-x-apabhram"])  # inc-x-magadhi-apabhram
```

CI checks the data against the tags that consumers use. `test/data/consumers/orthography2ipa_codes.txt` holds the spec codes of orthography2ipa, and `scripts/consumer_codes.py` writes it from an orthography2ipa checkout. The test fails when a data change removes a node of `genealogy.json` that the list names. To fix it, add a row to `renames.tsv` for a renamed tag, or tell the orthography2ipa owner before the merge. `test/data/consumers/orthography2ipa_unknown.txt` lists the codes that linguatag does not hold. The test also fails when the data holds one of them, so remove that line.

## The loader is read-only

The package reads its data files with the internal call `linguatag._bcp47.load_data`, which is not part of the public API. It returns a read-only view of the parsed JSON. Dictionaries are frozen dicts and JSON arrays are tuples, so a caller cannot change package data for every other caller. The view is made once when the file is read and shared, so a repeated call costs no copy. `registry` returns a read-only view of the records of one kind, made the same way. The language records are in `language_subtags.json`, so `load_data("subtags.json")` holds no `language` key; read them with `registry("language")` or `load_data("language_subtags.json")`.

The view stays a dict, so JSON, copy and pickle work. A deep copy or an unpickled value is a plain, mutable dict. A shallow copy leaves the nested views frozen. To change package data for one call only, make a deep copy first.

```python
from linguatag import lect_steps
from linguatag._bcp47 import load_data  # internal: for contributors only

print(lect_steps("pt-x-central", "pt-x-minhoto"))  # 2
try:
    load_data("genealogy.json")["nodes"]["pt-x-central"] = {"parent": "pt-x-minhoto"}
except TypeError:
    print("TypeError")  # TypeError
print(lect_steps("pt-x-central", "pt-x-minhoto"))  # 2
```

## Regenerate the CLDR and IANA files

`scripts/extract_cldr.py` writes the files above whose source is CLDR or the IANA registry, except `alias_rules.json`. It needs only the Python standard library. By default it downloads the CLDR 49 release of `cldr-json` and the IANA registry. Run it after a CLDR release or an IANA registry change.

1. Go to the root of a linguatag checkout.
2. Run the script:

   ```
   $ python3 scripts/extract_cldr.py
   likelySubtags: 7868 in, 7868 out
   languageAlias: 502 in, 502 out
   scriptAlias: 1 in, 1 out
   territoryAlias: 640 in, 640 out
   variantAlias: 2 in, 2 out
   registry: 9298 records in, 9298 out
   languageMatch: 381 in, 381 out
   territoryContainment: 46 in, 35 out (11 status entries left out)
   ```

3. Make sure that each "in" count agrees with its "out" count. The territory containment file leaves out the status entries on purpose.
4. Run `git diff --stat linguatag/data` to see which files changed.
5. Run the tests.

The counts change when the sources change. To read a source from a local file, give the paths in this order: likely subtags, aliases, IANA registry, language matching, territory containment. A missing argument takes the default URL:

```
python3 scripts/extract_cldr.py likelySubtags.json aliases.json language-subtag-registry languageMatching.json territoryContainment.json
```

To move to a different CLDR release, change the `CLDR_JSON` constant in the script.

## Add a language

Add a language or a lect as a pull request that changes `genealogy.json`, `places.json` and `times.json`. Do not edit the lines by hand. Write the facts to a JSON file and run `scripts/add_nodes.py`:

```json
{"pt-PT-x-ribatejo": {"parent": "pt-PT", "glottolog_code": null, "place": [39.24, -8.69]}}
```

```console
$ python scripts/add_nodes.py nodes.json
1 nodes in, 1 added, 0 updated
```

1. Give `parent` for each tag. The parent must be in the genealogy or in the same file.
2. Give `family_path` only when it is different from the family of the parent.
3. Give `glottolog_code` and `wikidata_qid` when you know them. Write `null` when the catalog has no entry for the variety. Leave the key out when no one checked.
4. Give `place` as `[latitude, longitude]` and `years` as `[start, end]`, where `start` is the year of the earliest attested distinct variety and `end` is `null` for a living language.
5. Write the source of each fact in the pull request.

The script refuses a tag that is not standard, a parent that the data does not hold, a cycle, a malformed glottocode or QID, and an unknown field. It refuses a tag that the data already holds, unless you give `--update`. An update changes only the keys that the file gives. When the parent changes, the update drops the `ancestors` links and takes the family of the new parent.

The tree models regional descent in more depth than Glottolog. A parent can differ from the Glottolog tree; `glottolog_code` keeps the link.

## Licences

linguatag is under the Apache License 2.0 ([LICENSE](../LICENSE)).

`linguatag/_bcp47.py` and `linguatag/_distance.py` port code from langcodes 3.5.1, Copyright (C) 2021 Robyn Speer, under the MIT License. The ported parts are `tag_parser.py`, `language_distance.py`, and the `Language.get`, `Language.maximize`, `Language.distance` and `standardize_tag` functions.

The four CLDR files hold Unicode CLDR release 49 data (cldr-json 49.0.0) under the Unicode License v3. The copyright is (C) 2015-2024 Unicode, Inc. [LICENSE-CLDR](../LICENSE-CLDR) holds the full notice.

`subtags.json` and `language_subtags.json` hold data from the IANA Language Subtag Registry. IANA and the IETF Trust dedicate their rights in the protocol registries to the public domain under CC0 1.0.

The Glottolog codes, families and levels in `genealogy.json`, `family_levels.json` and `default_members.json`, and the test snapshot `test/data/glottolog_iso_codes.json`, come from Glottolog 5.4: Hammarström, Harald, Robert Forkel, Martin Haspelmath and Sebastian Bank, Glottolog 5.4, Max Planck Institute for Evolutionary Anthropology, under the Creative Commons Attribution 4.0 International licence (<https://creativecommons.org/licenses/by/4.0/>).

[NOTICE](../NOTICE) gives the full text of each attribution.

---
[← Genealogy, place and time](genealogy.md) · [Home](index.md) · [Performance →](performance.md)
