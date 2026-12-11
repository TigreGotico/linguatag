"""The first two family() levels of the leader languages are a consumer contract.

The o2i calibration scripts of the benchmarks session (tools/bench/o2i_calibrate.py,
tools/bench/o2i_threshold.py in the agent workspace) split family() on ">" and
group thresholds by the first one or two levels.
"""
import pytest

from linguatag import family, family_path

LEADER_TOP_LEVELS = {
    "pt-PT": ("Indo-European", "Italic"),
    "pt-BR": ("Indo-European", "Italic"),
    "es-CO": ("Indo-European", "Italic"),
    "fr-FR": ("Indo-European", "Italic"),
    "it-IT": ("Indo-European", "Italic"),
    "de-DE": ("Indo-European", "Germanic"),
    "nl-NL": ("Indo-European", "Germanic"),
    "da-DK": ("Indo-European", "Germanic"),
    "kab": ("Afro-Asiatic", "Berber"),
    "hi-IN": ("Indo-European", "Indo-Iranian"),
    "bn-IN": ("Indo-European", "Indo-Iranian"),
    "mwr": ("Indo-European", "Indo-Iranian"),
}

CONSUMER = ("the o2i calibration of tools/bench groups by the first two levels; "
            "tell the benchmarks session if they change for a leader language")


@pytest.mark.parametrize("tag,top", LEADER_TOP_LEVELS.items())
def test_the_first_two_family_levels_of_a_leader_language_are_stable(tag, top):
    assert family_path(tag)[:2] == top, f"{tag}: {CONSUMER}"
    assert family(tag).split(" > ")[:2] == list(top), f"{tag}: {CONSUMER}"
