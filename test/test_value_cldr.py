"""Value tests whose expected values do not come from linguatag's data files.

Likely subtags: CLDR 49, common/supplemental/likelySubtags.xml (tag release-49).
Script distance: the weights of the ``script_distance`` docstring and the rows of
``linguatag/data/scripts.json``, summed by hand in each comment.
Lects: the ``refs`` text of ``linguatag/data/lects.json`` and ISO 3166-2.
"""
import pytest

from linguatag import (LECT_MODES, lang_distance, lect_places, maximize,
                       script_distance, script_distance_by_name, script_features)

# UTS #35 4.3 "Add Likely Subtags": try lang_script_region, lang_region,
# lang_script, then lang; fields the tag has are kept. CLDR 49 has no
# `from=` key for any tag with a region below, so each row uses the key shown.
MAXIMIZE = [
    # from="pt" to="pt_Latn_BR": script Latn from the row, region PT kept
    ("pt-PT", "pt-Latn-PT"),
    ("pt-BR", "pt-Latn-BR"),   # from="pt" to="pt_Latn_BR"
    ("es-CO", "es-Latn-CO"),   # from="es" to="es_Latn_ES": script Latn, region CO kept
    ("fr-FR", "fr-Latn-FR"),   # from="fr" to="fr_Latn_FR"
    ("it-IT", "it-Latn-IT"),   # from="it" to="it_Latn_IT"
    ("de-DE", "de-Latn-DE"),   # from="de" to="de_Latn_DE"
    ("nl-NL", "nl-Latn-NL"),   # from="nl" to="nl_Latn_NL"
    ("da-DK", "da-Latn-DK"),   # from="da" to="da_Latn_DK"
    ("kab", "kab-Latn-DZ"),    # from="kab" to="kab_Latn_DZ"
    ("hi-IN", "hi-Deva-IN"),   # from="hi" to="hi_Deva_IN"
    ("bn-IN", "bn-Beng-IN"),   # from="bn" to="bn_Beng_BD": script Beng, region IN kept
    ("mwr", "mwr-Deva-IN"),    # from="mwr" to="mwr_Deva_IN"
    ("pt", "pt-Latn-BR"),      # from="pt" to="pt_Latn_BR"
    ("es", "es-Latn-ES"),      # from="es" to="es_Latn_ES"
    ("fr", "fr-Latn-FR"),      # from="fr" to="fr_Latn_FR"
    ("it", "it-Latn-IT"),      # from="it" to="it_Latn_IT"
    ("de", "de-Latn-DE"),      # from="de" to="de_Latn_DE"
    ("nl", "nl-Latn-NL"),      # from="nl" to="nl_Latn_NL"
    ("da", "da-Latn-DK"),      # from="da" to="da_Latn_DK"
    ("hi", "hi-Deva-IN"),      # from="hi" to="hi_Deva_IN"
    ("bn", "bn-Beng-BD"),      # from="bn" to="bn_Beng_BD"
]


@pytest.mark.parametrize("tag,expected", MAXIMIZE)
def test_maximize_matches_cldr_49(tag, expected):
    assert str(maximize(tag)) == expected


# script_distance = 0.40 type + 0.15 direction + 0.15 vowel + 0.05 case
# + 0.25 (1 - Jaccard of ancestor scripts); the type distance is from the
# type_distances rows, the vowel distance is the order full 0, partial 1,
# inherent 2, none 3 over 3.
SCRIPT_PAIRS = [
    # types 0, direction 0, vowel 0, case 0; ancestors {Etruscan,Greek,Phoenician}
    # vs {Phoenician}: Jaccard 1/3; 0.25 * 2/3
    ("Latin", "Greek", 0.25 * 2 / 3),
    # alphabet/abjad 0.3 -> 0.12; RTL 0.15; full/partial 1/3 -> 0.05; case 0.05;
    # ancestors share only Phoenician of 5: 0.25 * 4/5 = 0.20; sum 0.57
    ("Latin", "Arabic", 0.57),
    # alphabet/logographic 0.9 -> 0.36; direction 0; full/none 1 -> 0.15; case 0.05;
    # Hanzi has no ancestors: 0.25; sum 0.81
    ("Latin", "Hanzi", 0.81),
    # same type, direction, vowel, case; ancestors share 2 of 3: 0.25 * 1/3
    ("Arabic", "Hebrew", 0.25 / 3),
    # abjad/abugida 0.4 -> 0.16; RTL 0.15; partial/inherent 1/3 -> 0.05; case 0;
    # no shared ancestor 0.25; sum 0.61
    ("Arabic", "Devanagari", 0.61),
    # featural/syllabary 0.5 -> 0.20; direction 0; vowel full/full 0; case 0;
    # both have no ancestors: 0.25; sum 0.45
    ("Hangul", "Kana", 0.45),
    # same features, same ancestors: 0
    ("Devanagari", "Bengali", 0.0),
]


