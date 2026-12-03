"""pin_upgrade: move every repository that is behind onto the current CNS release, one branch and one pull request each.

WHY THIS EXISTS

`pin_sites --apply` rewrites the files and stops, so the part that cost the most time after v4.4.0 (a branch per
repository, one commit that lists the tests it had to touch, a push, a pull request) was still by hand, twenty times.
This does that part the same way every time, and it does nothing until `--execute` is given.

WHAT IT DOES

    python -m cns_composition.pin_upgrade --stack DIR --owner NAME [--skip NAME ...]            (a plan, changes nothing)
    python -m cns_composition.pin_upgrade --stack DIR --owner NAME --execute [--branch NAME]

For each repository that has a live cns-pin behind the current release it: refuses a checkout with uncommitted changes;
moves to the branch from `origin/main`; applies `pin_sites.apply`; commits with a message that names the step and lists
the test files it edited; pushes the branch; and opens a pull request through the REST API (`gh api`). It never pushes
to main, never merges, and never touches a historical file. A repository that vendors another one that is also being
moved (a `.gitmodules` entry) is named at the end: its pull request must wait for the vendored one to merge, then
`git submodule update --remote` in it, because the vendored copy carries its own pin and pip refuses two of them.
What it leaves for a person is prose that is a worklist (the `pin_sites` report says which lines) and the Warden pin,
which a release of CNS does not move.
"""

from __future__ import annotations

import argparse
import subprocess  # nosec B404 - runs git and gh with a list of arguments, never a shell
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from cns_composition import cns_versions, delivery, pin_sites, repin

__all__ = ["plan", "execute", "main"]

BRANCH = "ccr-pin-upgrade"
TRAILER = "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
Run = Callable[[List[str], Path], Tuple[int, str]]


def _run(cmd: List[str], cwd: Path) -> Tuple[int, str]:
    done = subprocess.run(cmd, cwd=cwd, check=False, capture_output=True, text=True)  # nosec B603 - list, no shell
    return done.returncode, (done.stdout + done.stderr).strip()


def plan(sites: Sequence[pin_sites.Site]) -> Dict[str, List[pin_sites.Site]]:
    """The repositories with a live cns-pin behind the release, each with its sites. History is never in a plan."""
    out: Dict[str, List[pin_sites.Site]] = {}
    for s in sites:
        if s.klass != "historical" and s.kind == "cns-pin" and s.status.startswith("behind"):
            out.setdefault(s.repo, []).append(s)
    return out


def _message(table: cns_versions.Table, old: Sequence[str], tests: Sequence[str]) -> str:
    edited = ", ".join(tests) if tests else "none"
    return (f"Step 1 (CNS pin): move the cns pin from {', '.join(old)} to {table.current.ref}\n\n"
            "Manifest, workflow and install-hint lines moved with the tests and docs that state the same pin, in one "
            f"commit.\nPre-existing tests edited: {edited}"
            + (", only the pin text they assert, because each asserts the exact pin this step changes." if tests else ".")
            + f"\n\n{TRAILER}\n")


def _need(run: Run, cmd: List[str], cwd: Path, what: str) -> str:
    code, out = run(cmd, cwd)
    if code != 0:
        raise repin.RepinError(f"{cwd.name}: {what} failed: {out[:300]}")
    return out


