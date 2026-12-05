"""A variant, an extension or an unknown private-use subtag does not change the lineage lookup (#321)."""
import pytest

from linguatag import (ancestors, ancestry_similarity, catalog_ids, family,
                       geographic_distance, parent, temporal_distance)


@pytest.mark.parametrize("tag, other, stripped", [
    ("de-DE-1996", "de", "de-DE"),
    ("pt-BR-u-nu-latn", "pt-BR", "pt-BR"),
    ("es-CO-x-zzz", "es-CO", "es-CO"),
])
def test_similarity_ignores_extra_subtags(tag, other, stripped):
    assert ancestry_similarity(tag, other) == ancestry_similarity(stripped, other)
    assert ancestry_similarity(tag, other) > 0.9


def test_variant_tag_reads_region_tag():
    assert ancestors("de-DE-1996") == ancestors("de-DE")
    assert parent("de-DE-1996") == parent("de-DE")
    assert family("de-DE-1996") == family("de-DE") == "Indo-European > Germanic > Northwest Germanic > West Germanic"
    assert catalog_ids("de-DE-1996") == catalog_ids("de-DE")
    assert temporal_distance("de-DE-1996", "nl") == temporal_distance("de-DE", "nl")
    assert geographic_distance("de-DE-1996", "nl") == geographic_distance("de-DE", "nl")


def test_known_lects_keep_their_node():
    assert ancestry_similarity("pt-PT-x-porto", "pt-PT") == pytest.approx(0.5926086594467799)
    assert ancestry_similarity("es-CO-x-paisa", "es-CO") == pytest.approx(0.8500160902253981)
    assert ancestors("pt-PT-x-porto")[:3] == ["pt-PT-x-minho", "pt-PT", "pt-PT-x-medieval"]
    assert ancestors("es-CO-x-paisa")[:2] == ["es-ES", "es-ES-x-medieval"]


def test_extension_before_known_lect_keeps_the_lect():
    assert ancestry_similarity("pt-PT-u-ca-gregory-x-porto", "pt-PT") == pytest.approx(0.5926086594467799)
