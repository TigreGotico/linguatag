"""Rank the relatives of each leader language by their place in the Glottolog tree.

Input: ``languages.csv`` and ``values.csv`` of Glottolog CLDF (CC BY 4.0).
Output: ``test/data/glottolog_rank.json``.

    python scripts/glottolog_rank.py <cldf-dir> <release-tag>
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

# ISO 639-3 code -> linguatag tag
TAG = {
    "por": "pt", "spa": "es", "fra": "fr", "ita": "it", "deu": "de", "nld": "nl",
    "dan": "da", "hin": "hi", "ben": "bn", "rwr": "mwr", "kab": "kab",
    "glg": "gl", "cat": "ca", "oci": "oc", "ron": "ro", "eng": "en", "rus": "ru",
"swe": "sv", "isl": "is", "nob": "nb", "ydd": "yi", "ltz": "lb",
    "fry": "fy", "afr": "af", "fao": "fo", "urd": "ur", "mar": "mr", "pan": "pa",
    "npi": "ne", "guj": "gu", "pes": "fa", "asm": "as", "ory": "or", "snd": "sd",
    "tzm": "tzm", "shi": "shi", "rif": "rif", "zgh": "zgh", "arb": "ar",
    "hau": "ha", "amh": "am", "heb": "he", "som": "so",
}

# Marwari (mwr) is a macrolanguage with no Glottolog node; rwr is Marwari (India).
LEADERS = {
    "por": "glg spa cat oci fra ita ron eng deu rus",
    "spa": "por glg cat oci fra ita ron eng deu rus",
    "fra": "oci cat ita spa por ron eng deu nld rus",
    "ita": "spa fra cat por oci ron eng deu rus",
    "deu": "nld eng dan swe isl nob ydd ltz fry",
    "nld": "deu afr fry ltz eng dan swe nob isl",
    "dan": "nob swe isl fao deu nld eng ydd",
    "hin": "urd mar pan ben npi guj pes eng rus",
    "ben": "asm ory hin npi mar urd pes eng",
    "rwr": "hin guj pan urd npi ben mar snd eng",
    "kab": "tzm shi rif zgh arb hau amh heb som",
}


def main(cldf: Path, release: str) -> None:
    with open(cldf / "languages.csv", newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["ISO639P3code"]]
    by_iso = {r["ISO639P3code"]: r["ID"] for r in rows if r["Level"] == "dialect"}
    by_iso.update({r["ISO639P3code"]: r["ID"] for r in rows if r["Level"] == "language"})
    with open(cldf / "values.csv", newline="", encoding="utf-8") as f:
        path = {r["Language_ID"]: r["Value"].split("/") + [r["Language_ID"]]
                for r in csv.DictReader(f) if r["Parameter_ID"] == "classification" and r["Value"]}

    def shared_depth(a: str, b: str) -> int:
        n = 0
        for x, y in zip(path[by_iso[a]], path[by_iso[b]]):
            if x != y:
                break
            n += 1
        return n

    out = {"glottolog_release": release,
           "languages_csv_sha256": hashlib.sha256((cldf / "languages.csv").read_bytes()).hexdigest(),
           "values_csv_sha256": hashlib.sha256((cldf / "values.csv").read_bytes()).hexdigest(),
           "languages": {}}
    for leader, rel in LEADERS.items():
        depth = {c: shared_depth(leader, c) for c in rel.split()}
        tiers = [[TAG[c] for c in sorted(depth) if depth[c] == d]
                 for d in sorted(set(depth.values()), reverse=True)]
        out["languages"][TAG[leader]] = {"glottocode": by_iso[leader], "tiers": tiers}
    target = Path(__file__).resolve().parents[1] / "test" / "data" / "glottolog_rank.json"
    target.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(LEADERS)} leaders in, {len(out['languages'])} written to {target}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
