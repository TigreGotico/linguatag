"""Write the figures of docs/ from the repository's own data.

    python scripts/docs_figures.py            # write docs/figures/*.json and *.png
    python scripts/docs_figures.py --check    # exit 1 when a committed .json differs from fresh data
    python scripts/docs_figures.py --measure  # time the calls again and write docs/figures/timings.tsv

Inputs:

- ``lang_distance`` on the tag pairs of ``LADDER``. Output: ``docs/figures/distance-ladder.png``.
- ``linguatag/data/*.json``: the size and the record count of each file.
  Output: ``docs/figures/data-files.png``.
- ``docs/figures/timings.tsv``: the median of 7 fresh processes for each call,
  written by ``--measure``. Output: ``docs/figures/call-timings.png``.
- ``linguatag/data/genealogy.json``: the nodes of each top-level family.
  Output: ``docs/figures/genealogy-families.png``.
- ``standardize_lang``, ``maximize``, ``default_region``, ``family`` and
  ``catalog_ids`` on the tags of ``LEADERS``. Output: ``docs/leader-languages.md``.
- ``linguatag/data/lects.json`` with ``parent`` and ``lect_places``: the lect tags.
  Output: ``docs/lects.md``.

Each figure is a ``<stem>.json`` file with the plotted data and a ``<stem>.png`` file on a
white background, written by ``plot_style.save``. ``--check`` compares only the JSON data,
so it needs no matplotlib. Set ``DOCS_FIGURES_DATA_ONLY=1`` to write the JSON without the PNG. A run of
``--measure`` gives different numbers on each machine, so only ``--measure``
changes ``timings.tsv``.
"""
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plot_style import save  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIGURES = ROOT / "docs" / "figures"
DATA = ROOT / "linguatag" / "data"
TIMINGS = FIGURES / "timings.tsv"

LADDER = [("pt", "pt-PT"), ("nb", "no"), ("en-AU", "en-GB"), ("en-CA", "en-US"), ("pt", "pt-BR"),
          ("arz", "ar"), ("yue-HK", "zh-HK"), ("zh-Hans", "zh-Hant"), ("gsw", "de"), ("en", "fr"),
          ("de", "gsw"), ("yue", "cmn"), ("und", "en")]


def _bars(ax, labels, values, colours, notes, xmax, note_x=None):
    """Horizontal bars, top row first, with a note right of each bar or at note_x."""
    positions = range(len(labels))
    ax.barh(positions, values, color=colours, height=0.7)
    ax.set_yticks(list(positions), labels)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    for y, value, note in zip(positions, note_x or values, notes):
        ax.text(value, y, f"  {note}", va="center", fontsize=9)
    ax.set_xlim(right=xmax)


def distance_ladder() -> dict:
    from linguatag import DEFAULT_MAX_LANGUAGE_DISTANCE, lang_distance

    rows = sorted(((lang_distance(a, b), a, b) for a, b in LADDER), key=lambda row: (row[0], row[1]))
    return {"limit": DEFAULT_MAX_LANGUAGE_DISTANCE, "pairs": [[a, b, d] for d, a, b in rows]}


def _listed(names) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def distance_ladder_alt() -> str:
    data = distance_ladder()
    pairs, limit = data["pairs"], data["limit"]
    top = pairs[-1][2]
    highest = _listed([f"{a} to {b}" for a, b, d in pairs if d == top])
    near = ", ".join(f"{a} to {b} {d}" for a, b, d in pairs if d <= limit)
    far = ", ".join(f"{a} to {b} {d}" for a, b, d in pairs if d > limit)
    a, b, d = pairs[0]
    return (f"Horizontal bars of lang_distance for {len(pairs)} tag pairs, from {a} to {b} at {d} up to {highest} "
            f"at {top}. The default limit is {limit}. Pairs at {limit} or less: {near}. Pairs above the limit: {far}.")


