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
    "pt": "oc>fr",
    "es": "oc>fr",
    "mwr": "gu>hi gu>ur",
}
# Pairs that invert: a contact link lifts the farther relative past the closer one.
INVERSION_FAIL = {
    "mwr": "gu>ne",
}
TIE_FAIL = {lang: set(pairs.split()) for lang, pairs in TIE_FAIL.items()}
INVERSION_FAIL = {lang: set(pairs.split()) for lang, pairs in INVERSION_FAIL.items()}
OC_REASON = "sources differ: Glottolog and the Occitano-Romance tradition group oc with Catalan"
GU_REASON = ("sources differ: Glottolog groups gu with Rajasthani [guja1255]; Grierson 1927, LSI I.1, p. 126 derives gu "
             "from the Gaurjara and Rajasthani from the Avantya Apabhramsa, and p. 127 puts Pahari (ne) under the Avantya")


def _rows():
    for lang, entry in TIERS.items():
        tiers = entry["tiers"]
        for i, closer in enumerate(tiers):
            for farther in tiers[i + 1:]:
                for a in closer:
                    for b in farther:
                        pair, marks = f"{a}>{b}", []
                        if pair in TIE_FAIL.get(lang, ()) or pair in INVERSION_FAIL.get(lang, ()):
                            marks.append(pytest.mark.xfail(strict=True, reason=GU_REASON if lang == "mwr" else OC_REASON))
                        yield pytest.param(lang, a, b, marks=marks, id=f"{lang}:{a}>{b}")


@pytest.mark.parametrize("lang,closer,farther", list(_rows()))
def test_closer_relative_scores_higher(lang, closer, farther):
    assert ancestry_similarity(lang, closer) > ancestry_similarity(lang, farther)
