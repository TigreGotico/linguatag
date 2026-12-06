"""Temporal decay counts the years since two lineages split.

The factor for a shared ancestor is ``exp(-(2025 - split) / 2000)``, where the split year
is the smallest start year of the two nodes under the ancestor (the first node with a
period, walking down each path). The factor is 1.0 when no node has a period. The
similarity is the largest product ``weight_a * weight_b * factor`` over the shared
ancestors. Start years come from ``linguatag/data/times.json``, weights from
``linguatag/data/genealogy.json``.
"""
import pytest

from linguatag import ancestry_similarity
from linguatag._lineage import _split_year


@pytest.mark.parametrize("regional, language, siblings", [
    ("de-AT", "de", ("nl", "da")),
    ("nl-BE", "nl", ("de", "da")),
    ("es-MX", "es", ("pt", "fr")),
    ("pt-BR", "pt", ("es", "gl")),
    ("fr-CA", "fr", ("it", "es")),
])
def test_a_regional_lect_is_closest_to_its_parent_language(regional, language, siblings):
    own = ancestry_similarity(regional, language)
    for sibling in siblings:
        assert own > ancestry_similarity(regional, sibling)
        assert own > ancestry_similarity(language, sibling)


@pytest.mark.parametrize("a, b, expected", [
    # de-DE is the only parent of de-AT (weight 1.0). The shared node is de-DE itself, so
    # only de-AT lies under it: split 1800 (de-AT), factor exp(-225/2000) = 0.89360.
    ("de-AT", "de", 0.8935973),
    # Shared ancestor gem-x-west. de-DE -> goh 0.92 -> gem-x-west 1.0; nl-NL -> odt 0.9 -> gem-x-west 1.0.
    # Entries goh (750) and nl-NL (510; odt has no period): split 510, factor exp(-1515/2000) = 0.46868.
    # 0.92 * 0.9 * 0.46868 = 0.38820.
    ("de", "nl", 0.3881971),
    # Shared ancestor gem-x-north-west. de-DE -> goh 0.92; is -> non 0.95 -> gem-x-north 1.0.
    # Entries goh (750) and gem-x-north (200): split 200, factor exp(-1825/2000) = 0.40148.
    # 0.92 * 0.95 * 0.40148 = 0.35093.
    ("de", "is", 0.3509278),
    # Shared ancestor pt-PT-x-medieval. pt-PT 1.0 and pt-BR 0.85. pt-BR starts 1601 and
    # pt-PT 1214, so the split is the earlier start, 1214: factor exp(-811/2000) = 0.66664. 0.85 * 0.66664 = 0.56665.
    ("pt-PT", "pt-BR", 0.5666469),
    # Shared ancestor la-x-hispania. es-ES -> es-ES-x-medieval 0.85 -> la-x-hispania 0.78 = 0.663;
    # pt-PT -> pt-PT-x-medieval 1.0 -> roa-x-galaico-pt 1.0 -> la-x-hispania 0.8.
    # Entries es-ES-x-medieval (1200) and roa-x-galaico-pt (1100): split 1100, factor
    # exp(-925/2000) = 0.62986. 0.663 * 0.8 * 0.62986 = 0.33400.
    ("es", "pt", 0.3339968),
    # ur has the parent hi with weight 0.75. hi is the shared node and ur lies under it:
    # split 1800, factor 0.89360. 0.75 * 0.89360 = 0.67020.
    ("hi", "ur", 0.6701980),
    # mrj -> urj 0.9 and krl -> urj 1.0; no node under urj has a period: factor 1.0.
    ("mrj", "krl", 0.9),
    # bbc -> poz 0.9 and nia -> poz 0.9; no period: factor 1.0. 0.9 * 0.9 = 0.81.
    ("bbc", "nia", 0.81),
    # Shared node pt-BR. Both dialects hang from pt-BR with 1.0. The entry pt-BR-x-cuiaba has
    # no period, so only pt-BR-x-rj counts: split 1700, factor exp(-325/2000) = 0.85002.
    ("pt-BR-x-cuiaba", "pt-BR-x-rj", 0.8500161),
    # Shared ancestor ine. pt-PT reaches it through ine-x-italic (-1000), gem is -500; the
    # smaller start -1000 gives factor exp(-3025/2000) = 0.22033. Weights 0.576 * 0.92:
    # la-x-hispania -> x-clade-roma1334 0.8, which reads la-x-late, -> la 0.9.
    ("pt", "de", 0.1167723),
])
def test_the_factor_follows_the_split_year(a, b, expected):
    assert ancestry_similarity(a, b) == pytest.approx(expected, abs=1e-6)


def test_an_entry_without_a_period_takes_the_first_period_further_down():
    assert _split_year(("pt-BR-x-cuiaba", "pt-BR-x-rj"), ("pt-BR-x-cuiaba",)) == 1700


def test_no_period_on_either_path_gives_no_split_year():
    assert _split_year(("mrj",), ("krl",)) is None


def test_temporal_decay_off_keeps_the_link_weights():
    assert ancestry_similarity("de-AT", "de", temporal_decay=False) == 1.0
    assert ancestry_similarity("pt-PT", "pt-BR", temporal_decay=False) == pytest.approx(0.85)


WEST_GERMANIC = ("de", "nl")
OTHER_GERMANIC = ("is", "da")


@pytest.mark.parametrize("decay", [
    True,
    pytest.param(False, marks=pytest.mark.xfail(
        strict=True, reason="without decay de/is is 0.92*0.95 and de/nl is 0.92*0.9: the nl-NL weight decides")),
])
def test_west_germanic_languages_are_closer_to_each_other_than_to_north_germanic(decay):
    for a, b in (WEST_GERMANIC, WEST_GERMANIC[::-1]):
        for other in OTHER_GERMANIC:
            assert ancestry_similarity(a, b, temporal_decay=decay) > ancestry_similarity(a, other, temporal_decay=decay)


@pytest.mark.parametrize("decay", [True, False])
def test_spanish_is_closer_to_portuguese_than_to_italian(decay):
    assert ancestry_similarity("es", "pt", temporal_decay=decay) > ancestry_similarity("es", "it", temporal_decay=decay)
