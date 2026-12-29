"""scripts/check_doc_page.py finds the agent-hint pages; test_docs.py runs it on each page."""
import json
from collections import Counter
from pathlib import Path

from linguatag import _lineage as lineage

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted(path.relative_to(ROOT).as_posix() for path in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]
               if "<!-- agent-hint" in path.read_text(encoding="utf-8"))


def test_the_readme_and_the_index_are_among_the_checked_pages():
    assert {"README.md", "docs/index.md"} <= set(PAGES)



GENEALOGY = (ROOT / "docs" / "genealogy.md").read_text(encoding="utf-8")


def _data(name):
    return json.loads((ROOT / "linguatag" / "data" / name).read_text(encoding="utf-8"))


def test_genealogy_height_of_indo_european_is_the_computed_one():
    nodes = _data("genealogy.json")["nodes"]
    children = Counter(node["parent"] for node in nodes.values() if node.get("parent"))

    def level(tag):
        points, tag = 0, nodes[tag].get("parent")
        while tag:
            points += children[tag] > 1
            tag = nodes[tag].get("parent")
        return points + 1

    top = {}
    for tag, node in nodes.items():
        chain = tag
        while nodes[chain].get("parent"):
            chain = nodes[chain]["parent"]
        top[chain] = max(top.get(chain, 0), level(tag))
    assert f"({top['ine']} for Indo-European)" in GENEALOGY
    assert "the tag included" not in GENEALOGY


def test_genealogy_counts_the_script_records():
    records = _data("scripts.json")["scripts"]
    assert f"the {len(records)} records of `scripts.json`, which are {len(records) - 1} writing systems and `Qaaa`" in GENEALOGY
    assert f"| `scripts.json` | The {len(records)} records" in GENEALOGY
    assert "26 writing systems" not in GENEALOGY


def test_genealogy_counts_the_link_kinds():
    kinds = Counter(link[1] for node in _data("genealogy.json")["nodes"].values()
                    for link in node.get("ancestors", ()))
    counts = [kinds[kind] for kind in ("parent", "ancestor", "related", "proto_language", "parent_dialect")]
    assert counts == [717, 59, 15, 10, 9]
    assert (f"`parent` ({counts[0]} links), `ancestor` ({counts[1]}), `related` ({counts[2]}), "
            f"`proto_language` ({counts[3]}) or `parent_dialect` ({counts[4]})") in GENEALOGY


def test_genealogy_constants_match_the_code_and_data():
    assert (lineage._ANCESTOR_STEP, lineage._BRANCH_STEP) == (0.9, 0.75)
    assert "`0.9 ** n`" in GENEALOGY and "`0.75 ** max(1, height - depth)`" in GENEALOGY
    assert round(lineage.ancestry_similarity("ht", "fr-FR"), 4) == 0.65
    members = _data("territory_members.json")["members"]
    shares = (members["EG"]["arz"], members["HK"]["yue"], members["SA"]["ars"])
    assert shares == (64.0, 90.0, 3.0)
    assert (f"Egyptian Arabic {shares[0]:.0f} percent of Egypt and Cantonese {shares[1]:.0f} percent "
            f"of Hong Kong. It gives Najdi Arabic {shares[2]:.0f} percent") in GENEALOGY
