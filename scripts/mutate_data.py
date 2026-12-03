"""Apply 13 single-value mutations to a copy of linguatag/data and run the
tests against the copy. Every mutation must make at least one behavioural
test fail. Snapshot and freshness tests catch every edit, so they are
deselected. The docs tests are deselected too: they run scripts with
`python -I`, which imports the installed linguatag, not the copy. The run takes 3 to 5 minutes.

    LINGUATAG_MUTATE=1 python scripts/mutate_data.py [--only LABEL ...]  (labels: 1 2a 2b 3 ... 13)
    LINGUATAG_MUTATE=1 pytest test/test_mutations.py

A mutation is killed when pytest exits with 1 and prints a FAILED line.
Any other failing exit code (a collection or import error) is an ERROR, not
a kill. Exit code 1 when a mutation survives that KNOWN_GAPS does not list,
or when a run ends in ERROR.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SNAPSHOT_TESTS = (
    "test/test_add_nodes.py::test_other_nodes_keep_their_bytes",
    "test/test_docs.py",
    "test/test_doc_pages.py",
    "test/test_cold_start.py::test_the_compiled_alias_rules_are_fresh",
)

# mutation label -> reason no behavioural test fails
KNOWN_GAPS = {
    "1": "the es-AR ancestor weights cite no source, so a test has no value independent of the file",
    "2a": "the pt-BR-x-sp start year cites no source (no row in times.json sources)",
    "6": "the type distances in scripts.json cite no source",
    "9": "aliases.json reaches standardize only through the compiled alias_rules.json, which only the freshness test checks",
}

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "linguatag" / "data"


def mut_genealogy_weight(d):
    anc = d["nodes"]["es-AR"]["ancestors"][0]
    old = anc[2]
    anc[2] = 0.3
    return "nodes.es-AR.ancestors[0][2]", old, 0.3


def mut_time_nonleader(d):
    old = d["years"]["pt-BR-x-sp"][0]
    d["years"]["pt-BR-x-sp"][0] = 1500
    return "years.pt-BR-x-sp[0]", old, 1500


def mut_time_leader(d):
    old = d["years"]["pt-PT"][0]
    d["years"]["pt-PT"][0] = 1700
    return "years.pt-PT[0]", old, 1700


def mut_parent(d):
    old = d["nodes"]["pt-BR"]["parent"]
    d["nodes"]["pt-BR"]["parent"] = "ca"
    return "nodes.pt-BR.parent", old, "ca"


def mut_region(d):
    lect = d["lects"]["pt-BR-x-bahia"]
    old = lect["regions"][0]
    lect["regions"][0] = "BR-AM"
    return "lects.pt-BR-x-bahia.regions[0]", old, "BR-AM"


def mut_city(d):
    lect = d["lects"]["pt-PT-x-lisbon"]
    old = lect["cities"][0]
    lect["cities"][0] = "Porto"
    return "lects.pt-PT-x-lisbon.cities[0]", old, "Porto"


def mut_script_weight(d):
    row = d["type_distances"][0]
    old = row[2]
    row[2] = 0.9
    return f"type_distances[0] {row[0]}-{row[1]}", old, 0.9


def mut_script_ancestor(d):
    anc = d["scripts"]["Cyrillic"]["ancestor_scripts"]
    old = list(anc)
    anc[0] = "Armenian"
    return "scripts.Cyrillic.ancestor_scripts", old, list(anc)


def mut_likely(d):
    old = d["likely"]["aa"]
    d["likely"]["aa"] = "aa-Latn-ER"
    return "likely.aa", old, "aa-Latn-ER"


def mut_alias(d):
    # A CLDR-only alias: an IANA Preferred-Value would shadow the CLDR row.
    old = d["language"]["aar"]
    d["language"]["aar"] = ["ab", "overlong"]
    return "language.aar", old, ["ab", "overlong"]


def mut_default_member(d):
    old = d["members"]["mwr"]
    d["members"]["mwr"] = "dhd"
    return "members.mwr", old, "dhd"


def mut_containment(d):
    members = d["contains"]["419"]
    old = list(members)
    members.remove("013")
    return "contains.419", old, list(members)


def mut_source_removed(d):
    key = "ar-IQ-x-qeltu"
    old = d["sources"].pop(key)
    return f"sources.{key}", old[:60] + "...", "(removed)"


def mut_deprecated_preferred(d):
    rec = d["language"]["aam"]
    old = rec["preferred"]
    rec["preferred"] = "aa"
    return "language.aam.preferred", old, "aa"


MUTATIONS = [
    ("genealogy.json", mut_genealogy_weight),
    ("times.json", mut_time_nonleader),
    ("times.json", mut_time_leader),
    ("genealogy.json", mut_parent),
    ("lects.json", mut_region),
    ("lects.json", mut_city),
    ("scripts.json", mut_script_weight),
    ("scripts.json", mut_script_ancestor),
    ("likely_subtags.json", mut_likely),
    ("aliases.json", mut_alias),
    ("default_members.json", mut_default_member),
    ("territory_containment.json", mut_containment),
    ("genealogy.json", mut_source_removed),
    ("language_subtags.json", mut_deprecated_preferred),
]
# 14 rows: the two times.json rows count as mutation 2.
LABELS = [1, "2a", "2b", 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]


def build_copy(tmp: Path):
    shutil.copytree(ROOT / "linguatag", tmp / "linguatag", ignore=shutil.ignore_patterns("__pycache__"))
    tests = tmp / "test"
    shutil.copytree(
        ROOT / "test", tests,
        ignore=shutil.ignore_patterns("__pycache__", "test_mutations.py"),
    )
    for extra in ("docs", "scripts", ".github"):
        shutil.copytree(ROOT / extra, tmp / extra, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("README.md", "pyproject.toml", "CHANGELOG.md", "AGENTS.md", "NOTICE", "LICENSE", "LICENSE-CLDR"):
        shutil.copy(ROOT / name, tmp / name)


def run_tests(tmp: Path):
    env = {**os.environ, "PYTHONPATH": str(tmp)}
    deselect = [arg for test in SNAPSHOT_TESTS for arg in ("--deselect", test)]
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=no", "-rf", "-p", "no:cacheprovider", *deselect, "test"],
        cwd=tmp, env=env, capture_output=True, text=True,
    )
    failed = [line.split(" ", 1)[1].split(" - ")[0] for line in proc.stdout.splitlines()
              if line.startswith("FAILED")]
    return proc.returncode, failed


def check_copy_is_used(tmp: Path):
    env = {**os.environ, "PYTHONPATH": str(tmp)}
    out = subprocess.run(
        [sys.executable, "-c", "import linguatag; print(linguatag.__file__)"],
        cwd=tmp, env=env, capture_output=True, text=True, check=True,
    ).stdout.strip()
    if not out.startswith(str(tmp)):
        sys.exit(f"tests would import {out}, not the copy in {tmp}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="mutation labels, e.g. 10 2a 13")
    args = parser.parse_args()
    start = time.time()
    rows = []
    tmp = Path(tempfile.mkdtemp(prefix="mutate-data-", dir=Path.home() / "tmp"))
    try:
        build_copy(tmp)
        check_copy_is_used(tmp)
        code, failed = run_tests(tmp)
        if code != 0:
            sys.exit(f"the unmutated copy fails its own tests: {failed[:3]}")
        for label, (filename, mutate) in zip(LABELS, MUTATIONS):
            if args.only and str(label) not in args.only:
                continue
            path = tmp / "linguatag" / "data" / filename
            original = path.read_bytes()
            data = json.loads(original)
            key, old, new = mutate(data)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            code, failed = run_tests(tmp)
            path.write_bytes(original)
            status = "yes" if code == 1 and failed else "NO" if code == 0 else "ERROR"
            rows.append((label, filename, key, old, new, status, failed))
            print(f"{label}\t{filename}\t{key}\t{old!r}\t{new!r}\t{status}\t{len(failed)} failing: "
                  f"{', '.join(failed[:4])}", flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    survivors = [r for r in rows if r[5] == "NO"]
    errors = [r for r in rows if r[5] == "ERROR"]
    new_survivors = [r for r in survivors if str(r[0]) not in KNOWN_GAPS]
    print(f"\n{len(rows)} mutations, {len(rows) - len(survivors) - len(errors)} killed, {len(survivors)} survived, {len(errors)} ERROR, {time.time() - start:.0f} s")
    for r in survivors:
        print(f"SURVIVED {r[0]} {r[1]} {r[2]}" + (f" (known gap: {KNOWN_GAPS[str(r[0])]})" if str(r[0]) in KNOWN_GAPS else ""))
    sys.exit(1 if new_survivors or errors else 0)


if __name__ == "__main__":
    main()
