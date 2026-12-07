"""The descent rule of ``ancestry_similarity`` (roadmap row B6).

On the ``parent`` field, clades included. A branch point is a node with two or more
children. A tag and its ancestor ``n`` parent steps apart give ``0.9 ** n``. Two other
tags give ``0.6 ** (height - depth)``: ``depth`` counts the branch points from the root to
their nearest shared ancestor, and ``height`` is the largest number of branch points
above and including any tag of that family (12 for Indo-European). A direct contact link of
weight ``w`` lifts a value ``v > 0`` to ``v * (1 + w * (1 / 0.6 - 1))``, and gives ``w`` when
``v`` is 0. Expected values are worked out by hand from this rule and the tree in
``linguatag/data/genealogy.json``.
"""
import warnings

import pytest

from linguatag import ancestry_similarity as sim


@pytest.mark.parametrize("a, b, expected", [
    # eu is the parent of eu-x-zuberera: one parent step, 0.9 ** 1.
    ("eu", "eu-x-zuberera", 0.9),
    # es-CO hangs from es-ES (one step): 0.9. The depth of the lect in the tree does not matter.
    ("es-ES", "es-CO", 0.9),
    # pt-PT-x-porto -> pt-PT-x-minho -> pt-PT: two steps, 0.9 ** 2 = 0.81.
    ("pt-PT", "pt-PT-x-porto", 0.81),
    # Indo-European has height 12. pt-PT and es-ES share x-clade-iberrom, which has 7 branch
    # points from the root to itself: 0.6 ** (12 - 7) = 0.07776.
    ("pt-PT", "es-ES", 0.07776),
    ("es", "pt", 0.07776),
    # Shared x-clade-west2813 (depth 5): 0.6 ** 7 = 0.0279936.
    ("pt-PT", "fr-FR", 0.0279936),
    # Shared x-clade-roma1334 (depth 4): 0.6 ** 8 = 0.01679616. Same for it and fr.
    ("pt-PT", "ro", 0.01679616),
    ("it", "fr", 0.01679616),
    # Shared ine (depth 2): 0.6 ** 10 = 0.0060466. The depth of the French subtree does not matter.
    ("it", "ru", 0.00604662),
    ("en-US", "ru", 0.00604662),
    ("de-DE", "mwr", 0.00604662),
    # Shared x-clade-midd1352 (depth 7): 0.6 ** 5 = 0.07776.
    ("fa", "lrc", 0.07776),
    # Shared ira (depth 6): 0.6 ** 6 = 0.046656.
    ("fa", "mzn", 0.046656),
    # Shared x-clade-iran1269 (depth 5): 0.6 ** 7.
    ("fa", "ps", 0.0279936),
    # Shared gem-x-west (depth 7): 0.6 ** 5. Shared gem-x-north-west (depth 5): 0.6 ** 7.
    ("de-DE", "nl-NL", 0.07776),
    ("de-DE", "is", 0.0279936),
    # Two sisters under x-clade-luri1252 (depth 8): 0.6 ** 4.
    ("lrc", "luz", 0.1296),
    # pt-PT and pt-BR share pt-PT-x-medieval (depth 9): 0.6 ** 3.
    ("pt-PT", "pt-BR", 0.216),
    ("es-PE-x-andino", "es-BO-x-andino", 0.216),
    # eu-biscayan and eu-x-zuberera share eu (depth 1); the family height is 2: 0.6 ** 1.
    ("eu-biscayan", "eu-x-zuberera", 0.6),
    # No shared ancestor, no contact link.
    ("es", "ja", 0.0),
    ("es-PE-x-andino", "eu", 0.0),
    # With no shared ancestor, a contact link gives its weight: ht lexifier fr-FR 0.65, gn 0.1.
    ("ht", "fr-FR", 0.65),
    ("es-AR-x-nordeste", "gn", 0.1),
    # da and nb share gem-x-north (depth 6): v = 0.6 ** 6 = 0.046656. The nb link to da has
    # weight 0.12: 0.046656 * (1 + 0.12 * (1 / 0.6 - 1)) = 0.046656 * 1.08.
    ("da", "nb", 0.05038848),
    # hi and bn share sa (depth 6): v = 0.046656, adstrate weight 0.05: 0.046656 * (1 + 0.05 * 2 / 3).
    ("hi", "bn", 0.0482112),
    # Same node.
    ("pt-PT", "pt-PT", 1.0),
])
def test_the_rule_gives_the_hand_derived_value(a, b, expected):
    assert sim(a, b) == pytest.approx(expected, abs=1e-6)
    assert sim(b, a) == pytest.approx(expected, abs=1e-6)


def test_a_lect_scores_the_same_against_its_language_at_every_depth():
    assert sim("eu", "eu-x-zuberera") == sim("es-ES", "es-CO") == pytest.approx(0.9)


def test_pt_fr_is_nearer_than_pt_ro():
    assert sim("pt-PT", "fr-FR") > sim("pt-PT", "ro")


def test_italian_is_nearer_to_french_than_to_russian():
    assert sim("it", "fr") > sim("it", "ru")


def test_a_deeper_subtree_does_not_lower_a_value():
    # The French subtree has more levels than the Romanian one; both pairs part under the same ancestor.
    assert sim("pt-PT", "fr-FR") == sim("pt-PT", "es-ES") * 0.6 ** 2


def test_persian_is_nearer_to_luri_than_to_mazanderani_than_to_pashto():
    assert sim("fa", "lrc") > sim("fa", "mzn") > sim("fa", "ps")


def test_german_is_nearer_to_dutch_than_to_icelandic_than_to_marwari():
    assert sim("de-DE", "nl-NL") > sim("de-DE", "is") > sim("de-DE", "mwr")
    assert sim("de-DE", "mwr") < 0.1


def test_a_contact_link_never_lifts_a_pair_past_the_next_descent_level():
    # hi and bn part at depth 6, value 0.6 ** 6. The next descent level is depth 7, 0.6 ** 5 = 0.07776,
    # which a link of weight 1.0 reaches and none passes.
    assert sim("hi", "bn") < 0.07776


@pytest.mark.xfail(strict=True, reason="nb links to da with a superstrate weight of 0.12: TigreGotico/linguatag#394")
def test_danish_is_nearer_to_bokmal_than_to_swedish():
    assert sim("da", "nb") > sim("da", "sv")


@pytest.mark.parametrize("keyword, value", [
    ("temporal_decay", False), ("temporal_decay", True), ("decay_halflife", 100.0), ("max_depth", 3),
])
def test_a_removed_argument_warns_and_changes_nothing(keyword, value):
    with pytest.warns(DeprecationWarning, match=keyword) as record:
        assert sim("pt-PT", "es-ES", **{keyword: value}) == pytest.approx(0.07776)
    assert len(record) == 1
    others = {"temporal_decay", "decay_halflife", "max_depth"} - {keyword}
    assert not any(name in str(record[0].message) for name in others)


def test_the_default_call_does_not_warn():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        sim("pt-PT", "es-ES")
