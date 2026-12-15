"""A data change keeps every tag that orthography2ipa uses.

``test/data/consumers/orthography2ipa_codes.txt`` lists the spec codes of
orthography2ipa (``scripts/consumer_codes.py`` writes it). A tag is known when
its standard form is a node of ``genealogy.json``: orthography2ipa reads the
lineage of the tag. A fallback to the default region, to a parent lect or to
the plain language does not count, so a removed lect is unknown.
"""
from importlib.resources import files
from pathlib import Path

from linguatag import renamed_tags, standardize_lang
from linguatag._bcp47 import _raw_data

CONSUMERS = Path(__file__).parent / "data" / "consumers"
ACTION = ("Add a row to linguatag/data/renames.tsv for a renamed tag, "
          "or tell the orthography2ipa owner before the merge.")


def _lines(name: str) -> list:
    text = (CONSUMERS / name).read_text(encoding="utf-8")
    return [line for line in text.splitlines() if line and not line.startswith("#")]


def _known(tag: str) -> bool:
    return standardize_lang(tag) in _raw_data("genealogy.json")["nodes"]


def test_the_wheel_ships_the_renames_file():
    assert files("linguatag").joinpath("data/renames.tsv").is_file()


def test_the_renames_file_has_its_header_and_three_columns():
    rows = files("linguatag").joinpath("data/renames.tsv").read_text(encoding="utf-8").splitlines()
    assert rows[0] == "old\tnew\tversion"
    assert all(len(row.split("\t")) == 3 for row in rows[1:])
    olds = [row.split("\t")[0] for row in rows[1:]]
    assert len(olds) == len(set(olds)) == len(renamed_tags())


def test_renamed_tags_maps_old_to_new():
    assert renamed_tags()["pmh-x-apabhram"] == "inc-x-magadhi-apabhram"


def test_each_rename_points_from_a_removed_key_to_a_known_one():
    keys = {*_raw_data("genealogy.json")["nodes"], *_raw_data("lects.json")["lects"]}
    still_keys = sorted(old for old in renamed_tags() if old in keys)
    unknown_new = sorted(new for new in renamed_tags().values() if not _known(new))
    assert not still_keys, f"renames.tsv lists these old tags, but the data still holds them: {still_keys}"
    assert not unknown_new, f"renames.tsv points to these tags, but the data does not hold them: {unknown_new}"


def test_the_data_knows_every_tag_that_orthography2ipa_uses():
    renames, exceptions = renamed_tags(), set(_lines("orthography2ipa_unknown.txt"))
    codes = _lines("orthography2ipa_codes.txt")
    assert len(codes) == 1108, "scripts/consumer_codes.py wrote another number of codes: update this count"
    lost = [code for code in codes
            if not _known(code) and not (code in renames and _known(renames[code]))
            and code not in exceptions]
    assert not lost, f"orthography2ipa uses these tags, and the data no longer holds them: {lost}. {ACTION}"


def test_each_exception_is_still_unknown():
    known = [code for code in _lines("orthography2ipa_unknown.txt") if _known(code)]
    assert not known, f"The data knows these tags: remove them from test/data/consumers/orthography2ipa_unknown.txt: {known}"
