"""The ``standards`` table of ``lects.json`` and the ``standard`` lect mode."""
import pytest

import linguatag._lects as lects
from linguatag import closest_lang, lang_distance, lect_steps
from linguatag._bcp47 import _raw_data
from linguatag._regions import with_default_region

PERSIAN = ["fa-x-early", "fa-x-enp", "fa-x-isfahani", "fa-x-kermani", "fa-x-khorasan",
           "fa-x-mashhadi", "fa-x-shirazi", "fa-x-tehran", "fa-x-yazdi"]
# The sources make these city lects sisters under fa; the shipped tree puts
# the other four under fa-x-tehran.
CITIES = ["fa-x-isfahani", "fa-x-kermani", "fa-x-khorasan", "fa-x-shirazi", "fa-x-tehran"]
TEHRAN = {"fa-IR": {"lects": ["fa-x-tehran"], "source": "test «x»"}}


def problems(table: dict) -> list:
    """What makes ``table`` an invalid ``standards`` table."""
    found, language_of = [], {}
    for key, entry in table.items():
        listed = entry["lects"]
        if with_default_region(key) != key:
            found.append(f"{key}: not in default-region form ({with_default_region(key)})")
        if not listed:
            found.append(f"{key}: no lect")
        if len({lect.lower() for lect in listed}) != len(listed):
            found.append(f"{key}: a lect is listed twice")
        source = entry.get("source", "")
        if "«" not in source or "»" not in source or not source.partition("«")[2].partition("»")[0].strip():
            found.append(f"{key}: the source holds no quote in «»")
        for lect in listed:
            if not lects.private_use(lect) or lect.lower() not in lects._known():
                found.append(f"{key}: {lect} is not a known lect")
            if lect.split("-")[0].lower() != key.split("-")[0].lower():
                found.append(f"{key}: {lect} is a lect of another language")
            language = language_of.setdefault(lect.lower(), key.split("-")[0].lower())
            if language != key.split("-")[0].lower():
                found.append(f"{lect} is the standard of two languages")
    return found


@pytest.fixture
def standards(monkeypatch):
    def use(table):
        table = {key.lower(): frozenset(lect.lower() for lect in entry["lects"])
                 for key, entry in table.items()}
        monkeypatch.setattr(lects, "_standards", lambda: table)
    return use


@pytest.fixture
def corrected_tree(monkeypatch):
    parents = dict(lects._parents())
    parents.update({city: "fa" for city in CITIES})
    monkeypatch.setattr(lects, "_parents", lambda: parents)
    lects._known.cache_clear()
    yield
    lects._known.cache_clear()


def winners(target, candidates, mode="standard"):
    return (closest_lang(target, candidates, lects=mode),
            closest_lang(target, candidates[::-1], lects=mode))


def test_the_shipped_table_is_valid():
    assert problems(_raw_data("lects.json")["standards"]) == []


@pytest.mark.parametrize("table", [
    {"fa-IR": {"lects": ["fa-x-nowhere"], "source": "test «x»"}},
    {"fa": {"lects": ["fa-x-tehran"], "source": "test «x»"}},
    {"fa-IR": {"lects": ["fa-x-tehran"], "source": ""}},
    {"fa-IR": {"lects": [], "source": "test «x»"}},
    {"fa-IR": {"lects": ["fa-x-tehran", "fa-x-tehran"], "source": "test «x»"}},
    {"fa-IR": {"lects": ["pt-PT-x-porto"], "source": "test «x»"}},
])
def test_a_bad_table_is_invalid(table):
    assert problems(table)


def test_the_shipped_entries():
    assert {key: entry["lects"] for key, entry in _raw_data("lects.json")["standards"].items()} == {
        "bn-IN": ["bn-x-central"],
        "da-DK": ["da-x-copenhag"],
        "it-IT": ["it-IT-x-toscana"],
        "pt-PT": ["pt-PT-x-lisbon", "pt-PT-x-coimbra"],
    }


def shipped_lects(prefix):
    return sorted(lect for lect in _raw_data("lects.json")["lects"] if lect.startswith(prefix))


# Dialect-mode winners (sorted order, reversed order) from origin/dev before the entries.
SHIPPED = [
    ("pt", "pt-PT-x-", {"pt-PT-x-coimbra", "pt-PT-x-lisbon"}, ("pt-PT-x-acores", "pt-PT-x-viana")),
    ("pt-PT", "pt-PT-x-", {"pt-PT-x-coimbra", "pt-PT-x-lisbon"}, ("pt-PT-x-acores", "pt-PT-x-viana")),
    ("bn-IN", "bn-x-", {"bn-x-central"}, ("bn-x-central", "bn-x-western")),
    ("da", "da-x-", {"da-x-copenhag"}, ("da-x-copenhag", "da-x-copenhag")),
    ("it", "it-IT-x-", {"it-IT-x-toscana"}, ("it-IT-x-marche", "it-IT-x-umbria")),
    ("it-IT", "it-IT-x-", {"it-IT-x-toscana"}, ("it-IT-x-marche", "it-IT-x-umbria")),
]


@pytest.mark.parametrize("target", ["bn", "bn-BD"])
def test_bengali_of_bangladesh_has_no_standard_entry(target):
    """The Kolkata standard is cited for India only; the Dhaka standard has no entry yet."""
    candidates = shipped_lects("bn-x-")
    assert winners(target, candidates) == winners(target, candidates, "dialect")


