"""Check the ``has_case`` feature of each scripts.json record against the Unicode Character Database.

    python scripts/check_script_case.py <ucd folder>           # check
    python scripts/check_script_case.py <ucd folder> --write   # write the counts, then check

``<ucd folder>`` holds ``unicode16_Scripts.txt`` and
``unicode16_DerivedCoreProperties.txt`` of Unicode 16.0.0. For each record,
the script counts the code points of its Unicode script that have the
derived property ``Cased``, and compares ``has_case`` with (count > 0).
``--write`` stores the counts in ``test/data/unicode16_cased_counts.json``,
which the test suite reads, because CI has no copy of the database.

The folder has no ``PropertyValueAliases.txt``, so ``UCD_SCRIPTS`` maps each
record code to the script values of ``Scripts.txt``. The script prints the
count of records in and of records checked, and exits with 1 on a mismatch
or when it checks no record.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "linguatag" / "data" / "scripts.json"
COUNTS = ROOT / "test" / "data" / "unicode16_cased_counts.json"

# record code -> Script values of Scripts.txt. Hrkt is the two Japanese
# syllabaries. Qaaa (a phonetic reconstruction) has no Unicode script.
UCD_SCRIPTS = {
    "Latn": ["Latin"], "Cyrl": ["Cyrillic"], "Grek": ["Greek"], "Armn": ["Armenian"],
    "Geor": ["Georgian"], "Arab": ["Arabic"], "Hebr": ["Hebrew"], "Deva": ["Devanagari"],
    "Beng": ["Bengali"], "Taml": ["Tamil"], "Telu": ["Telugu"], "Knda": ["Kannada"],
    "Guru": ["Gurmukhi"], "Thai": ["Thai"], "Tibt": ["Tibetan"], "Ethi": ["Ethiopic"],
    "Hang": ["Hangul"], "Hani": ["Han"], "Hrkt": ["Hiragana", "Katakana"],
    "Cher": ["Cherokee"], "Gujr": ["Gujarati"], "Orya": ["Oriya"], "Mlym": ["Malayalam"],
    "Tfng": ["Tifinagh"], "Mymr": ["Myanmar"], "Thaa": ["Thaana"],
    "Khmr": ["Khmer"],
    "Gonm": ["Masaram_Gondi"], "Lepc": ["Lepcha"], "Olck": ["Ol_Chiki"], "Mroo": ["Mro"],
    "Toto": ["Toto"], "Wcho": ["Wancho"], "Tnsa": ["Tangsa"],
    "Hmnp": ["Nyiakeng_Puachue_Hmong"], "Pauc": ["Pau_Cin_Hau"],
    "Rohg": ["Hanifi_Rohingya"], "Mand": ["Mandaic"], "Vaii": ["Vai"],
    "Copt": ["Coptic"], "Cprt": ["Cypriot"], "Linb": ["Linear_B"], "Runr": ["Runic"],
    "Armi": ["Imperial_Aramaic"], "Prti": ["Inscriptional_Parthian"],
    "Phli": ["Inscriptional_Pahlavi"], "Avst": ["Avestan"], "Xpeo": ["Old_Persian"],
    "Egyp": ["Egyptian_Hieroglyphs"], "Merc": ["Meroitic_Cursive"], "Tagb": ["Tagbanwa"],
    "Batk": ["Batak"],
    "Syrc": ["Syriac"], "Talu": ["New_Tai_Lue"], "Tavt": ["Tai_Viet"], "Yiii": ["Yi"],
    "Bopo": ["Bopomofo"], "Nkoo": ["Nko"], "Bamu": ["Bamum"],
}


def ranges(path: Path, field: str = None) -> dict:
    """value -> set of code points, from a UCD file of ``range ; value`` lines."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        span, value = (part.strip() for part in line.split(";")[:2])
        if field is not None and value != field:
            continue
        first, _, last = span.partition("..")
        out.setdefault(value, set()).update(range(int(first, 16), int(last or first, 16) + 1))
    return out


def cased_counts(folder: Path) -> dict:
    by_script = ranges(folder / "unicode16_Scripts.txt")
    cased = ranges(folder / "unicode16_DerivedCoreProperties.txt", "Cased")["Cased"]
    return {code: sum(len(by_script[name] & cased) for name in names)
            for code, names in UCD_SCRIPTS.items()}


def main() -> None:
    folder = Path(sys.argv[1])
    records = json.loads(SCRIPTS.read_text(encoding="utf-8"))["scripts"]
    counts = cased_counts(folder)
    if "--write" in sys.argv:
        COUNTS.write_text(json.dumps({
            "source": "Unicode Character Database 16.0.0: unicode16_Scripts.txt, "
                      "unicode16_DerivedCoreProperties.txt (derived property Cased), "
                      "unicode16_UnicodeData.txt; written by scripts/check_script_case.py --write",
            "cased_counts": {code: counts[code] for code in sorted(records) if code in counts},
        }, indent=1) + "\n", encoding="utf-8")
    checked = bad = 0
    print(f"{'code':6}{'name':22}{'has_case':10}{'Cased':>7}  result")
    for code, record in records.items():
        if code not in counts:
            print(f"{code:6}{record['name']:22}{record['has_case']!s:10}{'-':>7}  no Unicode script")
            continue
        checked += 1
        ok = record["has_case"] == (counts[code] > 0)
        bad += not ok
        print(f"{code:6}{record['name']:22}{record['has_case']!s:10}{counts[code]:>7}  {'ok' if ok else 'MISMATCH'}")
    print(f"scripts.json: {len(records)} records in, {checked} checked, {bad} mismatches", file=sys.stderr)
    sys.exit(1 if bad or not checked else 0)


if __name__ == "__main__":
    main()
