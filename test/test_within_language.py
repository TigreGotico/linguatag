"""closest_lang(within_language=True): only candidates of the requested language compete."""
import pytest

from linguatag import closest_lang

BOSNIAN = ["bs", "sr", "sr-Latn", "hr", "cnr"]
ARABIC = ["ar", "arz-EG", "afb-AE", "apc-LB", "ar-SA"]


@pytest.mark.parametrize("target, available, expected", [
    ("bs-Cyrl", BOSNIAN, "bs"),
    ("bs-Cyrl-BA", BOSNIAN, "bs"),
    ("ar-ZZ", ARABIC, "ar"),
    ("ar-FR", ARABIC, "ar"),
    ("sr-Latn-RS", ["sr", "sr-Latn", "cnr"], "sr-Latn"),
    ("fat-GH", ["fat", "ak"], "fat"),
    ("als-AL", ["sq"], "sq"),
    ("sh", ["sr-Latn", "hr", "bs"], "sr-Latn"),
    ("pt-BR", ["pt", "pt-PT"], "pt"),
    ("pt-BR", ["pt-PT", "pt-BR"], "pt-BR"),
    ("zh-Hant-TW", ["zh-Hans", "zh-Hant"], "zh-Hant"),
])
def test_within_language(target, available, expected):
    assert closest_lang(target, available, within_language=True) == expected


def test_no_candidate_of_the_language_gives_the_default_result():
    available = ["en", "fr"]
    assert closest_lang("de-CH", available, within_language=True) == closest_lang("de-CH", available)


def test_default_call_is_unchanged():
    assert closest_lang("bs-Cyrl", BOSNIAN) is None
    assert closest_lang("ar-FR", ARABIC) == "ar-SA"
