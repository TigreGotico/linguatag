"""Every single-value change of the data files must fail at least one test."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "mutate_data.py"


@pytest.mark.slow
@pytest.mark.skipif(os.environ.get("LINGUATAG_MUTATE") != "1", reason="set LINGUATAG_MUTATE=1: runs the suite 15 times")
def test_every_data_mutation_is_killed():
    result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
