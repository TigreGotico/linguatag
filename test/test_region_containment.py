import pytest

from linguatag import region_contains, region_members

# UN M.49 region 419 as listed in scriptconv-copyleft espeak_es_419.json, whose
# extra "US" (added there for es-US) is not part of M.49 and is left out.
M49_419 = frozenset(
    "AI AG AW BS BB BQ VG KY CU CW DM DO GD GP HT JM MQ MS PR BL KN LC MF VC SX TT TC VI "
    "BZ CR SV GT HN MX NI PA AR BO BV BR CL CO EC FK GF GY PY PE GS SR UY VE".split())


def test_419_members_match_m49():
    assert len(M49_419) == 52
    assert region_members("419") == M49_419


@pytest.mark.parametrize("group, region, expected", [
    ("419", "MX", True),
    ("019", "CO", True),
    ("419", "ES", False),
    ("419", "419", False),
    ("PT", "PT", False),
    ("PT", "MX", False),
    ("XX", "MX", False),
    ("419", "XX", False),
    ("419", "mx", True),
])
def test_region_contains(group, region, expected):
    assert region_contains(group, region) is expected


def test_nested_group_is_not_a_member():
    assert "419" not in region_members("019")


def test_members_of_europe():
    europe = region_members("150")
    assert {"PT", "FR", "DE"} <= europe
    assert "US" not in europe


def test_members_of_world():
    world = region_members("001")
    assert len(world) > 200
    assert {"BR", "JP"} <= world


def test_members_of_non_group():
    assert region_members("PT") == frozenset()
    assert region_members("XX") == frozenset()


def test_the_world_has_257_region_codes_and_they_include_the_cldr_additions():
    # CLDR 49 territoryContainment, entries with no status: 257 leaves under 001.
    world = region_members("001")
    assert len(world) == 257
    assert {"XK", "AC", "CP", "CQ", "DG", "EA", "IC", "TA"} <= world


def test_a_two_letter_code_can_be_a_group():
    assert region_contains("EU", "PT")
    assert not region_contains("EU", "GB")
    assert len(region_members("EU")) == 27


def test_a_malformed_group_is_not_looked_up():
    from linguatag._distance import _contents
    before = _contents.cache_info().currsize
    assert region_members("not a region") == frozenset()
    assert _contents.cache_info().currsize == before
