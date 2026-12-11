# Performance

<!-- agent-hint
covers: what the import and the first call of each main function cost, and what a warm call costs
source: scripts/docs_figures.py, docs/figures/timings.tsv, test/test_cold_start.py, functools.lru_cache in linguatag/_standardize.py and linguatag/_bcp47.py
generated: no, but docs/figures/call-timings.png comes from scripts/docs_figures.py and docs/figures/timings.tsv from its --measure run. Edit the script, not the output
verify: python scripts/docs_figures.py --check && python scripts/check_doc_page.py docs/performance.md
see: matching.md, data-and-licence.md
-->

This page shows what the first call of each function costs, what a later call costs, and how to measure both on your own machine. The numbers come from one laptop, so read the shape, not the digits.

## The first call reads data

`import linguatag` reads no data file. The first call of a function reads the files that it needs, and later calls reuse them. In a fresh process:

- `standardize_lang("en")` reads `subtags.json` and `aliases.json`.
- `lang_distance("pt", "es")` and `closest_lang("pt", ["pt-BR", "es"])` read these two files, and also `default_members.json`, `likely_subtags.json`, `territory_containment.json`, `language_matching.json` and `renames.tsv`.
- `ancestry_similarity("pt", "es")` reads `subtags.json`, `aliases.json`, `likely_subtags.json`, `genealogy.json` and `renames.tsv`.

No call of this list reads `language_subtags.json`, because a tag with no alias needs none of its records.

This script times the import and the first call in a fresh process:

```python
import time

start = time.perf_counter()
import linguatag
imported = time.perf_counter() - start

start = time.perf_counter()
linguatag.lang_distance("en-AU", "en-US")
first = time.perf_counter() - start
```

![Horizontal bars on a log scale of the median time of each call in a fresh process. The slowest is import, 29.9 ms, and the fastest is warm, tag seen before, 7 microseconds.](figures/call-timings.png)

*Figure: the median of 7 fresh processes for each call, on a log scale. Read the two colours: a first call costs milliseconds, and a warm call on a tag that the process already saw costs microseconds.*

## A warm call is cheap, and a repeated one is cheaper

`standardize_lang` caches its result for each tag, up to 4,096 tags. A call with a tag that the process saw before costs the cache lookup. A call with a tag that the process did not see costs a fraction of a millisecond.

A service that serves one language list loads once. Call `closest_lang` at start-up to pay the first call before the first request, or call it on each request and pay the first call once.

## Measure on your machine

From the root of a checkout, run:

```bash
python scripts/docs_figures.py --measure
```

The command times the calls in 7 fresh processes each and writes `docs/figures/timings.tsv`. `python scripts/docs_figures.py` then draws the figure from that file. `test/test_cold_start.py` checks which files a first call reads.

---
[← Data and licence](data-and-licence.md) · [Home](index.md) · [Reference →](reference.md)
