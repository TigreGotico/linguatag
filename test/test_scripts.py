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
# This set can only shrink. Laoo, Mong and Jpan stay in it for a reason that is
# final, not for a lack of work (see `FINAL_EXCLUSIONS`). Of the other codes,
# the ones in `MISSING_FEATURE` have a section in Unicode chapters 7 to 21 that
# lacks a feature, and Seal has no section in any saved chapter (see
# `test_a_script_with_no_saved_section_has_no_record`).
NO_TYPOLOGY_RECORD = frozenset({
    "Bali", "Brah", "Cakm", "Cans", "Cham", "Goth", "Ital", "Java", "Jpan", "Kali",
    "Lana", "Laoo", "Lisu", "Mong", "Mtei", "Phnx", "Plrd", "Rjng", "Saur",
    "Seal", "Sgnw", "Sinh", "Sogd", "Sora", "Syrc", "Takr", "Tale", "Ugar", "Xsux",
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
# points has the derived property Cased.
@pytest.mark.parametrize("code", sorted(set(RECORDS) - {"Qaaa"}))
def test_has_case_agrees_with_the_unicode_cased_count(code):
    assert RECORDS[code]["has_case"] == (CASED[code] > 0)


@pytest.mark.parametrize("code,count", [("Geor", 173), ("Cher", 172)])
def test_georgian_and_cherokee_have_case(code, count):
    assert CASED[code] == count
    assert script_features(code)["has_case"] is True


@pytest.mark.parametrize("a,b,expected", [("Geor", "Latn", 0.25 / 3), ("Cher", "Latn", 0.45),
                                          ("Geor", "Grek", 0.05)])
def test_case_counts_in_the_distance_of_georgian_and_cherokee(a, b, expected):
    # Case weighs 0.05; Latn has case. Geor/Latn: ancestors {Greek, Phoenician} vs
    # {Etruscan, Greek, Phoenician} gives 0.25/3 with no case term.
    assert script_distance_by_name(a, b) == pytest.approx(expected)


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


@pytest.mark.parametrize("name", ["Berber", "Lao", "Sinhala", "Chakma", "Mongolian"])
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


# Chapter file of each record's section number, in the saved Unicode 16.0 core specification.
CHAPTER_FILES = {
    "7": "unicode16_core_ch7_europe_I.md",
    "8": "unicode16_core_ch8_europe_II.md",
    "9": "unicode16_core_ch9_middle_east_I.md",
    "10": "unicode16_core_ch10_middle_east_II.md",
    "11": "unicode16_core_ch11_cuneiform_hieroglyphs.md",
    "13": "unicode16_core_ch13_south_central_asia_II.md",
    "16": "unicode16_core_ch16_southeast_asia.md",
    "17": "unicode16_core_ch17_southeast_asia_II.md",
    "18": "unicode16_core_ch18_east_asia.md",
    "19": "unicode16_core_ch19_africa.md",
    "20": "unicode16_core_ch20_americas.md",
    "21": "unicode16_core_ch21_notational_systems.md",
}
STANDARDS = Path.home() / "Vault" / "TigreGotico" / "Papers" / "Reference" / "Standards"


# Laoo, Mong and Jpan have no record and never get one. Each reason is a
# fact of the source, so no further section can change it.
FINAL_EXCLUSIONS = {
    "Laoo": "Unicode 16.0 section 16.2.1 gives Lao no writing direction and no type",
    "Mong": "Unicode 16.0 section 13.5.1 says Mongolian is written vertically, which LTR and RTL cannot hold",
    "Jpan": "IANA calls Jpan a composite of Han, Hiragana and Katakana, and no record describes that",
}


@pytest.mark.parametrize("code", sorted(FINAL_EXCLUSIONS))
def test_lao_mongolian_and_japanese_have_no_record_and_the_exclusion_is_final(code):
    assert code in NO_TYPOLOGY_RECORD and code not in RECORDS and code not in DATA["aliases"]
    with pytest.raises(KeyError):
        script_features(code)


def test_the_final_exclusions_are_the_only_codes_with_a_reason_that_no_section_can_change():
    assert set(FINAL_EXCLUSIONS) == {"Laoo", "Mong", "Jpan"}
    assert set(FINAL_EXCLUSIONS) <= NO_TYPOLOGY_RECORD


def test_the_iana_description_of_jpan_is_a_composite():
    iana = json.loads((ROOT / "test" / "data" / "iana_script_descriptions.json").read_text(encoding="utf-8"))
    assert iana["Jpan"] == ["Japanese (alias for Han + Hiragana + Katakana)"]


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
def test_the_saved_mongolian_section_says_vertical_writing():
    text = (STANDARDS / CHAPTER_FILES["13"]).read_text(encoding="utf-8")
    assert "written vertically from top to bottom in columns running from left to right" in text


SECTIONS_7_TO_20 = {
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
    "Osge": ("Osage", "alphabet", "LTR", True, "full", "Osage", ["Latin", "Etruscan", "Greek", "Phoenician"]),
}

@pytest.mark.parametrize("code", sorted(SECTIONS_7_TO_20))
def test_a_record_from_chapters_7_to_20_holds_the_stated_features(code):
    name, type_, direction, case, vowels, block, ancestors = SECTIONS_7_TO_20[code]
    assert script_features(code) == {"name": name, "type": type_, "directionality": direction,
                                     "has_case": case, "vowel_marking": vowels,
                                     "unicode_block": block, "ancestor_scripts": ancestors}
    assert code not in NO_TYPOLOGY_RECORD
    assert CASED[code] > 0 if case else CASED[code] == 0


# Records of Unicode 16.0 core specification chapters 9 to 19 that no earlier
# record cites: name, type, directionality, vowel marking, unicode block, ancestors.
SECTIONS_9_TO_19 = {
    "Talu": ("New Tai Lue", "abugida", "LTR", "inherent", "New Tai Lue", ["Tai Tham", "Mon"]),
    "Tavt": ("Tai Viet", "alphabet", "LTR", "full", "Tai Viet", []),
    "Yiii": ("Yi", "syllabary", "LTR", "full", "Yi Syllables", ["Traditional Yi"]),
    "Bopo": ("Bopomofo", "mixed", "LTR", "full", "Bopomofo", []),
    "Nkoo": ("N’Ko", "alphabet", "RTL", "full", "NKo", []),
    "Bamu": ("Bamum", "syllabary", "LTR", "full", "Bamum", []),
}
# The sections that each record cites, in order of first mention.
SECTIONS_9_TO_19_CITED = {"Talu": ["16.6.1"], "Tavt": ["16.8.1"],
                          "Yiii": ["18.7.1"], "Bopo": ["18.3.1"], "Nkoo": ["19.4.1"], "Bamu": ["19.6.1"]}


@pytest.mark.parametrize("code", sorted(SECTIONS_9_TO_19))
def test_a_record_from_chapters_9_to_19_holds_the_stated_features(code):
    name, type_, direction, vowels, block, ancestors = SECTIONS_9_TO_19[code]
    assert script_features(code) == {"name": name, "type": type_, "directionality": direction,
                                     "has_case": False, "vowel_marking": vowels,
                                     "unicode_block": block, "ancestor_scripts": ancestors}
    assert code not in NO_TYPOLOGY_RECORD
    assert CASED[code] == 0
    assert script_features(name) == script_features(code)


@pytest.mark.parametrize("code", sorted(SECTIONS_9_TO_19))
def test_a_record_from_chapters_9_to_19_cites_its_sections(code):
    cited = re.findall(r"section (\d+\.\d+\.\d+)", RECORDS[code]["source"])
    assert list(dict.fromkeys(cited)) == SECTIONS_9_TO_19_CITED[code]


@pytest.mark.parametrize("code", ["Talu", "Yiii", "Bopo", "Nkoo", "Tavt", "Osge"])
def test_each_inference_of_a_record_is_stated(code):
    # A feature that no quote gives outright is marked in the source.
    source = RECORDS[code]["source"]
    assert "inference" in source or "none, because" in source


def test_syriac_has_no_record_because_its_type_is_not_stated():
    # Section 9.3.1 says «the letters of the alphabet» and states no type. The chapter 9
    # introduction says Syriac is «normally written with vocalization», so a partial
    # vowel marking by analogy to Arabic contradicts the source.
    assert "Syrc" in NO_TYPOLOGY_RECORD and "Syrc" not in RECORDS
    # For a later record, the ancestor sentences are section 9.5.1 («from a cursivized
    # form of the Aramaic script (as did the Syriac script)») and section 10.3.1
    # («Phoenician alphabet is a forerunner of the ... Syriac scripts»).


def test_new_tai_lue_ends_its_chain_at_mon():
    # Section 16.6.1 gives New Tai Lue from Lanna (Tai Tham) and Lanna from Mon, and no more.
    assert script_features("Talu")["ancestor_scripts"] == ["Tai Tham", "Mon"]
    assert "does not say that Mon descends from Brahmi" in RECORDS["Talu"]["source"]


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
@pytest.mark.parametrize("code", sorted(SECTIONS_7_TO_20) + sorted(SECTIONS_9_TO_19))
def test_every_quote_of_a_new_record_is_verbatim_in_the_saved_chapter(code):
    # A quote belongs to the chapter of the section number that precedes it.
    source = RECORDS[code]["source"]
    chapter, quotes = None, 0
    for part in re.finditer(r"section (\d+)\.\d+|«(.*?)»", source):
        if part.group(1):
            chapter = part.group(1)
            continue
        quotes += 1
        text = (STANDARDS / CHAPTER_FILES[chapter]).read_text(encoding="utf-8")
        assert part.group(2) in text, part.group(2)
    assert quotes >= 3


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
@pytest.mark.parametrize("code", ["Geor", "Cher"])
def test_every_quote_of_the_georgian_and_cherokee_case_statement_is_verbatim(code):
    source = RECORDS[code]["source"]
    chapter, quotes = None, 0
    for part in re.finditer(r"section (\d+)\.\d+|«(.*?)»", source):
        if part.group(1):
            chapter = part.group(1)
            continue
        quotes += 1
        assert part.group(2) in (STANDARDS / CHAPTER_FILES[chapter]).read_text(encoding="utf-8"), part.group(2)
    assert quotes == (4 if code == "Geor" else 3)


# Codes whose section in a saved chapter lacks a feature, with the chapter file
# key, the heading of the section and the features it does not state.
MISSING_FEATURE = {
    "Syrc": ("9", "#9.3.1 Syriac", ["type"]),
    "Sinh": ("13", "#13.2.1 Sinhala", ["directionality"]),
    "Mtei": ("13", "#13.7.1 Meetei Mayek", ["directionality"]),
    "Cakm": ("13", "#13.13.1 Chakma", ["directionality"]),
    "Saur": ("13", "#13.15.1 Saurashtra", ["directionality"]),
    "Tale": ("16", "#16.5.1 Tai Le", ["directionality", "type"]),
    "Lana": ("16", "#16.7.1 Tai Tham", ["directionality"]),
    "Kali": ("16", "#16.9.1 Kayah Li", ["directionality"]),
    "Cham": ("16", "#16.10.1 Cham", ["directionality"]),
    "Lisu": ("18", "#18.9.1 Lisu", ["directionality"]),
    "Plrd": ("18", "#18.10.1 Miao", ["type"]),
    "Cans": ("20", "# 20.2.1 Unified Canadian Aboriginal Syllabics", ["directionality"]),
    "Sgnw": ("21", "# 21.7.1 Sutton SignWriting", ["directionality"]),
}
FEATURE_WORDS = {
    "directionality": r"(left|right)[ -]to[ -](left|right)|top[ -]to[ -]bottom|directionality",
    "type": r"\b(abugida|syllabary|abjad)\b|(?<!letters of the )\balphabet\b",
}


@pytest.mark.parametrize("code", sorted(MISSING_FEATURE))
def test_a_script_whose_section_lacks_a_feature_has_no_record(code):
    assert code in NO_TYPOLOGY_RECORD and code not in RECORDS
    with pytest.raises(KeyError):
        script_features(code)


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
@pytest.mark.parametrize("code", sorted(MISSING_FEATURE))
def test_the_saved_section_of_each_of_those_scripts_lacks_the_feature(code):
    chapter, heading, missing = MISSING_FEATURE[code]
    lines = (STANDARDS / CHAPTER_FILES[chapter]).read_text(encoding="utf-8").split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip().startswith(heading))
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\s*#\s*\d+\.\d+", lines[i])), len(lines))
    section = "\n".join(lines[start:end])
    assert len(section) > 1500
    for feature in missing:
        assert not re.search(FEATURE_WORDS[feature], section, re.I), (code, feature)


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
def test_the_saved_sections_that_state_a_direction_match_the_words_of_the_check():
    # Control for the check above: the same words find the direction in a section that states one.
    lines = (STANDARDS / CHAPTER_FILES["18"]).read_text(encoding="utf-8").split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip().startswith("#18.7.1 Yi"))
    end = next(i for i in range(start + 1, len(lines)) if re.match(r"\s*#\d+\.\d+", lines[i]))
    assert re.search(FEATURE_WORDS["directionality"], "\n".join(lines[start:end]), re.I)