def draw_distance_ladder(fig, theme, data):
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    ax = fig.subplots()
    usable, other = theme["series"][0], theme["series"][1]
    pairs = data["pairs"]
    _bars(ax, [f"{a} to {b}" for a, b, _ in pairs], [max(d, 0.6) for _, _, d in pairs],
          [usable if d <= data["limit"] else other for _, _, d in pairs], [str(d) for _, _, d in pairs], 112,
          [data["limit"] if data["limit"] - 4 < d < data["limit"] else d for _, _, d in pairs])
    ax.axvline(data["limit"], color=theme["muted"], linestyle="--", linewidth=1)
    ax.set_xlabel("lang_distance")
    ax.legend(handles=[Patch(color=usable, label="usable match"), Patch(color=other, label="not a usable match"),
                       Line2D([], [], color=theme["muted"], linestyle="--", label=f"default limit, {data['limit']}")],
              loc="upper right")


def _file_rows() -> list:
    rows = []
    for path in sorted(DATA.glob("*.json")):
        content = json.loads(path.read_text(encoding="utf-8"))
        records = sum(len(value) for value in content.values() if not isinstance(value, str))
        rows.append((path.stat().st_size / 1000, path.name, records))
    return sorted(rows, reverse=True)


def data_files_alt() -> str:
    rows = _file_rows()
    kilobytes, name, records = rows[0]
    share = (rows[0][0] + rows[1][0]) / sum(row[0] for row in rows) * 100
    return (f"Horizontal bars of the size and record count of the {len(rows)} JSON data files. The largest is "
            f"{name}, {kilobytes:.0f} kB and {records:,} records, and {name} and {rows[1][1]} hold "
            f"{share:.0f} percent of the bytes.")


def data_files() -> dict:
    return {"files": [[name, kilobytes, records] for kilobytes, name, records in _file_rows()]}


def draw_data_files(fig, theme, data):
    ax = fig.subplots()
    files = data["files"]
    _bars(ax, [name for name, _, _ in files], [kb for _, kb, _ in files], theme["series"][0],
          [f"{kb:.0f} kB, {records:,} records" for _, kb, records in files], files[0][1] * 1.35)
    ax.set_xlabel("size (kB)")


def genealogy_families() -> dict:
    nodes = json.loads((DATA / "genealogy.json").read_text(encoding="utf-8"))["nodes"]
    counts = {}
    for node in nodes.values():
        family = (node.get("family_path") or ["no family"])[0]
        counts[family] = counts.get(family, 0) + 1
    unclassified = counts.pop("no family", 0)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    rest = ranked[12:]
    rows = [[name, count, "family"] for name, count in ranked[:12]]
    rows.append([f"{len(rest)} other families", sum(count for _, count in rest), "other"])
    rows.append(["no family", unclassified, "none"])
    return {"nodes": len(nodes), "families": len(counts), "rows": rows}


def genealogy_families_alt() -> str:
    rows = genealogy_families()["rows"]
    largest = [name for name, _, kind in rows if kind == "family"]
    return (f"Horizontal bars of the genealogy nodes in each top-level family. The {len(largest)} largest families "
            f"are {_listed(largest)}. One more bar groups the other families, and one bar holds the nodes with no "
            f"family. The Genealogy page explains the tree.")


def draw_genealogy_families(fig, theme, data):
    ax = fig.subplots()
    colour = {"family": theme["series"][0], "other": theme["series"][1], "none": theme["series"][2]}
    rows = data["rows"]
    top = max(count for _, count, _ in rows)
    _bars(ax, [name for name, _, _ in rows], [count for _, count, _ in rows],
          [colour[kind] for _, _, kind in rows], [f"{count:,}" for _, count, _ in rows], top * 1.15)
    ax.set_title(f"{data['nodes']:,} genealogy nodes in {data['families']} families")
    ax.set_xlabel("nodes")


def _timing_rows() -> list:
    rows = []
    for line in TIMINGS.read_text(encoding="utf-8").splitlines()[1:]:
        label, milliseconds = line.split("\t")
        rows.append((label, float(milliseconds)))
    return rows


