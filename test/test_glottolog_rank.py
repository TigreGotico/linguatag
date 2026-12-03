"""Relatives of each leader language rank in the order of the Glottolog tree.

``test/data/glottolog_rank.json`` holds, per language, tiers of relatives from the
closest to the farthest shared ancestor (``scripts/glottolog_rank.py``). A relative
in a closer tier must score above one in a farther tier. Pairs in ``KNOWN_FAIL``
fail today and are strict xfail.
"""
import json
from pathlib import Path

import pytest

from linguatag import ancestry_similarity

TIERS = json.loads((Path(__file__).parent / "data" / "glottolog_rank.json").read_text())["languages"]

# "closer>farther" pairs that the decay formula ranks wrongly
KNOWN_FAIL = {
    "pt": "fr>it",
    "es": "fr>it",
    "fr": "es>it",
    "de": "lb>en lb>fy yi>en yi>fy yi>nl lb>da lb>is lb>nb lb>sv yi>da yi>is yi>nb yi>sv en>da en>is en>sv fy>da fy>is fy>nb fy>sv nl>da nl>is nl>nb nl>sv",
    "nl": "de>da de>is de>nb de>sv en>da en>is en>sv fy>da fy>is fy>nb fy>sv lb>da lb>is lb>nb lb>sv",
    "da": "nb>en",
    "hi": "ur>gu ne>bn ne>mr ne>pa ne>fa",
    "bn": "as>or ne>fa",
    "mwr": "ne>bn ne>mr ne>pa ne>sd",
    "kab": "zgh>ha zgh>so rif>ha rif>so",
}
KNOWN_FAIL = {lang: set(pairs.split()) for lang, pairs in KNOWN_FAIL.items()}


def _rows():
    for lang, entry in TIERS.items():
        tiers = entry["tiers"]
        for i, closer in enumerate(tiers):
            for farther in tiers[i + 1:]:
                for a in closer:
                    for b in farther:
                        marks = []
                        if f"{a}>{b}" in KNOWN_FAIL.get(lang, ()):
                            marks.append(pytest.mark.xfail(
                                strict=True, reason="audit H2/H3: the decay formula, roadmap 3.3"))
                        yield pytest.param(lang, a, b, marks=marks, id=f"{lang}:{a}>{b}")


@pytest.mark.parametrize("lang,closer,farther", list(_rows()))
def test_closer_relative_scores_higher(lang, closer, farther):
    assert ancestry_similarity(lang, closer) > ancestry_similarity(lang, farther)
