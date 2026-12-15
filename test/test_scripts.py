"""The script calls take ISO 15924 codes and English names, and keep two scripts apart."""
import itertools
import json
import re
import sys
from pathlib import Path

import pytest

from linguatag import likely_script, script_distance, script_distance_by_name, script_features

ROOT = Path(__file__).parents[1]
DATA = json.loads((ROOT / "linguatag" / "data" / "scripts.json").read_text(encoding="utf-8"))
RECORDS = DATA["scripts"]
CASED = json.loads((ROOT / "test" / "data" / "unicode16_cased_counts.json").read_text(encoding="utf-8"))["cased_counts"]
FEATURE_KEYS = {"name", "type", "directionality", "has_case", "vowel_marking", "unicode_block", "ancestor_scripts"}

# Scripts that likely_script gives for a genealogy node and that scripts.json
# has no typology record for. A record needs a saved source for each feature.
# This set can only shrink. Laoo and Mong stay in it for a reason, not for a
# lack of work: Unicode 16.0 section 16.2.1 gives Lao no writing direction and
# no type (the chapter introduction calls Thai and Lao "mostly abugidas", and
# the section says Lao consonants carry no inherent vowel), and section 13.5.1
# says Mongolian is "written vertically from top to bottom in columns running
# from left to right", which the directionality values LTR and RTL cannot hold.
# Jpan stays too: IANA calls it "Han + Hiragana + Katakana", and neither the Han
# record nor the kana record describes a script that needs both in each sentence.
# Of the other codes, Phnx, Ugar, Xsux, Ital, Goth, Brah, Takr, Sora, Bali, Java,
# Rjng and Sogd have a section in Unicode chapters 7 to 17 that lacks a feature
# (see `test_a_script_with_a_missing_feature_has_no_record`); the rest have a
# section in a chapter that no record cites yet, or none.
NO_TYPOLOGY_RECORD = frozenset({
    "Bali", "Bamu", "Bopo", "Brah", "Cakm", "Cans", "Cham", "Goth", "Ital", "Java",
    "Jpan", "Kali", "Lana", "Laoo", "Lisu", "Mong", "Mtei", "Nkoo", "Osge", "Phnx",
    "Plrd", "Rjng", "Saur", "Seal", "Sgnw", "Sinh", "Sogd", "Sora", "Syrc", "Takr",
    "Tale", "Talu", "Tavt", "Ugar", "Xsux", "Yiii",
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
    # `Hans` and `Hant` are aliases of the Han record, `Hani`. Kore, Latf and
    # Latg are aliases too (see `test_iana_composites_and_variants_read_one_record`).
    assert script_features("Hans") == script_features("Hant") == script_features("Hani")
    assert scripts - set(RECORDS) - set(DATA["aliases"]) - {"Kana"} == NO_TYPOLOGY_RECORD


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


def test_every_alias_reads_a_record_and_hides_none():
    names = {record["name"].lower() for record in RECORDS.values()}
    codes = {code.lower() for code in RECORDS}
    for alias, code in DATA["aliases"].items():
        assert code in RECORDS, (alias, code)
        assert alias.lower() not in codes | names, alias


# Unicode Character Database 16.0.0: a script has case when one of its code
# points has the derived property Cased. Georgian (Mtavruli) and Cherokee
# (lowercase letters) have Cased code points; their records say no case.
CASE_DISAGREES_WITH_UCD = {"Geor": 173, "Cher": 172}


@pytest.mark.parametrize("code", sorted(set(RECORDS) - {"Qaaa"}))
def test_has_case_agrees_with_the_unicode_cased_count(code):
    if code in CASE_DISAGREES_WITH_UCD:
        assert CASED[code] == CASE_DISAGREES_WITH_UCD[code]
        assert RECORDS[code]["has_case"] is False
    else:
        assert RECORDS[code]["has_case"] == (CASED[code] > 0)


def test_the_cased_counts_cover_every_record_but_the_reconstruction():
    assert set(CASED) == set(RECORDS) - {"Qaaa"}


LEADER_TAG_SCRIPTS = {
    "pt-PT": "Latn", "pt-BR": "Latn", "es-CO": "Latn", "fr-FR": "Latn", "it-IT": "Latn",
    "de-DE": "Latn", "nl-NL": "Latn", "da-DK": "Latn", "kab": "Latn",
    "hi-IN": "Deva", "bn-IN": "Beng", "mwr": "Deva",
}


@pytest.mark.parametrize("tag,code", sorted(LEADER_TAG_SCRIPTS.items()))
def test_each_leader_tag_has_script_features(tag, code):
    assert likely_script(tag) == code
    assert script_features(likely_script(tag)) == script_features(RECORDS[code]["name"])


def test_kabyle_in_tifinagh_has_script_features():
    assert likely_script("kab-Tfng") == "Tfng"
    assert script_features(likely_script("kab-Tfng")) == {
        "name": "Tifinagh", "type": "alphabet", "directionality": "LTR", "has_case": False,
        "vowel_marking": "full", "unicode_block": "Tifinagh", "ancestor_scripts": []}


@pytest.mark.parametrize("code", sorted(RECORDS))
def test_the_feature_dict_holds_no_source(code):
    assert set(script_features(code)) == FEATURE_KEYS


BRAHMIC = {"type": "abugida", "directionality": "LTR", "has_case": False,
           "vowel_marking": "inherent", "ancestor_scripts": ["Brahmi"]}


@pytest.mark.parametrize("code, name, features", [
    ("Gujr", "Gujarati", BRAHMIC),
    ("Orya", "Oriya", BRAHMIC),
    ("Mlym", "Malayalam", BRAHMIC),
    ("Mymr", "Myanmar", BRAHMIC),
    ("Khmr", "Khmer", BRAHMIC),
    ("Thaa", "Thaana", {"type": "alphabet", "directionality": "RTL", "has_case": False,
                        "vowel_marking": "full", "ancestor_scripts": []}),
])
def test_a_record_from_the_unicode_standard(code, name, features):
    assert script_features(code) == {"name": name, "unicode_block": name, **features}
    assert script_features(name) == script_features(code)


def test_odia_reads_the_oriya_record():
    assert script_features("Odia") == script_features("odia") == script_features("Orya")


@pytest.mark.parametrize("code", ["Gujr", "Orya", "Mlym", "Mymr", "Khmr"])
def test_a_brahmic_abugida_is_at_the_floor_from_devanagari(code):
    assert script_distance_by_name(code, "Deva") == pytest.approx(0.05)
    assert script_distance_by_name(code, "Latn") == pytest.approx(0.56)
    assert script_distance_by_name(code, "Arab") == pytest.approx(0.61)


def test_gujarati_is_nearer_to_devanagari_than_to_latin_and_arabic():
    assert script_distance_by_name("Gujarati", "Devanagari") < script_distance_by_name("Gujarati", "Latin")
    assert script_distance_by_name("Gujarati", "Devanagari") < script_distance_by_name("Gujarati", "Arabic")


def test_thaana_is_nearer_to_arabic_than_to_latin_and_devanagari():
    assert script_distance_by_name("Thaa", "Deva") == pytest.approx(0.66)
    assert script_distance_by_name("Thaa", "Latn") == pytest.approx(0.45)
    assert script_distance_by_name("Thaa", "Arab") == pytest.approx(0.42)
    assert script_distance_by_name("Thaana", "Arabic") < script_distance_by_name("Thaana", "Latin")
    assert script_distance_by_name("Thaana", "Arabic") < script_distance_by_name("Thaana", "Devanagari")


@pytest.mark.parametrize("name", ["Berber", "Lao", "Sinhala", "Syriac", "Mongolian"])
def test_a_script_without_a_record_raises(name):
    with pytest.raises(KeyError):
        script_distance_by_name(name, "Latin")


def test_the_abugida_lies_between_the_alphabet_and_the_syllabary():
    # Unicode 16.0 core spec 6.1: "Abugidas represent a kind of blend of
    # syllabic and alphabetic characteristics in a writing system."
    # Only the type differs in the compared pairs: LTR, case-less, same
    # vowel marking, and no shared ancestor script on either side.
    def pair(a, b):
        features = {"directionality": "LTR", "has_case": False, "vowel_marking": "full", "ancestor_scripts": []}
        return script_distance({"name": a, "type": a, **features}, {"name": b, "type": b, **features})

    assert pair("alphabet", "abugida") < pair("alphabet", "syllabary")
    assert pair("syllabary", "abugida") < pair("syllabary", "alphabet")
    assert pair("alphabet", "abugida") == pytest.approx(pair("abugida", "alphabet"))


def test_the_type_distances_cite_the_unicode_ordering():
    assert "section 6.1" in DATA["type_distances_source"]
    assert "Abugidas represent a kind of blend of syllabic and alphabetic characteristics" in DATA["type_distances_source"]


NEW_FROM_UNICODE = {
    "Gonm": ("Masaram Gondi", "abugida", "LTR", "inherent", []),
    "Lepc": ("Lepcha", "abugida", "LTR", "inherent", ["Tibetan", "Brahmi"]),
    "Olck": ("Ol Chiki", "alphabet", "LTR", "full", []),
    "Mroo": ("Mro", "alphabet", "LTR", "full", []),
    "Toto": ("Toto", "alphabet", "LTR", "full", []),
    "Wcho": ("Wancho", "alphabet", "LTR", "full", []),
    "Tnsa": ("Tangsa", "alphabet", "LTR", "full", []),
    "Hmnp": ("Nyiakeng Puachue Hmong", "alphabet", "LTR", "full", []),
    "Pauc": ("Pau Cin Hau", "alphabet", "LTR", "full", []),
    "Rohg": ("Hanifi Rohingya", "alphabet", "RTL", "full", []),
    "Mand": ("Mandaic", "alphabet", "RTL", "full", []),
    "Vaii": ("Vai", "syllabary", "LTR", "full", []),
}


@pytest.mark.parametrize("code", sorted(NEW_FROM_UNICODE))
def test_a_record_from_a_unicode_section_holds_the_stated_features(code):
    name, type_, direction, vowels, ancestors = NEW_FROM_UNICODE[code]
    assert script_features(code) == {"name": name, "type": type_, "directionality": direction,
                                     "has_case": False, "vowel_marking": vowels,
                                     "unicode_block": name, "ancestor_scripts": ancestors}
    assert code not in NO_TYPOLOGY_RECORD
    assert "section " in RECORDS[code]["source"] and "«" in RECORDS[code]["source"]


@pytest.mark.parametrize("code, record", [("Latf", "Latn"), ("Latg", "Latn"), ("Kore", "Hang")])
def test_iana_composites_and_variants_read_one_record(code, record):
    # IANA: Latf "Latin (Fraktur variant)", Latg "Latin (Gaelic variant)",
    # Jpan "Japanese (alias for Han + Hiragana + Katakana)", Kore "Korean
    # (alias for Hangul + Han)".
    iana = json.loads((ROOT / "test" / "data" / "iana_script_descriptions.json").read_text(encoding="utf-8"))
    assert DATA["aliases"][code] == record
    assert code in iana and code not in RECORDS and code not in NO_TYPOLOGY_RECORD
    assert script_features(code) == script_features(record)
    assert script_distance_by_name(code, record) == 0.0


@pytest.mark.parametrize("code", ["Laoo", "Mong"])
def test_lao_and_mongolian_have_no_record_for_a_stated_reason(code):
    assert code in NO_TYPOLOGY_RECORD and code not in RECORDS
    with pytest.raises(KeyError):
        script_features(code)


SECTIONS_7_TO_17 = {
    "Copt": ("Coptic", "alphabet", "LTR", True, "full", "Coptic", ["Greek", "Phoenician"]),
    "Cprt": ("Cypriot syllabary", "syllabary", "RTL", False, "full", "Cypriot Syllabary", []),
    "Linb": ("Linear B", "syllabary", "LTR", False, "full", "Linear B Syllabary", []),
    "Runr": ("Runic", "alphabet", "LTR", False, "full", "Runic", []),
    "Armi": ("Imperial Aramaic", "abjad", "RTL", False, "none", "Imperial Aramaic", ["Phoenician"]),
    "Prti": ("Inscriptional Parthian", "abjad", "RTL", False, "none", "Inscriptional Parthian", ["Aramaic", "Phoenician"]),
    "Phli": ("Inscriptional Pahlavi", "abjad", "RTL", False, "none", "Inscriptional Pahlavi", ["Aramaic", "Phoenician"]),
    "Avst": ("Avestan", "alphabet", "RTL", False, "full", "Avestan", ["Aramaic", "Phoenician"]),
    "Xpeo": ("Old Persian", "alphabet", "LTR", False, "full", "Old Persian", []),
    "Egyp": ("Egyptian hieroglyphs", "mixed", "LTR", False, "none", "Egyptian Hieroglyphs", []),
    "Merc": ("Meroitic Cursive", "alphabet", "RTL", False, "inherent", "Meroitic Cursive", []),
    "Tagb": ("Tagbanwa", "abugida", "LTR", False, "inherent", "Tagbanwa", ["Brahmi"]),
    "Batk": ("Batak", "abugida", "LTR", False, "inherent", "Batak", ["Brahmi"]),
}

# Chapter file of each record's section number, in the saved Unicode 16.0 core specification.
CHAPTER_FILES = {
    "7": "unicode16_core_ch7_europe_I.md",
    "8": "unicode16_core_ch8_europe_II.md",
    "10": "unicode16_core_ch10_middle_east_II.md",
    "11": "unicode16_core_ch11_cuneiform_hieroglyphs.md",
    "17": "unicode16_core_ch17_southeast_asia_II.md",
}
STANDARDS = Path.home() / "Vault" / "TigreGotico" / "Papers" / "Reference" / "Standards"


@pytest.mark.parametrize("code", sorted(SECTIONS_7_TO_17))
def test_a_record_from_chapters_7_to_17_holds_the_stated_features(code):
    name, type_, direction, case, vowels, block, ancestors = SECTIONS_7_TO_17[code]
    assert script_features(code) == {"name": name, "type": type_, "directionality": direction,
                                     "has_case": case, "vowel_marking": vowels,
                                     "unicode_block": block, "ancestor_scripts": ancestors}
    assert code not in NO_TYPOLOGY_RECORD
    assert CASED[code] > 0 if case else CASED[code] == 0


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
@pytest.mark.parametrize("code", sorted(SECTIONS_7_TO_17))
def test_every_quote_of_a_new_record_is_verbatim_in_the_saved_chapter(code):
    source = RECORDS[code]["source"]
    chapter = re.search(r"section (\d+)\.", source).group(1)
    text = (STANDARDS / CHAPTER_FILES[chapter]).read_text(encoding="utf-8")
    quotes = re.findall(r"«(.*?)»", source)
    assert len(quotes) >= 3
    for quote in quotes:
        assert quote in text, quote


@pytest.mark.parametrize("code, missing", [
    ("Phnx", "vowel_marking"), ("Ugar", "vowel_marking"), ("Xsux", "vowel_marking"),
    ("Ital", "vowel_marking"), ("Goth", "directionality"), ("Brah", "directionality"),
    ("Takr", "directionality"), ("Sora", "directionality"), ("Bali", "directionality"),
    ("Java", "directionality"), ("Rjng", "directionality"), ("Sogd", "vowel_marking"),
])
def test_a_script_with_a_missing_feature_has_no_record(code, missing):
    # The section of each code states no value for the feature in `missing`.
    assert missing in RECORDS["Latn"]  # a feature that every record holds
    assert code in NO_TYPOLOGY_RECORD and code not in RECORDS


# The ancestor name that differs from the record name of the same script.
ANCESTOR_RECORD_NAME = {"Aramaic": "Imperial Aramaic"}


def test_an_ancestor_with_a_record_is_named_like_the_record():
    names = {record["name"] for record in RECORDS.values()}
    ancestors = {a for record in RECORDS.values() for a in record["ancestor_scripts"]}
    assert {ANCESTOR_RECORD_NAME.get(a, a) for a in ancestors} & names == {"Greek", "Imperial Aramaic", "Tibetan"}
    assert ancestors & names == {"Greek", "Tibetan"}


@pytest.mark.parametrize("child,parent,other", [
    ("Cyrl", "Grek", "Latn"),
    ("Copt", "Grek", "Latn"),
    ("Prti", "Armi", "Hebr"),
])
def test_a_script_is_nearer_to_its_ancestor_than_to_a_script_beside_it(child, parent, other):
    assert script_distance_by_name(child, parent) < script_distance_by_name(child, other)


def test_a_parent_has_full_ancestor_credit_and_sisters_keep_it():
    # Greek is listed by Cyrillic, so Greek counts it: ancestors {Greek, Phoenician}
    # on both sides, the term is 0 and the floor 0.05 stays.
    assert script_distance_by_name("Cyrl", "Grek") == pytest.approx(0.05)
    # Cyrillic {Greek, Phoenician} vs Latin {Etruscan, Greek, Phoenician}: 2 of 3 shared.
    assert script_distance_by_name("Cyrl", "Latn") == pytest.approx(0.25 / 3)
    # Deva and Beng list the same ancestors {Brahmi}: the term is 0 at the floor.
    assert script_distance_by_name("Deva", "Beng") == pytest.approx(0.05)
    # Imperial Aramaic is listed as "Aramaic" by Parthian.
    assert script_distance_by_name("Prti", "Armi") == pytest.approx(0.05)


def test_script_distance_is_symmetric_and_zero_on_itself():
    codes = sorted(RECORDS)
    for a, b in itertools.combinations(codes, 2):
        assert script_distance_by_name(a, b) == script_distance_by_name(b, a)
    for code in codes:
        assert script_distance_by_name(code, code) == 0.0
