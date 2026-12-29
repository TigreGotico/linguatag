"""Every lect tag that the docs and the lect code use as an example names a node in the data."""
import re
from pathlib import Path

import pytest

from linguatag._bcp47 import _raw_data
from linguatag._lineage import renamed_tags
from linguatag._standardize import standardize_lang

ROOT = Path(__file__).parent.parent
FILES = sorted((ROOT / "docs").glob("*.md")) + [ROOT / "linguatag" / "_lects.py"]
LECT_TAG = re.compile(r"(?<![A-Za-z0-9-])[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*-x-[a-z0-9]+(?:-[a-z0-9]+)*")

# Examples of a tag that has no node on purpose: an unknown lect, a lect that an
# example adds, or a tag that the code rewrites to another tag.
NO_NODE_ON_PURPOSE = {
    "an-x-benasques", "ast-PT-x-cantabri", "cmn-x-beijing", "es-CO-x-zzz", "eu-fr-x-zuberera",
    "eu-x-bizkaiera", "gl-x-central", "pt-PT-x-ribatejo", "pt-x-central", "pt-x-minhoto",
    "qqq-x-nothing", "und-x-foo",
}


def _is_a_node(tag, nodes):
    tag = re.sub(r"-foo$", "", tag)
    return standardize_lang(renamed_tags().get(tag, tag)) in nodes


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_a_lect_tag_in_the_docs_names_a_node(path):
    nodes = set(_raw_data("genealogy.json")["nodes"]) | set(_raw_data("lects.json"))
    stale = {t for t in LECT_TAG.findall(path.read_text(encoding="utf-8"))
             if not _is_a_node(t, nodes) and t not in NO_NODE_ON_PURPOSE}
    assert stale == set()
