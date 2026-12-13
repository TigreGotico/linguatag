"""Scoring the private-use subtag of a dialect."""
import json
from pathlib import Path

import pytest

import linguatag._bcp47
import linguatag._lects as lects
from linguatag import (DEFAULT_MAX_LANGUAGE_DISTANCE, LECT_MODES, closest_lang,
                       lang_distance, lect_steps, lookup_tags)

PARENTS = lects._parents()

# In the orthography2ipa specs, ars-SA-x-qassim and ars-SA-x-shamali have the
# parent ars-SA (Najdi); ars-SA, ayn-YE and afb have the parent ar-x-peninsul;
# afb-SA-x-sharqiya has the parent afb; every an-x-* lect has the parent an.
QASSIM = "ars-SA-x-qassim"


@pytest.mark.parametrize("other,steps", [
    ("ars-SA", 1), ("ars-SA-x-shamali", 2), ("ar-x-peninsul", 2),
    ("ayn-YE", 3), ("afb-SA-x-sharqiya", 4), (QASSIM, 0)])
def test_steps_follow_the_dialect_tree(other, steps):
    assert lect_steps(QASSIM, other) == steps
    assert lect_steps(other, QASSIM) == steps


def test_a_lect_the_tree_does_not_hold_sits_under_its_language():
    assert lect_steps("an-x-zzz", "an") == 1
    assert lect_steps("an-x-zzz", "an-x-cheso") == 2


def test_by_default_a_private_use_subtag_adds_nothing():
    assert lang_distance("an-x-cheso", "an-x-ansotano") == 0
    assert lang_distance("an-x-cheso", "an") == 0
    # No CLDR 49 languageMatch rule names `an`: `* ⇒ *` gives 80, and an-ES
    # and es-ES share script and region.
    assert lang_distance("an-x-cheso", "es") == lang_distance("an", "es") == 80


def test_dialect_mode_takes_the_nearest_dialect_before_the_standard():
    assert closest_lang("an-x-cheso", ["an", "an-x-ansotano"], lects="dialect") == "an-x-ansotano"
    assert closest_lang(QASSIM, ["ars-SA", "ars-SA-x-shamali"], lects="dialect") \
        == "ars-SA-x-shamali"


def test_standard_mode_takes_the_standard_before_any_dialect():
    assert closest_lang("an-x-cheso", ["an-x-ansotano", "an"], lects="standard") == "an"
    assert closest_lang(QASSIM, ["ars-SA-x-shamali", "ars-SA"], lects="standard") == "ars-SA"


@pytest.mark.parametrize("mode", LECT_MODES)
def test_the_exact_tag_wins_in_both_modes(mode):
    assert closest_lang("an-x-cheso", ["an", "an-x-ansotano", "an-x-cheso"], lects=mode) == "an-x-cheso"
    assert closest_lang("an", ["an-x-cheso", "an"], lects=mode) == "an"


@pytest.mark.parametrize("mode,scores", [
    ("dialect", {"an-x-ansotano": 2, "an": 4}),
    ("standard", {"an-x-ansotano": 3, "an": 1})])
def test_the_scores_are_the_documented_steps(mode, scores):
    for candidate, score in scores.items():
        assert lang_distance("an-x-cheso", candidate, lects=mode) == score


def test_a_region_still_outweighs_a_dialect():
    # es-ES-x-andalusi-e has the parent es-ES; es-419 is another region
    assert closest_lang("es-ES-x-andalusi-e", ["es-419", "es-ES-x-andalusi-w"],
                        lects="standard") == "es-ES-x-andalusi-w"


TAGS = sorted(tag for tag in PARENTS if "-x-" in tag) + ["en", "pt-BR", "es-419", "ar", "arz", "eu", "an"]


@pytest.mark.parametrize("mode", LECT_MODES)
def test_a_lect_score_never_crosses_the_default_threshold(mode):
    for a in TAGS:
        for b in TAGS:
            plain, scored = lang_distance(a, b), lang_distance(a, b, lects=mode)
            assert (plain <= DEFAULT_MAX_LANGUAGE_DISTANCE) == \
                (scored <= DEFAULT_MAX_LANGUAGE_DISTANCE), (a, b)


@pytest.mark.parametrize("mode", LECT_MODES)
@pytest.mark.parametrize("max_distance", [0, 3, 5])
def test_a_lect_score_never_decides_a_match(mode, max_distance):
    for a in TAGS:
        found = closest_lang(a, TAGS, max_distance=max_distance, lects=mode)
        plain = closest_lang(a, TAGS, max_distance=max_distance)
        assert (found is None) == (plain is None), a
        if found is not None:
            assert lang_distance(a, found) <= max_distance, (a, found)


def test_a_lect_score_keeps_a_near_candidate_under_a_tight_limit():
    # es-419 is a regional difference (5); a lect score on top would exceed 5
    assert closest_lang("es-ES-x-andalusi-e", ["es-419"], max_distance=5,
                        lects="dialect") == "es-419"


