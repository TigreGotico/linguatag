"""Relations of a lect, a language and its sisters that the descent rule keeps.

The values of the rule are in ``test_similarity_rule.py``.
"""
import pytest

from linguatag import ancestry_similarity


@pytest.mark.parametrize("regional, language, siblings", [
    ("de-AT", "de", ("nl", "da")),
    ("nl-BE", "nl", ("de", "da")),
    ("es-MX", "es", ("pt", "fr")),
    ("pt-BR", "pt", ("es", "gl")),
    ("fr-CA", "fr", ("it", "es")),
])
def test_a_regional_lect_is_closest_to_its_parent_language(regional, language, siblings):
    own = ancestry_similarity(regional, language)
    for sibling in siblings:
        assert own > ancestry_similarity(regional, sibling)
        assert own > ancestry_similarity(language, sibling)


WEST_GERMANIC = ("de", "nl")
OTHER_GERMANIC = ("is", "da")


def test_west_germanic_languages_are_closer_to_each_other_than_to_north_germanic():
    for a, b in (WEST_GERMANIC, WEST_GERMANIC[::-1]):
        for other in OTHER_GERMANIC:
            assert ancestry_similarity(a, b) > ancestry_similarity(a, other)


def test_spanish_is_closer_to_portuguese_than_to_italian():
    assert ancestry_similarity("es", "pt") > ancestry_similarity("es", "it")
