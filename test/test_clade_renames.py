"""A clade merged into the node with the same glottocode stays readable under its old tag."""
import pytest

from linguatag import ancestry_similarity, canonical_tag, catalog_ids, parent, renamed_tags

MERGED = [
    ("x-clade-afro1255", "afa"),
    ("x-clade-alba1267", "sq"),
    ("x-clade-atla1278", "alv"),
    ("x-clade-berb1260", "ber"),
    ("x-clade-celt1248", "cel"),
    ("x-clade-cent2236", "sem-x-central"),
    ("x-clade-chad1250", "cdc"),
    ("x-clade-cush1243", "cus"),
    ("x-clade-germ1287", "gem"),
    ("x-clade-goid1240", "cel-x-goidelic"),
    ("x-clade-indo1319", "ine"),
    ("x-clade-indo1320", "iir"),
    ("x-clade-iran1269", "ira"),
    ("x-clade-ital1284", "ine-x-italic"),
    ("x-clade-japo1237", "jpx"),
    ("x-clade-kart1248", "ccs"),
    ("x-clade-narr1281", "bnt"),
    ("x-clade-nort3152", "gem-x-north-west"),
    ("x-clade-nort3160", "gem-x-north"),
    ("x-clade-quec1387", "qu"),
    ("x-clade-sard1257", "sc"),
    ("x-clade-semi1276", "sem"),
    ("x-clade-sino1245", "sit"),
    ("x-clade-slav1255", "sla"),
    ("x-clade-taik1256", "tai"),
    ("x-clade-turk1311", "trk"),
    ("x-clade-ural1272", "urj"),
    ("x-clade-west2793", "gem-x-west"),
]


def test_every_merged_clade_has_a_row():
    assert len(MERGED) == 28


@pytest.mark.parametrize("old, new", MERGED)
def test_a_merged_clade_reads_as_its_node(old, new):
    assert canonical_tag(old) == (new, "renamed")
    assert catalog_ids(old) == catalog_ids(new) != {}
    assert parent(old) == parent(new)
    for other in ("pt-PT", "kab", "hi-IN"):
        assert ancestry_similarity(old, other) == ancestry_similarity(new, other)


def test_an_alias_nothing_reads_is_not_renamed():
    assert canonical_tag("x-clade-raja1256")[1] != "renamed"
    assert "x-clade-raja1256" not in renamed_tags()
    assert "x-clade-west2793" in renamed_tags()
