"""closest_lang(within_language=True): only candidates of the requested language compete."""
import json
import random
from importlib.resources import files

import pytest

from linguatag import closest_lang, standardize_lang

BOSNIAN = ["bs", "sr", "sr-Latn", "hr", "cnr"]
ARABIC = ["ar", "arz-EG", "afb-AE", "apc-LB", "ar-SA"]


@pytest.mark.parametrize("target, available, expected", [
    ("ar-ZZ", ARABIC, "ar"),
    ("ar-FR", ARABIC, "ar-SA"),
    ("sr-Latn-RS", ["sr", "sr-Latn", "cnr"], "sr-Latn"),
    ("fat-GH", ["fat", "ak"], "fat"),
    ("als-AL", ["sq"], "sq"),
    ("sh", ["sr-Latn", "hr", "bs"], "sr-Latn"),
    ("pt-BR", ["pt", "pt-PT"], "pt"),
    ("pt-BR", ["pt-PT", "pt-BR"], "pt-BR"),
    ("zh-Hant-TW", ["zh-Hans", "zh-Hant"], "zh-Hant"),
    ("zh-TW", ["zh-Hans", "zh-Hant"], "zh-Hant"),
    ("zh-HK", ["zh-Hans", "zh-Hant-TW"], "zh-Hant-TW"),
    ("zh-Hant", ["zh-TW"], "zh-TW"),
    ("zh-Hant", ["zh-HK"], "zh-HK"),
    ("zh-Hant", ["zh-CN", "zh-HK", "zh-TW"], "zh-TW"),
    ("zh-Hant", ["zh-CN"], None),
    ("pa-Arab", ["pa-PK"], "pa-PK"),
    ("sr-Cyrl-ME", ["sr-Latn-ME", "sr"], "sr"),
    ("en-US", ["en-US-JennyNeural", "en"], "en-US-JennyNeural"),
    ("en-GB", ["en-US-JennyNeural", "en-AU"], "en-AU"),
    ("eu-ES", ["eu-x-bizkaiera", "eu-FR"], "eu-x-bizkaiera"),
    ("pt-BR", ["pt--PT", "pt-AO"], "pt-AO"),
    ("pt-BR-", ["pt"], None),
    ("pt-BR", ["pt"], "pt"),
])
def test_within_language(target, available, expected):
    assert closest_lang(target, available, within_language=True) == expected


def test_no_candidate_of_the_language_gives_the_default_result():
    available = ["en", "fr"]
    assert closest_lang("de-CH", available, within_language=True) == closest_lang("de-CH", available)


def test_default_call_is_unchanged():
    assert closest_lang("bs-Cyrl", BOSNIAN) is None
    assert closest_lang("ar-FR", ARABIC) == "ar-SA"


def test_max_distance_bounds_the_returned_candidate():
    assert closest_lang("pt-BR", ["pt"], max_distance=0, within_language=True) is None


def test_distance_uses_the_requested_script_when_the_region_implies_it():
    assert closest_lang("zh-Hant", ["zh-HK"], max_distance=4, within_language=True) is None
    assert closest_lang("zh-Hant", ["zh-HK"], max_distance=5, within_language=True) == "zh-HK"


def test_invalid_lects_raise_like_the_default_call():
    with pytest.raises(ValueError, match="lects must be one of"):
        closest_lang("ar-FR", ["ar", "ar-SA"], lects="ignore")
    with pytest.raises(ValueError, match="lects must be one of"):
        closest_lang("ar-FR", ["ar", "ar-SA"], lects="ignore", within_language=True)


def test_random_calls_never_raise_and_stay_in_the_language():
    data = json.loads((files("linguatag") / "data" / "likely_subtags.json").read_text("utf-8"))
    pool = sorted(data["likely"])
    rng = random.Random(248)
    for _ in range(5000):
        available = [rng.choice(pool) for _ in range(rng.randint(3, 6))]
        target = rng.choice(pool)
        result = closest_lang(target, available, within_language=True)
        language = standardize_lang(target).split("-")[0].casefold()
        same = [c for c in available if standardize_lang(c).split("-")[0].casefold() == language]
        if same:
            assert result is None or result in same


