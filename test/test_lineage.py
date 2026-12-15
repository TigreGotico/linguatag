"""Genealogy, place and period functions.

Each expected value comes from the cited data and the formula in the docstring
of the function, worked out by hand.
"""
import html
import json
import math
import re
from pathlib import Path

import pytest

import linguatag
from linguatag._bcp47 import _raw_data
from linguatag._lineage import _key
from linguatag import (ancestors, ancestry_similarity, catalog_ids, family, family_path,
                       geographic_distance, parent, script_distance_by_name,
                       temporal_distance)


@pytest.mark.parametrize("a, b, expected", [
    # pt-PT and pt-BR share pt-PT-x-medieval (9 branch points from the root); Indo-European has
    # height 12: 0.75 ** (12 - 9) = 0.421875.
    ("pt-PT", "pt-BR", 0.421875),
    # gl-ES and pt-PT share roa-x-galaico-pt (depth 8): 0.75 ** 4 = 0.31640625.
    ("pt-PT", "gl", 0.31640625),
    ("pt-BR", "gl", 0.31640625),
    ("pt-PT", "pt-PT", 1.0),
])
def test_ancestry_similarity_follows_the_branch_points(a, b, expected):
    assert ancestry_similarity(a, b) == pytest.approx(expected)


@pytest.mark.parametrize("near, far", [
    # Catalan and Spanish share Latin; Catalan and English share only Proto-Indo-European.
    (("ca", "es"), ("ca", "en")),
    (("pt", "es"), ("pt", "de")),
    (("en", "de"), ("en", "hi")),
])
def test_a_shared_branch_is_nearer_than_a_shared_family(near, far):
    assert ancestry_similarity(*near) > ancestry_similarity(*far)


@pytest.mark.parametrize("a, b, expected", [
    # Start years (times.json sources): mwl 1609, aae 1450, ca-x-valencia 1343,
    # all still spoken, so each period ends at the reference year 2025.
    ("mwl", "aae", 1 - (2025 - 1609) / (2025 - 1450)),
    ("mwl", "ca-x-valencia", 1 - (2025 - 1609) / (2025 - 1343)),
    ("aae", "ca-x-valencia", 1 - (2025 - 1450) / (2025 - 1343)),
    # Old Dutch 400 to 1100 and Old High German 750 to 1050 share 300 of 700 years.
    ("odt", "goh", 1 - 300 / 700),
])
def test_temporal_distance_is_one_minus_the_shared_share(a, b, expected):
    assert temporal_distance(a, b) == pytest.approx(expected)


def test_temporal_distance_before_a_start_year_is_one():
    # With reference year 1500, mwl (1609) has not started: no shared years.
    assert temporal_distance("mwl", "aae", reference_year=1500) == 1.0


def test_geographic_distance_by_the_spherical_law_of_cosines():
    # A second formula for the great circle, on the points of places.json.
    places = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "places.json")
                        .read_text(encoding="utf-8"))["places"]
    (lat1, lon1), (lat2, lon2) = (map(math.radians, places[t]) for t in ("pt-PT", "es-ES"))
    angle = math.acos(math.sin(lat1) * math.sin(lat2)
                      + math.cos(lat1) * math.cos(lat2) * math.cos(lon2 - lon1))
    assert geographic_distance("pt-PT", "es-ES", normalize=False) == pytest.approx(6371.0088 * angle)
    assert geographic_distance("pt-PT", "es-ES") == pytest.approx(angle / math.pi)
    assert geographic_distance("pt-PT", "pt-PT") == 0.0


def test_script_distance_of_latin_and_cyrillic():
    # The two differ only in their ancestor scripts: they share Greek and
    # Phoenician of Etruscan, Greek and Phoenician, so 0.25 * (1 - 2/3).
    assert script_distance_by_name("Latin", "Cyrillic") == pytest.approx(0.25 / 3)
    assert script_distance_by_name("Latin", "Latin") == 0.0


@pytest.mark.parametrize("tag, period", [
    ("mwl", [1609, None]), ("ca-x-valencia", [1343, None]), ("aat", [1350, None]),
    ("aae", [1450, None]), ("an-x-cheso", [1200, None]), ("acm-IQ", None), ("pt-BR", [1601, None]),
    ("pt-PT", [1214, None]), ("es", [1500, None]), ("fr", [842, None]), ("it", [960, None]), ("de", [1350, None]),
    ("nl", [1500, None]), ("da", [1241, None]), ("bn", [950, None]), ("hi", [1191, None]), ("mwr", [1400, None]),
    ("kab", [1857, None]), ("es-CO", [1867, None]),
])
def test_a_cited_period(tag, period):
    # Both periods are open-ended, so the distance to a probe follows from the
    # two start years alone: 1 - (reference - later start) / (reference - earlier start).
    probe, probe_start = ("hi", 1191) if tag == "kab" else ("kab", 1857)
    if period is None:
        assert temporal_distance(tag, probe) is None
        return
    reference = 2025
    expected = 1 - (reference - max(period[0], probe_start)) / (reference - min(period[0], probe_start))
    assert temporal_distance(tag, probe) == pytest.approx(expected)


@pytest.mark.parametrize("tag", ["aae", "aat", "acm-IQ", "an-x-cheso", "bn", "ca-x-valencia", "da", "de", "es", "es-CO",
                                 "fr", "hi", "it", "kab", "mwl", "mwr", "nl", "pt-BR", "pt-PT"])
def test_a_period_record_has_a_source(tag):
    sources = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "times.json").read_text(encoding="utf-8"))["sources"]
    assert sources[_key(tag)]


LEADER_LANGUAGES = ["pt", "es", "fr", "it", "de", "nl", "da", "kab", "hi", "bn", "mwr"]


@pytest.mark.parametrize("tag", LEADER_LANGUAGES)
def test_every_dated_node_on_a_leader_chain_has_a_period_record(tag):
    times = _raw_data("times.json")
    dated = [node for node in [_key(tag), *ancestors(tag)] if node in times["years"]]
    assert [node for node in dated if not times["sources"].get(node)] == []


def test_a_period_that_starts_before_our_era_counts_its_overlap_in_years():
    # inc-x-magadhi is [-600, 600] and sa is [-1500, open]: the shared span is
    # 600 - (-600) = 1200 years of the 2025 - (-1500) = 3525 years in all.
    assert temporal_distance("inc-x-magadhi", "sa") == pytest.approx(1 - 1200 / 3525)
    assert temporal_distance("sa", "inc-x-magadhi") == pytest.approx(1 - 1200 / 3525)


def test_gem_x_north_has_no_period_without_a_source():
    assert "gem-x-north" not in _raw_data("times.json")["years"]
    assert _raw_data("times.json")["sources"]["gem-x-north"].startswith("NOT FOUND")
    assert temporal_distance("gem-x-north", "da") is None


@pytest.mark.parametrize("other", ["pt-PT", "pt"])
def test_pt_br_is_one_minus_the_shared_span_over_the_whole_span_to_pt_pt(other):
    # pt reads the pt-PT period. Both are open-ended to 2025: the shared span
    # is 2025 - 1601 = 424 years and the whole span is 2025 - 1214 = 811 years.
    assert temporal_distance(other, "pt-BR") == pytest.approx(1 - 424 / 811)
    assert temporal_distance("pt-BR", other) == pytest.approx(387 / 811)


def test_the_pt_br_start_year_is_a_century_bound_from_one_study():
    source = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "times.json").read_text(encoding="utf-8"))["sources"]["pt-BR"]
    assert "p. 6757" in source
    assert "Os dados analisados apontam para um processo de diferenciação que começa já no século XVII" in source
    assert "gives a century, not a year" in source
    assert "lower bound" in source
    assert "one study" in source
    assert not source.startswith("NOT FOUND")


@pytest.mark.parametrize("tag, parent, cited", [
    ("pt-PT-x-braga", "pt-PT-x-minho", "minhoto central"), ("ca-x-balear", "ca-x-medieval", "Recasens"),
    ("pt-UY", "pt-BR", "sul-rio-grandense"), ("ar-IQ-x-qeltu", "ayp", "Euphrat Qeltu [euph1239]"), ("ayp", "ar-x-mashriqi", "east2729"),
    ("pt-AO", "pt-PT", "norma padrão europeia"), ("pt-MZ", "pt-PT", "a norma de referência em Moçambique"),
    ("x-clade-ira-west", "ira", "most fundamental division"), ("x-clade-ira-east", "ira", "most fundamental division"),
    ("x-clade-sout3157", "x-clade-ira-west", "southwestern and northwestern"),
    ("x-clade-nort3177", "x-clade-ira-west", "Baluchi (North-Western Iranian)"),
    ("peo", "x-clade-sout3157", "typical representative of South-Western Iranian"),
    ("mzn", "x-clade-nort3177", "North-Western or Median branch"),
    ("glk", "x-clade-nort3177", "Gilaki in Gilān"), ("tly", "x-clade-nort3177", "Ṭāleši"),
    ("zza", "x-clade-nort3177", "Zaza (Dimli)"), ("diq", "x-clade-nort3177", "Zaza (Dimli)"),
    ("ku", "x-clade-nort3177", "Kurdish dialects found in western Persia"), ("ckb", "x-clade-nort3177", "Kurdish dialects found in western Persia"),
    ("bal", "x-clade-nort3177", "Baluchi (North-Western Iranian)"), ("xpr", "x-clade-nort3177", "Parthian (North-Western)"),
    ("kho", "x-clade-ira-east", "chief Eastern Middle Iranian languages are Khotanese"),
    ("ps", "x-clade-ira-east", "most widely spread of the eastern Iranian languages"),
    ("sog", "x-clade-ira-east", "Bactrian, Chorasmian, and Sogdian (North-Eastern)"),
    ("os", "x-clade-ira-east", "Ossetic; Yaghnobi"),
    ("pt-PT-x-alfena", "pt-PT", "Douro Litoral"), ("pt-PT-x-viana", "pt-PT", "Baixo-Minho"),
    ("pt-PT-x-coimbra", "pt-PT", "a montante de Coimbra"), ("pt-PT-x-terceira", "pt-PT", "Terceira Island"),
    ("pt-BR-x-mg", "pt-BR", "sub-falar mineiro"), ("pt-BR-x-ce", "pt-BR", "Ceará (Fortaleza)"),
    ("pt-BR-x-paraiba", "pt-BR", "Paraíba (João Pessoa)"), ("pt-BR-x-recife", "pt-BR", "dialeto recifense"),
    ("mwr", "raj", "Çaurasena Apabhraṃça"), ("rwr", "mwr", "macrolanguages"),
    ("ca-x-nord", "ca-x-medieval", "només tenia dos dialectes"), ("ca-x-occident", "ca-x-medieval", "només tenia dos dialectes"),
    ("ar-TR-x-kinderib", "ayp", "Untergruppe der Mardin-Dialekte"), ("pt-BR", "pt-PT-x-medieval", "aportou ao Brasil"),
    ("pt-PT-x-medieval", "roa-x-galaico-pt", "se originaram depois as duas línguas faladas em toda a faixa ocidental da península — o galego e o português"),
    ("pt-PT", "pt-PT-x-medieval", "Teyssier inova ao considerar"),
    ("kr", "x-clade-saha1256", "kanu1279"),
    ("raj", "inc-x-avantya", "the Āvantya … was the parent of Rājasthānī"),
    ("gu", "inc-x-gaurjara", "yet another, Gaurjara, of the modern Gujarātī"),
    ("psu-x-apabhram", "inc-x-nagara", "which was the parent of Western Hindī"),
    ("inc-x-nagara", "psu", "«Nāgara Apabhraṁśa»"), ("inc-x-avantya", "x-clade-guja1255", "most important progenitor"),
    ("inc-x-gaurjara", "x-clade-guja1255", "Gaurjara"), ("x-clade-guja1255", "inc-x-nagara", "Gujarâtî and Mârwârî"), ("x-clade-indo1310", "inc-x-nagara", "Recorded dissent: Grierson 1927"),
    ("ne", "x-clade-indo1310", "Turner names no Prakrit stage"),
    ("bgq", "mwr-x-northern", "bagr1243"), ("gju", "raj", "guja1253"),
    ("dhd", "mwr", "Dhundari"), ("mtr", "mwr", "Mewari"), ("swv", "mwr-x-northern", "Shekhawati"), ("wry", "mwr", "Merwari"),
])
def test_a_lineage_edge_names_its_source(tag, parent, cited):
    data = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "genealogy.json").read_text(encoding="utf-8"))
    assert data["nodes"][tag]["parent"] == parent
    assert cited in data["sources"][tag]


@pytest.mark.parametrize("tag, chain, cited", [
    ("de-DE", ["gmh", "goh"], "developing from Old High German and into Early New High German"),
    ("gmh", ["goh"], "Scherer's scheme"),
    ("dum", ["odt"], "1100 - 1500 Middle Dutch"),
    ("nl-NL", ["dum", "odt"], "500 - 1100 Old West Low Franconian"),
])
def test_modern_german_and_dutch_descend_through_their_middle_stage(tag, chain, cited):
    assert ancestors(tag)[:len(chain)] == chain
    assert cited in _raw_data("genealogy.json")["sources"][tag]


@pytest.mark.parametrize("tag, chain", [
    ("fr-FR", ["x-clade-cent2283", "x-clade-oila1234", "x-clade-gallorom", "la-x-gallia"]),
    ("pcd", ["x-clade-cent2283", "x-clade-oila1234", "x-clade-gallorom", "la-x-gallia"]),
    ("wa", ["x-clade-oila1234", "x-clade-gallorom", "la-x-gallia"]),
    ("nrf", ["x-clade-oila1234", "x-clade-gallorom", "la-x-gallia"]),
    ("frp", ["x-clade-gallorom", "la-x-gallia"]),
])
def test_the_oil_languages_sit_under_the_oil_clade(tag, chain):
    assert ancestors(tag)[:len(chain)] == chain
    assert family_path(tag) == ("Indo-European", "Italic", "Romance", "Gallo-Romance")
    assert _raw_data("genealogy.json")["sources"][tag]


