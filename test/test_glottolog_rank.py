"""Relatives of each leader language rank in the order of the Glottolog tree.

``test/data/glottolog_rank.json`` holds, per language, tiers of relatives from the
closest to the farthest shared ancestor (``scripts/glottolog_rank.py``). A relative
in a closer tier must score above one in a farther tier.

The test tracks a roadmap target: for leader languages, ``ancestry_similarity``
follows the Glottolog branch order. ``docs/genealogy.md`` does not promise this
(it says the shape can differ).
Pairs in ``TIE_FAIL`` and ``INVERSION_FAIL`` fail today and are strict xfail.
"""
import json
from pathlib import Path

import pytest

from linguatag import ancestry_similarity

TIERS = json.loads((Path(__file__).parent / "data" / "glottolog_rank.json").read_text())["languages"]

# Pairs that tie: the two relatives part at the same depth, so the rule gives them one value.
TIE_FAIL = {
    "pt": "oc>fr it>ro",
    "es": "oc>fr it>ro",
    "fr": "it>ro",
    "it": "ca>ro fr>ro oc>ro pt>ro es>ro",
    "hi": "ne>pa",
    "mwr": "ne>bn ne>mr ne>pa ne>sd",
}
# Pairs that invert: the adstrate link of bn and mr to hi lifts them past ne (roadmap row B6b).
INVERSION_FAIL = {
    "hi": "ne>bn ne>mr",
}
TIE_FAIL = {lang: set(pairs.split()) for lang, pairs in TIE_FAIL.items()}
INVERSION_FAIL = {lang: set(pairs.split()) for lang, pairs in INVERSION_FAIL.items()}
TIE_REASON = "the two relatives part at the same depth of the tree: one value, roadmap B6b"
INVERSION_REASON = "a gap of the tree or a contact link inverts the pair, roadmap B6b"


def _rows():
    for lang, entry in TIERS.items():
        tiers = entry["tiers"]
        for i, closer in enumerate(tiers):
            for farther in tiers[i + 1:]:
                for a in closer:
                    for b in farther:
                        pair, marks = f"{a}>{b}", []
                        if pair in TIE_FAIL.get(lang, ()):
                            marks.append(pytest.mark.xfail(strict=True, reason=TIE_REASON))
                        elif pair in INVERSION_FAIL.get(lang, ()):
                            marks.append(pytest.mark.xfail(strict=True, reason=INVERSION_REASON))
                        yield pytest.param(lang, a, b, marks=marks, id=f"{lang}:{a}>{b}")


@pytest.mark.parametrize("lang,closer,farther", list(_rows()))
def test_closer_relative_scores_higher(lang, closer, farther):
    assert ancestry_similarity(lang, closer) > ancestry_similarity(lang, farther)
