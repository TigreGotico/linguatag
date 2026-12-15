"""Where a language comes from, where it is spoken and when.

``data/genealogy.json``, ``places.json`` and ``times.json`` hold a parent,
weighted ancestors, a family, a point and a period for most tags. A tag that
the data does not hold has none of them, so the metrics give ``0.0`` or ``None``."""
from __future__ import annotations

import math
import warnings
from functools import lru_cache
from typing import Dict, List, Optional, Tuple

from linguatag._bcp47 import LanguageTagError, _raw_data, _raw_registry, parse as parse_tag, renamed_tags
from linguatag._lects import _as_known_lect, private_use
from linguatag._regions import with_default_region
from linguatag._standardize import standardize_lang

_EARTH_RADIUS_KM = 6371.0088


# ISO 639-5 collective codes with no node of their own, to the node of the
# clade that has the same extent. Each pair has a Wikidata item that holds the
# ISO 639-5 code (P1798) and the Glottolog 5.4 code (P1394) of the node. The
# exceptions are azc, kro, zle and zls: Wikidata gives them no usable Glottolog
# code, so the IANA description ("East Slavic languages") equals the Glottolog
# 5.4 name of the node ("East Slavic", a family).
_COLLECTIVE_NODES = {
    "aav": "x-clade-aust1305",  # Q33199, Austroasiatic
    "aql": "x-clade-algi1248",  # Q721612, Algic
    "auf": "x-clade-araw1282",  # Q626772, Arawan
    "azc": "x-clade-utoa1244",  # IANA name, Uto-Aztecan
    "awd": "x-clade-araw1281",  # Q626753, Arawakan
    "cba": "x-clade-chib1249",  # Q520478, Chibchan
    "cdd": "x-clade-cadd1255",  # Q1025090, Caddoan
    "csu": "x-clade-cent2225",  # Q190822, Central Sudanic
    "dmn": "x-clade-mand1469",  # Q33681, Mande
    "egx": "x-clade-egyp1245",  # Q34610803, Egyptian
    "esx": "x-clade-eski1264",  # Q25946, Eskimo-Aleut
    "gme": "x-clade-east2805",  # Q108662, East Germanic
    "gmq": "gem-x-north",  # Q106085, North Germanic
    "gmw": "gem-x-west",  # Q26721, West Germanic
    "grk": "x-clade-gree1276",  # Q9129, Greek
    "hmx": "x-clade-hmon1336",  # Q33322, Hmong-Mien
    "hyx": "x-clade-arme1241",  # Q12627235, Armenian
    "inc": "x-clade-indo1321",  # Q33577, Indo-Aryan
    "iro": "x-clade-iroq1247",  # Q33623, Iroquoian
    "itc": "ine-x-italic",  # Q131848, Italic
    "kro": "x-clade-krua1234",  # IANA name, Kru
    "map": "x-clade-aust1307",  # Q49228, Austronesian
    "myn": "x-clade-maya1287",  # Q33738, Mayan
    "nub": "x-clade-nubi1251",  # Q1517194, Nubian
    "omq": "x-clade-otom1299",  # Q33669, Oto-Manguean
    "roa": "x-clade-roma1334",  # Q19814, Romance
    "sal": "x-clade-sali1255",  # Q33985, Salishan
    "sgn": "x-clade-sign1238",  # Q34228, sign language
    "sio": "x-clade-siou1252",  # Q34181, Siouan
    "smi": "x-clade-saam1281",  # Q56463, Sami
    "son": "x-clade-song1307",  # Q505198, Songhay
    "tup": "x-clade-tupi1275",  # Q34070, Tupian
    "tuw": "x-clade-tung1282",  # Q34230, Tungusic
    "wak": "x-clade-waka1280",  # Q60069, Wakashan
    "xnd": "x-clade-atha1245",  # Q26986, Na-Dene
    "zhx": "x-clade-sini1245",  # Q33857, Sinitic
    "zlw": "x-clade-west2792",  # Q145852, West Slavic
    "zle": "x-clade-east1426",  # IANA name, East Slavic
    "zls": "x-clade-sout3147",  # IANA name, South Slavic
}


def _nodes() -> Dict[str, dict]:
    return _raw_data("genealogy.json")["nodes"]