def test_the_oil_clades_carry_their_glottocodes():
    assert catalog_ids("x-clade-oila1234") == {"glottolog_code": "oila1234"}
    assert catalog_ids("x-clade-cent2283") == {"glottolog_code": "cent2283"}


@pytest.mark.parametrize("tag", ["cy", "br", "kw"])
def test_a_brittonic_language_descends_from_common_brittonic(tag):
    assert ancestors(tag)[:2] == ["cel-x-brittoni", "x-clade-bryt1239"]
    assert "Common Brittonic is ancestral to Western and Southwestern Brittonic" in _raw_data("genealogy.json")["sources"][tag]


def test_common_brittonic_is_a_language_node_with_no_start_year():
    node = _raw_data("genealogy.json")["nodes"]["cel-x-brittoni"]
    assert not node.get("clade") and node["parent"] == "x-clade-bryt1239"
    assert "cel-x-brittoni" not in _raw_data("times.json")["years"]
    assert "Jackson 1953 was not read" in _raw_data("genealogy.json")["sources"]["cel-x-brittoni"]


# Floor on the `sources` records in genealogy.json, the count on dev. A lost or emptied
# `sources` map fails the test below.
MIN_EDGE_SOURCES = 195


def test_every_edge_source_belongs_to_a_node():
    data = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "genealogy.json").read_text(encoding="utf-8"))
    assert len(data["sources"]) >= MIN_EDGE_SOURCES
    assert set(data["sources"]) <= set(data["nodes"])
    assert all(data["sources"].values())


# The chains below are the `inherits` values of the orthography2ipa spec files,
# read by hand: pt-PT-x-porto to pt-PT-x-minho to pt-PT to pt-PT-x-medieval, and ars-SA-x-qassim
# to ars-SA to ar-x-peninsul to arb to xpa. `ar` is a sibling of `arb` under xpa.
def test_a_portuguese_lect_runs_up_to_portuguese():
    assert parent("pt-PT-x-porto") == "pt-PT-x-minho"
    assert parent("pt-PT") == "pt-PT-x-medieval"
    assert ancestors("pt-PT-x-porto")[:3] == ["pt-PT-x-minho", "pt-PT", "pt-PT-x-medieval"]
    assert family("pt-PT-x-porto").startswith("Indo-European > Italic > Romance")


def test_an_arabic_lect_runs_up_to_arabic():
    assert ancestors("ars-SA-x-qassim")[:4] == ["ars-SA", "ar-x-peninsul", "arb", "xpa"]
    assert parent("ar") == "xpa"
    assert family("ars-SA-x-qassim").startswith("Afro-Asiatic")


def test_a_chain_ends_at_a_tag_with_no_parent_and_a_tag_is_standardized():
    top = ancestors("pt-PT-x-porto")[-1]
    assert parent(top) is None
    assert parent("PT-pt-X-PORTO") == "pt-PT-x-minho"


def test_an_unknown_tag_has_no_genealogy():
    assert parent("qqq-x-nothing") is None
    assert ancestors("qqq-x-nothing") == []
    assert family("qqq-x-nothing") == ""
    assert family_path("qqq-x-nothing") == ()
    assert ancestry_similarity("qqq-x-nothing", "pt-PT") == 0.0
    assert geographic_distance("qqq-x-nothing", "pt-PT") is None
    assert temporal_distance("qqq-x-nothing", "pt-PT") is None


def test_an_isolate_has_the_isolate_category():
    assert family("sux") == "Isolate" and family_path("sux") == ()


def test_the_family_path_joins_to_the_family():
    path = family_path("pt-PT-x-porto")
    assert path[:3] == ("Indo-European", "Italic", "Romance")
    assert family("pt-PT-x-porto") == " > ".join(path)


def test_every_data_file_names_its_source_commit():
    data = Path(linguatag.__file__).parent / "data"
    for name in ("genealogy", "places", "times", "lects", "scripts"):
        source = json.loads((data / f"{name}.json").read_text(encoding="utf-8"))["source"]
        assert source.startswith("TigreGotico/orthography2ipa@") and len(source) == 28 + 40


def test_a_chain_terminates_on_a_cycle(monkeypatch):
    import linguatag._lineage as lineage
    monkeypatch.setattr(lineage, "_nodes", lambda: {"aa": {"parent": "bb"}, "bb": {"parent": "aa"}})
    assert ancestors("aa") == ["bb", "aa"]


def test_lects_hold_the_private_use_tags_of_the_genealogy():
    lects = linguatag._bcp47._raw_data("lects.json")["lects"]
    nodes = linguatag._bcp47._raw_data("genealogy.json")["nodes"]
    assert len(lects) == 232
    assert all(tag in nodes and "-x-" in tag for tag in lects)
    assert all(set(entry) == {"name", "regions", "islands", "cities", "areas"} for entry in lects.values())


