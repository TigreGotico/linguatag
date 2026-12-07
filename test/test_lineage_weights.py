"""Pins ancestry_similarity for well-known pairs, so that a change of a link
weight in genealogy.json shows up as a test failure."""
import pytest

from linguatag import ancestry_similarity


@pytest.mark.parametrize("a, b, expected", [
    # no is the parent of nb: 0.9 ** 1
    ("nb", "no", 0.9),
    # descent 0.6 ** 3 = 0.216, then the nb superstrate link of weight 0.12: 1 - 0.784 * 0.88
    ("da", "nb", 0.3101),
    # sisters under x-clade-eastnord, 0.6 ** 1
    ("da", "sv", 0.6),
    # sisters under gem-x-west, 0.6 ** 2
    ("de", "nl", 0.36),
    # shared x-clade-iberrom, 0.6 ** 3
    ("pt", "es", 0.216),
    # sisters under pt-PT-x-medieval, 0.6 ** 1
    ("pt-PT", "pt-BR", 0.6),
    # descent 0.6 ** 2 = 0.36 under sa, then the adstrate link of weight 0.05: 1 - 0.64 * 0.95
    ("hi", "bn", 0.392),
    # shared x-clade-roma1334, 0.6 ** 6
    ("fr", "it", 0.046656),
])
def test_ancestry_similarity_is_pinned(a, b, expected):
    assert ancestry_similarity(a, b) == pytest.approx(expected, abs=1e-3)
    assert ancestry_similarity(b, a) == pytest.approx(expected, abs=1e-3)