def call_timings_alt() -> str:
    rows = _timing_rows()
    label, ms = max(rows, key=lambda row: row[1])
    fastest, fast_ms = min(rows, key=lambda row: row[1])
    return (f"Horizontal bars on a log scale of the median time of each call in a fresh process. The slowest "
            f"is {label}, {ms:.1f} ms, and the fastest is {fastest}, {fast_ms * 1000:.0f} microseconds.")


def call_timings() -> dict:
    return {"calls": [[label, ms] for label, ms in _timing_rows()]}


def draw_call_timings(fig, theme, data):
    from matplotlib.patches import Patch

    ax = fig.subplots()
    calls = data["calls"]
    colours = [theme["series"][0] if label.startswith("first") or label == "import" else theme["series"][1]
               for label, _ in calls]
    _bars(ax, [label for label, _ in calls], [ms for _, ms in calls], colours,
          [f"{ms * 1000:.0f} µs" if ms < 0.1 else f"{ms:.1f} ms" for _, ms in calls], 1000)
    ax.legend(handles=[Patch(color=theme["series"][0], label="first call"),
                       Patch(color=theme["series"][1], label="warm call")], loc="lower right")
    ax.set_xscale("log")
    ax.set_xlim(0.001, 1000)
    ax.set_xticks([0.001, 0.01, 0.1, 1, 10, 100], ["1 µs", "10 µs", "0.1 ms", "1 ms", "10 ms", "100 ms"])
    ax.minorticks_off()
    ax.set_xlabel("median time in a fresh process (log scale)")


FIRST_CALLS = {
    "first standardize_lang": "L.standardize_lang('en_us')",
    "first with_default_region": "L.with_default_region('pt')",
    "first lang_distance": "L.lang_distance('en-AU', 'en-US')",
    "first closest_lang": "L.closest_lang('en-AU', ['fr-FR', 'en-US', 'en-GB'])",
}
TAGS = ["pt-BR", "de-CH", "fr-CA", "es-MX", "zh-HK", "ar-EG", "ja-JP", "ko-KR", "it-IT", "nl-BE"]
PROBE = """
import time
start = time.perf_counter()
import linguatag as L
imported = time.perf_counter() - start
def clock(call):
    start = time.perf_counter()
    call()
    return (time.perf_counter() - start) * 1000
out = {"import": imported * 1000}
%s
print(__import__("json").dumps(out))
"""


def probe(body: str) -> dict:
    code = PROBE % body
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True, cwd="/")
    return json.loads(result.stdout)


def measure() -> None:
    runs = 7
    samples: dict = {}
    for _ in range(runs):
        for label, call in FIRST_CALLS.items():
            samples.setdefault(label, []).append(probe(f"out[{label!r}] = clock(lambda: {call})")[label])
        samples.setdefault("import", []).append(probe("pass")["import"])
        warm = probe(f"clock(lambda: L.lang_distance('en-AU', 'en-US'))\n"
                     f"times = [clock(lambda t=t: L.lang_distance(t, 'en-US')) for t in {TAGS!r}]\n"
                     f"out['warm, tag not seen before'] = sorted(times)[len(times) // 2]\n"
                     f"out['warm, tag seen before'] = sorted(clock(lambda: L.lang_distance('pt-BR', 'en-US')) "
                     f"for _ in range(200))[100]")
        for label in ("warm, tag not seen before", "warm, tag seen before"):
            samples.setdefault(label, []).append(warm[label])
    order = ["import", *FIRST_CALLS, "warm, tag not seen before", "warm, tag seen before"]
    lines = ["call\tmedian ms of 7 fresh processes"]
    lines += [f"{label}\t{statistics.median(samples[label]):.4f}" for label in order]
    TIMINGS.write_text("\n".join(lines) + "\n", encoding="utf-8")


LEADERS = ["pt-PT", "pt-BR", "es-CO", "fr-FR", "it-IT", "de-DE", "nl-NL", "da-DK", "kab", "hi-IN", "bn-IN", "mwr"]