def test_a_lect_region_is_a_subdivision_of_the_lect_country():
    lects = linguatag._bcp47._raw_data("lects.json")["lects"]
    checked = 0
    for tag, entry in lects.items():
        match = re.match(r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?-([A-Z]{2}|\d{3})(?:-|$)", tag)
        if not match:  # no region subtag: any country
            continue
        country = match.group(1)
        assert all(code.startswith(country + "-") for code in entry["regions"]), tag
        checked += 1
    assert checked >= 101


# A lect whose region node is not among its ancestors, with the reason.
REGION_NODE_EXCEPTIONS = {
    **{tag: "the data has no node for the language in that region" for tag in (
        "afb-SA-x-dawasir", "afb-SA-x-sharqiya", "apc-TR-x-cukurova", "ar-IQ-x-qeltu", "ar-SA-x-janubi",
        "ar-SA-x-rijal-alma", "ar-SA-x-tihama-qahtan", "ar-TR-x-kinderib", "ast-ES-x-leon",
        "ast-PT-x-guadrami", "ast-PT-x-medieval", "ast-PT-x-rionor", "ext-PT-x-barranco")},
    **{tag: "an emigrant lect: it descends from the lect of the home region of its speakers" for tag in (
        "pt-US-x-calif", "pt-US-x-micaelen", "pt-US-x-mineiro")},
    **{tag: "the medieval stage is an ancestor of the modern node, not its descendant" for tag in (
        "es-ES-x-medieval", "pt-PT-x-medieval")},
    **{tag: "an Italo-Romance dialect group, not a variety of standard Italian" for tag in (
        "it-IT-x-abruzzo", "it-IT-x-calabria", "it-IT-x-puglia")},
    "es-PE-x-lima": "parent es-ES; no source in the data places the edge under es-PE",
}


def test_a_lect_descends_from_the_node_of_its_region():
    lects = linguatag._bcp47._raw_data("lects.json")["lects"]
    missing, checked = set(), 0
    for tag in lects:
        match = re.match(r"([a-z]{2,3}(?:-[A-Z][a-z]{3})?-(?:[A-Z]{2}|\d{3}))(?:-|$)", tag)
        if not match:
            continue
        checked += 1
        if match.group(1) not in ancestors(tag):
            missing.add(tag)
    assert sorted(missing - set(REGION_NODE_EXCEPTIONS)) == []
    assert sorted(set(REGION_NODE_EXCEPTIONS) - missing) == []
    assert checked == 105


@pytest.mark.parametrize("tag, parent", [
    ("es-CO-x-paisa", "es-CO"), ("es-CO-x-costa", "es-CO"), ("es-MX-x-costa", "es-MX")])
def test_a_spanish_lect_sits_under_its_country(tag, parent):
    assert linguatag.parent(tag) == parent
    assert _raw_data("genealogy.json")["sources"][tag]


KAB_OC = "occidental (OC : At Menguellat, At Yiraten, At Aïssi, At Yanni...)"
KAB_OR = "oriental (OR-Ouest : At Mlikeche, At Abbas, OR-Centre : At Aïdel, At Khiar, OR-Est : At Sliman...)"
KAB_EOC = "extrême occidental (EOC : Tizi-Ghennif, Boghni, Draa el Mizan...)"
KAB_EOR = "extrême oriental (EOR : Aoqas, Melbou, At Smail...)"
# Locators follow the OpenEdition copy of Naït-Zerrad 2004 (6 pages): list on PDF p. 3 (§7), notes on p. 4.
KAB_REF = "Naït-Zerrad 2004: PDF p. {} «{}»"
KAB_PLACES = {
    "kab-x-ext-occident": (["Tizi-Ghennif", "Boghni", "Draa el Mizan"], [], {
        "Tizi-Ghennif": KAB_EOC, "Boghni": KAB_EOC, "Draa el Mizan": KAB_EOC}),
    "kab-x-occident": ([], ["At Menguellat", "At Yiraten", "At Aïssi", "At Yanni"], {
        n: KAB_OC for n in ("At Menguellat", "At Yiraten", "At Aïssi", "At Yanni")}),
    "kab-x-oriental": ([], [], {}),
    "kab-x-oriental-ouest": (["Ighil-Ali"], ["At Mlikeche", "At Abbas"], {
        "Ighil-Ali": "OR-Ouest : Ighil-Ali (notes personnelles)", "At Mlikeche": KAB_OR, "At Abbas": KAB_OR}),
    "kab-x-oriental-centre": (["Tiwal"], ["At Aïdel", "At Khiar"], {
        "Tiwal": "OR-Centre : Tiwal (notes personnelles)", "At Aïdel": KAB_OR, "At Khiar": KAB_OR}),
    "kab-x-oriental-est": ([], ["At Sliman"], {"At Sliman": KAB_OR}),
    "kab-x-ext-oriental": (["Aoqas", "Melbou"], ["At Smail"], {
        "Aoqas": KAB_EOR, "Melbou": KAB_EOR, "At Smail": KAB_EOR}),
}


@pytest.mark.parametrize("tag, cities, areas, quotes", [(t, *v) for t, v in KAB_PLACES.items()])
def test_kabyle_lects_list_their_cities_areas_and_printed_quotes(tag, cities, areas, quotes):
    entry = linguatag._bcp47._raw_data("lects.json")["lects"][tag]
    assert (entry["cities"], entry["areas"], entry["regions"], entry["islands"]) == (cities, areas, [], [])
    refs = linguatag._bcp47._raw_data("lects.json")["refs"].get(tag, {})
    assert refs == {n: [KAB_REF.format("4" if q.endswith("(notes personnelles)") else "3 (§7)", q)] for n, q in quotes.items()}


@pytest.mark.parametrize("tag, name, parent", [
    ("kab-x-ext-occident", "Extreme Western Kabyle (EOC)", "kab"),
    ("kab-x-occident", "Western Kabyle (OC)", "kab"),
    ("kab-x-oriental-centre", "Eastern Kabyle, Centre (OR-Centre)", "kab-x-oriental"),
    ("kab-x-oriental-est", "Eastern Kabyle, East (OR-Est)", "kab-x-oriental"),
    ("kab-x-oriental-ouest", "Eastern Kabyle, West (OR-Ouest)", "kab-x-oriental"),
    ("kab-x-ext-oriental", "Extreme Eastern Kabyle (EOR)", "kab"),
    ("hi-x-hindosta", "Hindōstānī (Western Hindi)", "hi"),
])
def test_kabyle_and_hindi_lects_follow_the_dialect_surveys(tag, name, parent):
    entry = linguatag._bcp47._raw_data("lects.json")["lects"][tag]
    assert entry["name"] == name
    if tag == "hi-x-hindosta":
        assert (entry["cities"], entry["areas"]) == (["Ambala"], ["Western Rohilkhand", "Upper Gangetic Doab"])
    assert linguatag.parent(tag) == parent


def test_kabyle_lect_refs_carry_page_and_quote():
    refs = linguatag._bcp47._raw_data("lects.json")["refs"]
    assert refs["kab-x-ext-oriental"]["Aoqas"] == [
        "Naït-Zerrad 2004: PDF p. 3 (§7) «extrême oriental (EOR : Aoqas, Melbou, At Smail...)»"]
    quote = ["Grierson 1916: 1 «Hindōstānī, as a local vernacular, is spoken in Western Rohilkhand, the Upper Gangetic Dōāb, and the Panjab District of Ambala»"]
    assert refs["hi-x-hindosta"] == {c: quote for c in ("Ambala", "Western Rohilkhand", "Upper Gangetic Doab")}
    assert refs["bn-x-central"]["Hooghly"] == [
        "Grierson 1903: 18 «the purest and most admired Bengali is spoken in the area marked as Central, and that, perhaps, that spoken in the District of Hooghly»"]


def test_leader_lect_places_cite_the_dialect_surveys():
    from linguatag._lects import lect_places
    assert lect_places("kab-x-oriental-ouest")["refs"]["Ighil-Ali"] == [
        "Naït-Zerrad 2004: PDF p. 4 «OR-Ouest : Ighil-Ali (notes personnelles)»"]
    assert lect_places("kab-x-oriental-centre")["refs"]["Tiwal"] == [
        "Naït-Zerrad 2004: PDF p. 4 «OR-Centre : Tiwal (notes personnelles)»"]


B = "Grierson 1903: "
B_DACCA = B + "18 «The centre of the Eastern Branch of the language may be taken to be the District of Dacca, where what may be called Standard Eastern Bengali is spoken»"
B_EAST = B + "18 «It then extends in a north-easterly direction following the valleys of the Megna and its affluents over the Districts of Tippera, Dacca; Maimansingh, Sylhet, and Cachar.»"
B_HOOGHLY = B + "18 «the purest and most admired Bengali is spoken in the area marked as Central, and that, perhaps, that spoken in the District of Hooghly»"
B_DELTA = B + "19 «In the centre of the delta, in the Districts of Khulna, Jessore, and Faridpur, the language is in a transition stage» (East-Central)"
BENGALI_LECTS = [
    ("bn-x-central", "bn-x-occident", [], ["Hooghly"], {"Hooghly": [B_HOOGHLY]}),
    ("bn-x-occident", "bn", [], [], {}),
    ("bn-x-western", "bn-x-occident", [], ["Manbhum", "Lohardaga"], {
        "Manbhum": [B + "18 «Western Bengali has one sub-dialect called Khariā-ṭhār, spoken by the wild tribes, who inhabit the hills in the south of Manbhum»"],
        "Lohardaga": [B + "18 «Another variety of the dialect, called Sarākī, is spoken by the Jains of Lohardaga»"]}),
    ("bn-x-northern", "bn-x-occident", [], [], {}),
    ("bn-x-south-western", "bn-x-occident", [], [], {}),
    ("bn-x-oriental", "bn", [], ["Dacca"], {"Dacca": [B_DACCA]}),
    ("bn-x-eastern", "bn-x-oriental", [], ["Dacca", "Tippera", "Mymensingh", "Sylhet", "Cachar"], {
        "Dacca": [B_DACCA], **{c: [B_EAST] for c in ("Tippera", "Mymensingh", "Sylhet", "Cachar")}}),
    ("bn-x-eastern-central", "bn-x-eastern", [], ["Khulna", "Jessore", "Faridpur"],
     {c: [B_DELTA] for c in ("Khulna", "Jessore", "Faridpur")}),
    ("bn-x-south-eastern", "bn-x-oriental", [], ["Akyab"], {
        "Akyab": [B + "19 (table) «Add—South-Eastern Bengali, spoken in Akyab (Burmah)»"]}),
]


@pytest.mark.parametrize("tag, parent, cities, areas, refs", BENGALI_LECTS)
def test_bengali_lect_places_follow_grierson_1903(tag, parent, cities, areas, refs):
    from linguatag._lects import lect_places
    assert linguatag.parent(tag) == parent
    places = lect_places(tag)
    assert (places["regions"], places["islands"], places["cities"], places["areas"]) == ([], [], cities, areas)
    assert places["refs"] == refs


def test_alentejo_lect_name_follows_cintra():
    lects = linguatag._bcp47._raw_data("lects.json")["lects"]
    assert lects["pt-PT-x-alentejo"]["name"] == "Beira Baixa and Alto Alentejo Portuguese"


def test_every_lect_place_cites_a_listed_work():
    data = linguatag._bcp47._raw_data("lects.json")
    cited = 0
    for tag, entry in data["lects"].items():
        places = entry["regions"] + entry["islands"] + entry["cities"] + entry["areas"]
        assert len(places) == len(set(places)), tag
        assert sorted(data["refs"].get(tag, {})) == sorted(places), tag
        for refs in data["refs"].get(tag, {}).values():
            assert refs and all(ref.split(":")[0] in data["works"] for ref in refs), tag
            cited += 1
    assert cited >= 194


@pytest.mark.parametrize("tag, place, ref", [
    ("pt-PT-x-algarve", "PT-08", "Cintra 1971: PDF pp. 14–15 «a região do Barlavento algarvio» … "
                                 "«não ultrapassa Monchique ao Norte, nem Alvor a ocidente»"),
    ("pt-PT-x-algarve", "PT-08", "Cintra 1971: PDF p. 3 «c) o subdialecto do Algarve»"),
    ("pt-BR-x-floripa", "BR-SC", "Seara & Sosa 2017: 51 «Esse falar é característico, principalmente, de "
                                 "regiões não urbanas de Florianópolis, a capital de Santa Catarina»"),
    ("pt-BR-x-pr", "BR-PR", "Nascentes 1955: 218 «o sulista, compreendendo São Paulo, Paraná, Santa Catarina…» "
                            "(Paraná is part of the sulista subfalar)"),
    ("es-CL-x-norte", "CL-AP", "Espinosa 2003: PDF p. 2 «La Primera Región de Chile, administrativamente se "
                                "compone de tres provincias: Parinacota, Arica e Iquique», "
                                "PDF p. 6 «El español andino de Chile…»"),
    ("es-CL-x-norte", "CL-TA", "Espinosa 2003: PDF p. 2 «La Primera Región de Chile, administrativamente se "
                                "compone de tres provincias: Parinacota, Arica e Iquique», "
                                "PDF p. 6 «El español andino de Chile…»"),
    ("es-CL-x-norte", "CL-AN", "Oroz 1966: as quoted in the review in Atenea 417 (1967), p. 242, «Zona Nortina: provincias de Tarapacá, "
                                "Antofagasta, Atacama y Coquimbo.»"),
    ("es-CL-x-norte", "CL-AT", "Oroz 1966: as quoted in the review in Atenea 417 (1967), p. 242, «Zona Nortina: provincias de Tarapacá, "
                                "Antofagasta, Atacama y Coquimbo.»"),
    ("es-CL-x-norte", "CL-CO", "Oroz 1966: as quoted in the review in Atenea 417 (1967), p. 242, «Zona Nortina: provincias de Tarapacá, "
                                "Antofagasta, Atacama y Coquimbo.»"),
    ("es-AR-x-nordeste", "AR-W", "Wingeyer & Trevisán 2013: 95 «2. Nordeste (provincias de Misiones, Corrientes, "
                                "este de las de Formosa y Chaco, nordeste de la de Santa Fe y norte de Entre Ríos)»"),
    ("es-AR-x-nordeste", "AR-N", "Wingeyer & Trevisán 2013: 95 «2. Nordeste (provincias de Misiones, Corrientes, "
                                "este de las de Formosa y Chaco, nordeste de la de Santa Fe y norte de Entre Ríos)»"),
])
def test_lect_region_refs_carry_the_source_quote(tag, place, ref):
    data = linguatag._bcp47._raw_data("lects.json")
    assert ref in data["refs"][tag][place]


@pytest.mark.parametrize("tag, regions, islands, cities", [
    ("pt-BR-x-sul", ["BR-RS"], [], ["Porto Alegre"]),
    ("pt-BR-x-floripa", ["BR-SC"], [], ["Florianópolis"]),
    ("pt-BR-x-norte", ["BR-PA", "BR-AC", "BR-AM"], [], ["Belém"]),
    ("pt-PT-x-terceira", ["PT-20"], ["Terceira"], []),
    ("pt-PT-x-porto", [], [], ["Porto"]),
    ("pt-PT-x-medieval", [], [], []),
    ("es-CO-x-paisa", ["CO-ANT", "CO-CAL"], [], []),
    ("it-IT-x-roma", [], [], ["Roma"]),
    ("nl-BE-x-antwerp", ["BE-VAN"], [], ["Antwerp"]),
    ("da-x-copenhag", [], [], ["Copenhagen"]),
    ("nl-NL-x-polder", [], [], []),
    ("es-VE-x-zulia", ["VE-V"], [], ["Maracaibo"]),
    ("es-AR-x-cuyo", ["AR-J", "AR-M", "AR-D"], [], []),
    ("es-AR-x-cordoba", ["AR-X"], [], ["Córdoba"]),
    ("es-AR-x-patagoni", ["AR-U", "AR-Q", "AR-R"], [], []),
    ("es-EC-x-costa", ["EC-E", "EC-G", "EC-R", "EC-M"], [], []),
    ("es-CL-x-norte", ["CL-AP", "CL-TA", "CL-AN", "CL-AT", "CL-CO"], [], []),
    ("es-AR-x-nordeste", ["AR-W", "AR-N"], [], []),
    ("de-x-alemanni", [], [], ["Freiburg i. Breisgau", "Augsburg"]),
    ("pt-BR-x-pr", ["BR-PR"], [], ["Curitiba"]),
    ("pt-PT-x-algarve", ["PT-08"], [], []),
    ("fr-FR-x-midi", [], [], ["Douzens"]),
])
def test_lect_coverage(tag, regions, islands, cities):
    entry = linguatag._bcp47._raw_data("lects.json")["lects"][tag]
    assert (entry["regions"], entry["islands"], entry["cities"]) == (regions, islands, cities)


@pytest.mark.parametrize("tag, ids", [
    # Glottolog 5.4 Indo-European tree: Brazilian Portuguese [braz1246], Valencià [vale1252].
    ("pt-BR", {"glottolog_code": "braz1246", "wikidata_qid": "Q750553"}),
    ("ca-x-valencia", {"glottolog_code": "vale1252", "wikidata_qid": "Q32641"}),
    # Glottolog has no node for Cheso (Aragonese has only four dialect children).
    ("an-x-cheso", {"glottolog_code": None, "wikidata_qid": "Q3573993"}),
    ("gl", {"glottolog_code": "gali1258", "wikidata_qid": "Q9307"}),
    # Glottolog 5.4: Etruscan [etru1241], Sumerian [sume1241]; Wikidata Q35726 is Etruscan, Q36790 Sumerian.
    ("ett", {"glottolog_code": "etru1241", "wikidata_qid": "Q35726"}),
    ("sux", {"glottolog_code": "sume1241", "wikidata_qid": "Q36790"}),
    # ISO 639-3 etr is Edolo, a language of Papua New Guinea, so it has no Etruscan node.
    ("etr", {}),
    # Wikidata Q56312 is the Marwari macrolanguage (P220 mwr); Glottolog has no node for it.
    ("mwr", {"glottolog_code": None, "wikidata_qid": "Q56312"}),
    ("qqq-x-nothing", {}),
])
def test_catalog_ids(tag, ids):
    assert catalog_ids(tag) == ids


@pytest.mark.parametrize("tag, base", [
    ("ks-Arab", "ks"), ("sr-Latn-RS", "sr-RS"), ("sr-Cyrl", "sr"), ("pa-Arab", "pa"),
])
def test_a_script_subtag_reads_the_node_of_its_language(tag, base):
    assert catalog_ids(tag) == catalog_ids(base) != {}
    assert parent(tag) == parent(base)


@pytest.mark.parametrize("tag, ids", [
    ("ajt", {"glottolog_code": "tuni1259", "wikidata_qid": "Q56240"}),
    ("aeb-x-judeo", {"glottolog_code": "jude1263", "wikidata_qid": "Q56597"}),
    ("cnr", {"glottolog_code": "mont1282", "wikidata_qid": "Q8821"}),
    ("oji", {"glottolog_code": "ojib1241", "wikidata_qid": "Q33875"}),
    ("swc", {"glottolog_code": "cong1236"}),
    ("yol", {"glottolog_code": "midd1317", "wikidata_qid": "Q36395"}),
    ("enm-x-yola", {"glottolog_code": "yola1237", "wikidata_qid": "Q56395"}),
])
def test_a_deprecated_code_reads_the_ids_of_its_preferred_tag(tag, ids):
    assert catalog_ids(tag) == ids


def test_tunisian_arabic_is_not_the_judeo_tunisian_node():
    assert parent("aeb") == "ar-x-maghrebi"
    assert parent("aeb-x-judeo") == "aeb-TN"


@pytest.mark.parametrize("tag", ["pt-PT-x-braga", "pt-PT-x-porto"])
def test_braga_and_porto_are_minhoto_varieties(tag):
    # Paiva Boléo & Santos Silva 1959, via Cintra 1971: Braga is inside minhoto
    # central and Porto inside baixo-minhoto, both inside the Minhoto dialect.
    assert parent(tag) == "pt-PT-x-minho"


@pytest.mark.parametrize("tag, stage", [
    ("hi", "psu-x-apabhram"), ("bn", "inc-x-magadhi-apabhram"), ("gu", "inc-x-gaurjara"),
    ("as", "inc-x-magadhi-apabhram"), ("or", "inc-x-magadhi-apabhram"),
    ("mr", "pmh"), ("pa", "inc-x-takka"),
])
def test_an_indo_aryan_language_descends_through_a_middle_stage(tag, stage):
    assert parent(tag) == stage
    assert "sa" in ancestors(tag)


def test_two_indo_aryan_languages_are_nearer_than_two_branches():
    assert ancestry_similarity("hi", "bn") > ancestry_similarity("hi", "en")


@pytest.mark.parametrize("tag", ["dhd", "mtr", "swv", "wry"])
def test_a_marwari_member_is_indo_aryan(tag):
    assert "mwr" in ancestors(tag)
    assert family_path(tag) == ("Indo-European", "Indo-Iranian", "Indo-Aryan")


@pytest.mark.parametrize("other", ["as", "or"])
def test_a_magadhi_language_is_nearer_to_bengali_than_hindi_is(other):
    assert ancestry_similarity("bn", other) > ancestry_similarity("bn", "hi")


def test_pmh_is_maharastri_prakrit():
    data = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "genealogy.json").read_text(encoding="utf-8"))
    assert "Māhārāṣṭri Prākrit" in data["sources"]["pmh"]
    assert parent("bn") == "inc-x-magadhi-apabhram"


@pytest.mark.parametrize("other", ["pa", "mr"])
def test_an_inner_indo_aryan_language_is_nearer_to_hindi_than_english_is(other):
    assert ancestry_similarity("hi", other) > ancestry_similarity("hi", "en")


def test_a_retired_variety_has_no_node():
    # ISO 639-3 retired bbz in 2020, and Glottolog retired baba1273 as non-existent.
    assert "ar-TD-x-babalia" not in _raw_data("genealogy.json")["nodes"]
    assert family("ar-TD-x-babalia") == family("ar-TD")


