"""closest_lang(within_language=True): only candidates of the requested language compete."""
import json
import random
from importlib.resources import files

import pytest

from linguatag import closest_lang, standardize_lang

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
    ("zh-TW", ["zh-Hans", "zh-Hant"], "zh-Hant"),
    ("zh-HK", ["zh-Hans", "zh-Hant-TW"], "zh-Hant-TW"),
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
    ("sr-Latn-RS", ["sr", "cnr"], "sr"),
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
