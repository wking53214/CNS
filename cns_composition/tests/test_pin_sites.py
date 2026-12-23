"""pin_sites: every place that names a CNS release or a Warden commit is found, graded, and only live pins can fail.

The cases build small stack folders. The committed exceptions file is also held to the committed release table.
"""

import json
from pathlib import Path

import pytest

from cns_composition import cns_versions as cv, pin_sites as ps

ROOT = Path(__file__).resolve().parents[2]
URL = "git+https://github.com/wking53214/CNS.git"
W_OLD, W_NEW = "a" * 40, "b" * 40
C = {"v2.3.0": "3" * 40, "v4.3.0": "7" * 40, "v4.4.0": "9" * 40}


def table(tmp_path):
    rel = [{"ref": r, "commit": c, "version": r[1:]} for r, c in C.items()]
    path = tmp_path / "t.json"
    path.write_text(json.dumps({"schema": cv.SCHEMA, "current": "v4.4.0", "floor": "2.0.0", "releases": rel}),
                    encoding="utf-8")
    return cv.load_table(path)


def put(stack, repo, name, text):
    path = stack / repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run(tmp_path, exceptions=(), skip=()):
    return ps.scan(tmp_path / "stack", table(tmp_path), W_NEW, skip, exceptions)


def stack_of(tmp_path):
    (tmp_path / "stack").mkdir(exist_ok=True)
    return tmp_path / "stack"


def test_paths_are_graded_by_what_they_are():
    assert ps.classify("CHANGELOG.md") == "historical"
    assert ps.classify("docs/migrations/x.patch") == "historical"
    assert ps.classify("docs/history/a.md") == "historical"
    assert ps.classify(".github/workflows/tests.yml") == "workflow"
    assert ps.classify("pyproject.toml") == "manifest"
    assert ps.classify("requirements-cns.txt") == "manifest"
    assert ps.classify("tests/test_a.py") == "test"
    assert ps.classify("test_a.py") == "test"
    assert ps.classify("pkg/adapter.py") == "code"
    assert ps.classify("README.md") == "doc"


def test_a_cns_pin_is_current_behind_unknown_or_templated(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "pyproject.toml", f'x = ["cns @ {URL}@v4.4.0"]\ny = ["cns @ {URL}@v4.3.0"]\nz = "cns @ {URL}@v9.9.9"\n')
    put(s, "A", "tests/test_p.py", f'p = f"cns @ {URL}@{{TAG}}"\nq = "cns @ {URL}@v"\n')
    got = {(x.line, x.status) for x in run(tmp_path) if x.kind == "cns-pin"}
    assert (1, "current") in got and (2, "behind (v4.3.0)") in got and (3, "unknown") in got
    assert got >= {(1, "templated"), (2, "templated")}


def test_only_a_live_pin_that_is_not_current_fails(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "pyproject.toml", f'x = ["cns @ {URL}@v4.3.0"]\n')
    put(s, "B", "CHANGELOG.md", f"cns @ {URL}@v2.3.0\n")
    put(s, "C", "pyproject.toml", f'x = ["cns @ {URL}@v4.4.0"]\n')
    assert [(x.repo, x.status) for x in ps.stale(run(tmp_path))] == [("A", "behind (v4.3.0)")]


def test_prose_and_a_bare_tag_in_a_cns_file_are_a_worklist_not_a_failure(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "README.md", "Depends on CNS v4.3.0 for the connector.\nUnrelated v4.3.0 of something else.\n")
    put(s, "A", "tests/test_x.py", 'import cns\nPINNED_TAG = "v4.3.0"\nOTHER = "v1.0.0"\n')
    sites = run(tmp_path)
    assert {(x.file, x.line, x.status) for x in sites if x.kind == "cns-version"} == {
        ("README.md", 1, "behind (v4.3.0)"), ("tests/test_x.py", 2, "behind (v4.3.0)")}
    assert ps.stale(sites) == []


def test_a_commit_of_a_release_is_found_by_its_abbreviation(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "README.md", "The tag is at `9999999` and the older at `7777777`. Neither is `1234567`.\n")
    got = {(x.value, x.status) for x in run(tmp_path) if x.kind == "cns-commit"}
    assert got == {("9999999", "current"), ("7777777", "behind (v4.3.0)")}


