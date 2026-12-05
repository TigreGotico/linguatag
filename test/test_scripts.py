"""The script calls take ISO 15924 codes and English names, and keep two scripts apart."""
import json
import sys
from pathlib import Path

import pytest

from linguatag import likely_script, script_distance, script_distance_by_name, script_features

ROOT = Path(__file__).parents[1]
RECORDS = json.loads((ROOT / "linguatag" / "data" / "scripts.json").read_text(encoding="utf-8"))["scripts"]

# Scripts that likely_script gives for a genealogy node and that scripts.json
# has no typology record for. A record needs a saved source for each feature.
# This set can only shrink.
NO_TYPOLOGY_RECORD = frozenset({
    "Armi", "Avst", "Bali", "Bamu", "Batk", "Bopo", "Brah", "Cakm", "Cans", "Cham",
    "Copt", "Cprt", "Egyp", "Gonm", "Goth", "Gujr", "Hmnp", "Ital",
    "Java", "Jpan", "Kali", "Khmr", "Kore", "Lana", "Laoo", "Latf", "Latg",
    "Lepc", "Linb", "Lisu", "Mand", "Merc", "Mlym", "Mong", "Mroo", "Mtei", "Mymr",
    "Nkoo", "Olck", "Orya", "Osge", "Pauc", "Phli", "Phnx", "Plrd", "Prti", "Rjng",
    "Rohg", "Runr", "Saur", "Seal", "Sgnw", "Sinh", "Sogd", "Sora", "Syrc", "Tagb",
    "Takr", "Tale", "Talu", "Tavt", "Tfng", "Thaa", "Tnsa", "Toto", "Ugar", "Vaii",
    "Wcho", "Xpeo", "Xsux", "Yiii",
})

LEADER_TAGS = ["pt", "es", "fr", "it", "de", "nl", "da", "hi", "mwr", "bn", "kab"]


@pytest.mark.parametrize("tag,code,name", [("hi", "Deva", "Devanagari"),
                                           ("bn", "Beng", "Bengali"),
                                           ("pt", "Latn", "Latin")])
def test_the_likely_script_of_a_tag_has_features(tag, code, name):
    assert likely_script(tag) == code
    assert script_features(likely_script(tag))["name"] == name


@pytest.mark.parametrize("tag", LEADER_TAGS)
def test_each_leader_script_has_a_record_or_is_listed(tag):
    code = likely_script(tag)
    assert (code in RECORDS) != (code in NO_TYPOLOGY_RECORD)
    if code in RECORDS:
        assert script_features(code) == script_features(RECORDS[code]["name"])


def test_tifinagh_is_listed_as_without_a_record():
    assert "Tfng" in NO_TYPOLOGY_RECORD
    with pytest.raises(KeyError, match="Tfng"):
        script_features("Tfng")


@pytest.mark.parametrize("code", sorted(RECORDS))
def test_code_and_name_give_the_same_record(code):
    name = RECORDS[code]["name"]
    assert script_features(code) == script_features(name) == script_features(code.upper())
    assert script_features(code)["name"] == name
    assert script_distance_by_name(code, code) == 0.0
    assert script_distance_by_name(code, "Latn") == script_distance_by_name(name, "Latin")


def test_devanagari_and_bengali_are_apart():
    d = script_distance_by_name("Deva", "Beng")
    assert d == pytest.approx(0.05)
    assert d == script_distance_by_name("Beng", "Deva") == script_distance_by_name("Bengali", "Devanagari")


def test_two_different_records_are_never_at_distance_0():
    codes = sorted(RECORDS)
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            assert script_distance(script_features(a), script_features(b)) >= 0.05, (a, b)


def test_an_unknown_script_names_itself_and_the_record_count():
    with pytest.raises(KeyError, match=f"Klingon.*{len(RECORDS)}"):
        script_features("Klingon")


def test_coverage_list_matches_the_genealogy_nodes():
    nodes = json.loads((ROOT / "linguatag" / "data" / "genealogy.json").read_text(encoding="utf-8"))["nodes"]
    scripts = {likely_script(tag) for tag in nodes} - {None}
    # `Kana` (Katakana) has no key of its own: it reads the record of the two
    # Japanese syllabaries, `Hrkt`, whose name is Kana.
    assert script_features("Kana") == script_features("Hrkt")
    # `Hans` and `Hant` are aliases of the Han record, `Hani`.
    assert script_features("Hans") == script_features("Hant") == script_features("Hani")
    assert scripts - set(RECORDS) - {"Kana", "Hans", "Hant"} == NO_TYPOLOGY_RECORD


def test_every_key_is_the_iana_subtag_of_its_name():
    sys.path.insert(0, str(ROOT / "scripts"))
    from check_scripts import SNAPSHOT, failures
    registry = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert failures(RECORDS, registry) == []


# Unicode Standard 16.0, core specification, section 18.1: "The Han
# ideographic characters make up a coherent script"; section 18.1.3:
# simplified and traditional Chinese are "two main varieties of written Chinese".
@pytest.mark.parametrize("tag, code", [("zh", "Hans"), ("zh-TW", "Hant")])
def test_simplified_and_traditional_han_read_the_han_record(tag, code):
    assert likely_script(tag) == code
    assert script_features(code) == script_features("Hani") == script_features(code.lower())
    assert script_features(code)["name"] == "Hanzi"


def test_simplified_and_traditional_han_are_one_script():
    assert script_distance_by_name("Hans", "Hant") == 0.0
    assert script_distance_by_name("Hans", "Hans") == 0.0
    assert script_distance_by_name("Hant", "Latn") == script_distance_by_name("Hani", "Latn")
