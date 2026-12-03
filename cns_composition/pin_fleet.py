"""pin_fleet: clone every public, non-archived repository an owner has, so `pin_sites` can read all of them.

WHY THIS EXISTS

`stack.yml` reads the five repositories of the circuit, and nothing else read the other repositories that pin CNS.
After v4.4.0, seventeen of them were still on v4.3.0 and a person had to find them by hand. The repository list is
the one thing the weekly drift check cannot take from a file in this repository, because a new repository appears
without anyone editing this one. So the list comes from the owner's account, and the check fails if the list is
empty, if any repository cannot be cloned, or if the account lists a repository that did not arrive.

WHAT IT DOES

`python -m cns_composition.pin_fleet --owner NAME --dest DIR [--skip NAME ...]` asks the GitHub API for the owner's
public repositories (all pages), drops forks and archived ones, clones the rest into DIR/<name> (submodules included,
because a vendored copy can carry its own pin), and exits 2 on any gap. It uses no credential beyond an optional
read-only token in GITHUB_TOKEN, which only lifts the anonymous rate limit. Private repositories cannot be seen
here, which is the one thing it cannot cover; `docs/CNS_PINS.md` says how to run `pin_sites` over them by hand.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess  # nosec B404 - runs git with a list of arguments, never a shell
import sys
import urllib.request  # nosec B410 - fixed https URL, no user-controlled scheme
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

from cns_composition import delivery

__all__ = ["public_repos", "gather", "main"]

API = "https://api.github.com"
_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")
Fetch = Callable[[str], List[Dict[str, object]]]
Run = Callable[[List[str]], int]


def _fetch(url: str) -> List[Dict[str, object]]:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "pin_fleet"})
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:  # nosec B310 - https only, see API
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{url} did not return a list")
    return data


def public_repos(owner: str, fetch: Fetch = _fetch) -> List[str]:
    """Names of the owner's public repositories that are neither archived nor forks, every page read."""
    if not _NAME.fullmatch(owner):
        raise ValueError(f"{owner!r} is not an account name")
    names: List[str] = []
    page = 1
    while True:
        rows = fetch(f"{API}/users/{owner}/repos?type=owner&per_page=100&page={page}")
        for row in rows:
            name = str(row.get("name", ""))
            if not _NAME.fullmatch(name):
                raise ValueError(f"{name!r} is not a repository name")
            if row.get("private") or row.get("archived") or row.get("fork"):
                continue
            names.append(name)
        if len(rows) < 100:
            return sorted(names, key=str.lower)
        page += 1


def _git(args: List[str]) -> int:
    return subprocess.run(["git", *args], check=False).returncode  # nosec B603 B607 - fixed program, list arguments


def gather(owner: str, dest: Path, skip: Sequence[str] = (), fetch: Fetch = _fetch, run: Run = _git) -> List[str]:
    """Clone each repository into dest/<name>. Returns the names cloned; raises if the list is empty or any clone fails."""
    names = [n for n in public_repos(owner, fetch) if n not in skip]
    if not names:
        raise ValueError(f"{owner} lists no public repository to check, which is a failure and not a pass")
    Path(dest).mkdir(parents=True, exist_ok=True)
    failed: List[str] = []
    for name in names:
        target = Path(dest) / name
        if run(["clone", "--quiet", "--depth", "1", "--recurse-submodules", "--shallow-submodules",
                f"https://github.com/{owner}/{name}.git", str(target)]) != 0 or not target.is_dir():
            failed.append(name)
    if failed:
        raise ValueError("could not clone: " + ", ".join(failed))
    return names


def _main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cns_composition.pin_fleet",
                                 description="Clone every public, non-archived repository an owner has.")
    ap.add_argument("--owner", required=True)
    ap.add_argument("--dest", required=True, type=Path)
    ap.add_argument("--skip", nargs="*", default=[], metavar="NAME")
    args = ap.parse_args(argv)
    try:
        names = gather(args.owner, args.dest, args.skip)
    except (ValueError, OSError) as err:
        print(f"pin_fleet: {err}", file=sys.stderr)
        return 2
    print(f"pin_fleet: {len(names)} repositories cloned into {args.dest}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """The command. A report that could not be delivered is exit 2, never 0 (see `delivery`)."""
    return delivery.run(_main, argv, "pin_fleet")


if __name__ == "__main__":
    raise SystemExit(main())
