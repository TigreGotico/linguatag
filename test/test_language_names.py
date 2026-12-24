import unicodedata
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


@pytest.mark.parametrize("tag,in_language,name", [
    ("de", "es", "alemán"),
    ("pt-BR", "pt-PT", "português"),
    ("ja", "an", None),
    ("ja", "ja", None),
    ("qaa", "es", None),
])
def test_language_name_in_another_language(tag, in_language, name):
    assert language_name(tag, in_language) == name


def test_autonym():
    assert linguatag.autonym("pt-BR") == "português"
    assert linguatag.autonym("de") == "Deutsch"
    assert linguatag.autonym("qaa") is None


def test_autonym_in_the_script_of_the_tag():
    # sr_Latn.xml and uz_Cyrl.xml of CLDR 49
    assert linguatag.autonym("sr") == "српски"
    assert linguatag.autonym("sr-Latn") == "srpski"
    assert linguatag.autonym("uz-Cyrl") == "ўзбекча"


@pytest.mark.parametrize("tag,name", [
    # Read from common/main/*.xml of the CLDR release 49, which the package does not read
    ("pt", "português"),
    ("pt-BR", "português (Brasil)"),
    ("pt_PT.UTF-8", "português (Portugal)"),
    ("de-DE", "Deutsch (Deutschland)"),
    ("pt-PT", "português (Portugal)"),
    ("zh-TW", "中文（台灣）"),
    ("sr-Latn", "srpski (latinica)"),
    ("es-419", "español (Latinoamérica)"),
    ("eu-ES", "euskara (Espainia)"),
    ("kab-DZ", "Taqbaylit (Lezzayer)"),
    ("ar-SA", "العربية (المملكة العربية السعودية)"),
    ("sr-RS", "српски (Србија)"),
    ("sr-Latn-RS", "srpski (latinica, Srbija)"),
    ("ko-KR", "한국어(대한민국)"),
    ("zh-CN", "中文（中国）"),
    ("cmn-CN", "中文（中国）"),
    ("zh-Hant-TW", "中文（繁體，台灣）"),
    # The sources are beside CITED_AUTONYMS and CITED_REGIONS in scripts/extract_cldr.py
    ("an-ES", "aragonés (Espanya)"),
    ("mwl", "mirandés"),
    ("mwl-PT", "mirandés (Pertual)"),
    ("mwr", "मारवाड़ी"),
    # No name in the data: the code
    ("mwr-IN", "मारवाड़ी (IN)"),
    ("pt-ZW", "português (ZW)"),
    ("en-ZZ", "English"),
    # A malformed part after the language adds nothing
    ("en-U", "English"),
    ("hr_O", "hrvatski"),
    ("IT-2", "italiano"),
    ("arz-EG", None),
    ("qaa", None),
    ("qaa-BR", None),
    ("und", None),
    ("x-foo", None),
    ("pt-PT-", None),
    ("", None),
])
def test_native_name(tag, name):
    assert linguatag.native_name(tag) == (name and unicodedata.normalize("NFC", name))


def test_find_language():
    assert linguatag.find_language("Alemán", "es") == "de"
    assert linguatag.find_language("German") == "de"
    assert linguatag.find_language("banana", "es") is None
    assert linguatag.find_language("German", "ja") is None


@pytest.mark.parametrize("tag,code", [
    ("de-AT", "deu"), ("fr", "fra"), ("zh", "zho"), ("eu", "eus"), ("tl", "tgl"),
    ("ak", "aka"), ("tw", "twi"), ("yue", "yue"), ("qaa", None), ("und", None), ("x-foo", None),
])
def test_alpha3(tag, code):
    assert linguatag.alpha3(tag) == code


def test_every_two_letter_code_has_an_alpha3_code():
    two = [code for code in linguatag._bcp47.registry("language") if len(code) == 2]
    assert [code for code in two if linguatag.alpha3(code) is None] == []


@pytest.mark.parametrize("tag,in_language,name", [
    ("pl", "pt", "polaco"),
    ("pl", "pt-AO", "polaco"),
    ("pl", "pt-BR", "polonês"),
    ("cs", "pt_PT", "checo"),
])
def test_a_region_has_its_own_names_and_bare_pt_is_portugal(tag, in_language, name):
    assert language_name(tag, in_language) == name


def test_find_language_reads_the_region_and_its_parents():
    assert linguatag.find_language("polaco", "pt") == "pl"
    assert linguatag.find_language("checo", "pt") == "cs"
    assert linguatag.find_language("polonês", "pt") == "pl"


def test_find_language_ignores_unicode_composition():
    decomposed = unicodedata.normalize("NFD", "alemán")
    assert decomposed != "alemán"
    assert linguatag.find_language(decomposed, "es") == "de"
