"""How near two lects are: tags that name a dialect with a private-use subtag.

BCP-47 gives a private-use subtag no meaning, so the UTS #35 matching
distance ignores it:
``an-x-cheso``, ``an-x-ansotano`` and ``an`` are all at distance 0. The
genealogy in ``data/genealogy.json`` places each lect in a tree, a dialect
under its language and a sub-dialect under its dialect, and the number of
steps between two tags in it is their nearness.

A lect score is added to the language distance only when a caller asks for one,
with one of two orders:

``"dialect"``
    The nearest other dialect first, the standard language after it. A parent
    dialect is 1 step away, a sibling 2, anything further or unknown 3, and
    the standard language 4.
``"standard"``
    The standard language first (1), the dialects after it by the same steps
    (2 to 4). For a request with no private-use subtag, the lect that the
    ``standards`` table of ``data/lects.json`` lists for the language in its
    region also scores 1.
    Two standard lects of one region tie.

A request for the standard language scores a dialect of it by its steps plus 1.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Dict, FrozenSet, List, Optional, Tuple

from linguatag._bcp47 import _raw_data, is_region
from linguatag._regions import with_default_region
from linguatag._standardize import standardize_lang

LECT_MODES = ("dialect", "standard")

_FAR = 3
_STANDARD_LAST = _FAR + 1


@lru_cache(maxsize=1)
def _parents() -> Dict[str, str]:
    nodes = _raw_data("genealogy.json")["nodes"]
    return {tag: node["parent"] for tag, node in nodes.items() if node.get("parent")}


def private_use(tag: str) -> Tuple[str, ...]:
    """The private-use subtags of ``tag``: ``("cheso",)`` for ``an-x-cheso``."""
    parts = standardize_lang(tag).lower().split("-")
    return tuple(parts[parts.index("x") + 1:]) if "x" in parts else ()


def without_private_use(tag: str) -> str:
    """``tag`` standardized, without its private-use subtags."""
    tag = standardize_lang(tag)
    base, separator, _ = tag.partition("-x-")
    return base if separator else tag


@lru_cache(maxsize=1)
def _known() -> FrozenSet[str]:
    """Every lect that the data names, lowercase."""
    parents = _parents()
    return frozenset(tag.lower() for tag in [*parents, *parents.values(), *_raw_data("lects.json")["lects"]])


def _drop_last_private_use(tag: str) -> str:
    """``tag`` without its last private-use subtag: ``an-x-cheso-foo`` is
    ``an-x-cheso``, and ``an-x-cheso`` is ``an``."""
    head, _, _ = tag.rpartition("-")
    return head[:-2] if head.endswith("-x") else head


def _ancestors(tag: str) -> List[str]:
    """``tag`` and its ancestors. A lect the tree does not hold loses one
    private-use subtag at a time (RFC 4647 section 3.4) until it reaches a
    lect the tree holds, or its language."""
    parents = _parents()
    chain = [tag]
    while len(chain) <= len(parents) + len(tag):
        node = chain[-1]
        if node in parents:
            chain.append(parents[node])
        elif private_use(node) and not node.lower().startswith("x-"):
            chain.append(_drop_last_private_use(node))
        else:
            break
    return [node.lower() for node in chain]


def _without_extensions(tag: str) -> str:
    """``tag`` without its extensions: ``pt-PT-u-ca-gregory-x-porto`` is
    ``pt-PT-x-porto``."""
    kept, in_extension = [], False
    for index, part in enumerate(tag.split("-")):
        if index and len(part) == 1:
            in_extension = part.lower() != "x"
        if not in_extension:
            kept.append(part)
    return "-".join(kept)


def _as_known_lect(tag: str) -> str:
    """``tag`` as the nearest lect that the data names: an unknown subtag
    after a lect (``pt-BR-x-sp-foo``) does not change the lect."""
    known = _known()
    for node in _ancestors(_without_extensions(standardize_lang(tag))):
        if node in known or _without_region(node) in known:
            return node
        if not private_use(node):
            return node
    return tag


def _without_region(tag: str) -> str:
    """``tag`` without a region subtag: ``eu-fr-x-zuberera`` is ``eu-x-zuberera``."""
    parts = tag.split("-")
    for index, part in enumerate(parts[1:3], start=1):
        if len(part) == 1:
            break
        if is_region(part):
            return "-".join(parts[:index] + parts[index + 1:])
    return tag


def region_free_lect(tag: str) -> Optional[str]:
    """The known lect that ``tag`` names with a region the data does not hold
    for it: ``ast-PT-x-cantabri`` is ``ast-x-cantabri``. ``None`` when the
    data holds ``tag`` itself or no such lect."""
    tag = _as_known_lect(tag).lower()
    known = _known()
    if not private_use(tag) or tag in known:
        return None
    bare = _without_region(tag)
    return bare if bare != tag and bare in known else None


def lookup_tags(tag: str) -> List[str]:
    """The tags that RFC 4647 section 3.4 (Lookup) tries for ``tag``, most
    specific first: one subtag goes at a time from the end, and a singleton
    goes with the subtag after it.

    ``pt-PT-x-lisboa-foo`` gives ``pt-PT-x-lisboa-foo``, ``pt-PT-x-lisboa``,
    ``pt-PT`` and ``pt``. The tag is standardized first."""
    tags = [standardize_lang(tag)]
    while "-" in tags[-1] and not tags[-1].lower().startswith("x-"):
        head = tags[-1].rpartition("-")[0].rstrip("-")
        while len(head.rpartition("-")[2]) == 1:
            head = head.rpartition("-")[0].rstrip("-")
        if not head:
            break
        tags.append(head)
    return tags


def lect_steps(a: str, b: str) -> Optional[int]:
    """Steps between two tags in the lect tree, or ``None`` when they do not meet.

    Two tags of one language that do not meet are tried again with the default
    region of each tag that has no region and no private-use subtag, so that
    ``pt`` meets ``pt-PT-x-porto`` as ``pt-PT`` does. Then they are tried
    without the region of each tag whose region is the default region of its
    language, so that ``fa-IR`` meets ``fa-x-tehran`` as ``fa`` does."""
    tag_a, tag_b = standardize_lang(a), standardize_lang(b)
    pairs = [(tag_a, tag_b)]
    if tag_a.split("-")[0].lower() == tag_b.split("-")[0].lower():
        pairs.append(tuple(tag if private_use(tag) else with_default_region(tag)
                           for tag in (tag_a, tag_b)))
        pairs.append(tuple(_without_default_region(tag) for tag in (tag_a, tag_b)))
    for first, second in pairs:
        up_a, up_b = _ancestors(first), _ancestors(second)
        for steps_a, node in enumerate(up_a):
            if node in up_b:
                return steps_a + up_b.index(node)
    return None


def _without_default_region(tag: str) -> str:
    """``tag`` without its region when that region is the default region of
    its language: ``fa-IR`` is ``fa``, ``fa-AF`` stays ``fa-AF``."""
    if private_use(tag):
        return tag
    bare = _without_region(tag)
    return bare if bare != tag and with_default_region(bare) == tag else tag


@lru_cache(maxsize=1)
def _standards() -> Dict[str, FrozenSet[str]]:
    """The ``standards`` table of ``data/lects.json``: a language in its region
    to its standard lects, all lowercase."""
    return {key.lower(): frozenset(lect.lower() for lect in entry["lects"])
            for key, entry in _raw_data("lects.json")["standards"].items()}


def lect_score(desired: str, supported: str, mode: str) -> int:
    """The score :func:`~linguatag.lang_distance` adds for ``mode``, 0 to 4."""
    if mode not in LECT_MODES:
        raise ValueError(f"lects must be one of {LECT_MODES} or None, not {mode!r}")
    offered = private_use(supported)
    if private_use(desired) == offered:
        return 0
    desired = _as_known_lect(desired)
    wanted = private_use(desired)
    if wanted == offered:
        return 0
    if wanted and not offered:
        return _STANDARD_LAST if mode == "dialect" else 1
    steps = lect_steps(desired, supported)
    near = _FAR if steps is None else min(steps, _FAR)
    if offered and not wanted:
        if mode == "standard" and standardize_lang(supported).lower() in _standards().get(
                with_default_region(desired).lower(), ()):
            return 1
        return 1 + near
    return near if mode == "dialect" else 1 + near


def lect_places(tag: str) -> Optional[dict]:
    """The places where the lect ``tag`` is spoken, with the work behind each one.

    The result holds ``regions`` (ISO 3166-2 codes), ``islands`` and ``cities``,
    ``refs`` (each place to its ``"Author Year: page"`` references) and ``works``
    (each reference key to its full citation). A list is empty when no primary
    work names a place. ``None`` when ``tag`` is not a lect in the data. A tag with no region that
    the data does not hold is read with its default region.
    """
    data = _raw_data("lects.json")
    tag = standardize_lang(tag)
    entry = data["lects"].get(tag)
    if entry is None:
        tag = with_default_region(tag)
        entry = data["lects"].get(tag)
    if entry is None:
        return None
    refs = data["refs"].get(tag, {})
    keys = {ref.split(":")[0] for place_refs in refs.values() for ref in place_refs}
    return {"regions": list(entry["regions"]), "islands": list(entry["islands"]),
            "cities": list(entry["cities"]),
            "refs": {place: list(place_refs) for place, place_refs in refs.items()},
            "works": {key: data["works"][key] for key in sorted(keys)}}
