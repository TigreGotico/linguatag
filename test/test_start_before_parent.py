"""A start year is the year of the earliest attested distinct variety, so a
node never starts before its parent. The known offenders are listed in
``data/start_before_parent.json``; the list can only shrink."""
import json
from pathlib import Path

from linguatag import ancestry_similarity, parent, temporal_distance
from linguatag._bcp47 import _raw_data
from linguatag._lineage import _nodes

LISTED = json.loads((Path(__file__).parent / "data" / "start_before_parent.json").read_text())
LEADER_LANGUAGES = {"pt", "es", "fr", "it", "de", "nl", "da", "kab", "hi", "bn", "mwr"}


def _nearest_dated_ancestor(tag, years):
    up = parent(tag)
    while up is not None and (up not in years or years[up][0] is None):
        up = parent(up)
    return up


def _offenders(years):
    found = {}
    for tag in _nodes():
        if tag not in years or years[tag][0] is None:
            continue
        up = _nearest_dated_ancestor(tag, years)
        if up is not None and years[tag][0] < years[up][0]:
            found[tag] = {"start": years[tag][0], "ancestor": up, "ancestor_start": years[up][0]}
    return found


def test_no_node_starts_before_its_parent():
    found = _offenders(_raw_data("times.json")["years"])
    assert sorted(set(found) - set(LISTED)) == [], "new node that starts before its parent"
    assert sorted(set(LISTED) - set(found)) == [], "listed tag no longer offends: remove it"
    assert found == LISTED
    assert list(LISTED) == sorted(LISTED)


def test_an_undated_parent_does_not_hide_an_earlier_start():
    years = dict(_raw_data("times.json")["years"])
    del years["dum"], years["odt"]
    years["gem-x-north-west"] = [100, 500]
    years["nl-NL"] = [50, None]
    assert _offenders(years)["nl-NL"] == {"start": 50, "ancestor": "gem-x-north-west", "ancestor_start": 100}


def test_leader_language_rows_of_the_list():
    rows = {t: v for t, v in LISTED.items()
            if t.split("-")[0] in LEADER_LANGUAGES and (t.count("-") == 0 or t.split("-")[1].isupper() and t.count("-") == 1)}
    assert rows == {}


def test_dutch_stages_hold_their_own_years():
    years = _raw_data("times.json")["years"]
    assert years["odt"] == [400, 1100]
    assert years["dum"] == [1100, 1500]
    assert years["nl-NL"] == [1500, None]


def test_an_undated_node_has_no_temporal_distance():
    assert "es-CO-x-paisa" not in _raw_data("times.json")["years"]
    assert temporal_distance("es-CO-x-paisa", "es-CO") is None
    assert ancestry_similarity("es-CO-x-paisa", "es-CO") == 0.9
