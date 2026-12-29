"""Pins the link kinds whose weight ancestry_similarity reads."""
from linguatag import _lineage


def test_only_contact_kinds_carry_a_read_weight():
    assert _lineage._CONTACT_KINDS == {"adstrate", "superstrate", "substrate", "lexifier"}


def test_a_parent_link_weight_has_no_effect(monkeypatch):
    nodes = dict(_lineage._nodes())
    node = dict(nodes["es-AR"])
    node["ancestors"] = [["es-ES", "parent", 0.1]] + node["ancestors"][1:]
    nodes["es-AR"] = node
    before = _lineage.ancestry_similarity("es-AR", "es-ES")
    monkeypatch.setattr(_lineage, "_nodes", lambda: nodes)
    assert _lineage._contact_weight("es-AR", "es-ES") == 0.0
    assert _lineage.ancestry_similarity("es-AR", "es-ES") == before == 0.9