def test_an_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        lang_distance("an-x-cheso", "an", lects="nearest")


def test_the_table_reaches_every_lect_ancestor_it_names():
    parents = PARENTS
    assert sum("-x-" in code for code in parents) >= 180
    assert DEFAULT_MAX_LANGUAGE_DISTANCE == 10


def test_every_subtag_in_the_table_is_one_to_eight_alphanumerics():
    # BCP 47 section 2.1: a subtag is 1 to 8 alphanumeric characters
    codes = set(PARENTS) | set(PARENTS.values())
    malformed = sorted(code for code in codes
                       if not all(1 <= len(subtag) <= 8 and subtag.isascii()
                                  and subtag.isalnum()
                                  for subtag in code.split("-")))
    assert malformed == []


@pytest.mark.parametrize("lect", ["ar-SA-x-najd", "ar-x-gulf", "ar-SA-x-rijal-alma"])
def test_a_four_letter_private_use_subtag_is_not_a_script(lect):
    assert lang_distance(lect, "arb") <= 5 and lang_distance(lect, "ar") <= 5
    assert closest_lang(lect, ["arb"]) == "arb"


@pytest.mark.parametrize("tag", ["apc-x-test", "arz-x-cair"])
def test_a_four_letter_private_use_subtag_keeps_the_arabic_cap(tag):
    assert lang_distance(tag, "arb") == lang_distance(tag.split("-x-")[0], "arb") == 5


@pytest.mark.parametrize("spelling", ["arb", "ar-001", "arb-x-zzz", "ar-x-zzz"])
def test_every_msa_spelling_is_measured_as_bare_ar(spelling):
    for candidate in ["ar-EG", "ar-MA", "ar-SA", "arz", "ar-001", "arb"]:
        assert lang_distance(spelling, candidate) == lang_distance("ar", candidate), candidate


def test_msa_with_a_private_use_subtag_prefers_msa_to_egypt():
    assert closest_lang("arb-x-zzz", ["ar-EG", "ar"]) == "ar"
    assert closest_lang("arb", ["ar-EG", "ar"]) == "ar"


ARABIC_CATALOGUE = ["ar-EG", "ar-x-maghrebi", "ar-x-mashriqi", "arb"]


def test_standard_mode_picks_msa_over_the_arabic_clades():
    assert closest_lang("arb-x-zzz", ARABIC_CATALOGUE, lects="standard") == "arb"


@pytest.mark.parametrize("catalogue", [ARABIC_CATALOGUE, ARABIC_CATALOGUE[::-1]])
def test_default_mode_ties_msa_and_the_clades_on_the_first_candidate(catalogue):
    tied = [tag for tag in catalogue if lang_distance("arb-x-zzz", tag) == 0]
    assert tied == [tag for tag in catalogue if tag != "ar-EG"]
    assert closest_lang("arb-x-zzz", catalogue) == tied[0]


def test_a_lect_meets_its_language_through_a_genealogy_node_above_it():
    # ar-IQ-x-qeltu > ayp (North Mesopotamian Arabic) > ar-x-mashriqi
    assert lect_steps("ar-IQ-x-qeltu", "ar-x-mashriqi") == 2
    assert lect_steps("ar-TR-x-kinderib", "ar-x-mashriqi") == 2


@pytest.mark.parametrize("tag, candidates, expected", [
    ("pt-BR-x-sp-foo", ["pt", "pt-BR", "pt-BR-x-sp", "pt-PT"], "pt-BR-x-sp"),
    ("eu-x-zuberera-foo", ["eu", "eu-x-zuberera"], "eu-x-zuberera"),
])
def test_an_unknown_subtag_after_a_lect_reads_the_lect(tag, candidates, expected):
    assert closest_lang(tag, candidates, lects="standard") == expected
    assert closest_lang(tag, candidates, lects="dialect") == expected


@pytest.mark.parametrize("tag, expected", [
    ("pt-PT-x-lisboa-foo", ["pt-PT-x-lisboa-foo", "pt-PT-x-lisboa", "pt-PT", "pt"]),
    ("pt_br", ["pt-BR", "pt"]),
    ("zh-Hant-TW", ["zh-Hant-TW", "zh-Hant", "zh"]),
    ("eu", ["eu"]),
    ("en-US-u-ca-gregory", ["en-US-u-ca-gregory", "en-US-u-ca", "en-US", "en"]),
    ("x-foo", ["x-foo"]),
    ("pt--BR", ["pt--BR", "pt"]),
    ("en-a-bbb-x-a-ccc", ["en-a-bbb-x-a-ccc", "en-a-bbb", "en"]),
])
def test_lookup_tags_drops_one_subtag_at_a_time(tag, expected):
    assert lookup_tags(tag) == expected


