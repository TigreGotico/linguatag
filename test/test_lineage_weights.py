"""Pins ancestry_similarity for well-known pairs, so that a change of a link
weight in genealogy.json shows up as a test failure."""
import pytest

from linguatag import ancestry_similarity


@pytest.mark.parametrize("a, b, expected", [
    ("nb", "no", 0.6153),
    ("da", "nb", 0.4476),
    ("da", "sv", 0.5473),
    ("de", "nl", 0.3882),
    ("pt", "es", 0.3340),
    ("pt-PT", "pt-BR", 0.5666),
    ("hi", "bn", 0.1723),
    ("fr", "it", 0.1612),
])
def test_ancestry_similarity_is_pinned(a, b, expected):
    assert ancestry_similarity(a, b) == pytest.approx(expected, abs=1e-3)
    assert ancestry_similarity(b, a) == pytest.approx(expected, abs=1e-3)
