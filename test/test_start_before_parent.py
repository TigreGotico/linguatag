"""A start year is the year of the earliest attested distinct variety, so a
node never starts before its parent. The known offenders are listed in
``data/start_before_parent.json``; the list can only shrink."""
import json
from pathlib import Path

from linguatag import parent
from linguatag._bcp47 import _raw_data
from linguatag._lineage import _nodes

LISTED = json.loads((Path(__file__).parent / "data" / "start_before_parent.json").read_text())
LEADER_LANGUAGES = {"pt", "es", "fr", "it", "de", "nl", "da", "kab", "hi", "bn", "mwr"}


def _offenders():
    years = _raw_data("times.json")["years"]
    found = {}
    for tag in _nodes():
        up = parent(tag)
        if tag in years and up in years and None not in (years[tag][0], years[up][0]):
            if years[tag][0] < years[up][0]:
                found[tag] = {"start": years[tag][0], "parent": up, "parent_start": years[up][0]}
    return found


def test_no_node_starts_before_its_parent():
    found = _offenders()
    assert sorted(set(found) - set(LISTED)) == [], "new node that starts before its parent"
    assert sorted(set(LISTED) - set(found)) == [], "listed tag no longer offends: remove it"
    assert found == LISTED
    assert list(LISTED) == sorted(LISTED)


def test_leader_language_rows_of_the_list():
    rows = {t: v for t, v in LISTED.items()
            if t.split("-")[0] in LEADER_LANGUAGES and (t.count("-") == 0 or t.split("-")[1].isupper() and t.count("-") == 1)}
    assert rows == {
        "de-DE": {"start": 790, "parent": "gmh", "parent_start": 1050},
        "es-ES": {"start": 900, "parent": "es-ES-x-medieval", "parent_start": 1200},
    }
