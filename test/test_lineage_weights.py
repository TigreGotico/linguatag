"""Pins ancestry_similarity for well-known pairs, so that a change of a link
weight in genealogy.json shows up as a test failure."""
import pytest

from linguatag import ancestry_similarity


@pytest.mark.parametrize("a, b, expected", [
    # no is the parent of nb: 0.9 ** 1
    ("nb", "no", 0.9),
    # shared gem-x-north (depth 4): 0.75 ** 8 = 0.1001129150390625, then the nb superstrate link of weight 0.12: * (1 + 0.12 / 3)
    ("da", "nb", 0.104117),
    # shared gem-x-north (depth 4): 0.75 ** 8, no contact link
    ("da", "sv", 0.100113),
    # shared gem-x-west (depth 4): 0.75 ** 8
    ("de", "nl", 0.100113),
    # shared x-clade-iberrom (depth 7): 0.75 ** 5
    ("pt", "es", 0.2373047),
    # shared pt-PT-x-medieval (depth 9): 0.75 ** 3
    ("pt-PT", "pt-BR", 0.421875),
    # shared sa (depth 4): 0.75 ** 8, then the adstrate link of weight 0.05: * (1 + 0.05 / 3)
    ("hi", "bn", 0.101781),
    # shared x-clade-ital1285 (depth 4): 0.75 ** 8
    ("fr", "it", 0.100113),
])
def test_ancestry_similarity_is_pinned(a, b, expected):
    assert ancestry_similarity(a, b) == pytest.approx(expected, abs=1e-4)
    assert ancestry_similarity(b, a) == pytest.approx(expected, abs=1e-4)
