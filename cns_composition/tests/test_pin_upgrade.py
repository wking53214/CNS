"""pin_upgrade: a plan changes nothing; an execution makes one branch, one commit and one pull request per repository."""

from pathlib import Path

import pytest

from cns_composition import pin_sites as ps, pin_upgrade as pu, repin
from cns_composition.tests.test_pin_sites import URL, put, stack_of, table


class Fake:
    def __init__(self, dirty=()):
        self.calls = []
        self.dirty = set(dirty)

    def __call__(self, cmd, cwd):
        self.calls.append((cwd.name, cmd))
        if cmd[:2] == ["git", "status"]:
            return 0, "M x" if cwd.name in self.dirty else ""
        if cmd[:3] == ["git", "diff", "--name-only"]:
            return 0, "pyproject.toml\ntests/test_pin.py"
        return 0, ""


def build(tmp_path):
    stack = stack_of(tmp_path)
    for repo in ("A", "B"):
        put(stack, repo, "pyproject.toml", f'dependencies = ["cns @ {URL}@v4.3.0"]\n')
    put(stack, "A", "tests/test_pin.py", 'assert "CNS.git@v4.3.0" in "x"\n')
    put(stack, "C", "pyproject.toml", f'dependencies = ["cns @ {URL}@v4.4.0"]\n')
    return stack


def test_the_plan_names_only_live_behind_repositories(tmp_path):
    stack = build(tmp_path)
    got = pu.plan(ps.scan(stack, table(tmp_path), "w"))
    assert sorted(got) == ["A", "B"]
    assert (stack / "A" / "pyproject.toml").read_text(encoding="utf-8").count("v4.3.0") == 1


def test_execute_branches_applies_commits_pushes_and_opens_one_pull_request_each(tmp_path):
    stack, run = build(tmp_path), Fake()
    notes = pu.execute(stack, table(tmp_path), "me", ps.scan(stack, table(tmp_path), "w"), "br", run)
    assert [n.split(":")[0] for n in notes] == ["A", "B"]
    assert "v4.4.0" in (stack / "A" / "pyproject.toml").read_text(encoding="utf-8")
    a = [c for who, c in run.calls if who == "A"]
    assert ["git", "checkout", "-B", "br", "origin/main"] in a
    assert a.index(["git", "push", "-q", "-u", "origin", "br"]) > [c[:2] for c in a].index(["git", "commit"])
    commit = next(c for c in a if c[:2] == ["git", "commit"])[-1]
    assert commit.startswith("Step 1 (CNS pin)") and "tests/test_pin.py" in commit and "Claude Sonnet 5.5" in commit
    assert "—" not in commit
    assert sum(c[0] == "gh" for c in a) == 1 and not any("main" in c and "push" in c for c in a)


def test_a_dirty_checkout_stops_everything_before_anything_changes(tmp_path):
    stack, run = build(tmp_path), Fake(dirty={"B"})
    with pytest.raises(repin.RepinError, match="uncommitted"):
        pu.execute(stack, table(tmp_path), "me", ps.scan(stack, table(tmp_path), "w"), "br", run)
    assert "v4.3.0" in (stack / "A" / "pyproject.toml").read_text(encoding="utf-8")


def test_a_repository_whose_origin_main_is_already_current_is_reported_not_changed(tmp_path):
    stack = stack_of(tmp_path)
    put(stack, "A", "pyproject.toml", f'dependencies = ["cns @ {URL}@v4.3.0"]\n')
    sites = ps.scan(stack, table(tmp_path), "w")
    (stack / "A" / "pyproject.toml").write_text(f'dependencies = ["cns @ {URL}@v4.4.0"]\n', encoding="utf-8")
    run = Fake()
    assert pu.execute(stack, table(tmp_path), "me", sites, "br", run) == ["A: already current on origin/main"]
    assert not any(c[:2] == ["git", "commit"] for _, c in run.calls)


def test_a_vendored_repository_that_is_also_moving_is_named_for_ordering(tmp_path):
    stack = build(tmp_path)
    put(stack, "A", ".gitmodules", '[submodule "v"]\n\turl = https://github.com/me/B.git\n')
    # the submodule line only counts for a stack-owner repository, so use the owner the scanner knows
    put(stack, "A", ".gitmodules", '[submodule "v"]\n\turl = https://github.com/wking53214/B.git\n')
    notes = pu.execute(stack, table(tmp_path), "me", ps.scan(stack, table(tmp_path), "w"), "br", Fake())
    assert any("A: vendors B; merge B first" in n for n in notes)


def test_main_plans_without_changing_anything_and_the_module_has_no_em_dash(tmp_path, capsys, monkeypatch):
    stack = build(tmp_path)
    t = table(tmp_path)
    assert pu.main(["--stack", str(stack), "--owner", "me", "--table", str(tmp_path / "t.json")]) == 0
    out = capsys.readouterr().out
    assert "A: 1 live pin lines behind" in out and "2 repositories behind v4.4.0" in out
    assert "v4.3.0" in (stack / "A" / "pyproject.toml").read_text(encoding="utf-8") and t
    assert "—" not in Path(pu.__file__).read_text(encoding="utf-8")
