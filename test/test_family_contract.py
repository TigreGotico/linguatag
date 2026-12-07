"""The family() strings of the leader languages are a consumer contract.

The benchmarks session groups results by these strings and by their level-1
name, so a rename changes every board that it groups.
"""
import pytest

from linguatag import family, family_path

IE, ROMANCE, GERMANIC = "Indo-European", ("Indo-European", "Italic", "Romance"), (
    "Indo-European", "Germanic", "Northwest Germanic")
INDO_ARYAN = ("Indo-European", "Indo-Iranian", "Indo-Aryan")

LEADER_FAMILIES = {
    "pt-PT": ROMANCE + ("Ibero-Romance",),
    "pt-BR": ROMANCE + ("Ibero-Romance",),
    "es-CO": ROMANCE + ("Ibero-Romance",),
    "fr-FR": ROMANCE + ("Gallo-Romance",),
    "it-IT": ROMANCE + ("Italo-Romance",),
    "de-DE": GERMANIC + ("West Germanic",),
    "nl-NL": GERMANIC + ("West Germanic",),
    "da-DK": GERMANIC + ("North Germanic",),
    "kab": ("Afro-Asiatic", "Berber"),
    "hi-IN": INDO_ARYAN,
    "bn-IN": INDO_ARYAN,
    "mwr": INDO_ARYAN,
}

CONSUMER = ("benchmarks groups results by these strings; "
            "tell the benchmarks session before changing them")


@pytest.mark.parametrize("tag,path", LEADER_FAMILIES.items())
def test_the_family_string_of_a_leader_language_is_stable(tag, path):
    assert family(tag) == " > ".join(path), f"{tag}: {CONSUMER}"
    assert family_path(tag) == path, f"{tag}: {CONSUMER}"


@pytest.mark.parametrize("tag,path", LEADER_FAMILIES.items())
def test_the_level_one_name_of_a_leader_language_is_stable(tag, path):
    assert family_path(tag)[0] == path[0], f"{tag}: level-1 name changed. {CONSUMER}"
