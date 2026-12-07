"""Relatives of each leader language rank in the order of the Glottolog tree.

``test/data/glottolog_rank.json`` holds, per language, tiers of relatives from the
closest to the farthest shared ancestor (``scripts/glottolog_rank.py``). A relative
in a closer tier must score above one in a farther tier.

The test tracks a roadmap target: for leader languages, ``ancestry_similarity``
follows the Glottolog branch order. ``docs/genealogy.md`` does not promise this
(it says the shape can differ).
Pairs in ``TREE_FAIL`` fail today and are strict xfail.
"""
import json
from pathlib import Path

import pytest

from linguatag import ancestry_similarity

TIERS = json.loads((Path(__file__).parent / "data" / "glottolog_rank.json").read_text())["languages"]

# pairs that tie or invert under the descent rule: two relatives at the same branch depth score alike
TREE_FAIL = {
    "pt": "ca>fr oc>fr ca>it ca>ro it>ro",
    "es": "ca>fr ca>it ca>ro fr>it fr>ro it>ro",
    "fr": "ca>it ca>ro ca>nl it>ro it>nl ro>nl",
    "it": "ca>ro fr>ro oc>ro pt>ro es>ro fr>ru pt>ru es>ru",
    "de": "lb>fy lb>nl yi>fy yi>nl en>da en>is en>nb en>sv",
    "nl": "en>da en>is en>nb en>sv",
    "hi": "gu>bn gu>mr gu>pa ne>bn ne>mr ne>pa",
    "mwr": "ne>bn ne>mr ne>pa ne>sd",
    "kab": "shi>rif zgh>rif",
}
TREE_FAIL = {lang: set(pairs.split()) for lang, pairs in TREE_FAIL.items()}
TREE_REASON = "the descent rule scores relatives of one branch depth alike; Glottolog 5.4 orders them, roadmap 3.4"


def _rows():
    for lang, entry in TIERS.items():
        tiers = entry["tiers"]
        for i, closer in enumerate(tiers):
            for farther in tiers[i + 1:]:
                for a in closer:
                    for b in farther:
                        pair, marks = f"{a}>{b}", []
                        if pair in TREE_FAIL.get(lang, ()):
                            marks.append(pytest.mark.xfail(strict=True, reason=TREE_REASON))
                        yield pytest.param(lang, a, b, marks=marks, id=f"{lang}:{a}>{b}")


@pytest.mark.parametrize("lang,closer,farther", list(_rows()))
def test_closer_relative_scores_higher(lang, closer, farther):
    assert ancestry_similarity(lang, closer) > ancestry_similarity(lang, farther)