LEADER_PAGE = """# Leader languages

<!-- agent-hint
covers: the normalised tag, likely subtags, default region, macrolanguage step, family and data source of each leader tag.
source: scripts/docs_figures.py:leader_languages, linguatag/_standardize.py:standardize_lang, linguatag/_bcp47.py:maximize, linguatag/_regions.py:default_region, linguatag/_lineage.py:family, linguatag/_lineage.py:catalog_ids
generated: yes, by scripts/docs_figures.py
verify: python scripts/docs_figures.py --check
see: likely-subtags.md, genealogy.md, data-and-licence.md
-->

This page shows what linguatag returns for each leader tag. The script `scripts/docs_figures.py` writes the table from the public API. Do not edit the table by hand.

Each column comes from one call:

- **Normalised tag** is the result of `standardize_lang`.
- **Script** and **region** are the subtags that `maximize` adds from CLDR likely subtags.
- **Default region** is the result of `default_region`. The table shows it only for a tag that has no region subtag.
- **Macrolanguage step** is the language that `maximize` returns when it is different from the language of the tag. A dash means that `maximize` keeps the language.
- **Family** is the result of `family`. A dash means that linguatag returns no value.
- **Catalog ids** is the result of `catalog_ids`. A dash means that linguatag returns no value.
- **Data source** is the `source` field of each data file that gives a fact in the row.

%s

---
[← Reference](reference.md) · [Home](index.md)
"""


def _source(name: str) -> str:
    return f"{name}: {json.loads((DATA / name).read_text(encoding='utf-8'))['source']}"