@pytest.mark.parametrize("target, available, expected", [
    ("sr-Latn-RS", ["sr-Latn", "cnr"], "sr-Latn"),
    ("sr-Cyrl-RS", ["sr-Cyrl-RS", "cnr"], "sr-Cyrl-RS"),
    ("sr", ["cnr", "sr-Latn"], "sr-Latn"),
    ("cnr", ["sr", "cnr-Latn"], "cnr-Latn"),
    ("sr", ["cnr"], closest_lang("sr", ["cnr"])),
    ("zsm", ["ms"], "ms"),
    ("sh", ["sr-Latn", "hr", "bs"], "sr-Latn"),
    ("in-ID", ["in", "id-ID"], "id-ID"),
    ("id", ["in-ID", "id-Arab"], "in-ID"),
    ("ajp-JO", ["ajp", "apc-JO"], "apc-JO"),
])
def test_montenegrin_is_its_own_language(target, available, expected):
    assert closest_lang(target, available, within_language=True) == expected


GERMAN = ["de-DE", "de-AT", "de-CH"]


@pytest.mark.parametrize("target, available", [
    ("es-US", ["es-ES", "es-419"]),
    ("es-BR", ["es-ES", "es-419"]),
    ("es-CA", ["es-ES", "es-419"]),
    ("es-US", ["es", "es-ES", "es-419", "es-MX"]),
    ("pt-PT", ["pt", "pt-BR"]),
    ("pt-BR", ["pt", "pt-BR"]),
    ("pt-419", ["pt-PT", "pt-BR"]),
    ("pt-CA", ["pt-PT", "pt-BR"]),
    ("pt-MX", ["pt-PT", "pt-BR"]),
    ("pt-US", ["pt-PT", "pt-BR"]),
] + [(t, GERMAN) for t in ("de-419", "de-BR", "de-CA", "de-GB", "de-IN", "de-MX", "de-PT", "de-US")])
def test_unstated_region_still_reaches_region_containment(target, available):
    assert closest_lang(target, available, within_language=True) == closest_lang(target, available)


@pytest.mark.parametrize("target, expected", [
    ("es-US", "es-419"), ("es-BR", "es-419"), ("es-CA", "es-419"),
    ("pt-419", "pt-BR"), ("pt-CA", "pt-BR"), ("pt-MX", "pt-BR"), ("pt-US", "pt-BR"),
])
def test_containment_values(target, expected):
    available = ["es-ES", "es-419"] if target.startswith("es") else ["pt-PT", "pt-BR"]
    assert closest_lang(target, available, within_language=True) == expected


@pytest.mark.parametrize("target, available", [
    ("hr-Cyrl", ["hr", "hr-Latn"]),
    ("hi-Latn", ["hi"]),
    ("ms-Arab", ["ms"]),
    ("sd-Deva", ["sd"]),
    ("uz-Cyrl", ["uz"]),
    ("bal-Latn", ["bal"]),
    ("bs-Cyrl", BOSNIAN),
    ("sr-Latn-RS", ["sr", "cnr"]),
])
def test_stated_script_that_no_candidate_has_gives_none(target, available):
    assert closest_lang(target, available, within_language=True) is None


@pytest.mark.parametrize("target, available, expected", [
    ("uz-Cyrl", ["uz", "uz-Cyrl"], "uz-Cyrl"),
    ("bal-Latn", ["bal", "bal-Latn"], "bal-Latn"),
    ("ms-Arab", ["ms", "ms-Arab"], "ms-Arab"),
    ("hi-Latn", ["hi", "hi-Latn"], "hi-Latn"),
])
def test_stated_script_that_a_candidate_has_wins(target, available, expected):
    assert closest_lang(target, available, within_language=True) == expected


@pytest.mark.parametrize("target, available, expected", [
    ("sr_Latn", ["sr"], None),
    ("sr_Latn_RS", ["sr", "cnr"], None),
    ("und-Zzzz", ["und"], "und"),
])
def test_a_stated_script_is_read_from_any_spelling(target, available, expected):
    assert closest_lang(target, available, within_language=True) == expected


@pytest.mark.parametrize("target, available, expected", [
    ("id-ID", ["in", "id"], "id"),
    ("id-ID", ["id", "in"], "id"),
    ("id", ["in", "id"], "id"),
    ("he-IL", ["iw", "he"], "he"),
    ("he-IL", ["he", "iw"], "he"),
    ("id-ID", ["in-ID", "id-ID"], "id-ID"),
    ("id-ID", ["id-ID", "in-ID"], "id-ID"),
])
def test_within_language_prefers_current_code(target, available, expected):
    assert closest_lang(target, available, within_language=True) == expected


@pytest.mark.parametrize("target, available, expected", [
    ("id-ID", ["in"], "in"),
    ("iw-IL", ["iw"], "iw"),
    ("id-ID", ["in-ID"], "in-ID"),
])
def test_within_language_deprecated_only_is_returned(target, available, expected):
    assert closest_lang(target, available, within_language=True) == expected