def test_a_script_with_no_saved_section_has_no_record():
    assert "Seal" in NO_TYPOLOGY_RECORD and "Seal" not in RECORDS


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
def test_no_saved_chapter_has_a_section_heading_for_seal_and_chapters_20_to_24_do_not_name_it():
    # Chapter 14 names a seal script of Phags-pa, which is another script.
    for path in STANDARDS.glob("unicode16_core_ch*.md"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*#\s*\d+\.\d+.*\bSeal\b", text, re.M), path.name
        if re.search(r"_ch2[0-4]_", path.name):
            assert not re.search(r"seal script|small seal|large seal", text, re.I), path.name


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
def test_the_saved_sutton_signwriting_section_states_a_featural_system_and_no_direction():
    text = (STANDARDS / CHAPTER_FILES["21"]).read_text(encoding="utf-8")
    assert "Sutton SignWriting is a featural writing system" in text
    assert "arranged in two-dimensional layout" in text
    assert set(DATA["scripts"][c]["directionality"] for c in RECORDS) == {"LTR", "RTL"}


@pytest.mark.skipif(not STANDARDS.is_dir(), reason="the saved Unicode chapters are not on this machine")
def test_the_saved_osage_names_list_has_vowel_letters():
    # The vowel_marking of the Osage record rests on these letter names.
    names = (STANDARDS / "unicode16_NamesList.txt").read_text(encoding="utf-8")
    for vowel in ("A", "E", "I", "O", "U"):
        assert f"OSAGE CAPITAL LETTER {vowel}\n" in names, vowel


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
    assert {ANCESTOR_RECORD_NAME.get(a, a) for a in ancestors} & names == {"Greek", "Imperial Aramaic", "Latin", "Tibetan"}
    assert ancestors & names == {"Greek", "Latin", "Tibetan"}


def test_a_record_lists_the_whole_chain_of_each_ancestor_that_has_a_record():
    by_name = {record["name"]: record for record in RECORDS.values()}
    checked = 0
    for code, record in RECORDS.items():
        for ancestor in record["ancestor_scripts"]:
            parent = by_name.get(ANCESTOR_RECORD_NAME.get(ancestor, ancestor))
            if parent is None:
                continue
            checked += 1
            missing = [a for a in parent["ancestor_scripts"] if a not in record["ancestor_scripts"]]
            assert not missing, (code, ancestor, missing)
    assert checked == 13


def test_osage_is_as_near_to_latin_as_a_direct_child_and_nearer_than_to_greek():
    assert script_distance_by_name("Osge", "Latn") == pytest.approx(0.05)
    assert script_distance_by_name("Osge", "Latn") < script_distance_by_name("Osge", "Grek")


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
