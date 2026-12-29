import pytest

from linguatag import closest_lang, standard_tag, standardize_lang


@pytest.mark.parametrize("tag, requested", [
    ("pa-Guru-PK", "pa-Arab"), ("kk-Cyrl-CN", "kk-Arab"), ("ms-Latn-CC", "ms-Arab")])
def test_suppressed_script_stays_when_the_region_implies_another(tag, requested):
    assert standardize_lang(tag) == tag
    assert closest_lang(requested, [tag], within_language=True) is None


@pytest.mark.parametrize("tag, expected", [
    ("pa-Guru-IN", "pa-IN"), ("kk-Cyrl-KZ", "kk-KZ"), ("ms-Latn-MY", "ms-MY"),
    ("pa-Guru", "pa"), ("pan_Guru_PK_x_TEST", "pa-Guru-PK-x-test"), ("kk-Cyrl-156", "kk-Cyrl-CN")])
def test_script_suppression_uses_the_canonical_language_and_region(tag, expected):
    assert standardize_lang(tag) == expected


@pytest.mark.parametrize("tag, expected", [
    ("pt-PT-x-porto", "pt-PT"), ("en-GB-oed", "en-GB"), ("cmn-x-beijing", "zh"), ("zh-Hant-TW", "zh-Hant-TW"),
    ("sr-Latn-RS", "sr-Latn-RS"), ("pt_BR.UTF-8", "pt-BR"), ("eu-FR-x-zuberera", "eu-FR"), ("de-DE-u-co-phonebk", "de-DE"),
    ("sh", "sr-Latn"), ("iw", "he"), ("zh-HK-HiuMaanNeural", "zh-HK"), ("x-foo", "und"), ("", "und")])
def test_the_standard_tag_is_language_script_and_region(tag, expected):
    assert standard_tag(tag) == expected


@pytest.mark.parametrize("tag, expected", [("cmn-x-beijing", "zh"), ("cmn-TW-x-foo", "zh-TW"), ("arb-x-foo", "ar"),
                                           ("pt-PT-x-porto", "pt-PT-x-porto"), ("arz-x-cairo", "arz-x-cairo")])
def test_a_macrolanguage_fold_drops_the_private_lect_of_the_member(tag, expected):
    assert standardize_lang(tag, macro=True) == expected
