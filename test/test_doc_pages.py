"""scripts/check_doc_page.py finds the agent-hint pages; test_docs.py runs it on each page."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted(path.relative_to(ROOT).as_posix() for path in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]
               if "<!-- agent-hint" in path.read_text(encoding="utf-8"))


def test_the_readme_and_the_index_are_among_the_checked_pages():
    assert {"README.md", "docs/index.md"} <= set(PAGES)