def execute(stack: Path, table: cns_versions.Table, owner: str, sites: Sequence[pin_sites.Site], branch: str = BRANCH,
            run: Run = _run, exceptions: Sequence[Dict[str, str]] = ()) -> List[str]:
    """Do the plan. Returns one line per repository. Raises RepinError at the first thing that fails, leaving the rest."""
    todo = plan(sites)
    notes: List[str] = []
    for repo in todo:
        folder = Path(stack) / repo
        if _need(run, ["git", "status", "--porcelain"], folder, "git status"):
            raise repin.RepinError(f"{repo}: has uncommitted changes, so nothing was changed in it")
        _need(run, ["git", "fetch", "origin", "main"], folder, "fetch")
        _need(run, ["git", "checkout", "-B", branch, "origin/main"], folder, "checkout")
    fresh = pin_sites.scan(stack, table, "", [p.name for p in repin.stack_folders(Path(stack)) if p.name not in todo],
                           exceptions)
    for repo in todo:
        folder = Path(stack) / repo
        mine = [s for s in fresh if s.repo == repo]
        old = sorted({s.value for s in plan(mine).get(repo, [])}, key=lambda v: cns_versions._key(v.lstrip("v")))
        if not old:
            notes.append(f"{repo}: already current on origin/main")
            continue
        changed = pin_sites.apply(stack, table, mine)
        if not changed:
            raise repin.RepinError(f"{repo}: has a behind pin and apply moved nothing, so it is a form to add to pin_sites")
        files = _need(run, ["git", "diff", "--name-only"], folder, "diff").splitlines()
        tests = [f for f in files if pin_sites.classify(f) == "test"]
        _need(run, ["git", "add", "-A"], folder, "add")
        _need(run, ["git", "commit", "-q", "-m", _message(table, old, tests)], folder, "commit")
        _need(run, ["git", "push", "-q", "-u", "origin", branch], folder, "push")
        body = (f"Moves the cns pin to {table.current.ref} in {len(files)} files. Tests edited: "
                f"{', '.join(tests) or 'none'}.\n\nFound and moved by `python -m cns_composition.pin_upgrade`.")
        _need(run, ["gh", "api", f"repos/{owner}/{repo}/pulls", "-f", f"title=Step 1 (CNS pin): {table.current.ref}",
                    "-f", f"head={branch}", "-f", "base=main", "-f", f"body={body}"], folder, "open the pull request")
        notes.append(f"{repo}: opened ({len(changed)} lines, {len(files)} files)")
    for s in fresh:
        if s.kind == "submodule" and s.repo in todo and s.value in todo:
            notes.append(f"{s.repo}: vendors {s.value}; merge {s.value} first, then `git submodule update --remote` in {s.repo}")
    return notes


def _main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cns_composition.pin_upgrade", description=__doc__.split("\n\n")[0])
    ap.add_argument("--stack", required=True, type=Path)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--table", type=Path, default=cns_versions.DEFAULT_TABLE)
    ap.add_argument("--exceptions", type=Path, default=pin_sites.DEFAULT_EXCEPTIONS)
    ap.add_argument("--skip", nargs="*", default=[], metavar="NAME")
    ap.add_argument("--branch", default=BRANCH)
    ap.add_argument("--execute", action="store_true", help="branch, commit, push and open the pull requests")
    args = ap.parse_args(argv)
    table = cns_versions.load_table(args.table)
    exceptions = pin_sites.load_exceptions(args.exceptions)
    sites = pin_sites.scan(args.stack, table, "", args.skip, exceptions)
    todo = plan(sites)
    for repo, group in todo.items():
        print(f"{repo}: {len(group)} live pin lines behind, {', '.join(sorted({s.value for s in group}))}")
    print(f"pin_upgrade: {len(todo)} repositories behind {table.current.ref}")
    if args.execute and todo:
        for line in execute(args.stack, table, args.owner, sites, args.branch, exceptions=exceptions):
            print(line)
    return 0


def _guarded(argv: Optional[List[str]] = None) -> int:
    try:
        return _main(argv)
    except (repin.RepinError, OSError, ValueError, KeyError) as err:
        print(f"pin_upgrade: {err}", file=sys.stderr)
        return 2


def main(argv: Optional[List[str]] = None) -> int:
    """The command. A report that could not be delivered is exit 2, never 0 (see `delivery`)."""
    return delivery.run(_guarded, argv, "pin_upgrade")


if __name__ == "__main__":
    raise SystemExit(main())
