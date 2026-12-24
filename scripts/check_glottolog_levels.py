"""Print the Glottolog level of the glottolog_code of each genealogy node.

    python scripts/check_glottolog_levels.py [<glottolog-dir>]

<glottolog-dir> holds saved Glottolog languoid records named
``glottolog_<code>.json``, each with a ``level`` key (language, dialect or
family). The default is ``~/Vault/TigreGotico/Papers/Data/Glottolog``. The script
downloads nothing: a node whose record is not saved counts as missing.
A non-clade node whose code is a dialect or a family is flagged, because a
language-level node takes a language-level code.
"""
import json
import sys
from pathlib import Path

GENEALOGY = Path(__file__).resolve().parents[1] / "linguatag" / "data" / "genealogy.json"
DEFAULT = Path.home() / "Vault" / "TigreGotico" / "Papers" / "Data" / "Glottolog"


def main() -> None:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    nodes = json.loads(GENEALOGY.read_text(encoding="utf-8"))["nodes"]
    coded = {tag: node for tag, node in nodes.items() if node.get("glottolog_code")}
    checked = missing = flagged = 0
    for tag, node in sorted(coded.items()):
        code = node["glottolog_code"]
        record = folder / f"glottolog_{code}.json"
        if not record.exists():
            missing += 1
            continue
        checked += 1
        languoid = json.loads(record.read_text(encoding="utf-8"))
        level = languoid["level"]
        flag = not node.get("clade") and level in ("dialect", "family")
        flagged += flag
        print(f"{'FLAG' if flag else 'ok  '} {tag}\t{code}\t{level}\t{languoid['name']}")
    print(f"{len(coded)} nodes with a glottolog_code: {checked} checked, {missing} records missing, {flagged} flagged")
    if not checked:
        sys.exit("no Glottolog record found: nothing was checked")


if __name__ == "__main__":
    main()
