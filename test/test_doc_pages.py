"""scripts/check_doc_page.py finds the agent-hint pages and runs from another directory; test_docs.py runs it on each page."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted(path.relative_to(ROOT).as_posix() for path in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]
               if "<!-- agent-hint" in path.read_text(encoding="utf-8"))


def test_the_readme_and_the_index_are_among_the_checked_pages():
    assert {"README.md", "docs/index.md"} <= set(PAGES)


def test_a_root_relative_page_path_works_from_another_directory():
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_doc_page.py"), "docs/matching.md"],
                            cwd=ROOT / "docs", capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("OK ")