def test_a_warden_checkout_is_graded_by_its_ref_and_only_in_a_workflow(tmp_path):
    s = stack_of(tmp_path)
    wf = ".github/workflows/t.yml"
    put(s, "A", wf, f"      - with:\n          repository: o/WARDEN\n          ref: {W_NEW}\n")
    put(s, "A", "x.yml", "")
    put(s, "B", wf, f"      - with:\n          repository: wking53214/WARDEN\n          ref: {W_OLD}  # old\n")
    put(s, "C", wf, "      - with:\n          repository: wking53214/Warden\n          path: w\n")
    put(s, "D", "tests/test_w.py", 'assert "repository: wking53214/Warden" in text\n')
    put(s, "E", "pyproject.toml", f'"warden @ git+https://github.com/wking53214/Warden.git@{W_NEW}"\n')
    put(s, "F", "pyproject.toml", f'"warden @ git+https://github.com/wking53214/Warden.git@{W_OLD}"\n')
    got = {(x.repo, x.status) for x in run(tmp_path) if x.kind == "warden-pin"}
    assert got == {("B", "other (aaaaaaa)"), ("C", "unpinned"), ("E", "current"), ("F", "other (aaaaaaa)")}


def test_an_exception_turns_stale_into_intentional_and_names_nothing_else(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "tests/fix/a.toml", f"cns @ {URL}@v2.3.0\n")
    put(s, "A", "pyproject.toml", f'"cns @ {URL}@v4.3.0"\n')
    ex = [{"repo": "A", "file": "tests/fix/", "why": "frozen"}]
    sites = run(tmp_path, ex)
    assert {(x.file, x.status) for x in sites} == {("tests/fix/a.toml", "intentional"), ("pyproject.toml", "behind (v4.3.0)")}
    assert [x.file for x in ps.stale(sites)] == ["pyproject.toml"]


def test_a_skipped_repository_is_neither_read_nor_named(tmp_path):
    s = stack_of(tmp_path)
    put(s, "Hidden", "pyproject.toml", f'"cns @ {URL}@v4.3.0"\n')
    put(s, "Shown", "pyproject.toml", f'"cns @ {URL}@v4.3.0"\n')
    sites = run(tmp_path, skip=["Hidden"])
    assert {x.repo for x in sites} == {"Shown"}
    assert "Hidden" not in ps.markdown(sites, table(tmp_path), W_NEW, "d")


def test_apply_moves_live_behind_pins_and_leaves_history_prose_and_current_alone(tmp_path):
    s = stack_of(tmp_path)
    old = f'"cns @ {URL}@v4.3.0",  # v4.3.0 = {C["v4.3.0"]}\n'
    put(s, "A", "pyproject.toml", old)
    put(s, "A", "CHANGELOG.md", f"pinned cns @ {URL}@v4.3.0\n")
    put(s, "A", "README.md", "It was CNS v4.3.0 until today.\n")
    put(s, "B", "pyproject.toml", f'"cns @ {URL}@v4.4.0"\n')
    t = table(tmp_path)
    changed = ps.apply(s, t, ps.scan(s, t, W_NEW))
    assert len(changed) == 1 and "A/pyproject.toml:1" in changed[0]
    assert (s / "A/pyproject.toml").read_text() == f'"cns @ {URL}@v4.4.0",  # v4.4.0 = {C["v4.4.0"]}\n'
    assert (s / "A/CHANGELOG.md").read_text() == f"pinned cns @ {URL}@v4.3.0\n"
    assert (s / "A/README.md").read_text() == "It was CNS v4.3.0 until today.\n"
    assert ps.stale(ps.scan(s, t, W_NEW)) == []


def test_apply_moves_a_pin_written_as_a_commit(tmp_path):
    """A repository may pin CNS by the commit a release points at, with the tag in the comment. It stays a commit pin.
    `apply` used to write the tag over the commit and leave the comment behind, and a hyphen anywhere on the line (the
    name in `B`) stopped it with a KeyError, so nothing after that repository was moved."""
    s = stack_of(tmp_path)
    put(s, "A", "pyproject.toml", f'"cns @ {URL}@{C["v4.3.0"]}",  # v4.3.0 = {C["v4.3.0"]}\n')
    put(s, "B", "pyproject.toml", f'my-extra = ["cns @ {URL}@{C["v4.3.0"]}"]\n')
    put(s, "D", "pyproject.toml", f'"cns @ {URL}@v4.3.0"\n')
    t = table(tmp_path)
    changed = ps.apply(s, t, ps.scan(s, t, W_NEW))
    assert (s / "A/pyproject.toml").read_text() == f'"cns @ {URL}@{C["v4.4.0"]}",  # v4.4.0 = {C["v4.4.0"]}\n'
    assert (s / "B/pyproject.toml").read_text() == f'my-extra = ["cns @ {URL}@{C["v4.4.0"]}"]\n'
    assert (s / "D/pyproject.toml").read_text() == f'"cns @ {URL}@v4.4.0"\n'
    assert len(changed) == 3 and ps.stale(ps.scan(s, t, W_NEW)) == []