@lru_cache(maxsize=4096)
def _key(tag: str) -> str:
    """The data key of ``tag``: ``gl`` reads ``gl-ES`` (keyed by default-region
    tag), ``ks-Arab`` reads ``ks`` and ``sr-RS`` reads ``sr`` when they have no
    node of their own, and ``cmn`` reads its macrolanguage ``zh``. A collective code with no node of
    its own, such as ``roa``, reads the node of its clade."""
    tag = standardize_lang(renamed_tags().get(tag, tag))
    if tag in _nodes():
        return tag
    if tag in _COLLECTIVE_NODES:
        return _COLLECTIVE_NODES[tag]
    regional = with_default_region(tag)
    if regional in _nodes():
        return regional
    try:
        parsed = parse_tag(tag)
    except LanguageTagError:
        return tag
    if parsed.variants or parsed.extensions or parsed.private:
        lect = standardize_lang(_as_known_lect(tag))
        if private_use(lect):
            return tag if lect == tag else _key(lect)
        return _key("-".join(part for part in (parsed.language, parsed.script, parsed.region) if part))
    if parsed.script:
        return _key(tag.replace(f"-{parsed.script}", "", 1))
    if parsed.region:
        member = _majority_member(parsed.language, parsed.region)
        if member:
            return _key(f"{member}-{parsed.region}")
        language = _key(parsed.language)
        if language in _nodes():
            return language
    folded = standardize_lang(tag, macro=True)
    if folded != tag:
        macro = _key(folded)
        if macro in _nodes():
            return macro
    return tag


@lru_cache(maxsize=None)
def _majority_member(macrolanguage: str, region: str) -> Optional[str]:
    """The member of ``macrolanguage`` with no ISO 639-1 code that 50 percent or
    more of ``region`` speaks: ``ar`` in ``EG`` is ``arz``, ``zh`` in ``HK`` is ``yue``."""
    shares = _raw_data("territory_members.json")["members"].get(region, {})
    record = _raw_registry("language")
    language, share = max(((code, share) for code, share in shares.items()
                           # a member with an ISO 639-1 code (id, nb) is a standard language, not a lect
                           if len(code) == 3
                           and record.get(code, {}).get("macrolanguage") == macrolanguage),
                          key=lambda item: item[1], default=(None, 0))
    return language if share >= 50 else None


def parent(tag: str) -> Optional[str]:
    """The genealogical parent of ``tag``, or ``None`` at the top of a tree."""
    return _nodes().get(_key(tag), {}).get("parent")


def ancestors(tag: str) -> List[str]:
    """The parent of ``tag``, its parent and so on, nearest first. Clade nodes
    such as ``x-clade-iberrom`` are part of the chain."""
    chain, node = [], parent(tag)
    while node and node not in chain:
        chain.append(node)
        node = parent(node)
    return chain


def family(tag: str) -> str:
    """The family of ``tag`` as a path, such as ``"Indo-European > Italic >
    Romance"``, or ``""`` when it has none."""
    return _nodes().get(_key(tag), {}).get("family", "")


def family_path(tag: str) -> Tuple[str, ...]:
    """The clade names above ``tag``, broadest first."""
    return tuple(_nodes().get(_key(tag), {}).get("family_path", ()))


def catalog_ids(tag: str) -> Dict[str, Optional[str]]:
    """The ids of ``tag`` in other catalogs: ``glottolog_code`` and
    ``wikidata_qid``. A key with the value ``None`` means that the catalog has
    no entry for the variety. A key that is absent means that no one checked."""
    node = _nodes().get(_key(tag), {})
    return {k: node[k] for k in ("glottolog_code", "wikidata_qid") if k in node}


_REFERENCE_YEAR = 2025


def _period(tag: str) -> Optional[List[Optional[int]]]:
    return _raw_data("times.json")["years"].get(tag)


_ANCESTOR_STEP = 0.9
_BRANCH_STEP = 0.75
_CONTACT_KINDS = frozenset({"adstrate", "superstrate", "substrate", "lexifier"})


@lru_cache(maxsize=None)
def _children() -> Dict[str, int]:
    """The number of children of each node."""
    count: Dict[str, int] = {}
    for node in _nodes().values():
        if node.get("parent"):
            count[node["parent"]] = count.get(node["parent"], 0) + 1
    return count


@lru_cache(maxsize=None)
def _chain(tag: str) -> Tuple[str, ...]:
    """``tag`` and its parents up to the root, nearest first."""
    nodes, chain = _nodes(), []
    while tag in nodes and tag not in chain:
        chain.append(tag)
        tag = nodes[tag].get("parent")
    return tuple(chain)


