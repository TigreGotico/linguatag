"""A tag that is not a str, or a candidate list that is a str, raises TypeError (#323)."""
import pytest

from linguatag import closest_lang, lang_distance, parse_tag, standardize_lang


@pytest.mark.parametrize("within_language", [False, True])
def test_a_str_as_candidates_raises(within_language):
    with pytest.raises(TypeError, match=r"^available must be a sequence of tags, not the str 'pt-PT'$"):
        closest_lang("pt-BR", "pt-PT", within_language=within_language)


@pytest.mark.parametrize("call", [
    lambda: closest_lang(None, ["pt-PT"]),
    lambda: closest_lang("pt", [None]),
    lambda: closest_lang(None, ["pt-PT"], within_language=True),
    lambda: lang_distance(None, "pt-PT"),
    lambda: lang_distance("pt-PT", None),
    lambda: standardize_lang(None),
    lambda: parse_tag(None),
    lambda: parse_tag(None, strict=False),
])
def test_none_as_tag_raises(call):
    with pytest.raises(TypeError, match=r"^a language tag must be a str, not NoneType$"):
        call()
