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
]


@pytest.mark.parametrize("tag, canonical, reason", CONSUMER_ROWS + OTHER_ROWS)
def test_canonical_tag(tag, canonical, reason):
    assert canonical_tag(tag) == (canonical, reason)


@pytest.mark.parametrize("tag", ["pt", "en", "zh", "sv", "es"])
def test_canonical_tag_adds_no_region(tag):
    assert canonical_tag(tag)[0] == tag