@pytest.mark.parametrize("target,prefix,standard,dialect", SHIPPED)
def test_the_shipped_standard_wins_and_the_dialect_mode_is_unchanged(target, prefix, standard, dialect):
    candidates = shipped_lects(prefix)
    assert set(winners(target, candidates)) <= standard
    assert winners(target, candidates, "dialect") == dialect


def test_the_first_of_two_shipped_standards_wins():
    candidates = shipped_lects("pt-PT-x-")
    for target in ("pt", "pt-PT"):
        assert winners(target, candidates) == ("pt-PT-x-coimbra", "pt-PT-x-lisbon")


@pytest.mark.parametrize("target", ["fa", "fa-IR"])
def test_the_standard_lect_wins_in_either_order(standards, target):
    standards(TEHRAN)
    assert winners(target, ["fa-x-isfahani", "fa-x-tehran"]) == ("fa-x-tehran", "fa-x-tehran")
    assert winners(target, PERSIAN) == ("fa-x-tehran", "fa-x-tehran")


@pytest.mark.parametrize("target", ["fa", "fa-IR"])
def test_the_standard_lect_wins_on_a_tree_of_sisters(standards, corrected_tree, target):
    standards(TEHRAN)
    assert winners(target, ["fa-x-isfahani", "fa-x-tehran"]) == ("fa-x-tehran", "fa-x-tehran")
    assert winners(target, PERSIAN) == ("fa-x-tehran", "fa-x-tehran")


def test_without_an_entry_a_tree_of_sisters_ties(corrected_tree):
    assert winners("fa", ["fa-x-isfahani", "fa-x-tehran"]) == ("fa-x-isfahani", "fa-x-tehran")


def test_another_region_gets_no_standard(standards):
    without = winners("fa-AF", PERSIAN)
    standards(TEHRAN)
    assert winners("fa-AF", PERSIAN) == without


@pytest.mark.parametrize("target", ["fa", "fa-IR", "fa-AF", "fa-x-isfahani"])
def test_the_dialect_mode_and_a_lect_request_ignore_the_table(standards, target):
    candidates = [lect for lect in PERSIAN if lect != target]
    without = {mode: winners(target, candidates, mode) for mode in ("dialect", "standard")}
    standards(TEHRAN)
    assert winners(target, candidates, "dialect") == without["dialect"]
    if target == "fa-x-isfahani":
        assert winners(target, candidates) == without["standard"]


def test_the_standard_lect_is_one_nearer_and_never_nearer_than_the_language(standards):
    assert lang_distance("fa", "fa-x-tehran", "standard") == 2
    standards(TEHRAN)
    assert lang_distance("fa", "fa-x-tehran", "standard") == 1
    assert lang_distance("fa", "fa", "standard") == 0
    assert lang_distance("fa", "fa-x-isfahani", "standard") == 3


@pytest.mark.parametrize("a,b,steps", [
    ("fa-IR", "fa-x-tehran", 1), ("fa", "fa-x-tehran", 1),
    ("pt-PT", "pt-PT-x-porto", 2), ("fa-AF", "fa-x-tehran", 2)])
def test_a_default_region_meets_the_lects_of_its_language(a, b, steps):
    assert lect_steps(a, b) == steps


def test_a_lect_request_does_not_take_the_standard(standards):
    """Porto is nearer to Minho than to Lisbon in the tree, so the standard must not win for a Porto request."""
    candidates = [lect for lect in sorted(_raw_data("lects.json")["lects"])
                  if lect.startswith("pt-PT-x-") and lect != "pt-PT-x-porto"]
    without = {mode: winners("pt-PT-x-porto", candidates, mode) for mode in ("dialect", "standard")}
    assert "pt-PT-x-lisbon" not in without["standard"]
    standards({"pt-PT": {"lects": ["pt-PT-x-lisbon"], "source": "test «x»"}})
    assert {mode: winners("pt-PT-x-porto", candidates, mode) for mode in ("dialect", "standard")} == without


def test_two_standard_lects_beat_the_others_and_tie(standards):
    standards({"pt-PT": {"lects": ["pt-PT-x-lisbon", "pt-PT-x-coimbra"], "source": "test «x»"}})
    for target in ("pt", "pt-PT"):
        for standard in ("pt-PT-x-lisbon", "pt-PT-x-coimbra"):
            assert winners(target, [standard, "pt-PT-x-porto"]) == (standard, standard)
        assert closest_lang(target, ["pt-PT-x-lisbon", "pt-PT-x-coimbra", "pt-PT-x-porto"],
                            lects="standard") == "pt-PT-x-lisbon"
        assert closest_lang(target, ["pt-PT-x-porto", "pt-PT-x-coimbra", "pt-PT-x-lisbon"],
                            lects="standard") == "pt-PT-x-coimbra"


def test_the_known_lects_are_the_tags_of_the_tree_and_the_lects_map():
    parents = lects._parents()
    tags = {tag.lower() for tag in [*parents, *parents.values(), *_raw_data("lects.json")["lects"]]}
    assert lects._known() == tags
    assert lects._known().isdisjoint(_raw_data("lects.json"))


@pytest.mark.parametrize("mode", ["dialect", "standard"])
def test_a_lect_of_the_lects_map_only_reads_through_an_unknown_subtag(mode):
    # ext-PT-x-barranco is in the lects map and not in genealogy.json.
    assert closest_lang("ext-PT-x-barranco-foo", ["ext-PT", "ext-PT-x-barranco"], lects=mode) == "ext-PT-x-barranco"
