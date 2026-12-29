"""Atlantic-Congo (Glottolog atla1278) is ISO 639-5 `alv`, not the collective `nic`."""
from linguatag import canonical_tag, catalog_ids, parent


def test_bantu_hangs_under_atlantic_congo():
    assert parent("bnt") == "alv"


def test_the_atlantic_congo_clade_tag_reads_as_alv():
    assert canonical_tag("x-clade-atla1278") == ("alv", "renamed")
    assert catalog_ids("alv")["glottolog_code"] == "atla1278"


def test_nic_does_not_carry_the_atlantic_congo_glottocode():
    assert catalog_ids("nic").get("glottolog_code") != "atla1278"
    assert parent("alv") is None