def test_no_sourced_lineage_edge_is_not_found():
    data = _raw_data("genealogy.json")
    assert len(data["sources"]) == 216
    assert not [tag for tag, source in data["sources"].items() if source.startswith("NOT FOUND")]


# Expected parents come from the cited records, not from the data:
# Glottolog 5.4 (cldf-v5.4/values.csv): mwr under Rajasthani [raja1256] (marw1260 classification
# ends raja1256/mewa1254; Glottolog has no mwr or raj code, so raj is matched by name), Kabyle [kaby1243] under
# Kabyle-Atlas Berber [kaby1244], French [stan1290] under Central Oil [cent2283], Standard
# European Portuguese [stan1329] under the medieval stage; Chatterji 1926 p. 84 and p. 91 for
# `hi` (Śaurasenī Apabhraṅśa) and `bn` (Māgadhī Apabhraṅśa); Hajek & Stevens 2008 p. 519 for
# `it` (Central Italo-Romance); Gooskens 2020 p. 761 for `da` (East Nordic);
# Montes Giraldo 1982 p. 50 n. 11 for `es-CO` (the Castilian system, `es-ES`).
# Glottolog puts Middle Dutch [midd1321, ISO dum] and Middle High German [midd1343, ISO gmh] beside
# the modern branches, not above them, so it does not confirm `nl` -> `dum` or `de` -> `gmh`. These two
# rows follow the data's own edge sources: Donaldson 1983 p. 128 for Dutch, and CELT (Middle High
# German develops into Early New High German) for German.
@pytest.mark.parametrize("tag, expected", [
    ("pt", "pt-PT-x-medieval"), ("pt-BR", "pt-PT-x-medieval"), ("hi", "psu-x-apabhram"),
    ("bn", "inc-x-magadhi-apabhram"), ("mwr", "raj"), ("nl", "dum"), ("de", "gmh"),
    ("es", "es-ES-x-medieval"), ("fr", "x-clade-cent2283"), ("it", "x-clade-italorom"),
    ("da", "x-clade-sout3248"), ("kab", "ber-x-kabyle-atlas"), ("es-CO", "es-ES"),
])
def test_a_leader_language_has_a_sourced_edge_to_its_parent(tag, expected):
    data = _raw_data("genealogy.json")
    assert parent(tag) == expected
    assert data["sources"].get(_key(tag))


@pytest.mark.parametrize("tag, cited", [
    ("pt-PT", "Standard European Portuguese [stan1329]"), ("pt-BR", "Brazilian Portuguese [braz1246]"),
    ("fr", "Global French [glob1239]"), ("it", "Central Italian Romance [cent2427]"),
    ("da", "South Scandinavian [sout3248]"), ("sv", "North Scandinavian [nort3266]"), ("kab", "Kabyle-Atlas Berber [kaby1244]"),
    ("hi", "Hindustani [hind1270]"), ("bn", "Gauda-Banga [gaud1238]"),
    ("es", "Old Spanish [olds1249]"), ("rwr", "Rajasthani [raja1256]"),
    ("mve", "Rajasthani [raja1256]"), ("dhd", "Rajasthani [raja1256]"),
    ("kab", "Group 3. Kabyle"),
    ("es", "\"name\": \"Castilic\", \"id\": \"cast1243\""),
])
def test_a_leader_edge_cites_its_glottolog_parent(tag, cited):
    assert cited in _raw_data("genealogy.json")["sources"][_key(tag)]


@pytest.mark.parametrize("tag, start", [("de", 1350), ("es", 1500), ("fr", 842), ("it", 960), ("nl", 1500)])
def test_the_cited_start_year_is_in_the_times_data(tag, start):
    years = _raw_data("times.json")["years"]
    assert years[_key(tag)][0] == start
    assert tag not in years


def test_one_node_holds_north_mesopotamian_arabic():
    nodes = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "genealogy.json").read_text(encoding="utf-8"))["nodes"]
    assert [tag for tag, node in nodes.items() if node.get("glottolog_code") == "nort3142"] == ["ayp"]


@pytest.mark.parametrize("tag", ["kab", "es-CO", "da"])
def test_a_first_description_is_marked_as_a_latest_bound(tag):
    sources = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "times.json").read_text(encoding="utf-8"))["sources"]
    assert "latest bound" in sources[tag]


@pytest.mark.parametrize("tag, glottolog", [
    ("ar-EG", "egyp1253"), ("ar-MA", "moro1292"), ("zh-HK", "yuec1235"),
    ("ar-SA", "stan1318"), ("zh-TW", "mand1415"), ("ar", "stan1318"),
    ("ms-ID", "stan1306"), ("no-NO", "norw1258"), ("zh-Hant-HK", "yuec1235"),
])
def test_a_region_reads_the_member_lect_that_most_of_it_speaks(tag, glottolog):
    assert catalog_ids(tag)["glottolog_code"] == glottolog


@pytest.mark.parametrize("tag", ["bs-Cyrl-BA-Latn", "pt-BR-", "en--US"])
def test_a_malformed_tag_has_no_lineage(tag):
    assert parent(tag) is None
    assert ancestors(tag) == []
    assert family(tag) == ""
    assert catalog_ids(tag) == {}


# Glottolog 5.4: Yue Chinese is in Sino-Tibetan > Sinitic.
@pytest.mark.parametrize("tag", ["yue", "zh-HK", "yue-Latn-jyutping"])
def test_cantonese_is_sinitic(tag):
    assert family(tag) == "Sino-Tibetan > Sinitic"


# CLDR folds these members into their macrolanguage, and the data has no node of their own.
@pytest.mark.parametrize("member, macro", [("cmn", "zh"), ("pes", "fa"), ("zsm", "ms"), ("ekk", "et"), ("npi", "ne")])
def test_a_member_with_no_node_reads_its_macrolanguage(member, macro):
    assert family(member) == family(macro) != ""
    assert ancestry_similarity(member, macro) == 1.0


# Glottolog 5.4: Kanuri-Kanembu [kanu1279] is in Saharan [saha1256].
@pytest.mark.parametrize("tag", ["kr", "knc", "kau"])
def test_kanuri_is_saharan(tag):
    assert family(tag) == "Saharan"


def test_the_kanuri_edge_source_uses_the_glottolog_name():
    sources = linguatag._bcp47._raw_data("genealogy.json")["sources"]
    assert "Kanuri-Kanembu [kanu1279]" in sources["kr"]


def test_paraiba_cities_cite_the_colingpb_survey_points():
    data = linguatag._bcp47._raw_data("lects.json")
    entry = data["lects"]["pt-BR-x-paraiba"]
    assert len(entry["cities"]) == 26
    assert data["refs"]["pt-BR-x-paraiba"]["Cuité"] == ["CoLingPB n.d.: 4, 16"]


def test_castelo_branco_is_in_the_beira_baixa_alto_alentejo_variety():
    # Cintra 1971, PDF p. 14: Castelo-Branco and Portalegre are the main towns of one variety.
    data = linguatag._bcp47._raw_data("lects.json")
    assert "Castelo Branco" in data["lects"]["pt-PT-x-alentejo"]["cities"]
    assert "Castelo Branco" not in data["lects"]["pt-PT-x-beira"]["cities"]


_NODES = json.loads((Path(linguatag.__file__).parent / "data" / "genealogy.json").read_text("utf-8"))["nodes"]
_LEVELS = set(json.loads((Path(linguatag.__file__).parent / "data" / "family_levels.json").read_text("utf-8"))["levels"])


def test_every_top_level_name_is_in_the_family_level_list():
    outside = {code: family_path(code)[0] for code in _NODES
               if family_path(code) and family_path(code)[0] not in _LEVELS}
    assert outside == {}


def test_every_listed_top_level_name_is_used():
    used = {family_path(code)[0] for code in _NODES if family_path(code)}
    assert sorted(_LEVELS - used) == []


def test_family_is_the_joined_path_for_every_node_with_a_path():
    differ = {code: (family(code), family_path(code)) for code in _NODES
              if family_path(code) and family(code) != " > ".join(family_path(code))}
    assert differ == {}


@pytest.mark.parametrize("tag", ["cbk-PH", "cbk-PH-x-cavite", "cbk-PH-x-ternate", "pln"])
def test_a_spanish_creole_reads_the_glottolog_path_of_its_lexifier_group(tag):
    # Glottolog 5.4 puts chav1241, cavi1254, tern1248 and pale1260 under West Ibero-Romance (Castilic).
    assert family(tag) == "Indo-European > Italic > Romance > Ibero-Romance"


def test_a_node_with_no_path_names_no_family():
    named = {code: family(code) for code in _NODES
             if not family_path(code) and family(code) in _LEVELS}
    assert named == {}


@pytest.mark.parametrize("tag, parent, name, city, ref", [
    ("pt-US-x-micaelen", "pt-PT-x-sao-miguel", "New England Azorean Portuguese (Micaelense)", "Cambridge",
     "Silva 2008: PDF p. 4 (journal p. 6) «preserve a majority of the dialect’s acoustic characteristics», "
     "said of the minority of speakers whose social network stays in the Micaelense sub-community in the "
     "United States"),
    ("pt-US-x-mineiro", "pt-BR-x-mg", "Brazilian Portuguese of Massachusetts", "Framingham",
     "Espíndola 2014: PDF p. 19 «A maioria dos brasileiros que vivem em Framingham são mineiros e, desses, 40% "
     "são de Governador Valadares». Neither source describes the phonology of these speakers, so the parent "
     "rests on the stated origin of the emigrants"),
])
def test_the_us_emigrant_lects(tag, parent, name, city, ref):
    data = linguatag._bcp47._raw_data("lects.json")
    assert linguatag.parent(tag) == parent
    assert data["lects"][tag]["name"] == name
    assert data["lects"][tag]["cities"] == [city]
    assert ref in data["refs"][tag][city]
    assert linguatag.lang_distance("pt-US", "pt-BR") == 4


def test_the_california_lect_rests_on_the_azorean_origin_of_its_speakers():
    data = linguatag._bcp47._raw_data("genealogy.json")
    lect = linguatag._bcp47._raw_data("lects.json")
    assert linguatag.parent("pt-US-x-calif") == "pt-PT-x-acores"
    assert lect["lects"]["pt-US-x-calif"] == {"name": "California Azorean Portuguese", "regions": [],
                                              "islands": [], "cities": [], "areas": []}
    assert "PDF p. 129 (printed p. 127): «a maneira especial como as assimila e modifica a grande maioria dos "\
           "falantes de português, pelo menos na Califórnia»" in data["sources"]["pt-US-x-calif"]
    assert lect["works"]["Parreira 1971-75"].startswith("Parreira, Miguel Abreu de Castro. 1971-75.")


def test_rajasthani_sits_with_its_members_not_directly_under_sanskrit():
    # Grierson 1927, LSI I.1, p. 126 derives Rajasthani from the Avantya Apabhramsa; Glottolog 5.4
    # puts Marwari (marw1260), Dhundari (dhun1238) and Merwari (merw1238) inside Rajasthani.
    assert parent("raj") == "inc-x-avantya"
    assert "raj" in ancestors("mwr")
    assert "raj" in ancestors("bgq")
    assert "inc-x-avantya" in ancestors("mwr")
    assert ancestry_similarity("raj", "mwr") > ancestry_similarity("raj", "hi")
    assert ancestry_similarity("raj", "mwr") > ancestry_similarity("mwr", "hi")


KNOWN_DEFECTS = json.loads((Path(__file__).parent / "data" / "lineage_known_defects.json").read_text())


def _genealogy():
    return json.loads((Path(linguatag.__file__).parent / "data" / "genealogy.json").read_text())["nodes"]


def _skip_clades(nodes, tag):
    """The nearest ancestor of ``tag``, itself included, that is not a clade; the
    weighted ancestors of ``ancestry_similarity`` skip clades the same way."""
    seen = set()
    while tag in nodes and tag not in seen:
        seen.add(tag)
        if not nodes[tag].get("clade"):
            return tag
        tag = nodes[tag].get("parent")
    return None


def test_parent_is_the_first_weighted_link_except_pinned():
    nodes = _genealogy()
    disagree = {tag for tag, node in nodes.items()
                if node.get("ancestors") and node.get("parent") != node["ancestors"][0][0]
                and _skip_clades(nodes, node.get("parent")) != node["ancestors"][0][0]}
    assert sorted(disagree - set(KNOWN_DEFECTS["parent_vs_first_link"])) == []
    assert sorted(set(KNOWN_DEFECTS["parent_vs_first_link"]) - disagree) == []


def test_parent_is_the_first_parent_link():
    """The first weighted link of kind ``parent`` names the ``parent`` field
    itself, never an ancestor above a clade parent."""
    nodes = _genealogy()
    wrong = []
    for tag, node in nodes.items():
        links = [code for code, kind, _ in node.get("ancestors") or [] if kind == "parent"]
        if links and links[0] != node.get("parent"):
            wrong.append(tag)
    assert wrong == []


def test_no_node_starts_before_its_parent_except_pinned():
    nodes = _genealogy()
    years = _raw_data("times.json")["years"]
    early = {tag for tag, node in nodes.items()
             if tag in years and node.get("parent") in years and years[tag][0] < years[node["parent"]][0]}
    assert sorted(early - set(KNOWN_DEFECTS["starts_before_parent"])) == []
    assert sorted(set(KNOWN_DEFECTS["starts_before_parent"]) - early) == []