def _branch_points(nodes: Tuple[str, ...]) -> int:
    count = _children()
    return sum(1 for node in nodes if count.get(node, 0) > 1)


def _contact_weight(a: str, b: str) -> float:
    nodes = _nodes()
    return max((weight for one, other in ((a, b), (b, a))
                for code, kind, weight in nodes.get(one, {}).get("ancestors", ())
                if code == other and kind in _CONTACT_KINDS), default=0.0)


def _level(tag: str) -> int:
    return _branch_points(_chain(tag)[1:]) + 1


@lru_cache(maxsize=None)
def _heights() -> Dict[str, int]:
    """The largest level of any node, for each root."""
    height: Dict[str, int] = {}
    for tag in _nodes():
        root = _chain(tag)[-1]
        height[root] = max(height.get(root, 0), _level(tag))
    return height


@lru_cache(maxsize=4096)
def _similarity(a: str, b: str) -> float:
    if a == b:
        return 1.0
    chain_a, chain_b = _chain(a), _chain(b)
    shared = next((node for node in chain_a if node in chain_b), None)
    if a in chain_b:
        return _ANCESTOR_STEP ** chain_b.index(a)
    if b in chain_a:
        return _ANCESTOR_STEP ** chain_a.index(b)
    contact = _contact_weight(a, b)
    if shared is None:
        return contact
    descent = _BRANCH_STEP ** max(1, _heights()[chain_a[-1]] - _branch_points(_chain(shared)))
    return min(descent / _BRANCH_STEP, descent * (1 + contact * (1 / _BRANCH_STEP - 1)))


def ancestry_similarity(a: str, b: str, max_depth: Optional[int] = None,
                        temporal_decay: Optional[bool] = None,
                        decay_halflife: Optional[float] = None) -> float:
    """How strongly two tags are linked by descent, from 0.0 to 1.0.

    1.0 is the same tag and 0.0 no shared ancestor. A tag and its ancestor,
    ``n`` parent steps apart, give ``0.9 ** n``. Two other tags give
    ``0.75 ** max(1, height - depth)``: ``depth`` counts the branching nodes
    (two or more children) from the root to their nearest shared ancestor, and
    ``height`` is the largest such count over any tag of that family. A direct
    contact link of weight ``w`` between two such tags lifts the value ``v`` to
    ``v * (1 + w * (1 / 0.75 - 1))``, at most ``v / 0.75``. Two tags with no
    shared ancestor give the weight of their contact link, or 0.0.

    ``max_depth``, ``temporal_decay`` and ``decay_halflife`` have no effect.
    """
    passed = [name for name, value in (("max_depth", max_depth), ("temporal_decay", temporal_decay),
                                       ("decay_halflife", decay_halflife)) if value is not None]
    if passed:
        warnings.warn(f"{', '.join(passed)} of ancestry_similarity has no effect and will be removed",
                      DeprecationWarning, stacklevel=2)
    return _similarity(_key(a), _key(b))


def geographic_distance(a: str, b: str, normalize: bool = True) -> Optional[float]:
    """The great-circle distance between the points of two tags.

    The result is in kilometres, or with ``normalize`` a share of half the
    circumference of the Earth, from 0.0 to 1.0. It is ``None`` when either
    tag has no point. A point stands for an area, so the number says most about
    dialects of one language and little about a language that is spoken in
    several continents.
    """
    places = _raw_data("places.json")["places"]
    here, there = places.get(_key(a)), places.get(_key(b))
    if here is None or there is None:
        return None
    lat1, lon1, lat2, lon2 = map(math.radians, (*here, *there))
    haversine = (math.sin((lat2 - lat1) / 2) ** 2
                 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    km = 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(haversine))
    return km / (math.pi * _EARTH_RADIUS_KM) if normalize else km


def temporal_distance(a: str, b: str, reference_year: int = _REFERENCE_YEAR) -> Optional[float]:
    """One minus the share of time that two tags are both spoken, from 0.0 to 1.0.

    A tag with no end year is spoken until ``reference_year``. The result is
    ``None`` when either tag has no period.
    """
    first, second = _period(_key(a)), _period(_key(b))
    if first is None or second is None:
        return None
    start_a, end_a = first[0], reference_year if first[1] is None else first[1]
    start_b, end_b = second[0], reference_year if second[1] is None else second[1]
    span = max(end_a, end_b) - min(start_a, start_b)
    if span <= 0:
        return 0.0
    return 1.0 - max(0, min(end_a, end_b) - max(start_a, start_b)) / span
