"""A macrolanguage and its members match, and a tie goes to the default member."""
from itertools import permutations

import pytest

from linguatag import closest_lang, default_member, lang_distance, macrolanguage_members


@pytest.mark.parametrize("order", list(permutations(["dhd", "rwr", "hi"])))
def test_mwr_picks_rwr_in_every_order(order):
    assert closest_lang("mwr", list(order)) == "rwr"


@pytest.mark.parametrize("available, expected", [
    (["mwr", "rwr", "dhd"], "mwr"),
    (["dhd", "mwr", "rwr"], "mwr"),
    (["dhd", "rwr"], "rwr"),
    (["rwr", "dhd"], "rwr"),
    (["dhd", "hi"], "dhd"),
])
def test_mwr_target(available, expected):
    assert closest_lang("mwr", available) == expected


@pytest.mark.parametrize("target, available, expected", [
    ("rwr", ["mwr"], "mwr"),
    ("mwr", ["rwr"], "rwr"),
    ("rwr", ["dhd", "hi"], None),
    ("rwr", ["mwr", "dhd"], "mwr"),
])
def test_member_and_macrolanguage(target, available, expected):
    assert closest_lang(target, available) == expected


def test_distances_are_fixed_values():
    assert lang_distance("rwr", "mwr") == 4
    assert lang_distance("rwr", "mve") == 134
    assert lang_distance("mve", "mwr") == 4
    assert lang_distance("rwr", "hi") == 80


# ISO 639-3 macrolanguage table (SIL) is the source of each member list.
@pytest.mark.parametrize("macro, members", [
    ("mwr", {"dhd", "mtr", "mve", "rwr", "swv", "wry"}),
    ("sq", {"aae", "aat", "aln", "als"}),
    ("no", {"nb", "nn"}),
])
def test_members(macro, members):
    assert macrolanguage_members(macro) == members


@pytest.mark.parametrize("tag", ["pt", "rwr", "xx"])
def test_a_non_macrolanguage_has_no_members(tag):
    assert macrolanguage_members(tag) == frozenset()


@pytest.mark.parametrize("tag, expected", [
    ("mwr", "rwr"), ("zh", "cmn"), ("sq", "als"), ("ar", "arb"), ("pt", None), ("rwr", None), ("no", None)])
def test_default_member(tag, expected):
    assert default_member(tag) == expected


@pytest.mark.parametrize("target, available", [
    ("ak", ["fat"]), ("fat", ["tw"]), ("mnk", ["man"]), ("sr-Latn", ["hr"]), ("nn", ["no"]),
    ("sq", ["aln"]), ("id", ["ms"])])
def test_other_macrolanguages_keep_their_distance(target, available):
    assert closest_lang(target, available) is None


def test_the_stored_member_list_is_the_iana_list():
    import json
    from pathlib import Path

    import linguatag
    data = json.loads((Path(linguatag.__file__).parent / "data" / "default_members.json").read_text("utf-8"))
    for macro, codes in data["member_codes"].items():
        assert frozenset(codes) == macrolanguage_members(macro)
        assert data["members"][macro] in codes


def test_chinese_and_arabic_keep_their_policy():
    assert closest_lang("yue", ["zh"]) is None
    assert closest_lang("arz", ["ar"]) == "ar"
    assert lang_distance("yue", "zh") == 100
    assert lang_distance("ar", "arz") == 84


def test_a_cited_default_member_names_its_source():
    import json
    from pathlib import Path

    import linguatag
    data = json.loads((Path(linguatag.__file__).parent / "data" / "default_members.json").read_text("utf-8"))
    assert set(data["sources"]) == set(data["members"])
