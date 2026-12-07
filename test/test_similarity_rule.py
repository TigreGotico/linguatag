"""The descent rule of ``ancestry_similarity`` (roadmap row B6).

On the ``parent`` field, clades included. A branch point is a node with two or more
children. A tag and its ancestor ``n`` parent steps apart give ``0.9 ** n``. Two other
tags give ``0.6 ** (level - depth)``: ``depth`` counts the branch points from the root to
their nearest shared ancestor, ``level`` the branch points above the deeper tag plus one.
A direct contact link of weight ``w`` lifts a value ``v`` to ``1 - (1 - v)(1 - w)``.
Expected values are worked out by hand from this rule and the tree in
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
    # Shared ancestor x-clade-iberrom, which has 7 branch points from the root to itself.
    # pt-PT has 10 branch points above it and itself counted, es-ES has 9: level 10.
    # 0.6 ** (10 - 7) = 0.216.
    ("pt-PT", "es-ES", 0.216),
    # Shared ancestor x-clade-west2813 (depth 5); pt-PT and fr-FR both have level 10:
    # 0.6 ** 5 = 0.07776. Shared ancestor x-clade-roma1334 (depth 4) for ro, level of pt-PT 10:
    # 0.6 ** 6 = 0.046656.
    ("pt-PT", "fr-FR", 0.07776),
    ("pt-PT", "ro", 0.046656),
    # Shared ancestor x-clade-midd1352 (depth 7), both levels 9: 0.6 ** 2 = 0.36.
    ("fa", "lrc", 0.36),
    # Shared ancestor ira (depth 6), level of fa 9: 0.6 ** 3 = 0.216.
    ("fa", "mzn", 0.216),
    # Shared ancestor x-clade-iran1269 (depth 5), level of fa 9: 0.6 ** 4 = 0.1296.
    ("fa", "ps", 0.1296),
    # Shared ancestor gem-x-west (depth 7), levels 9 and 8: 0.6 ** 2 = 0.36.
    ("de-DE", "nl-NL", 0.36),
    # Shared ancestor gem-x-north-west (depth 5), level 9: 0.6 ** 4 = 0.1296.
    ("de-DE", "is", 0.1296),
    # Shared ancestor ine (depth 2), level of mwr 10: 0.6 ** 8 = 0.016796.
    ("de-DE", "mwr", 0.01679616),
    # Two sisters under x-clade-luri1252 (depth 8), both level 9: 0.6 ** 1.
    ("lrc", "luz", 0.6),
    # Both hang from eu (depth 1) as one-branch-point lects: level 2, 0.6 ** (2 - 1).
    ("eu-biscayan", "eu-x-zuberera", 0.6),
    # Shared ancestor ine (depth 2), levels 11 and 7: 0.6 ** 9 = 0.010078.
    ("en-US", "ru", 0.010077696),
    # No shared ancestor, no contact link.
    ("es", "ja", 0.0),
    # ht has no parent. The lexifier link to fr-FR has weight 0.65: 1 - (1 - 0) * (1 - 0.65).
    ("ht", "fr-FR", 0.65),
    # gn has no shared ancestor with es-AR-x-nordeste; the contact link has weight 0.1.
    ("es-AR-x-nordeste", "gn", 0.1),
    # Same node.
    ("pt-PT", "pt-PT", 1.0),
])
def test_the_rule_gives_the_hand_derived_value(a, b, expected):
    assert sim(a, b) == pytest.approx(expected, abs=1e-4)
    assert sim(b, a) == pytest.approx(expected, abs=1e-4)


def test_a_lect_scores_the_same_against_its_language_at_every_depth():
    assert sim("eu", "eu-x-zuberera") == sim("es-ES", "es-CO") == pytest.approx(0.9)


def test_pt_fr_is_nearer_than_pt_ro():
    assert sim("pt-PT", "fr-FR") > sim("pt-PT", "ro")


def test_persian_is_nearer_to_luri_than_to_mazanderani_than_to_pashto():
    assert sim("fa", "lrc") > sim("fa", "mzn") > sim("fa", "ps")


def test_german_is_nearer_to_dutch_than_to_icelandic_than_to_marwari():
    assert sim("de-DE", "nl-NL") > sim("de-DE", "is") > sim("de-DE", "mwr")
    assert sim("de-DE", "mwr") < 0.1


def test_the_andino_lects_of_two_countries_share_the_spanish_branch():
    # Shared ancestor es-ES (depth 9), both levels 11: 0.6 ** 2 = 0.36.
    assert sim("es-PE-x-andino", "es-BO-x-andino") == pytest.approx(0.36)
    assert sim("es-PE-x-andino", "eu") == 0.0


@pytest.mark.xfail(strict=True, reason="nb links to da with a superstrate weight of 0.12: TigreGotico/linguatag#394")
def test_danish_is_nearer_to_bokmal_than_to_swedish():
    assert sim("da", "nb") > sim("da", "sv")


@pytest.mark.parametrize("keyword, value", [
    ("temporal_decay", False), ("temporal_decay", True), ("decay_halflife", 100.0), ("max_depth", 3),
])
def test_a_removed_argument_warns_and_changes_nothing(keyword, value):
    with pytest.warns(DeprecationWarning, match=keyword):
        assert sim("pt-PT", "es-ES", **{keyword: value}) == pytest.approx(0.216)


def test_the_default_call_does_not_warn():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        sim("pt-PT", "es-ES")