def test_an_extension_before_the_lect_keeps_the_lect():
    assert closest_lang("pt-PT-u-ca-gregory-x-porto", ["pt-PT", "pt-PT-x-porto"], lects="dialect") == "pt-PT-x-porto"


@pytest.mark.parametrize("mode", ["standard", "dialect"])
@pytest.mark.parametrize("tag, expected", [
    ("eu-FR-x-zuberera", "eu-x-zuberera"), ("eu-FR-x-zuberera-foo", "eu-x-zuberera"),
    ("pt-BR-x-sp-foo", "pt-BR-x-sp"),
])
def test_a_region_before_a_lect_keeps_the_lect(tag, expected, mode):
    supported = ["eu", "eu-x-bizkaiera", "eu-x-zuberera", "pt", "pt-BR", "pt-BR-x-sp"]
    assert closest_lang(tag, supported, lects=mode) == expected


@pytest.mark.parametrize("tag, expected", [("en-x-foo", "en-GB"), ("pt-x-foo", "pt-PT"), ("de-x-foo", "de-DE")])
def test_an_unknown_private_use_subtag_picks_the_standard(tag, expected):
    supported = ["en-GB", "en-GB-x-scotland", "pt-PT", "pt-PT-x-acores", "de-DE", "de-x-alemanni"]
    assert closest_lang(tag, supported, lects="dialect") == expected


@pytest.mark.parametrize("mode", ["standard", "dialect"])
@pytest.mark.parametrize("tag, expected", [
    ("ast-PT-x-cantabri", "ast-x-cantabri"), ("ast-PT-x-leon-foo", "ast-x-leon"),
])
def test_a_named_lect_outweighs_a_region_it_is_not_held_with(tag, expected, mode):
    from linguatag._lects import _parents
    supported = sorted({t for t in [*_parents(), *_parents().values()] if t.lower().startswith("ast")})
    from linguatag._lects import private_use
    assert private_use(closest_lang(tag, supported, lects=mode)) == private_use(expected)


def test_lect_places_gives_each_place_its_work():
    places = linguatag.lect_places("pt_BR-x-sul")
    assert places["regions"] == ["BR-RS"]
    assert places["cities"] == ["Porto Alegre"]
    assert places["refs"]["BR-RS"] == ["Nascentes 1955: 218"]
    assert places["works"]["Nascentes 1955"].startswith("Nascentes, Antenor. 1955.")


def test_lect_places_is_none_for_a_tag_that_is_not_a_lect():
    assert linguatag.lect_places("pt-BR") is None
    assert linguatag.lect_places("pt-PT-x-medieval")["regions"] == []


@pytest.mark.parametrize("bare,regioned,lect", [
    ("pt", "pt-PT", "pt-PT-x-porto"),
    ("es", "es-ES", "es-ES-x-andaluz")])
def test_a_bare_tag_uses_its_default_region_for_lects(bare, regioned, lect):
    assert lect_steps(lect, regioned) is not None
    assert lect_steps(lect, bare) == lect_steps(lect, regioned)
    assert lect_steps(bare, lect) == lect_steps(regioned, lect)
    assert (lang_distance(bare, lect, "dialect")
            == lang_distance(regioned, lect, "dialect"))
    assert (lang_distance(bare, lect, "standard")
            == lang_distance(regioned, lect, "standard"))


def test_a_bare_tag_gives_the_same_lect_places():
    assert linguatag.lect_places("pt-x-porto") == linguatag.lect_places("pt-PT-x-porto")
    assert linguatag.lect_places("pt-x-porto") is not None


def test_a_bare_pt_porto_is_three_dialect_steps_away():
    assert lang_distance("pt", "pt-PT-x-porto", "dialect") == 3


def test_a_bare_tag_with_no_lects_in_its_default_region_is_unchanged():
    assert lect_steps("fr-x-zzz", "fr") == 1
    assert lang_distance("fr", "pt-PT-x-porto", "dialect") == 84


def test_mirandese_lects_name_their_places_with_their_works():
    sendim = linguatag.lect_places("mwl-x-sendim")
    assert sendim["cities"] == ["Sendim"]
    assert sendim["refs"]["Sendim"] == [
        "Leite de Vasconcellos 1900: PDF p. 196 «sendinês, ou mirandês meridional (Sendim).»"]
    assert sendim["works"]["Leite de Vasconcellos 1900"].startswith("Leite de Vasconcellos, José. 1900.")
    ifanes = linguatag.lect_places("mwl-x-ifanes")
    assert ifanes["cities"] == ["Ifanes"]
    ref = ifanes["refs"]["Ifanes"][0]
    assert "Infainç" in ref
    assert "Leite de Vasconcellos 1900: 86 (PDF p. 110) «A pronúncia mirandesa é Infanheç e Eifanheç»" in ref
    assert "PDF p. 196 «mirandês septentrional, ou raiano (S. Martinho, etc.)»" in ref
    assert "sendim.net/gramatica" in ifanes["works"]["Gramática mirandesa"]
