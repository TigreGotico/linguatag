"""canonical_tag gives the canonical tag and the rule that made it."""
import pytest

from linguatag import canonical_tag

# The ten rows of orthography2ipa (roadmap C2). orthography2ipa maps
# zh-Hant-TW to zh, and the data has no zh-Hant or zh-TW key.
CONSUMER_ROWS = [
    ("por", "pt", "iso639-3"),
    ("eng", "en", "iso639-3"),
    ("glg", "gl", "iso639-3"),
    ("ron", "ro", "iso639-3"),
    ("arg", "an", "iso639-3"),
    ("lat", "la", "iso639-3"),
    ("swe", "sv", "iso639-3"),
    ("ell", "el", "iso639-3"),
    ("zho", "zh", "iso639-3"),
    ("zh-Hant-TW", "zh", "lect-fallback"),
]

OTHER_ROWS = [
    ("cmn", "zh", "macrolanguage"),
    ("iw", "he", "deprecated"),
    ("mo", "ro", "deprecated"),
    ("es-CL-x-andino", "es-CL-x-norte", "renamed"),
    ("pt-PT", "pt-PT", None),
    ("pt", "pt", None),
    ("cmn-Hans", "zh-Hans", "macrolanguage"),
]

# Expected values from CLDR aliases.json (languageAlias): the replacement
# keeps its script, but a region that the input does not have goes; a
# legacy or deprecated row gives "deprecated", an overlong row "iso639-3".
REVIEW_ROWS = [
    ("swc", "sw", "iso639-3"),          # swc -> sw-CD, overlong
    ("cnr", "sr", "deprecated"),        # cnr -> sr-ME, legacy
    ("prs", "fa", "iso639-3"),          # prs -> fa-AF, overlong
    ("drw", "fa", "deprecated"),        # drw -> fa-AF, deprecated
    ("zh-cmn-Hans", "zh-Hans", "deprecated"),  # zh-cmn -> zh, deprecated
    ("sh", "sr-Latn", "deprecated"),    # sh -> sr-Latn, legacy
    ("sh-Cyrl", "sr-Cyrl", "deprecated"),  # UTS #35: a script in the source tag wins over the replacement
    ("i-klingon", "tlh", "deprecated"),
    ("art-lojban", "jbo", "deprecated"),
    ("zh-min-nan", "nan", "deprecated"),
    ("i-default", "en-x-i-default", "deprecated"),  # legacy
    # CLDR maps tl to fil (legacy); linguatag keeps tl (docs/parsing.md).
    ("tl", "tl", None),
    ("tgl", "tl", "iso639-3"),
    # Suppress-Script stays: no rule in the closed set removes it.
    ("en-Latn", "en-Latn", None),
    # IANA grandfathered, Preferred-Value sfb; not in aliases.json.
    ("sgn-BE-FR", "sfb", "deprecated"),
]


@pytest.mark.parametrize("tag, canonical, reason", CONSUMER_ROWS + OTHER_ROWS + REVIEW_ROWS)
def test_canonical_tag(tag, canonical, reason):
    assert canonical_tag(tag) == (canonical, reason)


@pytest.mark.parametrize("tag", ["pt", "en", "zh", "sv", "es"])
def test_canonical_tag_adds_no_region(tag):
    assert canonical_tag(tag)[0] == tag


@pytest.mark.parametrize("tag", ["por", "eng", "zho", "sh", "cmn-Hans"])
def test_a_tag_that_no_rule_changes_has_no_reason(tag):
    canonical, _ = canonical_tag(tag)
    assert canonical_tag(canonical) == (canonical, None)
