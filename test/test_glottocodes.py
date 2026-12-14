"""A bare ISO tag points at the Glottolog languoid that carries its ISO 639-3 code.

``test/data/glottolog_iso_codes.json`` maps each three-letter node tag to that
languoid (Glottolog 5.4, ``scripts/check_glottocodes.py --write``).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from linguatag import catalog_ids
from linguatag._bcp47 import _raw_data

DATA = Path(__file__).parent / "data" / "glottolog_iso_codes.json"
GENEALOGY = Path(__file__).parents[1] / "linguatag" / "data" / "genealogy.json"

# tag -> (code in genealogy.json, reason it stays)
PINNED = {
    "nrf": ("norm1245", "node is Norman (Q33850); Glottolog gives nrf to Jerriais"),
    "doi": ("dogr1250", "both language level; Glottolog gives the macrolanguage code indo1311"),
    "idb": ("sril1245", "both language level; not a level defect"),
    "rom": ("vlax1238", "both language level; Glottolog gives the macrolanguage code roma1329"),
    "xda": ("daci1234", "both language level; not a level defect"),
}


def test_bare_tag_code_is_the_iso_languoid():
    expected = json.loads(DATA.read_text())["code_by_iso"]
    nodes = json.loads(GENEALOGY.read_text())["nodes"]
    wrong = {t: (nodes[t]["glottolog_code"], want) for t, want in expected.items()
             if nodes[t]["glottolog_code"] != want and t not in PINNED}
    assert wrong == {}


def test_pinned_exceptions_still_differ():
    expected = json.loads(DATA.read_text())["code_by_iso"]
    nodes = json.loads(GENEALOGY.read_text())["nodes"]
    for tag, (code, _) in PINNED.items():
        assert nodes[tag]["glottolog_code"] == code
        assert expected[tag] != code


def test_family_nodes_are_clades_not_iso_tags():
    nodes = json.loads(GENEALOGY.read_text())["nodes"]
    for tag in ("pko", "xbr", "nrm"):
        assert tag not in nodes
    assert nodes["x-clade-kore1284"]["glottolog_code"] == "kore1284"
    assert nodes["x-clade-bryt1239"]["glottolog_code"] == "bryt1239"


def test_clade_ancestors():
    from linguatag import ancestors
    assert ancestors("ko") == ["x-clade-kore1284"]
    for tag in ("br", "cy", "kw"):
        assert ancestors(tag)[:3] == ["cel-x-brittoni", "x-clade-bryt1239", "cel"]


def test_ikt_is_the_language_level_inuktitut_node():
    nodes = json.loads(GENEALOGY.read_text())["nodes"]
    assert nodes["ikt"]["glottolog_code"] == "west2618"


@pytest.mark.parametrize("tag, code", [
    ("pt-PT", "port1283"),
    ("pt-BR", "braz1246"),
    ("es-CO", None),
    ("fr-FR", "stan1290"),  # Glottolog: French
    ("it-IT", "ital1282"),  # Glottolog: Italian
    ("de-DE", "stan1295"),
    ("nl-NL", "dutc1256"),
    ("da", "dani1285"),  # Glottolog: Danish
    ("kab", "kaby1243"),  # Glottolog: Kabyle
    ("hi", "hind1269"),
    ("bn", "beng1280"),
    ("mwr", None),
    ("es-ES", "stan1288"),  # Glottolog: Spanish, a language; cast1244 is its dialect Castilian
])
def test_the_glottocode_of_a_leader_language_is_pinned(tag, code):
    assert catalog_ids(tag)["glottolog_code"] == code


def test_the_chinese_macrolanguage_has_no_glottocode():
    # Glottolog 5.4 has no entry for zho: cldf-v5.4/languages.csv lists mand1415 for cmn only.
    # docs/data-and-licence.md: "Write `null` when the catalog has no entry for the variety."
    ids = catalog_ids("zh")
    assert ids["glottolog_code"] is None
    assert ids["wikidata_qid"] == "Q7850"
    assert catalog_ids("zh-HK")["glottolog_code"] == "yuec1235"


def test_the_level_check_flags_a_dialect_code_on_a_language_node(tmp_path):
    for code, level in (("stan1288", "language"), ("norm1245", "dialect")):
        (tmp_path / f"glottolog_{code}.json").write_text(json.dumps({"level": level, "name": code}))
    script = Path(__file__).resolve().parents[1] / "scripts" / "check_glottolog_levels.py"
    out = subprocess.run([sys.executable, str(script), str(tmp_path)], capture_output=True, text=True, check=True).stdout
    assert "ok   es-ES\tstan1288\tlanguage" in out
    assert "FLAG nrf\tnorm1245\tdialect" in out
    assert out.splitlines()[-1].endswith(": 2 checked, %d records missing, 1 flagged" % (
        sum(1 for node in _raw_data("genealogy.json")["nodes"].values() if node.get("glottolog_code")) - 2))


# tag -> reason it still hangs from a clade with its own glottocode
SAME_CODE_CLADE = {
    "dra": "dra and ta-x-proto-dravidia both carry drav1251, so the clade has no single node to merge into",
    "ta-x-proto-dravidia": "dra and ta-x-proto-dravidia both carry drav1251, so the clade has no single node to merge into",
    "kha-x-proto-mon-khmer": "carries aust1305 (Austroasiatic), which is wider than Mon-Khmer; the code is in doubt",
}


def test_no_node_hangs_from_a_clade_with_its_own_glottocode():
    nodes = json.loads(GENEALOGY.read_text())["nodes"]
    doubled = {tag for tag, node in nodes.items()
               if node.get("glottolog_code")
               and (node.get("parent") or "").startswith("x-clade-")
               and nodes[node["parent"]].get("glottolog_code") == node["glottolog_code"]}
    assert sorted(doubled) == sorted(SAME_CODE_CLADE)
