"""An ISO 639-5 collective code that names a clade of the tree reads that clade."""
import re
from collections import Counter
from pathlib import Path

import pytest

from linguatag import ancestors, ancestry_similarity, catalog_ids, family, family_path, parent
from linguatag._bcp47 import _raw_registry
from linguatag import _lineage
from linguatag._lineage import _nodes

# Wikidata SPARQL, 2026-12-15: items with P1798 (ISO 639-5) and P1394 (Glottolog).
# Each code maps to the node whose glottolog_code equals the P1394 value. The
# codes azc, kro, zle and zls have no usable P1394: the IANA description equals
# the Glottolog 5.4 name of the node.
GLOTTOLOG_OF_CODE = {
    "aav": "aust1305", "aql": "algi1248", "auf": "araw1282", "awd": "araw1281", "cba": "chib1249",
    "cdd": "cadd1255", "csu": "cent2225", "dmn": "mand1469", "egx": "egyp1245", "esx": "eski1264",
    "gme": "east2805", "gmq": "nort3160", "gmw": "west2793", "grk": "gree1276", "hmx": "hmon1336",
    "hyx": "arme1241", "inc": "indo1321", "iro": "iroq1247", "itc": "ital1284", "map": "aust1307",
    "myn": "maya1287", "nub": "nubi1251", "omq": "otom1299", "roa": "roma1334", "sal": "sali1255",
    "sgn": "sign1238", "sio": "siou1252", "smi": "saam1281", "son": "song1307", "tup": "tupi1275",
    "azc": "utoa1244", "kro": "krua1234", "zle": "east1426", "zls": "sout3147",
    "tuw": "tung1282", "wak": "waka1280", "xnd": "atha1245", "zhx": "sini1245", "zlw": "west2792",
}
# A name or Wikidata match exists, but the node is a language, a proto-language or another extent.
NOT_A_CLADE = {"euq", "mun", "qwe", "sqj", "art", "ijo"}


def _classes():
    nodes = _nodes()
    count = Counter()
    for code, record in _raw_registry("language").items():
        if record.get("scope") != "collection":
            continue
        if code in nodes:
            count["node"] += 1
        elif code in _lineage._COLLECTIVE_NODES:
            count["alias"] += 1
        else:
            count["unresolved"] += 1
    return count


def test_es_and_roa_share_ancestry():
    assert ancestry_similarity("es", "roa") == ancestry_similarity("es", "x-clade-roma1334") > 0


def test_hi_and_inc_share_ancestry():
    assert ancestry_similarity("hi", "inc") == ancestry_similarity("hi", "x-clade-indo1321") > 0


def test_class_counts():
    assert _classes() == {"node": 25, "alias": 39, "unresolved": 53}


def test_alias_codes_are_the_sourced_list():
    assert set(_lineage._COLLECTIVE_NODES) == set(GLOTTOLOG_OF_CODE)
    assert not NOT_A_CLADE & set(_lineage._COLLECTIVE_NODES)


@pytest.mark.parametrize("code", sorted(GLOTTOLOG_OF_CODE))
def test_code_reads_the_clade_of_its_glottolog_code(code):
    node = _lineage._COLLECTIVE_NODES[code]
    assert _raw_registry("language")[code]["scope"] == "collection"
    assert code not in _nodes()
    assert _nodes()[node]["glottolog_code"] == GLOTTOLOG_OF_CODE[code]
    assert parent(code) == parent(node)
    assert ancestors(code) == ancestors(node)
    assert family(code) == family(node)
    assert family_path(code) == family_path(node)
    assert catalog_ids(code) == catalog_ids(node)
    assert ancestry_similarity(code, node) == 1.0


def test_a_collective_code_with_a_script_reads_its_clade():
    assert parent("roa-Latn") == parent("x-clade-roma1334")


def test_codes_that_are_nodes_keep_their_node():
    assert parent("gem") == "ine"
    assert family("sla").startswith("Indo-European")


def test_unresolved_codes_have_no_lineage():
    for code in NOT_A_CLADE | {"alg", "cau"}:
        assert parent(code) is None and family(code) == ""


def test_docs_list_the_resolved_codes():
    page = (Path(__file__).resolve().parent.parent / "docs" / "genealogy.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([a-z]{3})` \| [^|]+ \| `([^`]+)` \| `([^`]+)` \|$", page, re.M)
    assert {code: node for code, node, _ in rows} == _lineage._COLLECTIVE_NODES
    assert {code: glotto for code, _, glotto in rows} == GLOTTOLOG_OF_CODE


def test_aav_reads_the_clade_and_not_the_proto_language():
    # both nodes hold aust1305
    assert _lineage._COLLECTIVE_NODES["aav"] == "x-clade-aust1305"
    assert _nodes()["x-clade-aust1305"]["clade"] is True


def test_no_code_reads_a_proto_language():
    assert not [node for node in _lineage._COLLECTIVE_NODES.values() if "-x-proto-" in node]


@pytest.mark.parametrize("tag, code", [("ru", "zle"), ("bg", "zls"), ("azd", "azc"), ("bet", "kro")])
def test_a_member_is_near_its_collective_code(tag, code):
    node = _lineage._COLLECTIVE_NODES[code]
    assert ancestry_similarity(tag, code) == ancestry_similarity(tag, node) > 0


def test_unresolved_codes_read_an_alias_or_no_node():
    nodes = _nodes()
    aliased = {"bh": "bho", "bih": "bho", "him": "srx"}
    unresolved = [code for code, record in _raw_registry("language").items()
                  if record.get("scope") == "collection"
                  and code not in nodes and code not in _lineage._COLLECTIVE_NODES]
    assert len(unresolved) == 53
    for code, language in aliased.items():
        assert code in unresolved
        assert _lineage._key(code) == language
    bare = [code for code in unresolved if code not in aliased]
    assert len(bare) == 50
    assert [code for code in bare if parent(code) is not None or family(code) != ""] == []