@pytest.mark.parametrize("a,b,expected", SCRIPT_PAIRS)
def test_script_distance_follows_the_documented_weights(a, b, expected):
    assert script_distance_by_name(a, b) == pytest.approx(expected, abs=1e-9)
    assert script_distance_by_name(b, a) == pytest.approx(expected, abs=1e-9)
    assert script_distance(script_features(a), script_features(b)) == pytest.approx(expected, abs=1e-9)


def test_script_features_of_arabic_follow_the_typology_rows():
    assert script_features("Arabic") == {
        "name": "Arabic", "type": "abjad", "directionality": "RTL",
        "has_case": False, "vowel_marking": "partial", "unicode_block": "Arabic",
        "ancestor_scripts": ["Nabataean", "Aramaic", "Phoenician"]}


def test_unknown_script_raises_key_error():
    with pytest.raises(KeyError):
        script_features("Klingon")
    with pytest.raises(KeyError):
        script_distance_by_name("Latin", "Klingon")


# docs/reference.md and docs/dialects.md: print(LECT_MODES) -> ('dialect', 'standard')
def test_lect_modes_are_the_documented_tuple():
    assert LECT_MODES == ("dialect", "standard")


@pytest.mark.parametrize("mode", ["dialect", "standard"])
def test_each_lect_mode_is_accepted(mode):
    assert lang_distance("an-x-cheso", "an", lects=mode) in (4, 1)


def test_unknown_lect_mode_raises_value_error():
    with pytest.raises(ValueError, match="lects must be one of"):
        lang_distance("pt", "pt", lects="nearest")


# regions are ISO 3166-2 codes (CO-ARA Arauca, CO-CAS Casanare, CO-CHO Choco,
# CO-ANT Antioquia, CO-CAL Caldas, AR-J San Juan, AR-M Mendoza, AR-D San Luis);
# each place and page is the text of the lect's `refs` in lects.json.
MG = "Montes Giraldo 1982"
LECT_PLACES = [
    ("es-CO-x-llanero", ["CO-ARA", "CO-CAS"], [], ["Arauca"],
     {"CO-ARA": [f"{MG}: 44, 46"], "CO-CAS": [f"{MG}: 44, 46"], "Arauca": [f"{MG}: 46"]}),
    ("es-CO-x-pacifico", ["CO-CHO"], [], ["Buenaventura", "Tumaco"],
     {"CO-CHO": [f"{MG}: 44, 45"], "Buenaventura": [f"{MG}: 44"], "Tumaco": [f"{MG}: 44"]}),
    ("es-CO-x-paisa", ["CO-ANT", "CO-CAL"], [], [],
     {"CO-ANT": [f"{MG}: 48"], "CO-CAL": [f"{MG}: 48"]}),
    ("es-CL-x-chilote", [], ["Chiloé"], [],
     {"Chiloé": ["Aleza-Izquierdo 2024: PDF p. 106"]}),
    ("es-AR-x-cuyo", ["AR-J", "AR-M", "AR-D"], [], [],
     {"AR-J": ["Toranzos 2021: 949"], "AR-M": ["Toranzos 2021: 949"], "AR-D": ["Toranzos 2021: 949"]}),
]


@pytest.mark.parametrize("tag,regions,islands,cities,refs", LECT_PLACES)
def test_lect_places_match_the_cited_places(tag, regions, islands, cities, refs):
    places = lect_places(tag)
    assert places["regions"] == regions
    assert places["islands"] == islands
    assert places["cities"] == cities
    assert places["refs"] == refs
