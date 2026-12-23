from pathlib import Path

import pytest

import linguatag
from linguatag import language_name


@pytest.mark.parametrize("tag,name", [
    ("en", "English"),
    ("ca", "Catalan"),
    ("ca-ES", "Catalan (Spain)"),
    ("pt-BR", "Portuguese (Brazil)"),
    ("pt_PT.UTF-8", "Portuguese (Portugal)"),
    ("zh-Hant", "Chinese (Traditional)"),
    ("zh-Hans-CN", "Chinese (Simplified, China)"),
    ("sr-Latn", "Serbian (Latin)"),
    ("es-419", "Spanish (Latin America)"),
    ("ca-ES-valencia", "Catalan (Spain)"),
    ("pt-PT-x-porto", "Portuguese (Portugal)"),
    ("cmn", "Chinese"),
    ("yue", "Cantonese"),
    ("zz-ZZ", None),
    ("xx", None),
    ("qaa", None),
    ("und", None),
    ("x-foo", None),
    ("", None),
    ("pt-PT-", None),
    ("en-ZZ", "English"),
])
def test_language_name(tag, name):
    assert language_name(tag) == name


def test_the_cldr_licence_ships_beside_the_names():
    package = Path(linguatag.__file__).parent
    root = Path(__file__).resolve().parent.parent
    assert (package / "data" / "LICENSE-CLDR").read_text() == (root / "LICENSE-CLDR").read_text()
