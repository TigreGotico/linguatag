"""A macrolanguage, its members and its default member."""
from __future__ import annotations

from functools import lru_cache
from typing import Dict, FrozenSet, Optional

from linguatag._bcp47 import _raw_data, _raw_registry

__all__ = ["default_member", "macrolanguage_members"]

# A member against its macrolanguage, for a macrolanguage in default_members.json.
MACRO_MEMBER = 4


@lru_cache(maxsize=1)
def _members() -> Dict[str, FrozenSet[str]]:
    table: Dict[str, set] = {}
    for code, record in _raw_registry("language").items():
        if "macrolanguage" in record:
            table.setdefault(record["macrolanguage"], set()).add(code)
    return {macro: frozenset(codes) for macro, codes in table.items()}


@lru_cache(maxsize=1)
def _cldr_defaults() -> Dict[str, str]:
    return {replacement: code
            for code, (replacement, reason) in _raw_data("aliases.json")["language"].items()
            if reason == "macrolanguage"}


def cited_default(code: str) -> Optional[str]:
    """The cited default member of ``code``, or ``None`` when the table does not list it."""
    return _raw_data("default_members.json")["members"].get(code)


def macrolanguage_members(tag: str) -> FrozenSet[str]:
    """The IANA individual languages of a macrolanguage, or an empty set.

    ``macrolanguage_members("mwr")`` holds ``dhd``, ``mtr``, ``mve``, ``rwr``,
    ``swv`` and ``wry``."""
    return _members().get(tag.strip().casefold(), frozenset())


def default_member(tag: str) -> Optional[str]:
    """The member of a macrolanguage that stands for it, or ``None``.

    A cited choice in ``data/default_members.json`` comes first, then the
    member that CLDR folds into the macrolanguage."""
    code = tag.strip().casefold()
    return cited_default(code) or _cldr_defaults().get(code)


def macro_distance(a: str, b: str) -> Optional[int]:
    """``MACRO_MEMBER`` for a listed macrolanguage against one of its members,
    else ``None``. Only the macrolanguages of ``default_members.json`` count."""
    macrolanguages = _members()
    if a not in macrolanguages and b not in macrolanguages:
        return None
    codes = _raw_data("default_members.json")["member_codes"]
    if a in codes:
        return MACRO_MEMBER if b in codes[a] else None
    return MACRO_MEMBER if b in codes and a in codes[b] else None
