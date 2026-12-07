"""Pins ancestry_similarity for well-known pairs, so that a change of a link
weight in genealogy.json shows up as a test failure."""
import pytest

from linguatag import ancestry_similarity


@pytest.mark.parametrize("a, b, expected", [
    # no is the parent of nb: 0.9 ** 1
    ("nb", "no", 0.9),
    # shared gem-x-north (depth 6): 0.6 ** 6 = 0.046656, then the nb superstrate link of weight 0.12: * 1.08
    ("da", "nb", 0.0504),
    # shared x-clade-eastnord (depth 7): 0.6 ** 5
    ("da", "sv", 0.07776),
    # shared gem-x-west (depth 7): 0.6 ** 5
    ("de", "nl", 0.07776),
    # shared x-clade-iberrom (depth 7): 0.6 ** 5
    ("pt", "es", 0.07776),
    # shared pt-PT-x-medieval (depth 9): 0.6 ** 3
    ("pt-PT", "pt-BR", 0.216),
    # shared sa (depth 6): 0.6 ** 6, then the adstrate link of weight 0.05: * (1 + 0.05 * 2 / 3)
    ("hi", "bn", 0.04821),
    # shared x-clade-roma1334 (depth 4): 0.6 ** 8
    ("fr", "it", 0.016796),
])
def test_ancestry_similarity_is_pinned(a, b, expected):
    assert ancestry_similarity(a, b) == pytest.approx(expected, abs=1e-4)
    assert ancestry_similarity(b, a) == pytest.approx(expected, abs=1e-4)