def test_a_weighted_parent_link_follows_the_parent_field():
    """The ``parent`` field is the tree. A weighted link of kind ``parent``
    names the parent itself, or an ancestor above it with clade nodes only
    between the two."""
    nodes = _genealogy()
    wrong = []
    for tag, node in nodes.items():
        for code, kind, _ in node.get("ancestors") or []:
            if kind != "parent":
                continue
            step = node.get("parent")
            while step != code and step in nodes and nodes[step].get("clade"):
                step = nodes[step].get("parent")
            if step != code:
                wrong.append(tag)
    assert sorted(wrong) == sorted(KNOWN_DEFECTS["parent_link_off_the_tree"])


@pytest.mark.parametrize("tag, chain", [
    # Glottolog 5.4 classification lines dani1285, norw1258, norw1259,
    # icel1247, faro1244, oldn1244 and swed1254. icel1246 is Icelandic-Faroese.
    ("da", ["x-clade-sout3248", "gem-x-north", "gem-x-north-west"]),
    ("no", ["x-clade-west2805", "gem-x-north", "gem-x-north-west"]),
    ("nb", ["no", "x-clade-west2805", "gem-x-north"]),
    ("nn", ["no", "x-clade-west2805", "gem-x-north"]),
    ("is", ["x-clade-icel1246", "x-clade-west2805", "gem-x-north"]),
    ("fo", ["x-clade-icel1246", "x-clade-west2805", "gem-x-north"]),
    ("non", ["x-clade-west2805", "gem-x-north", "gem-x-north-west"]),
    ("sv", ["x-clade-east2781", "x-clade-east2780", "x-clade-nort3266"]),
])
def test_north_germanic_follows_the_glottolog_subgroups(tag, chain):
    assert ancestors(tag)[:len(chain)] == chain
    assert family(tag) == "Indo-European > Germanic > Northwest Germanic > North Germanic"


@pytest.mark.parametrize("tag, phrases", [
    ("nb", ["norw1259-classification: indo1319/clas1257/germ1287/nort3152/nort3160/west2805/norw1258",
            "Gooskens 2020", "p. 761", "Dano-Norwegian (Bokmål)",
            "more closely related to Icelandic and Faroese than to Swedish and Danish"]),
    ("nn", ["norw1262-classification: indo1319/clas1257/germ1287/nort3152/nort3160/west2805/norw1258",
            "Gooskens 2020", "p. 761", "New-Norwegian (Nynorsk)",
            "more closely related to Icelandic and Faroese than to Swedish and Danish"]),
    ("x-clade-icel1246", ["icel1246-classification: indo1319/clas1257/germ1287/nort3152/nort3160/west2805",
                          "icel1247-classification", "faro1244-classification"]),
])
def test_norwegian_and_icelandic_faroese_edges_have_records(tag, phrases):
    source = _raw_data("genealogy.json")["sources"][tag]
    for phrase in phrases:
        assert phrase in source


def test_icelandic_and_faroese_are_nearer_to_each_other_than_to_norwegian():
    assert ancestry_similarity("is", "fo") > ancestry_similarity("is", "nb")
    assert ancestry_similarity("fo", "nn") == ancestry_similarity("is", "nn")


def test_tulu_keeps_its_dravidian_link():
    assert ancestry_similarity("tcy", "kn") > 0.3


@pytest.mark.parametrize("tag, parent_tag", [
    # Encyclopaedia Iranica «Tajik iii»: «Fārsi of Iran, Tajiki, and Dari are
    # distinct branches of the Persian language»; «Tajik ii»: «Early New
    # Persian ... a continuation of spoken Middle Persian».
    ("fa", "fa-x-early"),
    ("fa-AF", "fa-x-early"),
    ("tg", "fa-x-early"),
    # Glottolog 5.4: Esfahani, Kermani, Fars and Khorasan Persian are
    # descendants of Iranian Persian [west2369], as Tehrani [tehr1242] is.
    ("fa-x-isfahani", "fa"),
    ("fa-x-kermani", "fa"),
    ("fa-x-shirazi", "fa"),
    ("fa-x-khorasan", "fa"),
    ("fa-x-tehran", "fa"),
])
def test_the_persian_branches_hang_where_their_sources_put_them(tag, parent_tag):
    assert linguatag.parent(tag) == parent_tag
    assert _genealogy()[tag]["ancestors"][0][0] == parent_tag


@pytest.mark.parametrize("a, b", [("fa-AF", "tg"), ("fa-x-tehran", "fa-x-shirazi")])
def test_the_persian_cluster_stays_together(a, b):
    # Both pairs part under the Middle-Modern Persian clade or below it; Pashto parts higher, under ira.
    assert ancestry_similarity(a, b) > ancestry_similarity(a, "ps")


def test_the_north_chilean_lect_is_es_cl_x_norte():
    assert linguatag.parent("es-CL-x-norte") == "es-CL"
    places = linguatag.lect_places("es-CL-x-norte")
    assert places["regions"] == ["CL-AP", "CL-TA", "CL-AN", "CL-AT", "CL-CO"]
    assert sorted(places["refs"]) == ["CL-AN", "CL-AP", "CL-AT", "CL-CO", "CL-TA"]
    assert all(places["refs"].values())
    assert sorted(places["works"]) == ["Espinosa 2003", "Oroz 1966"]


def test_the_old_north_chilean_tag_is_unknown():
    old = "es-CL-x-andino"
    assert linguatag.renamed_tags()[old] == "es-CL-x-norte"
    assert old not in linguatag._bcp47._raw_data("lects.json")["lects"]
    assert linguatag.lect_places(old) is None
    assert linguatag.standard_tag(old) == "es-CL"
    assert linguatag.parent(old) == linguatag.parent("es-CL-x-norte")
    assert linguatag.lookup_tags(old) == [old, "es-CL", "es"]
    assert linguatag.closest_lang(old, ["es-ES", "es-CL"]) == "es-CL"


def test_the_chilean_north_name_and_zone_works_are_listed():
    works = linguatag._bcp47._raw_data("lects.json")["works"]
    assert "Estudios Filológicos 60" in works["Wagner 2017"]
    assert "región norte" in works["Wagner 2017"] and "p. 215" in works["Wagner 2017"]
    assert "review" in works["Oroz 1966"] and "Atenea 417" in works["Oroz 1966"]


def test_the_es_ar_italian_weight_is_an_editorial_value_next_to_a_cited_contact():
    source = _raw_data("genealogy.json")["sources"]["es-AR"]
    assert "Thesaurus 20" in source and "printed p. 68" in source
    assert "la rioplatense es la comunidad hispano-americana más rica en italianismos" in source
    assert "editorial values" in source
    assert not source.startswith("NOT FOUND")


def test_the_pt_br_x_sp_start_year_is_not_found_and_an_editorial_estimate():
    source = _raw_data("times.json")["sources"]["pt-BR-x-sp"]
    assert source.startswith("NOT FOUND:")
    assert "editorial estimate" in source
    assert "Amaral 1920" in source and "printed p. 39 §15" in source
    assert "a gente do campo falava a língua geral até fins do seculo XVIII" in source
    assert _raw_data("times.json")["years"]["pt-BR-x-sp"][0] == 1800


G = "Grierson 1908: 16 "
MARWARI_LECTS = [
    ("mwr-x-standard", "Standard Marwari", ["Marwar"],
     {"Marwar": [G + "«Standard Mārwāṛī is spoken in the centre of the Marwar State»"]}),
    ("mwr-x-southern", "Southern Marwari", ["South Marwar", "Sirohi", "Palanpur"],
     {c: [G + "«In South Marwar, in the State of Sirōhī, and in the north of Palanpur in Gujarāt, the Mārwāṛī is affected by Gujarātī, and we have a southern sub-dialect»"]
      for c in ("South Marwar", "Sirohi", "Palanpur")}),
    ("mwr-x-western", "Western Marwari", ["West Marwar", "Jaisalmer", "Thar and Parkar"],
     {"West Marwar": [G + "«In West Marwar, in Jaisalmer and in Thar and Parker of Sind, the influence of Sindhī makes itself felt»"],
      "Jaisalmer": [G + "«In West Marwar, in Jaisalmer and in Thar and Parker of Sind, the influence of Sindhī makes itself felt»"],
      "Thar and Parkar": [G + "«In West Marwar, in Jaisalmer and in Thar and Parker of Sind, the influence of Sindhī makes itself felt»"]}),
    ("mwr-x-northern", "Northern Marwari", ["Bikaner", "Bahawalpur", "Shekhawati"],
     {c: [G + "«Finally there are a Northern Mārwāṛī in Bikaner, the neighbouring parts of Bahawalpur, and Shekhawati of Jaipur»"]
      for c in ("Bikaner", "Bahawalpur", "Shekhawati")}),
]


@pytest.mark.parametrize("tag, name, areas, refs", MARWARI_LECTS)
def test_marwari_lects_follow_grierson_1908(tag, name, areas, refs):
    from linguatag._lects import lect_places
    assert linguatag.parent(tag) == "mwr"
    places = lect_places(tag)
    assert (places["regions"], places["islands"], places["cities"], places["areas"]) == ([], [], [], areas)
    assert places["refs"] == refs
    assert linguatag._bcp47._raw_data("lects.json")["lects"][tag]["name"] == name


def test_eastern_marwari_is_the_mewari_language_node():
    assert linguatag.parent("mtr") == "mwr"
    assert "mwr-x-eastern" not in linguatag._bcp47._raw_data("lects.json")["lects"]

B = "Bénit 2002: "
WA = B + "83 «il couvre la majeure partie de la Belgique de tradition romane, mais il est également parlé en France dans le couloir de Givet, Fumay, Revin»"
PCD = B + "83 «il couvre une aire très vaste comprenant, en Belgique, l’Ouest du Hainaut (arrondissements de Tournai, Ath, Mons, Soignies, et, en partie, de Thuin), et, en France, les départements du Nord (à l’exception d’une zone flamande), du Pas-de-Calais, de la Somme, une partie de l’Oise»"
LOR = B + "83 «il est parlé dans les départements de Meurthe-et-Moselle, de la Meuse et des Vosges»"
CHA = B + "84 «en France, il est parlé dans l’Aube, dans certaines parties des Ardennes, en Marne et en Haute-Marne ; en Belgique, il est encore en usage dans quelques villages de la basse-Semois, à la limite méridionale des provinces de Namur et de Luxembourg (Bohan, Bagimont, Pussemange, Sugny, Corbion, Membre)»"
BN = "Billy & Nadiras n.d.: "
ET = "Etalab 2024: "
# tag, parent, Bénit regions, cities, areas, Bénit quote, map zone, name, zone cantons, extra departments of the map
OIL_LECTS = [
    ("pcd-x-picard", "pcd", ["FR-59", "FR-62", "FR-80", "FR-60"], [],
     ["Tournai", "Ath", "Mons", "Soignies", "Thuin"], PCD, "1.3", "Picard", 183, {"02": 12, "76": 3}),
    ("roa-x-lorrain", "x-clade-oila1234", ["FR-54", "FR-55", "FR-88"], [], [], LOR,
     "1.17", "Lorrain", 123, {"08": 1, "57": 22, "67": 3, "68": 2}),
    ("roa-x-champen", "x-clade-cent2283", ["FR-10", "FR-08", "FR-51", "FR-52"],
     ["Bohan", "Bagimont", "Pussemange", "Sugny", "Corbion", "Membre"], [], CHA,
     "1.16", "Champenois", 212, {"02": 26, "77": 41, "89": 30}),
]


@pytest.mark.parametrize("tag, parent, regions, cities, areas, ref, zone, name, total, extra", OIL_LECTS)
def test_oil_lects_follow_benit_2002_and_the_archives_map(tag, parent, regions, cities, areas, ref, zone, name, total, extra):
    from linguatag._lects import lect_places
    assert linguatag.parent(tag) == parent
    places = lect_places(tag)
    added = [f"FR-{code}" for code in extra]
    assert (places["regions"], places["islands"], places["cities"], places["areas"]) == (
        regions + added, [], cities, areas)
    expected = {place: [ref] for place in regions + cities + areas}
    for code, count in extra.items():
        expected[f"FR-{code}"] = [
            f"{BN}zone {zone} {name}, {count} of {total} cantons in FR-{code}",
            f"{ET}zone {zone} {name}, FR-{code} holds the representative point of {count} cantons"]
    assert places["refs"] == expected
    assert list(places["works"]) == ["Billy & Nadiras n.d.", "Bénit 2002", "Etalab 2024"]


# zone, tag, name, parent, canton count per department (point of each canton in the Etalab polygon)
ARCHIVES_OIL = [
    ("1.1", "roa-x-francien", "Francien", {"28": 1, "60": 15, "75": 20, "78": 35, "91": 39, "92": 33, "93": 32, "94": 35, "95": 37}),
    ("1.4", "nrf-x-normand", "Normand", {"14": 38, "27": 36, "50": 52, "61": 26, "76": 51}),
    ("1.5", "roa-x-gallo", "Gallo", {"22": 23, "35": 40, "44": 42, "56": 10}),
    ("1.6", "roa-x-manceau", "Manceau", {"53": 20, "72": 25}),
    ("1.7", "roa-x-angevin", "Angevin", {"49": 31, "53": 6, "72": 7}),
    ("1.8", "roa-x-poitevin", "Poitevin", {"79": 30, "85": 30, "86": 28}),
    ("1.9", "roa-x-saintong", "Saintongeais", {"16": 25, "17": 38, "33": 7}),
    ("1.10", "roa-x-tourange", "Tourangeau", {"37": 30}),
    ("1.11", "roa-x-percher", "Percheron", {"28": 6, "41": 2, "61": 9}),
    ("1.12", "roa-x-orleanai", "Orléanais", {"28": 18, "41": 22, "45": 36}),
    ("1.13", "roa-x-berricho", "Berrichon", {"18": 30, "36": 21}),
    ("1.14", "roa-x-bourbonn", "Bourbonnais", {"03": 29, "42": 3, "71": 1}),
    ("1.15", "roa-x-bourguig", "Bourguignon", {"21": 35, "42": 2, "58": 28, "71": 40, "89": 6}),
    ("1.18", "roa-x-comtois", "Comtois d'oïl", {"25": 26, "39": 15, "70": 30, "90": 11}),
]