def test_main_check_exit_codes_and_markdown(tmp_path, capsys):
    s = stack_of(tmp_path)
    put(s, "A", "pyproject.toml", f'"cns @ {URL}@v4.3.0"\n')
    manifest = tmp_path / "w.json"
    manifest.write_text(json.dumps({"repos": {"WARDEN": W_NEW}}), encoding="utf-8")
    ex = tmp_path / "e.json"
    ex.write_text(json.dumps({"schema": "pin-exceptions/1", "exceptions": []}), encoding="utf-8")
    tbl = table(tmp_path)
    args = ["--stack", str(s), "--manifest", str(manifest), "--exceptions", str(ex), "--markdown", str(tmp_path / "o.md")]
    # the real release table is the default; a pin it does not know is stale
    assert ps.main(args + ["--check"]) == 1
    assert ps.main(args) == 0
    assert "### A" in (tmp_path / "o.md").read_text()
    assert tbl.current.ref == "v4.4.0"
    assert ps.main(["--stack", str(tmp_path / "nope")]) == 2
    capsys.readouterr()


def test_the_committed_exceptions_are_well_formed_and_each_names_a_reason():
    rows = ps.load_exceptions(ps.DEFAULT_EXCEPTIONS)
    assert rows and all(len(r["why"]) > 20 for r in rows)
    with pytest.raises(ValueError):
        ps.load_exceptions(ROOT / "contracts" / "cns-releases.json")


def test_the_module_and_its_exceptions_carry_no_em_dash():
    for path in (ROOT / "cns_composition" / "pin_sites.py", ps.DEFAULT_EXCEPTIONS):
        assert "—" not in path.read_text(encoding="utf-8")


def test_markdown_keeps_the_text_around_its_markers_and_groups_prose_by_file(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "pyproject.toml", f'"cns @ {URL}@v4.3.0"\n')
    put(s, "A", "README.md", "CNS is pinned at v4.3.0.\nIt is also tested on CNS v4.3.0.\n")
    t = table(tmp_path)
    body = ps.markdown(ps.scan(s, t, W_NEW), t, W_NEW, "2026-01-01")
    assert "| A | 0 | 1 at v4.3.0 | none | 2 |" in body
    assert body.count("| README.md |") == 1
    doc = tmp_path / "doc.md"
    doc.write_text(f"hand written head\n{ps.BEGIN}\nold\n{ps.END}\nhand written tail\n", encoding="utf-8")
    ps.write_markdown(doc, body)
    text = doc.read_text(encoding="utf-8")
    assert text.startswith("hand written head\n") and text.endswith("hand written tail\n") and "old" not in text
    ps.write_markdown(doc, body)
    assert doc.read_text(encoding="utf-8") == text


def test_apply_also_moves_a_bare_tag_in_a_test_or_comment_but_not_a_sentence_about_the_past(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "pyproject.toml", f'# used. Pinned to tag v4.3.0.\n"cns @ {URL}@v4.3.0"\n')
    put(s, "A", "tests/test_a.py", 'PINNED_TAG = "v4.3.0"\nOLD = "v4.3.0"  # it was v4.3.0 until today\nimport cns\n')
    put(s, "A", "README.md", 'CNS is "v4.3.0" here, pinned.\n')
    t = table(tmp_path)
    ps.apply(s, t, ps.scan(s, t, W_NEW))
    assert (s / "A/pyproject.toml").read_text() == f'# used. Pinned to tag v4.4.0.\n"cns @ {URL}@v4.4.0"\n'
    assert (s / "A/tests/test_a.py").read_text() == (
        'PINNED_TAG = "v4.4.0"\nOLD = "v4.3.0"  # it was v4.3.0 until today\nimport cns\n')
    assert (s / "A/README.md").read_text() == 'CNS is "v4.3.0" here, pinned.\n'


def test_apply_moves_a_bare_tag_only_when_it_names_the_release_the_repository_pins(tmp_path):
    s = stack_of(tmp_path)
    put(s, "A", "pyproject.toml", f'"cns @ {URL}@v4.3.0"\n')
    put(s, "A", ".github/w.yml", "# CNS v2.3.0 was the tag when Warden v2.3.0 was cut; pinned to tag v2.3.0 here\n")
    put(s, "A", "tests/test_a.py", 'import cns\nPIN = "v4.3.0"\nWARDEN = "v2.3.0"\n')
    t = table(tmp_path)
    ps.apply(s, t, ps.scan(s, t, W_NEW))
    assert (s / "A/.github/w.yml").read_text() == "# CNS v2.3.0 was the tag when Warden v2.3.0 was cut; pinned to tag v2.3.0 here\n"
    assert (s / "A/tests/test_a.py").read_text() == 'import cns\nPIN = "v4.4.0"\nWARDEN = "v2.3.0"\n'


