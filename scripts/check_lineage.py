"""List the nodes of genealogy.json whose parent disagrees with the rest of the data.

    python scripts/check_lineage.py

(a) A node whose ``parent`` differs from the target of its first weighted link,
    with a class:

    - ``clade``: the parent is a clade node whose nearest non-clade ancestor is
      the first link. ``ancestry_similarity`` skips clades, so the two agree.
    - ``reorder``: the link of kind ``parent`` is in the list but not first.
    - ``conflict``: the data names two different parents.
    - ``no-parent``: the node has weighted links and no ``parent``.

(b) A node whose start year in times.json is earlier than the start year of its parent.
(c) The counts.
"""
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "linguatag" / "data"


def load():
    nodes = json.loads((DATA / "genealogy.json").read_text())["nodes"]
    years = json.loads((DATA / "times.json").read_text())["years"]
    return nodes, years


def skip_clades(nodes, tag):
    """The nearest ancestor of ``tag``, itself included, that is not a clade."""
    seen = set()
    while tag in nodes and tag not in seen:
        seen.add(tag)
        if not nodes[tag].get("clade"):
            return tag
        tag = nodes[tag].get("parent")
    return None


def classify(nodes, tag):
    """None when the parent and the first weighted link agree, else the class."""
    node = nodes[tag]
    links = node.get("ancestors")
    if not links or node.get("parent") == links[0][0]:
        return None
    up = node.get("parent")
    if up is None:
        return "no-parent"
    if skip_clades(nodes, up) == links[0][0]:
        return "clade"
    if up in [link[0] for link in links if link[1] == "parent"]:
        return "reorder"
    return "conflict"


def parent_mismatches(nodes):
    """(tag, class) for each node whose first link is not its parent."""
    return [(tag, kind) for tag in sorted(nodes) if (kind := classify(nodes, tag))]


def early_starts(nodes, years):
    """(tag, start, parent, parent start) for each node that starts before its parent."""
    found = []
    for tag, node in sorted(nodes.items()):
        up = node.get("parent")
        if tag in years and up in years and years[tag][0] < years[up][0]:
            found.append((tag, years[tag][0], up, years[up][0]))
    return found


def main():
    nodes, years = load()
    mismatches, early = parent_mismatches(nodes), early_starts(nodes, years)
    print("(a) parent differs from the first weighted link")
    for tag, kind in mismatches:
        links = [link[0] for link in nodes[tag]["ancestors"]]
        print(f"{tag}\t{kind}\tparent={nodes[tag].get('parent')}\tlinks={links}")
    print("(b) start year earlier than the parent's")
    for tag, start, up, up_start in early:
        print(f"{tag}\t{start}\tparent={up}\t{up_start}")
    counts = Counter(kind for _, kind in mismatches)
    print(f"(c) a={len(mismatches)} {dict(sorted(counts.items()))} b={len(early)}")


if __name__ == "__main__":
    main()
