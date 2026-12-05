"""Check that each key of scripts.json is an ISO 15924 subtag whose IANA description is its name.

    python scripts/check_scripts.py [registry]           # check
    python scripts/check_scripts.py [registry] --write   # write the snapshot, then check

``registry`` is a path or URL of the IANA Language Subtag Registry. Without
it, the check reads the snapshot; ``--write`` without it reads the IANA URL.
``--write`` stores the Description fields of every script
subtag in ``test/data/iana_script_descriptions.json``. The test suite runs the
check against that snapshot, without network access.

The code of a name is the one subtag with a description equal to the name.
When no description is equal to it, the code is the one subtag with a
description whose part before a parenthesis is equal to the name
(``Georgian`` is ``Geor``, ``Georgian (Mkhedruli and Mtavruli)``).
``EXCEPTIONS`` holds the keys whose name matches no description, each with
its reason. The script prints the count of records in and of records that
pass, and exits with 1 when a record fails.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_cldr import IANA_URL, read, records  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "linguatag" / "data" / "scripts.json"
SNAPSHOT = ROOT / "test" / "data" / "iana_script_descriptions.json"

# key -> reason the name matches no IANA description
EXCEPTIONS = {
    "Hrkt": "the name Kana is the common name of the two Japanese syllabaries, "
            "which IANA describes as 'Japanese syllabaries'",
    "Qaaa": "a phonetic reconstruction has no ISO 15924 code; Qaaa is the first "
            "private-use code",
}


def descriptions(text: str) -> dict:
    return {r["Subtag"][0]: r["Description"] for r in records(text)
            if r.get("Type") == ["script"]}


def codes_of(name: str, registry: dict) -> list:
    exact = [code for code, names in registry.items() if name in names]
    return exact or [code for code, names in registry.items()
                     if name in {n.split(" (")[0] for n in names}]


def failures(scripts: dict, registry: dict) -> list:
    out = []
    for code, record in scripts.items():
        if code in EXCEPTIONS:
            continue
        codes = codes_of(record["name"], registry)
        if codes != [code]:
            out.append(f"{code}: the name {record['name']!r} gives the codes {codes}")
    return out


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--write"]
    if "--write" in sys.argv:
        registry = descriptions(read(args[0] if args else IANA_URL))
        SNAPSHOT.write_text(json.dumps(registry, indent=1, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    elif args:
        registry = descriptions(read(args[0]))
    else:
        registry = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    scripts = json.loads(SCRIPTS.read_text(encoding="utf-8"))["scripts"]
    bad = failures(scripts, registry)
    print(f"scripts.json: {len(scripts)} records in, {len(scripts) - len(bad)} pass", file=sys.stderr)
    for line in bad:
        print(line)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
