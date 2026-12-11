"""The cost of a first call: a tag with no alias builds no alias table and
reads no language record, and a tag that has an alias still gets its
replacement."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

import linguatag
from linguatag import _bcp47 as bcp47

DATA = Path(linguatag.__file__).parent / "data"


def _after(call: str) -> dict:
    """What a fresh interpreter has done after ``call``: the files it read
    and the alias tables it built."""
    tree = str(DATA.parent.parent)
    code = (
        "import json, pathlib, linguatag, linguatag._bcp47 as b\n"
        f"assert linguatag.__file__.startswith({tree!r}), linguatag.__file__\n"
        "read = []\n"
        "read_text = pathlib.Path.read_text\n"
        "pathlib.Path.read_text = lambda self, *a, **k: read.append(self.name) or read_text(self, *a, **k)\n"
        f"{call}\n"
        "print(json.dumps({'read': read, 'tables': b._alias_table.cache_info().currsize"
        " + b._rules.cache_info().currsize}))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True, cwd="/", env={"PYTHONPATH": tree})
    return json.loads(out.stdout)


@pytest.mark.parametrize("tag", ["en", "pt-PT", "de", "fr-CA", "uk", "pt-BR-x-minhoto"])
def test_a_tag_with_no_alias_builds_no_table(tag):
    state = _after(f"assert linguatag.standardize_lang({tag!r}) == {tag!r}")
    assert state["tables"] == 0
    assert "language_subtags.json" not in state["read"]


def test_import_reads_no_data_file():
    tree = str(DATA.parent.parent)
    code = ("import pathlib\n"
            "read = []\n"
            "read_text = pathlib.Path.read_text\n"
            "pathlib.Path.read_text = lambda self, *a, **k: read.append(self.name) or read_text(self, *a, **k)\n"
            "import linguatag\n"
            "print(read)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True, cwd="/", env={"PYTHONPATH": tree})
    assert out.stdout.strip() == "[]"


@pytest.mark.parametrize("call", ["closest_lang('es-MX', ['es', 'es-419']) == 'es-419'",
                                  "lang_distance('es-MX', 'es-419') == 4"])
def test_a_first_match_reads_no_registry_of_languages(call):
    read = _after(f"assert linguatag.{call}")["read"]
    assert "language_subtags.json" not in read
    assert "genealogy.json" not in read


@pytest.mark.parametrize("call", ["default_region('pt') == 'PT'", "with_default_region('fr-CA') == 'fr-CA'",
                                  "likely_script('pt') == 'Latn'"])
def test_a_bare_or_regional_tag_builds_no_table(call):
    state = _after(f"assert linguatag.{call}")
    assert state["tables"] == 0
    assert "language_subtags.json" not in state["read"]


@pytest.mark.parametrize("tag, expected", [("iw", "he"), ("eng", "en"), ("sh", "sr-Latn"),
                                           ("en-GB-oed", "en-GB-oxendict"), ("zh-min-nan", "nan"),
                                           ("de-DD", "de-DE"), ("en-polytoni", "en-polyton")])
def test_a_tag_with_an_alias_builds_the_table(tag, expected):
    state = _after(f"assert linguatag.standardize_lang({tag!r}) == {expected!r}")
    assert state["tables"] > 0


def test_a_legacy_whole_tag_is_not_canonical_without_rules(monkeypatch):
    """A tag that a legacy replacement matches whole takes the table path,
    though no rule key names any of its subtags."""
    tag = bcp47.parse("xx-YY")
    monkeypatch.setattr(bcp47, "_alias_keys", lambda: (frozenset(), frozenset({"xx-yy"})))
    assert not bcp47._has_no_alias(tag)
    monkeypatch.setattr(bcp47, "_alias_keys", lambda: (frozenset(), frozenset()))
    assert bcp47._has_no_alias(tag)


def test_every_deprecated_subtag_is_a_cldr_alias_type():
    """The fast path takes its keys from the CLDR alias types alone."""
    aliases = json.loads((DATA / "aliases.json").read_text(encoding="utf-8"))
    registry = json.loads((DATA / "subtags.json").read_text(encoding="utf-8"))
    registry.update(json.loads((DATA / "language_subtags.json").read_text(encoding="utf-8")))
    deprecated = {"language": 112, "script": 0, "region": 6, "variant": 1}
    for kind, count in deprecated.items():
        subtags = [subtag for subtag, record in registry[kind].items()
                   if "preferred" in record and ".." not in subtag]
        assert len(subtags) == count, kind
        assert [subtag for subtag in subtags if subtag not in aliases[kind]] == [], kind


def test_the_compiled_alias_rules_are_fresh():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build", DATA.parent.parent / "scripts" / "build_alias_rules.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    assert json.loads((DATA / "alias_rules.json").read_text()) == build.compiled()


def _files_read(call: str) -> set:
    """The data files that a fresh interpreter opens for the import and ``call``."""
    tree = str(DATA.parent.parent)
    code = (
        "import json, sys\n"
        "read = set()\n"
        f"data = {str(DATA)!r} + '/'\n"
        "sys.addaudithook(lambda event, args: event == 'open' and isinstance(args[0], str)"
        " and args[0].startswith(data) and read.add(args[0][len(data):]))\n"
        "import linguatag\n"
        f"assert linguatag.__file__.startswith({tree!r}), linguatag.__file__\n"
        f"{call}\n"
        "print(json.dumps(sorted(read)))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True, cwd="/", env={"PYTHONPATH": tree})
    return set(json.loads(out.stdout))


MATCHING_FILES = {"subtags.json", "aliases.json", "default_members.json", "likely_subtags.json",
                  "territory_containment.json", "language_matching.json", "renames.tsv"}


@pytest.mark.parametrize("call, files", [
    ("pass", set()),
    ("linguatag.standardize_lang('en')", {"subtags.json", "aliases.json"}),
    ("linguatag.lang_distance('pt', 'es')", MATCHING_FILES),
    ("linguatag.closest_lang('pt', ['pt-BR', 'es'])", MATCHING_FILES),
    ("linguatag.ancestry_similarity('pt', 'es')",
     {"subtags.json", "aliases.json", "likely_subtags.json", "genealogy.json", "renames.tsv"}),
])
def test_first_call_reads_the_files_that_performance_md_names(call, files):
    assert _files_read(call) == files
