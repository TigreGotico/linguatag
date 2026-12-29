"""Write the spec codes that orthography2ipa uses to
``test/data/consumers/orthography2ipa_codes.txt``.

    python scripts/consumer_codes.py <orthography2ipa checkout> <sha>

The codes are the keys of ``quality`` in ``orthography2ipa/registry_index.json``
at ``sha`` whose tier is not ``stub``.
"""
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "test" / "data" / "consumers" / "orthography2ipa_codes.txt"
FILE = "orthography2ipa/registry_index.json"

checkout, sha = sys.argv[1], sys.argv[2]
sha = subprocess.run(["git", "-C", checkout, "rev-parse", sha], capture_output=True, text=True, check=True).stdout.strip()
quality = json.loads(subprocess.run(["git", "-C", checkout, "show", f"{sha}:{FILE}"],
                                    capture_output=True, text=True, check=True).stdout)["quality"]
codes = sorted(code for code, tier in quality.items() if tier != "stub")
OUT.write_text(f"# TigreGotico/orthography2ipa {FILE} key quality, tier not stub, at {sha}\n"
               + "".join(f"{code}\n" for code in codes), encoding="utf-8")
print(f"{len(quality)} codes in, {len(codes)} codes out")
