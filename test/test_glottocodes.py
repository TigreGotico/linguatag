"""A bare ISO tag points at the Glottolog languoid that carries its ISO 639-3 code.

``test/data/glottolog_iso_codes.json`` maps each three-letter node tag to that
languoid (Glottolog 5.4, ``scripts/check_glottocodes.py --write``).
"""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data" / "glottolog_iso_codes.json"
GENEALOGY = Path(__file__).parents[1] / "linguatag" / "data" / "genealogy.json"

# tag -> (code in genealogy.json, reason it stays)
PINNED = {
    "ikt": ("copp1244", "node is Inuinnaqtun, a dialect; Glottolog gives ikt to Western Canadian Inuktitut"),
    "nrf": ("norm1245", "node is Norman (Q33850); Glottolog gives nrf to Jerriais"),
    "nrm": ("norm1245", "node is Norman (Q33850); ISO nrm is Narom, a Borneo language"),
    "pko": ("kore1284", "node is the Koreanic family; ISO pko is Pokoot, a Nilotic language"),
    "xbr": ("bryt1239", "node is the Brythonic family; ISO xbr is Kambera, an Austronesian language"),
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
