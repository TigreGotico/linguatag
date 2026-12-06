"""Check the glottolog_code of every bare-ISO node in genealogy.json against Glottolog.

A bare tag has no region and no -x- part. Its code should be a language-level
languoid. Two non-language cases are legitimate: the code carries the tag's own
ISO 639 code in Glottolog (Glottolog attaches the ISO code to a dialect or a
family), or Glottolog has no languoid for the ISO code at all (collective codes).
A mismatch is a non-language code while Glottolog gives another languoid
for the tag's ISO code.

    python scripts/check_glottocodes.py <cldf-dir>           # report
    python scripts/check_glottocodes.py <cldf-dir> --write   # refresh test/data/glottolog_iso_codes.json

<cldf-dir> holds ``languages.csv`` of Glottolog CLDF 5.4 (CC BY 4.0).
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENEALOGY = ROOT / "linguatag" / "data" / "genealogy.json"
SNAPSHOT = ROOT / "test" / "data" / "glottolog_iso_codes.json"
BARE = re.compile(r"[a-z]{2,3}")


def load(cldf: Path):
    with open(cldf / "languages.csv", newline="", encoding="utf-8") as f:
        rows = {r["ID"]: r for r in csv.DictReader(f)}
    iso_to_code = {r["ISO639P3code"]: r["ID"] for r in rows.values() if r["ISO639P3code"]}
    return rows, iso_to_code


def main(cldf: Path, write: bool) -> None:
    rows, iso_to_code = load(cldf)
    nodes = json.loads(GENEALOGY.read_text(encoding="utf-8"))["nodes"]
    checked = [(t, n["glottolog_code"]) for t, n in nodes.items()
               if BARE.fullmatch(t) and n.get("glottolog_code")]
    non_language, expected = {}, {}
    for tag, code in checked:
        row = rows[code]
        if row["Level"] == "language":
            continue
        non_language[code] = {"level": row["Level"], "iso": row["ISO639P3code"]}
        if tag in iso_to_code:
            expected[tag] = iso_to_code[tag]
    mismatches = [(t, c, non_language[c]["level"], expected[t]) for t, c in checked
                  if c in non_language and t in expected and expected[t] != c]
    for tag, code, level, want in mismatches:
        print(f"{tag}: {code} ({rows[code]['Name']}, {level}) -> expected {want} ({rows[want]['Name']})")
    print(f"{len(checked)} bare tags checked, {sum(c in non_language for _, c in checked)} "
          f"not language level, {len(mismatches)} mismatched")
    if write:
        by_iso = {t: iso_to_code[t] for t, _ in checked if len(t) == 3 and t in iso_to_code}
        out = {"glottolog_release": "5.4", "code_by_iso": dict(sorted(by_iso.items()))}
        SNAPSHOT.write_text(json.dumps(out, indent=0) + "\n", encoding="utf-8")
        print(f"wrote {len(by_iso)} ISO codes to {SNAPSHOT}")

if __name__ == "__main__":
    main(Path(sys.argv[1]), "--write" in sys.argv)