@pytest.mark.parametrize("zone, tag, name, cantons", ARCHIVES_OIL)
def test_oil_lects_follow_the_archives_nationales_map(zone, tag, name, cantons):
    from linguatag._lects import lect_places
    total = sum(cantons.values())
    places = lect_places(tag)
    assert places["regions"] == sorted(f"FR-{code}" for code in cantons)
    assert (places["islands"], places["cities"], places["areas"]) == ([], [], [])
    assert set(places["refs"]) == set(places["regions"])
    for code, count in cantons.items():
        assert places["refs"][f"FR-{code}"] == [
            f"{BN}zone {zone} {name}, {count} of {total} cantons in FR-{code}",
            f"{ET}zone {zone} {name}, FR-{code} holds the representative point of {count} cantons"]
    assert list(places["works"]) == ["Billy & Nadiras n.d.", "Etalab 2024"]


@pytest.mark.parametrize("tag, parent", [
    ("roa-x-francien", "x-clade-cent2283"), ("nrf-x-normand", "nrf"), ("roa-x-gallo", "x-clade-cent2283"),
    ("roa-x-manceau", "x-clade-cent2283"), ("roa-x-angevin", "x-clade-cent2283"),
    ("roa-x-poitevin", "x-clade-cent2283"), ("roa-x-saintong", "x-clade-cent2283"),
    ("roa-x-tourange", "x-clade-cent2283"), ("roa-x-percher", "x-clade-cent2283"),
    ("roa-x-orleanai", "x-clade-cent2283"), ("roa-x-berricho", "x-clade-cent2283"),
    ("roa-x-bourbonn", "x-clade-cent2283"), ("roa-x-bourguig", "x-clade-cent2283"),
    ("roa-x-comtois", "x-clade-cent2283")])
def test_archives_oil_lects_have_a_sourced_parent(tag, parent):
    assert linguatag.parent(tag) == parent
    assert tag in _raw_data("genealogy.json")["sources"]


def test_wallon_holds_the_one_canton_of_givet():
    from linguatag._lects import lect_places
    places = lect_places("wa-x-wallon")
    assert linguatag.parent("wa-x-wallon") == "wa"
    assert places["regions"] == ["FR-08"]
    assert (places["cities"], places["areas"]) == (["Givet", "Fumay", "Revin"], ["Romance Belgium"])
    assert places["refs"] == {place: [WA] for place in places["cities"] + places["areas"]} | {"FR-08": [
        BN + "zone 1.2 wallon, 1 of 1 cantons in FR-08",
        ET + "zone 1.2 wallon, FR-08 holds the representative point of 1 cantons"]}
    assert list(places["works"]) == ["Billy & Nadiras n.d.", "Bénit 2002", "Etalab 2024"]


def test_a_lect_place_with_refs_is_in_exactly_one_list():
    from linguatag._lects import lect_places
    for tag, entry in linguatag._bcp47._raw_data("lects.json")["lects"].items():
        places = lect_places(tag)
        lists = [places[key] for key in ("regions", "islands", "cities", "areas")]
        for place in places["refs"]:
            assert sum(place in names for names in lists) == 1, (tag, place)


def test_lect_places_gives_the_named_areas_of_hindostani():
    from linguatag._lects import lect_places
    places = lect_places("hi-x-hindosta")
    assert places["areas"] == ["Western Rohilkhand", "Upper Gangetic Doab"]
    assert places["cities"] == ["Ambala"]


def test_the_de_de_start_year_is_the_start_of_early_new_high_german():
    source = _raw_data("times.json")["sources"]["de-DE"]
    assert "Jänich 2026" in source
    assert "p. 77" in source
    assert "das Mhd. von 1050 bis 1350, das Fnhd. von 1350 bis 1650 und das Nhd. von 1650 bis 1950" in source
    assert "Early New High German" in source
    assert "1650" in source
    assert not source.startswith("NOT FOUND")
    assert temporal_distance("de-DE", "kab") == pytest.approx(1 - (2025 - 1857) / (2025 - 1350))


def test_the_es_es_start_year_is_a_century_bound_with_a_competing_view():
    source = _raw_data("times.json")["sources"]["es-ES"]
    assert "Flores & Melis 2015" in source
    assert "p. 11" in source
    assert "starting during the 16th and 17th centuries and continuing until the present" in source
    assert "lower bound" in source
    assert "traditional two-period division" in source
    assert "premature" in source
    assert "Sánchez Lancis 2001" in source
    assert "p. 399" in source
    assert "siglo XVIII" in source
    assert not source.startswith("NOT FOUND")
    assert temporal_distance("es-ES", "kab") == pytest.approx(1 - (2025 - 1857) / (2025 - 1500))


PAPERS = Path.home() / "Vault" / "TigreGotico" / "Papers"


def _saved_text(path):
    """The visible text of a saved HTML page, with runs of white space folded."""
    raw = re.sub(r"<(script|style)[^>]*>.*?</\\1>", "", path.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))


@pytest.mark.parametrize("tag, parent_tag, work, page, phrase", [
    ("it-IT", "x-clade-italorom", "Hajek & Stevens 2008", "printed p. 519",
     "The normative variety of standard Italian is historically a variety of Central Italo-Romance"),
    ("es-ES", "es-ES-x-medieval", "Melis, Flores & Bogard 2003", "printed p. 1",
     "establecen dos grandes etapas en su evolución: el español medieval y el español moderno"),
    ("da", "x-clade-sout3248", "dani1285-classification", "nort3160/sout3248",
     "Recorded dissent: Gooskens 2020"),
    ("sv", "x-clade-east2781", "swed1254-classification", "nort3266/east2780/east2781",
     "Figure 32.1"),
    ("es-CO", "es-ES", "Montes Giraldo 1982", "printed p. 50, note 11",
     "del andaluz y las variantes americanas, derivados, en lo esencial, del sistema castellano"),
])
def test_edge_record_cites_work_page_and_quote(tag, parent_tag, work, page, phrase):
    assert parent(tag) == parent_tag
    source = _raw_data("genealogy.json")["sources"][tag]
    assert work in source
    assert page in source
    assert phrase in source
    assert "Catalog only" not in source


def test_the_es_es_edge_record_cites_alvarez_rodriguez_with_his_caveat():
    source = _raw_data("genealogy.json")["sources"]["es-ES"]
    assert "Álvarez Rodríguez 2000, Español antiguo frente a castellano antiguo, CLAC 2:3-12, printed p. 4" in source
    assert "«de castellano pasa a ser y a llamarse español»" in source
    assert "«no se originó solamente al norte de Burgos, sino también en la Rioja. León y Aragón»" in source
    assert "León and Aragón also feed it" in source
    assert "Melis, Flores & Bogard 2003" in source and "printed p. 1" in source
    assert "the source does not use the word descends" in source


ALVAREZ = PAPERS / "Languages" / "Romance" / "lineage" / "alvarez_rodriguez2000_espanol_antiguo_frente_castellano_antiguo_clac2.txt"


@pytest.mark.skipif(not ALVAREZ.is_file(), reason="the saved Álvarez Rodríguez 2000 text is not on this machine")
def test_the_saved_alvarez_text_has_the_quote_on_printed_page_4_and_the_caveat_in_the_abstract():
    lines = ALVAREZ.read_text(encoding="utf-8").splitlines()
    # A page header is the first line that holds only the page number; later such lines are footnote numbers.
    marks = {}
    for i, line in enumerate(lines):
        if line.strip() in {"4", "5"}:
            marks.setdefault(line.strip(), i)
    page4 = re.sub(r"\s+", " ", " ".join(lines[marks["4"]:marks["5"]]))
    assert "de castellano pasa a ser y a llamarse español" in page4
    abstract = re.sub(r"\s+", " ", " ".join(lines[:marks["4"]]))
    assert "no se originó solamente al norte de Burgos, sino también en la Rioja. León y Aragón" in abstract


# The rows of Glottolog 5.4 values.csv (cldf-v5.4), `<glottocode>-classification`, from the root down.
GLOTTOLOG_CLASSIFICATION = {
    "da": ("dani1285", "indo1319/clas1257/germ1287/nort3152/nort3160/sout3248"),
    "sv": ("swed1254", "indo1319/clas1257/germ1287/nort3152/nort3160/nort3266/east2780/east2781"),
    "nb": ("norw1259", "indo1319/clas1257/germ1287/nort3152/nort3160/west2805/norw1258"),
    "nn": ("norw1262", "indo1319/clas1257/germ1287/nort3152/nort3160/west2805/norw1258"),
    "is": ("icel1247", "indo1319/clas1257/germ1287/nort3152/nort3160/west2805/icel1246"),
    "fo": ("faro1244", "indo1319/clas1257/germ1287/nort3152/nort3160/west2805/icel1246"),
}


@pytest.mark.parametrize("tag", sorted(GLOTTOLOG_CLASSIFICATION))
def test_north_germanic_chain_has_the_glottolog_codes_in_order(tag):
    own, line = GLOTTOLOG_CLASSIFICATION[tag]
    nodes = _genealogy()
    chain = [c for node in [tag, *ancestors(tag)] if (c := nodes[node].get("glottolog_code"))]
    # The data has no node for Classical Indo-European [clas1257].
    expected = [own, *reversed([c for c in line.split("/") if c != "clas1257"])]
    assert chain == expected


def test_danish_and_swedish_hang_from_their_glottolog_clades():
    assert parent("da") == "x-clade-sout3248"
    assert parent("sv") == "x-clade-east2781"
    assert parent("x-clade-sout3248") == parent("x-clade-nort3266") == "gem-x-north"
    assert "x-clade-eastnord" not in _genealogy()
    assert family_path("da") == family_path("sv") == family_path("no")


def test_danish_is_nearer_to_bokmal_than_to_swedish_and_ties_swedish_with_icelandic():
    assert ancestry_similarity("da", "nb") > ancestry_similarity("da", "sv")
    assert ancestry_similarity("da", "sv") == ancestry_similarity("da", "is")


def test_the_danish_and_swedish_records_quote_glottolog_and_keep_gooskens_as_dissent():
    sources = _raw_data("genealogy.json")["sources"]
    for tag in ("da", "sv"):
        assert "Recorded dissent: Gooskens 2020" in sources[tag]
        assert "printed p. 763" in sources[tag]
    for tag, code in [("x-clade-sout3248", "sout3248"), ("x-clade-nort3266", "nort3266"),
                      ("x-clade-east2780", "east2780"), ("x-clade-east2781", "east2781")]:
        assert code in sources[tag] and "classification line" in sources[tag]
        assert _genealogy()[tag]["glottolog_code"] == code and _genealogy()[tag]["clade"] is True


def test_colombian_spanish_keeps_its_parent_and_its_lects():
    assert parent("es-CO") == "es-ES"
    assert "x-clade-cast1243" not in _genealogy()
    assert ancestors("es-CO-x-paisa")[:2] == ["es-CO", "es-ES"]
    source = _raw_data("genealogy.json")["sources"]["es-CO"]
    assert "Inference: es-ES starts in 1500" in source
    assert "«sistema castellano»" in source
    assert _raw_data("times.json")["years"]["es-ES"][0] == 1500


def test_extremaduran_start_year_cites_its_earliest_dated_text():
    assert _raw_data("times.json")["years"]["ext"] == [1579, None]
    source = _raw_data("times.json")["sources"]["ext"]
    for phrase in ("González Salgado 2009", "pp. 364-365", "Frago 1999", "1579", "Juan de Villalobos",
                   "perfectos de tipo leonés", "Inference:", "1574", "December 1882"):
        assert phrase in source


def test_barranquenho_starts_after_its_extremaduran_adstrate():
    years = _raw_data("times.json")["years"]
    assert years["ext"][0] <= years["ext-PT-x-barranco"][0]


def test_cantonese_start_year_cites_its_earliest_work():
    assert _raw_data("times.json")["years"]["yue"] == [1828, None]
    source = _raw_data("times.json")["sources"]["yue"]
    for phrase in ("CUHK 2018", "printed p. 3", "footnote 2", "the earliest extant work in Cantonese",
                   "Yue\u2019ou", "Zhao Ziyong", "1828", "vernacular", "classical"):
        assert phrase in source
    assert temporal_distance("zh-HK", "yue") == 0.0


def test_hong_kong_cantonese_reads_the_sinitic_level():
    assert family_path("zh-HK") == ("Sino-Tibetan", "Sinitic")
    assert ancestors("yue") == ["ltc", "och", "x-clade-sini1245", "sit"]
    assert ancestors("zh-HK") == ancestors("yue")


def test_cantonese_is_a_sister_of_mandarin_wu_and_gan():
    # Glottolog 5.4 puts yuec1235, mand1415, wuch1236 and ganc1239 under Middle-Modern Sinitic [midd1354].
    assert parent("yue") == parent("zh") == parent("wuu") == parent("gan") == "ltc"
    assert ancestry_similarity("yue", "zh") == ancestry_similarity("zh", "wuu")
    assert ancestry_similarity("yue", "zh") > ancestry_similarity("yue", "nan")


def test_hakka_descends_from_middle_chinese():
    assert ancestors("hak") == ["ltc", "och", "x-clade-sini1245", "sit"]
    assert ancestors("hak-Latn-x-phak-fa-su")[1:] == ancestors("hak")


