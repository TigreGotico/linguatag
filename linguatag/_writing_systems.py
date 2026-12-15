"""How far apart two writing systems are, from their typology.

``data/scripts.json`` holds, for each writing system by ISO 15924 code, its
name, type, direction, case, vowel marking and ancestor scripts. The distance
is a weighted sum of the differences."""
from __future__ import annotations

from functools import lru_cache
from typing import Dict, Tuple

from linguatag._bcp47 import _raw_data, require_str

_VOWEL_ORDER = {"full": 0, "partial": 1, "inherent": 2, "none": 3}
# The case weight, the smallest feature weight: two different scripts are
# never closer than a difference in case alone.
_DIFFERENT_SCRIPT_FLOOR = 0.05


@lru_cache(maxsize=None)
def _codes() -> Dict[str, str]:
    """Lowercase code, alias or name -> code. A code wins over an equal name."""
    data = _raw_data("scripts.json")
    scripts = data["scripts"]
    index = {record["name"].lower(): code for code, record in scripts.items()}
    for alias, code in data["aliases"].items():
        if code not in scripts:
            raise ValueError(f"scripts.json: the alias {alias!r} reads {code!r}, which is not a record")
        index[alias.lower()] = code
    index.update((code.lower(), code) for code in scripts)
    return index


def script_features(script: str) -> dict:
    """The typology of a writing system, given by its ISO 15924 code
    (``"Latn"``), an alias code (``"Hans"`` reads ``"Hani"``) or its English
    name (``"Latin"``), case-insensitively.
    Raises ``KeyError`` for a script that the table does not hold."""
    require_str(script, "script code or name")
    scripts = _raw_data("scripts.json")["scripts"]
    code = _codes().get(script.lower())
    if code is None:
        raise KeyError(f"{script!r}: not one of the {len(scripts)} scripts of scripts.json")
    return {key: value for key, value in scripts[code].items() if key != "source"}


@lru_cache(maxsize=None)
def _type_distances() -> Dict[Tuple[str, str], float]:
    table = {}
    for a, b, distance in _raw_data("scripts.json")["type_distances"]:
        table[a, b] = table[b, a] = distance
    return table


def script_distance(a: dict, b: dict) -> float:
    """The distance of two writing systems, from 0.0 to 1.0, given as the
    feature dicts of :func:`script_features`.

    The weights are 0.40 for the type, 0.15 for the direction, 0.15 for the
    vowel marking, 0.05 for case and 0.25 for the part of the two lineages
    (the script and its ancestors) that they do not share. Two systems with different names are at least 0.05
    apart.
    """
    for features in (a, b):
        if not isinstance(features, dict):
            raise TypeError(f"script features must be a dict, not {type(features).__name__}")
    if a["name"] == b["name"]:
        return 0.0
    type_d = 0.0 if a["type"] == b["type"] else _type_distances().get((a["type"], b["type"]), 0.5)
    direction_d = 0.0 if a["directionality"] == b["directionality"] else 1.0
    vowel_d = abs(_VOWEL_ORDER[a["vowel_marking"]] - _VOWEL_ORDER[b["vowel_marking"]]) / 3.0
    case_d = 0.0 if a["has_case"] == b["has_case"] else 1.0
    lineage_a = {a["name"], *a["ancestor_scripts"]}
    lineage_b = {b["name"], *b["ancestor_scripts"]}
    shared = len(lineage_a & lineage_b) / len(lineage_a | lineage_b)
    combined = 0.40 * type_d + 0.15 * direction_d + 0.15 * vowel_d + 0.05 * case_d + 0.25 * (1.0 - shared)
    return min(max(combined, _DIFFERENT_SCRIPT_FLOOR), 1.0)


def script_distance_by_name(a: str, b: str) -> float:
    """:func:`script_distance` for two writing systems, each given by its
    ISO 15924 code or its English name. Raises ``KeyError`` for a script that
    the table does not hold."""
    return script_distance(script_features(a), script_features(b))
