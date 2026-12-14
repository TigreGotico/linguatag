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
    assert lang_distance("mve", "mwr") == 58  # mve-Arab-PK against mwr-Deva-IN: the script still counts
    assert lang_distance("mve-Deva-IN", "mwr") == 4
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
    ("mwr", "rwr"), ("zh", "cmn"), ("sq", "als"), ("ar", "arb"), ("pt", None), ("rwr", None), ("no", "nb")])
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
    assert list(data["member_codes"]) == ["mwr"], "default_members.json must store mwr"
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


def test_the_mwr_default_member_cites_grierson_for_standard_marwari():
    import json
    from pathlib import Path

    import linguatag
    data = json.loads((Path(linguatag.__file__).parent / "data" / "default_members.json").read_text("utf-8"))
    source = data["sources"]["mwr"]
    assert "Grierson" in source
    assert "p.16" in source
    assert "Standard Marwari is spoken in the centre of the Marwar State" in source
    assert default_member("mwr") == "rwr"


def test_a_script_mismatch_still_costs_against_a_member():
    assert lang_distance("mwr-Latn", "rwr") > lang_distance("mwr", "rwr")
    assert closest_lang("mwr-Latn", ["rwr-Deva", "hi-Latn"]) is None


def test_a_match_outside_the_table_reads_no_registry_of_languages():
    import subprocess, sys
    code = (
        "import pathlib\n"
        "reads = []\n"
        "real = pathlib.Path.read_text\n"
        "def spy(self, *a, **k):\n"
        "    reads.append(self.name)\n"
        "    return real(self, *a, **k)\n"
        "pathlib.Path.read_text = spy\n"
        "from linguatag import closest_lang\n"
        "closest_lang('pt-BR', ['pt-PT', 'es'])\n"
        "print('language_subtags.json' in reads)\n")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


@pytest.mark.parametrize("member", ["dhd", "mtr", "mve", "rwr", "swv", "wry", "wry-Deva", "rwr-Latn"])
@pytest.mark.parametrize("macro", ["mwr", "mwr-Latn", "mwr-IN", "mwr-Arab-PK"])
def test_a_macrolanguage_distance_is_the_same_both_ways(macro, member):
    assert lang_distance(macro, member) == lang_distance(member, macro)


def test_norwegian_stands_for_bokmal():
    # SSB 2025: 11,1 % of pupils have Nynorsk as main form, so Bokmål is the majority.
    assert default_member("no") == "nb"
