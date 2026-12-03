"""Relatives of each leader language rank in the order of the Glottolog tree.

``test/data/glottolog_rank.json`` holds, per language, tiers of relatives from the
closest to the farthest shared ancestor (``scripts/glottolog_rank.py``). A relative
in a closer tier must score above one in a farther tier.

The test tracks a roadmap target: for leader languages, ``ancestry_similarity``
follows the Glottolog branch order. ``docs/genealogy.md`` does not promise this
yet (it says the shape can differ); the docs change comes with the formula fix.
Pairs in ``DECAY_FAIL`` and ``TREE_FAIL`` fail today and are strict xfail.
"""
import json
from pathlib import Path

import pytest

from linguatag import ancestry_similarity

TIERS = json.loads((Path(__file__).parent / "data" / "glottolog_rank.json").read_text())["languages"]

# "closer>farther" pairs that the decay formula ranks wrongly; they pass with temporal_decay=False
DECAY_FAIL = {
    "de": "lb>en lb>fy lb>da lb>is lb>nb lb>sv fy>nb nl>nb",
    "nl": "de>da de>nb de>sv fy>nb lb>da lb>is lb>nb lb>sv",
    "da": "nb>en",
    "hi": "ur>gu ne>bn ne>mr ne>pa ne>fa",
    "bn": "ne>fa",
    "mwr": "ne>bn ne>mr ne>pa ne>sd",
    "kab": "zgh>ha zgh>so rif>ha",
}
# pairs that fail with temporal_decay=False too: the tree weights or shape differ from Glottolog
TREE_FAIL = {
    "pt": "fr>it",
    "es": "fr>it",
    "fr": "es>it",
    "de": "yi>en yi>fy yi>nl yi>da yi>is yi>nb yi>sv en>da en>is en>sv fy>da fy>is fy>sv nl>da nl>is nl>sv",
    "nl": "de>is en>da en>is en>sv fy>da fy>is fy>sv",
    "bn": "as>or",
    "kab": "rif>so",
}
DECAY_FAIL = {lang: set(pairs.split()) for lang, pairs in DECAY_FAIL.items()}
TREE_FAIL = {lang: set(pairs.split()) for lang, pairs in TREE_FAIL.items()}
DECAY_REASON = "audit H2/H3: the decay formula, roadmap 3.3"
TREE_REASON = "tree weights or shape differ from Glottolog 5.4, roadmap 3.4"


def _rows():
    for lang, entry in TIERS.items():
        tiers = entry["tiers"]
        for i, closer in enumerate(tiers):
            for farther in tiers[i + 1:]:
                for a in closer:
                    for b in farther:
                        pair, marks = f"{a}>{b}", []
                        if pair in DECAY_FAIL.get(lang, ()):
                            marks.append(pytest.mark.xfail(strict=True, reason=DECAY_REASON))
                        elif pair in TREE_FAIL.get(lang, ()):
                            marks.append(pytest.mark.xfail(strict=True, reason=TREE_REASON))
                        yield pytest.param(lang, a, b, marks=marks, id=f"{lang}:{a}>{b}")


@pytest.mark.parametrize("lang,closer,farther", list(_rows()))
def test_closer_relative_scores_higher(lang, closer, farther):
    assert ancestry_similarity(lang, closer) > ancestry_similarity(lang, farther)
