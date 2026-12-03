"""pin_fleet: the repository list comes from the account, and a gap in it is a failure, never a pass."""

from pathlib import Path

import pytest

from cns_composition import pin_fleet as pf


def rows(*names, **flags):
    return [{"name": n, "private": False, "archived": False, "fork": False, **flags.get(n, {})} for n in names]


def test_forks_archived_and_private_repositories_are_dropped_and_every_page_is_read():
    pages = {1: rows(*[f"r{i:03d}" for i in range(100)]), 2: rows("zz", "old", "fk", "pv", "A")}
    pages[2][1]["archived"] = True
    pages[2][2]["fork"] = True
    pages[2][3]["private"] = True
    seen = []

    def fetch(url):
        seen.append(url)
        return pages[int(url.rsplit("=", 1)[1])]

    got = pf.public_repos("me", fetch)
    assert len(seen) == 2 and got[0] == "A" and "zz" in got and not {"old", "fk", "pv"} & set(got) and len(got) == 102


def test_a_bad_owner_or_repository_name_is_refused():
    with pytest.raises(ValueError):
        pf.public_repos("a/b", lambda u: [])
    with pytest.raises(ValueError):
        pf.public_repos("me", lambda u: [{"name": "../x"}])


def test_gather_clones_each_and_fails_on_an_empty_list_or_a_failed_clone(tmp_path):
    calls = []

    def run(args):
        calls.append(args)
        Path(args[-1]).mkdir(parents=True)
        return 0

    assert pf.gather("me", tmp_path, ["skipme"], lambda u: rows("a", "b", "skipme"), run) == ["a", "b"]
    assert all("--recurse-submodules" in c for c in calls)
    with pytest.raises(ValueError, match="no public repository"):
        pf.gather("me", tmp_path / "e", (), lambda u: [], run)
    with pytest.raises(ValueError, match="could not clone: c"):
        pf.gather("me", tmp_path / "f", (), lambda u: rows("c"), lambda args: 1)
    with pytest.raises(ValueError, match="could not clone: d"):
        pf.gather("me", tmp_path / "g", (), lambda u: rows("d"), lambda args: 0)


def test_main_exits_2_when_the_list_is_empty(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(pf, "_fetch", lambda u: [])
    monkeypatch.setattr(pf, "public_repos", lambda owner, fetch=None: [])
    assert pf.main(["--owner", "me", "--dest", str(tmp_path / "d")]) == 2
    assert "no public repository" in capsys.readouterr().err


def test_the_module_carries_no_em_dash():
    assert "—" not in Path(pf.__file__).read_text(encoding="utf-8")
