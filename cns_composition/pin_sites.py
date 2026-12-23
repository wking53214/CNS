"""pin_sites: every place in every repository that names a CNS release or a Warden commit, found and graded in one pass.

WHY THIS EXISTS

`cns_versions` reads the pins that pip reads (pyproject.toml, requirements files, workflow files). A CNS upgrade also
has to move places pip never reads: a test that asserts the pin text, an install hint printed by code, a README that
says which tag it pins, a comment that names the commit, a workflow that checks Warden out at a commit. Measured on
2026-12-02 across the public repositories, seventeen repositories were still on v4.3.0 after v4.4.0 was current, and
the stale lines were not only in manifests. This finds all of them, says what kind of place each is, and says whether
it is current. `docs/CNS_PINS.md` is its output.

WHAT IT FINDS (kind)

  cns-pin       `wking53214/CNS(.git)@<ref>`, wherever it is written
  cns-version   a line that says CNS and names a release the table knows (prose, comments, test strings)
  cns-commit    a line that names the commit of a release in the table (seven characters or more)
  warden-pin    `wking53214/Warden(.git)@<ref>`, or a checkout of that repository and its `ref:` (none is "unpinned")
  warden-text   a line that says Warden and names a commit

WHAT IT SAYS ABOUT EACH (class)

  historical    CHANGELOG, release notes, migrations, patches, evidence, decisions. They record what was true then.
                Never rewritten, and never counted as stale.
  manifest      pyproject, setup, requirements: what pip installs
  workflow      .github: what CI installs or checks out
  test          a test or fixture, usually asserting the pin text, so it moves in the same commit as the manifest
  code          source that carries the pin text (an install hint, an adapter's message)
  doc           everything else that is prose

WHAT IT DOES NOT DO

It never runs git, never imports what it reads, and never touches a repository unless `--apply` is given. `--apply`
rewrites one thing only: the ref of a cns-pin line (and the commit that names the old release on that same line) in a
class that is not historical, from an older release in the table to `current`. Prose is a worklist, not a rewrite.
Nothing is committed. A repository named by `--skip` (a private one, whose name must not appear in a public file) is
not read and not named.

    python -m cns_composition.pin_sites --stack DIR [--skip NAME ...] [--markdown FILE] [--check] [--apply]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from cns_composition import cns_versions, delivery, repin

__all__ = ["Site", "classify", "load_exceptions", "scan", "stale", "apply", "markdown", "write_markdown", "main"]

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STACK_MANIFEST = ROOT / "contracts" / "warden-stack.json"
DEFAULT_EXCEPTIONS = ROOT / "contracts" / "pin-exceptions.json"
#: this tool's own output is not a site, or the document would list itself
SELF_OUTPUT = "docs/CNS_PINS.md"
#: written in a comment under a Warden checkout that has no ref on purpose (a job that reports drift on the default branch)
FLOATING = "pin_sites: floating on purpose"
#: nor are this tool, its test and its exceptions file, which name pins as examples
SELF_FILES = {SELF_OUTPUT, "cns_composition/pin_sites.py", "cns_composition/tests/test_pin_sites.py",
              "contracts/pin-exceptions.json"}
MAX_BYTES = 2_000_000
#: a longer line is data (base64, minified JSON), not prose or a pin, and the patterns below are not built for it
MAX_LINE = 2000
_SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache", ".pytest_cache"}

_CNS_PIN = re.compile(r"(?i)wking53214/cns(?:\.git)?@(?P<ref>[0-9A-Za-z._/{}$-]+)")
_WARDEN_PIN = re.compile(r"(?i)wking53214/warden(?:\.git)?@(?P<ref>[0-9A-Za-z._/{}$-]+)")
_CHECKOUT = re.compile(r"(?i)repository:\s*wking53214/(?P<repo>warden|cns)\b")
#: a link or archive that names a release: github.com/.../CNS/archive/refs/tags/v4.3.0.zip, /tree/v4.3.0, /releases/tag/v4.3.0
_CNS_LINK = re.compile(r"(?i)wking53214/cns/(?:archive/(?:refs/tags/)?|tree/|blob/|releases/(?:download|tag)/)"
                       r"(?P<ref>v\d+\.\d+\.\d+)")
#: `cns==4.3.0`, `cns[extra]~=4.3.0`: pip's own spelling of an exact pin (a `>=` floor is not a pin and is not matched)
_CNS_SPEC = re.compile(r"(?i)(?<![\w/.-])cns(?:\[[\w,.-]+\])?\s*(?:===|==|~=)\s*(?P<ver>\d+\.\d+\.\d+)")
_SUBMODULE = re.compile(r"(?i)^\s*url\s*=\s*\S*wking53214/(?P<name>[\w.-]+?)(?:\.git)?\s*$")
_REF_LINE = re.compile(r"^\s*ref:\s*(?P<ref>[0-9A-Za-z._/{}$-]+)")
_CNS_WORD = re.compile(r"(?i)(?<![\w/.-])cns(?![\w-])")
_WARDEN_WORD = re.compile(r"(?i)(?<![\w/.-])warden(?![\w-])")
_VERSION = re.compile(r"(?<![\w.])v?(\d+\.\d+\.\d+)(?![\w.]*\d)")
#: a prose line only matters to an upgrade when it claims something is pinned, installed, required or tested; "2.1.0 adds
#: X" is history and is not a place the next release has to touch
_CLAIM = re.compile(r"(?i)\b(pin|pinned|pins|pinning|depends|dependency|install|installs|installed|requires|required|"
                    r"current|currently|tested|extra|tag|tagged|checkout|checked out)\b")
_QUOTED_TAG = re.compile(r"""["'`]v(\d+\.\d+\.\d+)["'`]""")
_TAG_WORD = re.compile(r"(?i)\btags?\s+`?v(\d+\.\d+\.\d+)")
#: wording that says a version is the past, so apply leaves the line alone
_PAST = re.compile(r"(?i)\b(was|until|from|moved|before|older|previously|then|since|used to|were)\b")
_HEX = re.compile(r"(?<![0-9A-Za-z])([0-9a-f]{7,40})(?![0-9A-Za-z])")
_HISTORICAL = re.compile(
    r"(?i)(^|/)(changelog[^/]*|history|releases?|migrations?|evidence|decisions|archive|snapshots?)(/|\.|$)|\.(patch|diff)$")
_MANIFEST = re.compile(r"(?i)(^|/)(pyproject\.toml|setup\.(py|cfg)|[^/]*requirements[^/]*\.txt|tox\.ini)$")


@dataclass(frozen=True)
class Site:
    repo: str
    file: str
    line: int
    kind: str
    value: str
    klass: str
    status: str
    text: str

    def key(self) -> tuple:
        return (self.repo, self.file, self.line, self.kind, self.value)


def classify(path: str) -> str:
    """Which class of place a repository-relative path is."""
    p = path.replace(os.sep, "/")
    if _HISTORICAL.search(p):
        return "historical"
    if p.startswith(".github/"):
        return "workflow"
    if _MANIFEST.search(p):
        return "manifest"
    name = p.rsplit("/", 1)[-1]
    if re.search(r"(?i)(^|/)(tests?|fixtures)/", p) or name.startswith("test_") or name.endswith("_test.py"):
        return "test"
    if name.endswith((".py", ".js", ".ts", ".sh")):
        return "code"
    return "doc"


def _files(folder: Path):
    for base, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
        for name in sorted(names):
            path = Path(base) / name
            if path.is_symlink() or not path.is_file():
                continue
            try:
                if path.stat().st_size > MAX_BYTES:
                    continue
                data = path.read_bytes()
            except OSError:
                continue
            if b"\0" in data[:4096]:
                continue
            try:
                yield path, data.decode("utf-8")
            except UnicodeDecodeError:
                continue


def _cns_status(ref: str, table: cns_versions.Table) -> str:
    if "{" in ref or "$" in ref or ref.lower() == "v":
        return "templated"
    release = cns_versions.resolve(ref, table)
    if release is None:
        return "unknown"
    if release.ref == table.current.ref:
        return "current"
    return f"behind ({release.ref})"


def _warden_status(ref: str, want: str) -> str:
    if "{" in ref or "$" in ref:
        return "templated"
    if not ref:
        return "unpinned"
    if len(ref) >= 7 and want.startswith(ref):
        return "current"
    return f"other ({ref[:7]})"


def load_exceptions(path: Path) -> List[Dict[str, str]]:
    """The deliberate holds: a repository, a file (or a folder ending in `/`) and why it is not on the current pin."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data.get("exceptions")
    if data.get("schema") != "pin-exceptions/1" or not isinstance(rows, list):
        raise ValueError("pin-exceptions is not schema pin-exceptions/1 with an `exceptions` list")
    for row in rows:
        if not all(isinstance(row.get(k), str) and row[k] for k in ("repo", "file", "why")):
            raise ValueError("every exception needs a repo, a file and a why")
    return rows


def _excused(repo: str, rel: str, exceptions: Sequence[Dict[str, str]]) -> Optional[str]:
    for row in exceptions:
        if row["repo"] == repo and (rel == row["file"] or (row["file"].endswith("/") and rel.startswith(row["file"]))):
            return row["why"]
    return None


def scan(stack: Path, table: cns_versions.Table, warden: str, skip: Sequence[str] = (),
         exceptions: Sequence[Dict[str, str]] = ()) -> List[Site]:
    """Every site in each immediate subfolder of `stack`, but those named in `skip`. A
    cns-pin or warden-pin that is not current in a file the exceptions name is `intentional`, not stale."""
    versions = {r.version: r for r in table.releases}
    commits = {r.commit: r for r in table.releases}
    sites: List[Site] = []
    for folder in repin.stack_folders(Path(stack)):
        if folder.name in skip:
            continue
        for path, text in _files(folder):
            rel = path.relative_to(folder).as_posix()
            if folder.name == "CNS" and rel in SELF_FILES:
                continue
            klass = classify(rel)
            name = rel.rsplit("/", 1)[-1]
            has_cns = bool(_CNS_WORD.search(text))
            floor = cns_versions._key(table.floor)
            excused = _excused(folder.name, rel, exceptions)
            lines = text.splitlines()
            for i, line in enumerate(lines):
                n = i + 1
                if len(line) > MAX_LINE:
                    continue
                snippet = line.strip()[:160]

                def add(kind: str, value: str, status: str, _n=n, _s=snippet) -> None:
                    if kind in ("cns-pin", "warden-pin") and status not in ("current", "templated") and excused:
                        status = "intentional"
                    sites.append(Site(folder.name, rel, _n, kind, value, klass, status, _s))

                pinned = False
                for m in _CNS_PIN.finditer(line):
                    pinned = True
                    add("cns-pin", m.group("ref"), _cns_status(m.group("ref"), table))
                for m in _WARDEN_PIN.finditer(line):
                    add("warden-pin", m.group("ref"), _warden_status(m.group("ref"), warden))
                for m in _CNS_LINK.finditer(line):
                    pinned = True
                    add("cns-pin", m.group("ref"), _cns_status(m.group("ref"), table))
                for m in _CNS_SPEC.finditer(line):
                    pinned = True
                    add("cns-pin", "v" + m.group("ver"), _cns_status("v" + m.group("ver"), table))
                if name == ".gitmodules":
                    sm = _SUBMODULE.match(line)
                    if sm:
                        add("submodule", sm.group("name"), "current")
                co = _CHECKOUT.search(line) if klass == "workflow" else None
                if co:
                    ref = ""
                    floats = False
                    ref_n = n
                    for k, later in enumerate(lines[i + 1:i + 4]):
                        r = _REF_LINE.match(later)
                        if r:
                            ref = r.group("ref")
                            ref_n = n + 1 + k
                            break
                        floats = floats or FLOATING in later
                    if co.group("repo").lower() == "warden":
                        add("warden-pin", ref or "(none)",
                            "intentional" if floats and not ref else _warden_status(ref, warden))
                    else:
                        pinned = True
                        add("cns-pin", ref or "(none)", "intentional" if floats and not ref else
                            ("unpinned" if not ref else _cns_status(ref, table)), _n=ref_n)
                if not pinned and _CNS_WORD.search(line) and _CLAIM.search(line):
                    seen = {v for v in (m.group(1) for m in _VERSION.finditer(line)) if v in versions}
                    for v in sorted(seen, key=cns_versions._key):
                        add("cns-version", versions[v].ref,
                            "current" if versions[v].ref == table.current.ref else f"behind ({versions[v].ref})")
                elif not pinned and has_cns and not _CNS_WORD.search(line) and klass != "doc":
                    # a bare tag in a file that is about CNS: `PINNED_TAG = "v4.3.0"` carries no CNS word of its own
                    seen = {m.group(1) for m in _QUOTED_TAG.finditer(line)} | \
                        {m.group(1) for m in _TAG_WORD.finditer(line)}
                    seen = {v for v in seen if v in versions and cns_versions._key(v) >= floor}
                    for v in sorted(seen, key=cns_versions._key):
                        add("cns-version", versions[v].ref,
                            "current" if versions[v].ref == table.current.ref else f"behind ({versions[v].ref})")
                for h in dict.fromkeys(_HEX.findall(line)):
                    hits = [c for c in commits if c.startswith(h)] if len(h) >= 7 else []
                    if len(hits) == 1 and not _CNS_PIN.search(line) and _CLAIM.search(line):
                        named = commits[hits[0]]
                        add("cns-commit", h, "current" if named.ref == table.current.ref else f"behind ({named.ref})")
                    elif _WARDEN_WORD.search(line) and _CLAIM.search(line) and not _WARDEN_PIN.search(line) and not _CNS_PIN.search(line) \
                            and re.search(r"[a-f]", h) and re.search(r"\d", h) and h not in {c[:len(h)] for c in commits}:
                        add("warden-text", h, _warden_status(h, warden))
    return sites


def stale(sites: Sequence[Site]) -> List[Site]:
    """The sites that make a check fail: a live (not historical) pin that is not current. Prose and commit mentions are
    a worklist, not a failure, because a sentence may say what a pin used to be."""
    return [s for s in sites if s.klass != "historical" and s.kind in ("cns-pin", "warden-pin")
            and s.status not in ("current", "templated", "intentional")]


def apply(stack: Path, table: cns_versions.Table, sites: Sequence[Site]) -> List[str]:
    """Rewrite what is mechanical, outside the historical class, from an older release to the current one:

      a cns-pin line (its ref, the `# vX = <commit>` comment and the old commit on that line), and
      a bare tag in a manifest, workflow, test or code file (`PINNED_TAG = "v4.3.0"`, "Pinned to tag v4.3.0") unless
      the line says it is the past ("was", "until", "from").

    Prose in a doc is a worklist and is not touched. Returns what changed, one line each."""
    cur = table.current
    old_commit = {r.ref: r.commit for r in table.releases}
    old_ref = {r.commit: r.ref for r in table.releases}
    changed: List[str] = []
    todo: Dict[tuple, List[Site]] = {}
    #: the release each repository's own pin is at: a bare tag is moved only when it names that release, so a Warden
    #: tag, an older release named in a comment, or a sibling's version is never mistaken for the CNS pin
    own = {(s.repo, s.value) for s in sites if s.kind == "cns-pin" and s.klass != "historical"
           and s.status.startswith("behind")}
    for s in sites:
        if s.klass == "historical" or not s.status.startswith("behind"):
            continue
        if s.kind == "cns-pin" or (s.kind == "cns-version" and s.klass != "doc" and (s.repo, s.value) in own):
            todo.setdefault((s.repo, s.file), []).append(s)
    for (repo, rel), group in sorted(todo.items()):
        path = Path(stack) / repo / rel
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        for s in group:
            before = lines[s.line - 1]
            if s.kind == "cns-pin" and s.value in old_ref:
                # pinned by the release's commit, not its tag: it stays a commit pin, and the comment's tag moves too
                after = before.replace(s.value, cur.commit).replace(f"# {old_ref[s.value]} =", f"# {cur.ref} =")
            elif s.kind == "cns-pin":
                after = before.replace(f"@{s.value}", f"@{cur.ref}").replace(f"# {s.value} =", f"# {cur.ref} =")
                if after == before:
                    # not an `@ref` pin: `cns==4.3.0`, an archive or tree link, or a checkout's `ref:` line
                    after = re.sub(rf"(?<![\w.])(v?){re.escape(s.value.lstrip('v'))}(?![\w.]*\d)",
                                   lambda m: cur.ref if m.group(1) else cur.ref.lstrip("v"), before)
            elif _PAST.search(before):
                continue
            else:
                after = re.sub(rf"(?<![\w.]){re.escape(s.value)}(?!\w)", cur.ref, before)
            if s.value in old_commit and old_commit[s.value] in after:
                after = after.replace(old_commit[s.value], cur.commit)
            if after != before:
                lines[s.line - 1] = after
                changed.append(f"{repo}/{rel}:{s.line}: {s.value} -> {cur.ref}")
        path.write_text("".join(lines), encoding="utf-8")
    return changed


def _row(s: Site) -> str:
    return f"| {s.file}:{s.line} | {s.klass} | {s.kind} | `{s.value}` | {s.status} |"


def markdown(sites: Sequence[Site], table: cns_versions.Table, warden: str, generated: str) -> str:
    """The body of docs/CNS_PINS.md: one section per repository, live places first, prose second, history counted."""
    out: List[str] = []
    live = [s for s in sites if s.klass != "historical"]
    repos = sorted({s.repo for s in sites}, key=str.lower)
    out.append(f"Generated {generated} by `python -m cns_composition.pin_sites`. Current CNS release: "
               f"`{table.current.ref}` (commit `{table.current.commit}`). Correct Warden pin: `{warden}`.")
    out.append("")
    bad = stale(sites)
    out.append(f"{len(sites)} sites in {len(repos)} repositories. {len(live)} are live (not historical). "
               f"{len(bad)} live pins are not current.")
    out.append("")
    out += ["| Repository | CNS pins current | CNS pins not current | Warden pins | Prose lines to read |",
            "|---|---|---|---|---|"]
    for repo in repos:
        mine = [s for s in sites if s.repo == repo and s.klass != "historical"]
        cns = [s for s in mine if s.kind == "cns-pin" and s.status != "templated"]
        behind = sorted({s.value for s in cns if s.status not in ("current", "intentional")})
        wd = sorted({f"{s.status}" for s in mine if s.kind == "warden-pin" and s.status != "templated"})
        to_read = sum(1 for s in mine if s.kind not in ("cns-pin", "warden-pin") and s.status != "current")
        out.append(f"| {repo} | {sum(s.status == 'current' for s in cns)} | "
                   + (", ".join(f"{sum(s.status not in ('current', 'intentional') and s.value == v for s in cns)} at {v}"
                                for v in behind) or "0") + f" | {', '.join(wd) or 'none'} | {to_read} |")
    out.append("")
    for repo in repos:
        mine = [s for s in sites if s.repo == repo]
        hist = [s for s in mine if s.klass == "historical"]
        out.append(f"### {repo}")
        out.append("")
        pins = [s for s in mine if s.klass != "historical" and s.kind in ("cns-pin", "warden-pin")]
        prose = [s for s in mine if s.klass != "historical" and s.kind not in ("cns-pin", "warden-pin")]
        if pins:
            out += ["Pins (these move in an upgrade):", "", "| Where | Class | Kind | Value | Status |", "|---|---|---|---|---|"]
            out += [_row(s) for s in pins]
            out.append("")
        if prose:
            out += ["Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are "
                    "history (\"it was v4.2.0 until\"), some are a stale claim.", "",
                    "| File | Class | Lines (the release each names) |", "|---|---|---|"]
            by_file: Dict[str, List[Site]] = {}
            for s in prose:
                by_file.setdefault(s.file, []).append(s)
            for file, group in by_file.items():
                cells = ", ".join(f"{s.line} `{s.value}`" + ("" if s.status == "current" else " (behind)")
                                  for s in group if s.kind != "warden-text")
                warden_cells = ", ".join(f"{s.line} Warden `{s.value}` ({s.status})" for s in group if s.kind == "warden-text")
                out.append(f"| {file} | {group[0].klass} | " + "; ".join(c for c in (cells, warden_cells) if c) + " |")
            out.append("")
        if hist:
            files = sorted({s.file for s in hist})
            out.append(f"Historical, never rewritten ({len(hist)} lines in {len(files)} files): "
                       + ", ".join(f"`{f}`" for f in files))
            out.append("")
    return "\n".join(out)


BEGIN, END = "<!-- pin_sites:begin -->", "<!-- pin_sites:end -->"


def write_markdown(path: Path, body: str) -> None:
    """Replace what is between the two markers if the file has them, so the text around them is kept; else write it all."""
    path = Path(path)
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if BEGIN in old and END in old:
            head, rest = old.split(BEGIN, 1)
            tail = rest.split(END, 1)[1]
            body = f"{head}{BEGIN}\n{body}\n{END}{tail}"
            path.write_text(body if body.endswith("\n") else body + "\n", encoding="utf-8")
            return
    path.write_text(body + "\n", encoding="utf-8")


def _warden_commit(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    return str(data["repos"]["WARDEN"])


def _main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cns_composition.pin_sites",
                                 description="Find every place that names a CNS release or a Warden commit.")
    ap.add_argument("--stack", required=True, type=Path, help="a folder holding one checkout per repository")
    ap.add_argument("--table", type=Path, default=cns_versions.DEFAULT_TABLE)
    ap.add_argument("--manifest", type=Path, default=DEFAULT_STACK_MANIFEST,
                    help="the manifest that names the correct Warden commit (default: contracts/warden-stack.json)")
    ap.add_argument("--exceptions", type=Path, default=DEFAULT_EXCEPTIONS,
                    help="deliberate holds (default: contracts/pin-exceptions.json)")
    ap.add_argument("--skip", nargs="*", default=[], metavar="NAME", help="repositories not read and not named")
    ap.add_argument("--markdown", type=Path, default=None, metavar="FILE", help="write the report as markdown")
    ap.add_argument("--date", default="", help="the date written in the markdown header")
    ap.add_argument("--check", action="store_true", help="exit 1 if any live pin is not current")
    ap.add_argument("--apply", action="store_true", help="rewrite behind cns-pin lines (never historical files)")
    args = ap.parse_args(argv)
    table = cns_versions.load_table(args.table)
    warden = _warden_commit(args.manifest)
    exceptions = load_exceptions(args.exceptions)
    sites = scan(args.stack, table, warden, args.skip, exceptions)
    if args.apply:
        for line in apply(args.stack, table, sites):
            print(f"rewrote {line}")
        sites = scan(args.stack, table, warden, args.skip, exceptions)
    if args.markdown:
        body = markdown(sites, table, warden, args.date or date.today().isoformat())
        write_markdown(args.markdown, body)
    bad = stale(sites)
    for s in bad:
        print(f"stale: {s.repo}/{s.file}:{s.line} {s.kind} {s.value} ({s.status}, {s.klass})")
    print(f"pin_sites: {len(sites)} sites, {sum(s.klass != 'historical' for s in sites)} live, {len(bad)} live pins not current")
    return 1 if (args.check and bad) else 0


def _guarded(argv: Optional[List[str]] = None) -> int:
    try:
        return _main(argv)
    except (repin.RepinError, OSError, ValueError, KeyError) as err:
        print(f"pin_sites: {err}", file=sys.stderr)
        return 2


def main(argv: Optional[List[str]] = None) -> int:
    """The command. A report that could not be delivered is exit 2, never 0 (see `delivery`)."""
    return delivery.run(_guarded, argv, "pin_sites")


if __name__ == "__main__":
    raise SystemExit(main())
