"""An ISO 639-5 collection is not a genetic family and carries no family."""
from linguatag import catalog_ids, family, family_path
from linguatag._bcp47 import _raw_data


def test_khi_is_an_areal_collection_with_no_family():
    # ISO 639-5 / IANA registry: khi = "Khoisan languages", Scope: collection.
    # Glottolog 5.4 has no Khoisan family; khoe1240 is Khoe-Kwadi only.
    assert family("khi") == ""
    assert family_path("khi") == ()
    assert catalog_ids("khi")["glottolog_code"] is None


def test_khi_names_its_source():
    source = _raw_data("genealogy.json")["sources"]["khi"]
    assert "Khoisan languages" in source
    assert "areal" in source
