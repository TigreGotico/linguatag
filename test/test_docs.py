"""The docs say what the code does: each example prints its ``# `` comment,
each link resolves, and each figure equals a fresh one."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["README.md", *sorted(str(p.relative_to(ROOT)) for p in (ROOT / "docs").glob("*.md"))]


@pytest.mark.parametrize("page", PAGES)
def test_a_docs_page_matches_the_code(page):
    # Run from docs/ so that a root-relative page path is also proved to work from another directory.
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_doc_page.py"), page],
                            capture_output=True, text=True, cwd=ROOT / "docs")
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("OK ")


def test_the_figures_are_fresh():
    result = subprocess.run([sys.executable, "scripts/docs_figures.py", "--check"],
                            capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 0, result.stdout + result.stderr


def test_the_data_caption_names_the_two_largest_files():
    root = Path(__file__).resolve().parent.parent
    page = (root / "docs" / "data-and-licence.md").read_text(encoding="utf-8")
    caption = next(line for line in page.splitlines() if line.startswith("*Figure: the data files by size"))
    largest = sorted((root / "linguatag" / "data").glob("*.json"), key=lambda p: p.stat().st_size, reverse=True)
    assert [name for name in (p.name for p in largest[:2]) if f"`{name}`" not in caption] == []