def test_a_warden_checkout_with_no_ref_is_intentional_only_when_it_says_it_floats_on_purpose(tmp_path):
    s = stack_of(tmp_path)
    wf = ".github/workflows/t.yml"
    put(s, "A", wf, f"      - with:\n          repository: wking53214/Warden\n          # {ps.FLOATING}\n          path: w\n")
    put(s, "B", wf, "      - with:\n          repository: wking53214/Warden\n          path: w\n")
    got = {(x.repo, x.status) for x in run(tmp_path) if x.kind == "warden-pin"}
    assert got == {("A", "intentional"), ("B", "unpinned")}


CORPUS = [
    # one line per spelling of a CNS pin seen or plausible, each with the file it lives in and what the scan must say
    ("pyproject.toml", 'dependencies = ["cns @ git+https://github.com/wking53214/CNS.git@v4.3.0"]', "v4.3.0"),
    ("requirements-demo.txt", "cns @ git+ssh://git@github.com/wking53214/CNS.git@v4.3.0", "v4.3.0"),
    ("requirements.txt", "git+https://github.com/wking53214/CNS@v4.3.0#egg=cns", "v4.3.0"),
    ("requirements-cns.txt", "cns==4.3.0", "v4.3.0"),
    ("setup.cfg", "    cns[extra]~=4.3.0", "v4.3.0"),
    ("docs/install.md", "https://github.com/wking53214/CNS/archive/refs/tags/v4.3.0.zip", "v4.3.0"),
    ("docs/install.md", "see https://github.com/wking53214/CNS/tree/v4.3.0/contracts", "v4.3.0"),
    (".github/workflows/ci.yml", "        run: pip install 'cns @ git+https://github.com/wking53214/CNS.git@v4.3.0'", "v4.3.0"),
    ("tests/test_pin.py", 'assert "wking53214/CNS.git@v4.3.0" in text', "v4.3.0"),
]


@pytest.mark.parametrize("name,line,value", CORPUS)
def test_every_known_spelling_of_a_cns_pin_is_found_and_moved(tmp_path, name, line, value):
    stack = stack_of(tmp_path)
    put(stack, "R", name, line + "\n")
    hits = [s for s in run(tmp_path) if s.kind == "cns-pin"]
    assert [(s.value, s.status) for s in hits] == [(value, "behind (v4.3.0)")]
    if ps.classify(name) != "doc":
        assert ps.stale(hits) == hits
    ps.apply(stack, table(tmp_path), hits)
    after = (stack / "R" / name).read_text(encoding="utf-8")
    assert "4.3.0" not in after and "4.4.0" in after, after
    assert [s.status for s in run(tmp_path) if s.kind == "cns-pin"] == ["current"]


def test_a_gte_floor_is_not_a_pin(tmp_path):
    stack = stack_of(tmp_path)
    put(stack, "R", "requirements.txt", "cns>=4.3.0\n")
    assert [s for s in run(tmp_path) if s.kind == "cns-pin"] == []


def test_a_cns_checkout_in_a_workflow_is_graded_by_its_ref(tmp_path):
    stack = stack_of(tmp_path)
    put(stack, "R", ".github/workflows/a.yml",
        "      - uses: actions/checkout@abc\n        with:\n          repository: wking53214/CNS\n          ref: v4.3.0\n")
    put(stack, "S", ".github/workflows/a.yml",
        "      - uses: actions/checkout@abc\n        with:\n          repository: wking53214/CNS\n")
    got = {(s.repo, s.line, s.value, s.status) for s in run(tmp_path) if s.kind == "cns-pin"}
    assert got == {("R", 4, "v4.3.0", "behind (v4.3.0)"), ("S", 3, "(none)", "unpinned")}
    ps.apply(stack, table(tmp_path), [s for s in run(tmp_path) if s.kind == "cns-pin"])
    assert "ref: v4.4.0" in (stack / "R" / ".github/workflows/a.yml").read_text(encoding="utf-8")


def test_a_submodule_that_points_at_a_stack_repository_is_listed(tmp_path):
    stack = stack_of(tmp_path)
    put(stack, "R", ".gitmodules", '[submodule "v"]\n\tpath = v\n\turl = https://github.com/wking53214/sentinel_os.git\n')
    assert [(s.kind, s.value) for s in run(tmp_path) if s.kind == "submodule"] == [("submodule", "sentinel_os")]


def test_a_retired_repository_snapshot_is_history_and_never_stale(tmp_path):
    stack = stack_of(tmp_path)
    put(stack, "Graveyard", "x/2026-01-01-retirement/snapshot/requirements.txt", f"cns @ {URL}@v4.3.0\n")
    assert ps.classify("x/2026-01-01-retirement/snapshot/requirements.txt") == "historical"
    assert ps.stale(run(tmp_path)) == []
