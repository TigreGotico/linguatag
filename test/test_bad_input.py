"""A tag that is not a str, or a candidate list that is a str, raises TypeError (#323)."""
import pytest

from linguatag import (LanguageTagError, closest_lang, region_contains, script_distance, script_distance_by_name,
                       script_features, default_member, default_region, lang_distance, language_scope,
                       likely_script, macrolanguage_members, parse_tag, region_members,
                       standard_tag, standardize_lang)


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


@pytest.mark.parametrize("call", [
    default_member, default_region, language_scope, likely_script, macrolanguage_members, region_members,
])
def test_none_as_tag_raises_in_lookups(call):
    with pytest.raises(TypeError, match=r"^a language tag must be a str, not NoneType$"):
        call(None)


@pytest.mark.parametrize("tag", ["pt-PT-", "pt-", "pt--PT", "-pt", "pt_PT-"])
def test_empty_subtag_names_no_language(tag):
    assert standard_tag(tag) == "und"
    assert lang_distance(tag, "pt-PT") == 100
    assert closest_lang(tag, ["pt-PT", "pt-BR"]) is None
    with pytest.raises(LanguageTagError, match=r"^subtag '' is not 1 to 8 letters and digits$"):
        parse_tag(tag)


def test_non_strict_parse_keeps_the_well_formed_prefix():
    assert str(parse_tag("pt-PT-", strict=False)) == "pt-PT"


def test_other_ill_formed_tags_keep_the_voice_name_prefix():
    assert standard_tag("zh-HK-HiuMaanNeural") == "zh-HK"


@pytest.mark.parametrize("call, kind", [
    (lambda: script_features(None), "script code or name"),
    (lambda: script_distance_by_name(None, "Latn"), "script code or name"),
    (lambda: script_distance_by_name("Latn", None), "script code or name"),
    (lambda: region_contains("419", None), "region"),
])
def test_none_as_script_or_region_raises(call, kind):
    with pytest.raises(TypeError, match=rf"^a {kind} must be a str, not NoneType$"):
        call()


@pytest.mark.parametrize("args", [(None, "Latn"), ("Latn", None)])
def test_none_as_script_features_raises(args):
    features = [script_features(a) if a else None for a in args]
    with pytest.raises(TypeError, match=r"^script features must be a dict, not NoneType$"):
        script_distance(*features)