def leader_languages() -> str:
    from linguatag import catalog_ids, default_region, family, maximize, standardize_lang

    lines = ["| Tag | Normalised tag | Script | Region | Default region | Macrolanguage step | Family | Catalog ids "
             "| Data source |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for tag in LEADERS:
        normal = standardize_lang(tag)
        full = maximize(tag)
        region = "-" if "-" in normal else default_region(tag)
        language = normal.split("-")[0]
        step = full.language if full.language != language else "-"
        ids = ", ".join(f"{key}: {value or 'no entry'}" for key, value in catalog_ids(tag).items()) or "-"
        files = ["aliases.json", "likely_subtags.json"]
        if family(tag) or ids != "-":
            files.append("genealogy.json")
        sources = "<br>".join(_source(name) for name in files)
        lines.append(f"| `{tag}` | `{normal}` | {full.script} | {full.region} | {region} | {step} | "
                     f"{family(tag) or '-'} | {ids} | {sources} |")
    return LEADER_PAGE % "\n".join(lines)


LECT_PAGE = """# Lect tags

<!-- agent-hint
covers: the standards table of lects.json, and every tag with a private-use -x- subtag in genealogy.json or lects.json, with the name and the number of places from lects.json, where it has an entry, and the parent.
source: scripts/docs_figures.py:lects, linguatag/data/genealogy.json, linguatag/data/lects.json, linguatag/_lects.py:lect_places, linguatag/_lineage.py:parent
generated: yes, by scripts/docs_figures.py
verify: python scripts/docs_figures.py --check
see: dialects.md, genealogy.md
-->

This page lists the %d lect tags of linguatag: each tag with a private-use `-x-` subtag in `linguatag/data/genealogy.json` or `linguatag/data/lects.json`. A lect tag names a variety: a dialect, a historical stage or a written form, such as `pt-PT-x-porto`. Pass it to `closest_lang` with the `lects` argument ([Dialects](dialects.md)), or to `lect_places` and `parent` ([Genealogy, place and time](genealogy.md)). The script `scripts/docs_figures.py` writes the table from the data file and the public API. Do not edit the table by hand.

- **Parent** is the result of `parent`.
- **Name** and **Places** come from `lects.json`. **Places** counts the regions, islands, cities and areas of `lect_places`. A dash means that the data lists none, or that `lects.json` has no entry for the tag.

## Standard lects

The `standards` table of `linguatag/data/lects.json` names the standard lects of a language in a region ([Dialects](dialects.md), "The standard lect of a language"). It holds %d entries:

%s

## All lect tags

%s

---
[← Dialects](dialects.md) · [Home](index.md) · [Genealogy, place and time →](genealogy.md)
"""


def lects() -> str:
    from linguatag import lect_places, parent

    data = json.loads((DATA / "lects.json").read_text(encoding="utf-8"))["lects"]
    nodes = json.loads((DATA / "genealogy.json").read_text(encoding="utf-8"))["nodes"]
    tags = sorted({tag for tag in nodes if "-x-" in tag} | set(data))
    lines = ["| Tag | Name | Parent | Places |", "| --- | --- | --- | --- |"]
    for tag in tags:
        info = lect_places(tag)
        places = sum(len(info[key]) for key in ("regions", "islands", "cities", "areas")) if info else 0
        name = data[tag]["name"] if tag in data else "-"
        lines.append(f"| `{tag}` | {name} | {('`' + parent(tag) + '`') if parent(tag) else '-'} | {places or '-'} |")
    standards = json.loads((DATA / "lects.json").read_text(encoding="utf-8"))["standards"]
    rows = ["| Key | Standard lects | Source |", "| --- | --- | --- |"]
    rows += [f"| `{key}` | {', '.join(f'`{lect}`' for lect in entry['lects'])} | {entry['source']} |"
             for key, entry in sorted(standards.items())]
    return LECT_PAGE % (len(tags), len(standards), "\n".join(rows), "\n".join(lines))


GENERATED_PAGES = {"leader-languages.md": leader_languages, "lects.md": lects}


#: The data function, the draw function and the height in inches of each figure, by file stem.
FIGURES_BY_STEM = {"distance-ladder": (distance_ladder, draw_distance_ladder, 4.6),
                   "data-files": (data_files, draw_data_files, 4.6),
                   "call-timings": (call_timings, draw_call_timings, 3.0),
                   "genealogy-families": (genealogy_families, draw_genealogy_families, 4.8)}


#: The page and the alt-text writer of each figure that a page shows with an alt text from the data.
ALT_TEXTS = {"data-files.png": ("data-and-licence.md", data_files_alt),
             "call-timings.png": ("performance.md", call_timings_alt),
             "distance-ladder.png": ("matching.md", distance_ladder_alt),
             "genealogy-families.png": ("index.md", genealogy_families_alt)}


def _with_alt(page: str, name: str, alt: str) -> str:
    pattern = re.compile(r"!\[[^\]]*\]\(figures/" + re.escape(name) + r"\)")
    if len(pattern.findall(page)) != 1:
        raise ValueError(f"the page must show figures/{name} once")
    return pattern.sub(lambda _: f"![{alt}](figures/{name})", page)


def main(argv) -> int:
    if argv == ["--measure"]:
        measure()
        return 0
    if argv not in ([], ["--check"]):
        print(__doc__)
        return 2
    status = 0
    for stem, (make, draw, height) in FIGURES_BY_STEM.items():
        path = FIGURES / f"{stem}.json"
        data = make()
        if argv:
            fresh = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
            if not path.exists() or path.read_text(encoding="utf-8") != fresh:
                print(f"{path} is out of date: run python scripts/docs_figures.py")
                status = 1
        else:
            save(str(FIGURES / stem), draw, data, height=height)
    for name, make in GENERATED_PAGES.items():
        path = ROOT / "docs" / name
        fresh = make()
        if argv:
            if not path.exists() or path.read_text(encoding="utf-8") != fresh:
                print(f"{path} is out of date: run python scripts/docs_figures.py")
                status = 1
        else:
            path.write_text(fresh, encoding="utf-8")
    for name, (page_name, alt) in ALT_TEXTS.items():
        page = ROOT / "docs" / page_name
        text_now = page.read_text(encoding="utf-8")
        fresh = _with_alt(text_now, name, alt())
        if argv:
            if fresh != text_now:
                print(f"{page} has an out-of-date alt text for {name}: run python scripts/docs_figures.py")
                status = 1
        else:
            page.write_text(fresh, encoding="utf-8")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