def test_hakka_is_a_sister_of_mandarin_and_cantonese():
    # Glottolog 5.4 puts hakk1236 under Middle-Modern Sinitic [midd1354], as it puts mand1415 and yuec1235.
    assert parent("hak") == parent("zh") == parent("yue") == "ltc"
    assert ancestry_similarity("hak", "zh") == ancestry_similarity("zh", "wuu")
    assert ancestry_similarity("hak", "yue") == ancestry_similarity("yue", "zh")
    assert ancestry_similarity("hak", "zh") > ancestry_similarity("hak", "nan")


def test_hakka_parent_cites_its_middle_chinese_source():
    source = _raw_data("genealogy.json")["sources"]["hak"]
    for phrase in ("Sagart 2002", "PDF p. 6", "southern variety of Late Middle Chinese",
                   "hakk1236-classification", "sino1245/sini1245/clas1255/midd1354", "ltc"):
        assert phrase in source


def test_cantonese_parent_cites_its_middle_chinese_source():
    source = _raw_data("genealogy.json")["sources"]["yue"]
    for phrase in ("Sung 2026", "printed p. 16", "From Middle Chinese to present-day Yue dialects",
                   "sino1245/sini1245/clas1255/midd1354/yuep1234/sout3432", "ltc"):
        assert phrase in source


def test_cantonese_period_starts_in_1828():
    # zh runs from 1300; the overlap is 2025 - 1828 = 197 years of a 725-year span.
    assert temporal_distance("yue", "zh") == pytest.approx(1 - 197 / 725)
    assert temporal_distance("yue", "zh", reference_year=1828) == 1.0


@pytest.mark.parametrize("tag, parent_tag", [
    # Glottolog 5.4: Luric [luri1252] is under Luric-Dezfulic [luri1257], under
    # Modern Southwestern Iranian [mode1259], under Middle-Modern Persian
    # [midd1352], under Southwestern Iranian [sout3157], under Iranian.
    ("lrc", "x-clade-luri1252"),
    ("luz", "x-clade-luri1252"),
    ("bqi", "x-clade-luri1252"),
    ("x-clade-luri1252", "x-clade-luri1257"),
    ("x-clade-luri1257", "x-clade-mode1259"),
    ("x-clade-mode1259", "x-clade-midd1352"),
    ("x-clade-midd1352", "x-clade-sout3157"),
    ("x-clade-sout3157", "x-clade-ira-west"),
    ("x-clade-ira-west", "ira"),
    # Borjian 2004, p. 296: Mazandarani is Northwestern, not Southwestern.
    ("mzn", "x-clade-nort3177"),
    ("x-clade-nort3177", "x-clade-ira-west"),
])
def test_luri_sits_under_southwestern_iranian_beside_persian(tag, parent_tag):
    assert linguatag.parent(tag) == parent_tag


@pytest.mark.parametrize("tag", ["lrc", "luz", "bqi"])
def test_luri_family_path_names_the_southwestern_iranian_levels(tag):
    # Taheri-Ardali, Borjian and Anonby 2025, p. 554: Bakhtiari is «classified
    # as Southwestern within the Iranian family».
    assert linguatag.family_path(tag) == (
        "Indo-European", "Indo-Iranian", "Iranian", "Southwestern Iranian",
        "Middle-Modern Persian", "Modern Southwestern Iranian",
        "Luric-Dezfulic", "Luric")
    assert linguatag.family_path("mzn") == ("Indo-European", "Indo-Iranian", "Iranian")


def test_the_three_luri_languages_are_not_descendants_of_persian():
    for tag in ("lrc", "luz", "bqi"):
        assert "fa" not in linguatag.ancestors(tag)
        assert "pal" not in linguatag.ancestors(tag)
    assert linguatag.ancestors("lrc")[:5] == [
        "x-clade-luri1252", "x-clade-luri1257", "x-clade-mode1259",
        "x-clade-midd1352", "x-clade-sout3157"]


WESTERN = "x-clade-west2812"
EASTERN = "x-clade-east2726"


@pytest.mark.parametrize("tag, parent_tag", [
    # Grierson 1916, LSI IX part I, p. 1: five dialects of Western Hindi.
    ("bgc", WESTERN), ("bra", WESTERN), ("bjj", WESTERN), ("bns", WESTERN),
    # Grierson 1904, LSI VI, p. 1: three main dialects of Eastern Hindi.
    ("awa", EASTERN), ("bfy", EASTERN), ("hne", EASTERN),
    (WESTERN, "psu-x-apabhram"), (EASTERN, "psu-x-apabhram"),
    # Grierson 1908, LSI IX part II, pp. 16-17: the Marwari groups.
    ("gdx", "mwr-x-southern"), ("mki", "mwr-x-western"),
    ("bgq", "mwr-x-northern"), ("swv", "mwr-x-northern"),
    ("hi", "psu-x-apabhram"),
])
def test_hindi_dialects_and_marwari_sub_dialects_hang_where_grierson_puts_them(tag, parent_tag):
    assert parent(tag) == parent_tag


@pytest.mark.parametrize("tag", ["bgc", "bra", "bjj", "bns", "awa", "bfy", "hne", "gdx", "mki", "bgq", "swv"])
def test_the_hindi_and_marwari_dialects_hold_the_indo_aryan_level(tag):
    assert family_path(tag)[:3] == ("Indo-European", "Indo-Iranian", "Indo-Aryan")


@pytest.mark.parametrize("tag, last", [(WESTERN, "Western Hindi"), (EASTERN, "Eastern Hindi")])
def test_the_hindi_clades_name_their_level(tag, last):
    assert family_path(tag) == ("Indo-European", "Indo-Iranian", "Indo-Aryan", last)


@pytest.mark.parametrize("tag, clade", [("bgc", WESTERN), ("bra", WESTERN), ("bjj", WESTERN), ("bns", WESTERN),
                                        ("awa", EASTERN), ("bfy", EASTERN), ("hne", EASTERN)])
def test_a_hindi_dialect_reaches_hindi_through_apabhramsa(tag, clade):
    assert ancestors(tag)[:2] == [clade, "psu-x-apabhram"]
    # The dialect parts from hi below the Indo-Aryan level, where bn parts from it.
    assert ancestry_similarity("hi", tag) > ancestry_similarity("hi", "bn")


@pytest.mark.parametrize("tag, quote", [
    ("x-clade-west2812", "Grierson 1916, LSI vol. IX part I, p. 1: «Western Hindi has five dialects,—Hindōstānī, Bāṅgarū, Braj Bhākhā, Kanaujī, and Bundēlī.»"),
    ("x-clade-east2726", "Grierson 1904, LSI vol. VI, p. 1: «This language, which includes three main dialects, Awadhī, Baghēlī, and Chhattīsgaṛhī»"),
    ("bgc", "Grierson 1916, LSI vol. IX part I, p. 1: «Bāṅgarū is the dialect of Western Hindī which is spoken in the Eastern Panjab."),
    ("bra", "Grierson 1916, LSI vol. IX part I, p. 1: «Braj Bhākhā is the dialect of the west central Dōāb"),
    ("bjj", "Grierson 1916, LSI vol. IX part I, p. 1: «Kanaujī is really a form of Braj Bhākhā"),
    ("bns", "Grierson 1916, LSI vol. IX part I, p. 1: «Bundēlī is spoken in Gwalior and Bundelkhand."),
    ("awa", "Grierson 1904, LSI vol. VI, p. 1: «This language, which includes three main dialects, Awadhī, Baghēlī, and Chhattīsgaṛhī»"),
    ("bfy", "Grierson 1904, LSI vol. VI, p. 1: «Indeed, Baghēlī differs so little from Awadhī"),
    ("hne", "Grierson 1904, LSI vol. VI, p. 1: «This language, which includes three main dialects, Awadhī, Baghēlī, and Chhattīsgaṛhī»"),
    ("gdx", "Grierson 1908, LSI vol. IX part II, p. 17"),
    ("mki", "Grierson 1908, LSI vol. IX part II, p. 16: «which are grouped together as Western Mārwāṛī»"),
    ("bgq", "Grierson 1908, LSI vol. IX part II, p. 17"),
    ("swv", "Grierson 1908, LSI vol. IX part II, p. 16: «Shekhawati of Jaipur»"),
])
def test_a_hindi_or_marwari_edge_cites_grierson_with_its_page(tag, quote):
    assert quote in _raw_data("genealogy.json")["sources"][tag]


@pytest.mark.parametrize("tag", ["bgc", "hne"])
def test_the_weighted_parent_link_follows_the_clade(tag):
    node = _raw_data("genealogy.json")["nodes"][tag]
    assert node["ancestors"][0][:2] == [node["parent"], "parent"]


def test_persian_and_luri_meet_under_middle_modern_persian():
    # Glottolog 5.4 values.csv: pahl1241 (Pahlavi) is directly under midd1352,
    # as are mode1259 and so west2369 (Persian) and luri1252 (Luri).
    assert parent("pal") == "x-clade-midd1352"
    shared = set(ancestors("fa")) & set(ancestors("lrc"))
    assert "x-clade-midd1352" in shared
    assert ancestors("fa").index("x-clade-midd1352") < ancestors("fa").index("ira")
    assert "x-clade-midd1352" not in ancestors("mzn")


def test_old_persian_stays_a_weighted_ancestor_of_middle_persian():
    # Glottolog puts oldp1254 under sout3157 and has no edge to pahl1241, so
    # the descent stays a weighted link and is not a parent.
    assert "peo" not in ancestors("pal")
    # Shared x-clade-sout3157 (5 branch points from the root); Indo-European has height 12: 0.75 ** 7.
    assert ancestry_similarity("fa", "peo") == pytest.approx(0.13348388671875)


def test_persian_and_luri_part_at_the_start_of_middle_persian():
    # The two lines part under the Middle-Modern Persian clade (6 branch points: ira, the Western Iranian
    # clade and x-clade-sout3157 now branch): 0.75 ** (12 - 6).
    assert ancestry_similarity("fa", "lrc") == pytest.approx(0.177978515625)


@pytest.mark.parametrize("tag", ["la-x-hispania", "la-x-gallia", "eml", "mxi"])
def test_western_romance_nodes_hang_from_the_western_romance_clade(tag):
    # Glottolog 5.4 values.csv: roma1334/ital1285/west2813 holds port1283,
    # stan1290, emil1243 and moza1249, but not east2714.
    assert parent(tag) == "x-clade-west2813"


def test_portuguese_and_french_share_a_node_that_romanian_does_not():
    western = "x-clade-west2813"
    assert western in ancestors("pt-PT") and western in ancestors("fr-FR")
    assert western not in ancestors("ro-RO")
    assert ancestors("pt-PT").index(western) < ancestors("pt-PT").index("x-clade-roma1334")
    assert parent(western) == "x-clade-ital1285"
    assert family_path(western) == ("Indo-European", "Italic", "Romance")


# Chains read by hand from the Glottolog 5.4 classification lines (cldf-v5.4/values.csv):
# stan1289 .../west2813/shif1234/sout3183; luxe1241 and east2295 .../west2793/high1289/fran1268/...;
# oldh1241 .../west2793/high1289/high1286; tach1250 afro1255/berb1260/kaby1244/atla1275;
# stan1324 .../atla1275/cent2194 (cent2194 is the language tzm); tari1263 and tach1249
# afro1255/berb1260/grea1296/zena1250.
@pytest.mark.parametrize("tag, chain, code", [
    ("ca-x-medieval", ["la-x-hispania", "x-clade-west2813"], "sout3183"),
    ("goh", ["x-clade-high1289", "gem-x-west"], "high1289"),
    ("lb", ["x-clade-fran1268", "x-clade-high1289", "gem-x-west"], "fran1268"),
    ("yi", ["x-clade-fran1268", "x-clade-high1289", "gem-x-west"], "fran1268"),
    ("shi", ["x-clade-atla1275", "ber-x-kabyle-atlas", "ber"], "atla1275"),
    ("tzm", ["x-clade-atla1275", "ber-x-kabyle-atlas", "ber"], "cent2194"),
    ("zgh", ["tzm", "x-clade-atla1275", "ber-x-kabyle-atlas", "ber"], "cent2194"),
    ("rif", ["x-clade-zena1250", "x-clade-grea1296", "ber"], "zena1250"),
    ("shy", ["x-clade-zena1250", "x-clade-grea1296", "ber"], "zena1250"),
])
def test_a_tree_gap_edge_follows_glottolog_and_names_its_source(tag, chain, code):
    assert ancestors(tag)[:len(chain)] == chain
    source = _raw_data("genealogy.json")["sources"][tag]
    assert "Glottolog 5.4" in source and f"[{code}]" in source and "Inference:" in source


@pytest.mark.parametrize("tag, code", [
    ("x-clade-high1289", "high1289"), ("x-clade-fran1268", "fran1268"), ("x-clade-atla1275", "atla1275"),
    ("x-clade-grea1296", "grea1296"), ("x-clade-zena1250", "zena1250"),
])
def test_a_tree_gap_clade_carries_its_glottocode_and_source(tag, code):
    assert catalog_ids(tag) == {"glottolog_code": code}
    assert _raw_data("genealogy.json")["nodes"][tag]["clade"] is True
    assert f"[{code}]" in _raw_data("genealogy.json")["sources"][tag]


@pytest.mark.parametrize("tag", ["ca-x-medieval", "tzm", "zgh", "rif", "shy"])
def test_a_moved_node_has_its_parent_field_and_parent_link_in_agreement(tag):
    node = _raw_data("genealogy.json")["nodes"][tag]
    links = [target for target, kind, _ in node["ancestors"] if kind == "parent"]
    assert links == [node["parent"]]


# Chains read by hand from the Glottolog 5.4 classification lines (cldf-v5.4/values.csv):
# ital1282 .../roma1334/ital1285/ital1286/ital1287/cent2427;
@pytest.mark.parametrize("tag, chain, code", [
    ("la-x-italia", ["x-clade-ital1285", "x-clade-roma1334"], "ital1285"),
    ("x-clade-west2813", ["x-clade-ital1285", "x-clade-roma1334"], "ital1285"),
])
def test_a_tree_gap_edge_of_the_second_round_follows_glottolog(tag, chain, code):
    assert ancestors(tag)[:len(chain)] == chain
    source = _raw_data("genealogy.json")["sources"][tag]
    assert "Glottolog 5.4" in source and f"[{code}]" in source and "Inference:" in source


def test_italo_western_romance_is_a_clade_with_its_glottocode_and_source():
    assert catalog_ids("x-clade-ital1285") == {"glottolog_code": "ital1285"}
    assert _raw_data("genealogy.json")["nodes"]["x-clade-ital1285"]["clade"] is True
    assert "[ital1285]" in _raw_data("genealogy.json")["sources"]["x-clade-ital1285"]


def test_italian_and_romanian_part_above_italian_and_french():
    # Italian and French part at Italo-Western Romance; Romanian parts at Romance.
    assert ancestry_similarity("it-IT", "fr-FR") > ancestry_similarity("it-IT", "ro-RO")


def test_occitan_hangs_from_the_southwestern_shifted_romance_node_and_its_record_keeps_the_dissent():
    assert ancestors("oc-provenc")[:3] == ["oc", "la-x-hispania", "x-clade-west2813"]
    assert family("oc") == family("oc-provenc") == "Indo-European > Italic > Romance"
    assert catalog_ids("la-x-hispania")["glottolog_code"] == "sout3183"
    record = _raw_data("genealogy.json")["sources"]["oc"]
    assert "occi1239-classification" in record and "sout3183" in record
    assert "Recorded dissent: Cerquiglini 1999" in record and "Sichel-Bazin, Buthke & Meisenburg 2012" in record


def test_gujarati_and_rajasthani_share_the_glottolog_clade_below_the_nagara_apabhramsa():
    nodes = _raw_data("genealogy.json")["nodes"]
    assert nodes["x-clade-guja1255"]["parent"] == "inc-x-nagara"
    assert nodes["x-clade-guja1255"]["glottolog_code"] == "guja1255" and nodes["x-clade-guja1255"]["clade"] is True
    assert nodes["inc-x-gaurjara"]["parent"] == nodes["inc-x-avantya"]["parent"] == "x-clade-guja1255"
    assert ancestors("gu")[:3] == ["inc-x-gaurjara", "x-clade-guja1255", "inc-x-nagara"]
    record = _raw_data("genealogy.json")["sources"]["x-clade-guja1255"]
    assert "raja1256-classification" in record and "p. 21" in record and "Tessitori 1914" in record
    assert "inc-x-avantya, which hangs from x-clade-guja1255" in _raw_data("genealogy.json")["sources"]["mwr"]
    assert "inc-x-owr" not in _raw_data("genealogy.json")["sources"]["mwr"].split("and raj hangs from")[1]


@pytest.mark.parametrize("tag", ["la-x-italia"])
def test_a_second_round_node_has_its_parent_field_and_parent_link_in_agreement(tag):
    node = _raw_data("genealogy.json")["nodes"][tag]
    links = [target for target, kind, _ in node["ancestors"] if kind == "parent"]
    assert links == [node["parent"]]


def test_no_source_record_runs_a_citation_into_the_next_sentence():
    run_together = re.compile(r"[a-z0-9\]\)] (?:Glottolog 5\.4|Inference:)")
    sources = _raw_data("genealogy.json")["sources"]
    assert [tag for tag in ("ca-x-medieval", "goh", "lb") if run_together.search(sources[tag])] == []


def test_nepali_hangs_from_the_northern_zone_clade_under_the_nagara_apabhramsa():
    data = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "genealogy.json").read_text(encoding="utf-8"))
    nodes, sources = data["nodes"], data["sources"]
    assert nodes["ne"]["parent"] == "x-clade-indo1310"
    assert nodes["x-clade-indo1310"]["parent"] == "inc-x-nagara"
    assert nodes["x-clade-indo1310"]["glottolog_code"] == "indo1310"
    assert nodes["x-clade-indo1310"]["clade"] is True
    record = sources["x-clade-indo1310"]
    assert "Gujarati, Sindhi, Lahnda, Panjabi, and Hindi" in record and "p. xiii" in record
    assert "distinctly allied to Rājasthānī" in record and "p. 15" in record
    assert "Āvantya Apabhraṁśa" in record and "p. 127" in record
    assert "midl1245/indo1310/east1436" in record
    assert "hind1269-classification" in record and "guja1252-classification" in record
    assert "sources differ" in record and "Masica 1991" in record
    assert "x-clade-indo1310" in sources["ne"]


def test_the_fr_fr_start_year_cites_scholarly_sources():
    source = json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "times.json").read_text(encoding="utf-8"))["sources"]["fr-FR"]
    assert "Marnette 2024" in source
    assert "Considered the first text in early Old French (OF), the Strasbourg Oaths (842)" in source
    assert "closer to Gallo-Romance than to OF" in source
    assert "Wright 2003" in source
    assert "WIKIPEDIA-ONLY" not in source
    assert "Université Montpellier 3" in source
    assert "no named author" in source and "secondary source" in source
    assert 'Les Serments de Strasbourg (842) constituent le plus ancien texte "français" conservé' in source
    assert "14 février 842" in source
    assert "unanimes pour indiquer que les Serments appartiennent au gallo-roman" in source
    assert "oldest surviving Gallo-Romance text, by tradition the first French one" in source
    assert "Cerquiglini 2013: 107, cited by the page" in source
    assert "roman original (842)" in source and "makes no first-text claim" in source


@pytest.mark.skipif(not (PAPERS / "Languages" / "Romance" / "French" / "montpellier3_langues_romanes_serments_de_strasbourg.html").is_file(),
                    reason="the saved Montpellier 3 page is not on this machine")
def test_the_saved_french_pages_say_what_the_fr_fr_record_quotes():
    french = PAPERS / "Languages" / "Romance" / "French"
    page = _saved_text(french / "montpellier3_langues_romanes_serments_de_strasbourg.html")
    assert 'Les Serments de Strasbourg (842) constituent le plus ancien texte "français" conservé' in page
    assert "cérémonie solennelle du 14 février 842" in page
    assert "les linguistes sont aujourd'hui unanimes pour indiquer que les Serments appartiennent au gallo-roman" in page
    assert "Cerquiglini (2013 : 107)" in page
    assert "roman original (842)" in _saved_text(french / "cefan_laval_serments_de_strasbourg.html")


# Coordinates: Glottolog 5.4 (cldf-v5.4/languages.csv) languoid lat/long, except `es-CO`:
# Bogotá city centre, 4.711 N 74.072 W (GeoNames), since Glottolog has no Colombian Spanish languoid.
# hi hind1269 (25.0, 77.0); de-DE stan1295 German (48.649, 12.4676); kab kaby1243 (36.4103, 4.76137);
# pt-PT stan1329 (39.91, -8.1); rwr marw1260 Marwari (India) (27.002, 75.0656); bn beng1280 (24.0, 90.0).
@pytest.mark.parametrize("tag, lat, lon", [
    ("es-CO", 4.711, -74.072), ("de-DE", 48.649, 12.4676), ("hi", 25.0, 77.0),
    ("kab", 36.4103, 4.76137), ("pt-PT", 39.91, -8.1), ("rwr", 27.002, 75.0656), ("bn", 24.0, 90.0),
])
def test_a_leader_place_is_near_its_glottolog_point(tag, lat, lon):
    places = _raw_data("places.json")["places"]
    (lat1, lon1), (lat2, lon2) = (map(math.radians, point) for point in (places[_key(tag)], (lat, lon)))
    angle = math.acos(math.sin(lat1) * math.sin(lat2)
                      + math.cos(lat1) * math.cos(lat2) * math.cos(lon2 - lon1))
    assert 6371.0088 * angle < 100


def test_marwari_has_the_point_of_its_default_member():
    import math
    from linguatag import geographic_distance
    assert geographic_distance("mwr", "rwr", normalize=False) == 0
    # Haversine on the Glottolog 5.4 points: rwr (marw1260) and hi (hind1269).
    lat1, lon1, lat2, lon2 = map(math.radians, (27.002, 75.0656, *_place("hi")))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    expected = 2 * 6371.0088 * math.asin(math.sqrt(h))
    assert geographic_distance("mwr", "hi", normalize=False) == pytest.approx(expected, rel=0.1)


def _place(tag):
    return json.loads((Path(__file__).parent.parent / "linguatag" / "data" / "places.json")
                      .read_text(encoding="utf-8"))["places"][tag]


FUNCHAL = "Paulino 2016: PDF p. 21 «Região do Funchal (Ilha da Madeira, Arquipélago da Madeira)»"


def test_madeira_places_cite_the_page_that_names_madeira():
    from linguatag._lects import lect_places
    places = lect_places("pt-PT-x-madeira")
    assert places["refs"] == {
        "PT-30": [FUNCHAL], "Madeira": [FUNCHAL], "Funchal": ["Paulino 2016: PDF p. 29"]}


def test_alemannic_lect_names_only_places_with_a_label_on_the_map():
    from linguatag._lects import lect_places
    places = lect_places("de-x-alemanni")
    assert places["regions"] == []
    assert places["cities"] == ["Freiburg i. Breisgau", "Augsburg"]
    assert places["refs"] == {
        "Freiburg i. Breisgau": ["Lameli 2008: PDF p. 3 (Karte 1)"],
        "Augsburg": ["Lameli 2008: PDF p. 3 (Karte 1)"]}


def test_tuscan_livorno_cites_the_section_that_names_the_livornese_variety():
    from linguatag._lects import lect_places
    assert lect_places("it-IT-x-toscana")["refs"]["Livorno"] == [
        "Calamai 2011: §3.2 I principali tratti delle varietà più importanti «ora suddiviso in due differenti varietà, il lucchese e il pisano-livornese»"]


@pytest.mark.skipif(not (PAPERS / "Languages" / "Romance" / "Italian" / "treccani_edi_dialetti_toscani.html").is_file(),
                    reason="the saved Calamai 2011 page is not on this machine")
def test_the_saved_calamai_section_3_2_names_the_pisano_livornese_variety():
    text = _saved_text(PAPERS / "Languages" / "Romance" / "Italian" / "treccani_edi_dialetti_toscani.html")
    quote = "ora suddiviso in due differenti varietà, il lucchese e il pisano-livornese"
    heading = "I principali tratti delle varietà più importanti"
    # The heading occurs twice: in the table of contents and over the section.
    section = text[text.rindex(heading):text.index("Vitalità attuale e tendenze nell’uso del dialetto", text.rindex(heading))]
    assert quote in section


def test_no_node_under_the_gujarati_rajasthani_clade_is_in_the_glottolog_northern_zone():
    nodes = _raw_data("genealogy.json")["nodes"]

    def below(root):
        found, todo = set(), [root]
        while todo:
            todo = [tag for tag, node in nodes.items() if node.get("parent") in todo and tag not in found]
            found.update(todo)
        return found

    guja, northern = below("x-clade-guja1255"), below("x-clade-indo1310")
    assert {"gu", "raj", "mwr"} <= guja and "ne" in northern
    assert not guja & northern
    assert "x-clade-indo1310" not in guja
    assert "Recorded dissent: Grierson 1927" in _raw_data("genealogy.json")["sources"]["x-clade-indo1310"]


def test_fa_persian_is_south_western_by_chaining_two_sources():
    source = _raw_data("genealogy.json")["sources"]["fa"]
    assert "descended from Old Persian" in source
    assert "typical representative of South-Western Iranian" in source
    assert "x-clade-ira-west" in ancestors("fa")
    assert ancestors("fa").index("x-clade-sout3157") < ancestors("fa").index("x-clade-ira-west")


@pytest.mark.parametrize("tag", ["x-clade-ira-west", "x-clade-ira-east"])
def test_the_iranian_branch_clades_have_no_glottolog_code(tag):
    # Glottolog 5.4 has no Western or Eastern Iranian node.
    assert _raw_data("genealogy.json")["nodes"][tag]["glottolog_code"] is None
    assert _raw_data("genealogy.json")["nodes"][tag]["clade"] is True
    assert linguatag.parent(tag) == "ira"


@pytest.mark.parametrize("tag, code", [
    ("mzn", "maza1291"), ("glk", "gila1241"), ("tly", "taly1247"), ("zza", "zaza1246"), ("diq", "diml1238"),
    ("ku", "nort2641"), ("ckb", "cent1972"), ("bal", "balo1260"), ("xpr", "part1239"),
])
def test_northwestern_members_cite_their_glottolog_line(tag, code):
    # Glottolog 5.4 values.csv: each <code>-classification line passes through nort3177.
    assert f"{code}-classification" in _raw_data("genealogy.json")["sources"][tag]
    assert _raw_data("genealogy.json")["nodes"]["x-clade-nort3177"]["glottolog_code"] == "nort3177"


def test_the_sogdian_record_keeps_the_glottolog_dissent():
    source = _raw_data("genealogy.json")["sources"]["sog"]
    assert "Recorded dissent: Glottolog 5.4 puts sogd1245 under cent2317" in source
    assert "sogd1245-classification" in source
