# CNS pins: every place a CNS or Warden pin lives

When CNS cuts a release, every repository that pins it has to move, and the pins are not only where pip looks. This page
is the list of all of them, the audit of where they stand, and the command that finds them again for the next release.

Measured 2026-12-02 on `main` of all 43 public repositories (the owner's public set). Five private repositories were
not read and are not named here; run the same command in a checkout that holds them with no `--skip`.

## The macro

One command finds every site, grades it, and can move the mechanical ones. It reads files as text and never runs git.

```
# the report (and the generated section at the bottom of this page)
python -m cns_composition.pin_sites --stack ~/repos --skip <private repos> --markdown docs/CNS_PINS.md

# the gate: exit 1 if any live pin is not the current release or the manifest's Warden commit
python -m cns_composition.pin_sites --stack ~/repos --skip <private repos> --check

# the upgrade: move every behind pin, then the hand-written places below by hand
python -m cns_composition.pin_sites --stack ~/repos --skip <private repos> --apply
```

`--stack` is a folder holding one checkout per repository. The current release comes from `contracts/cns-releases.json`
and the Warden commit from `contracts/warden-stack.json`, so cut and record the release first (`python -m
cns_composition.release --record vX.Y.Z`), then run this.

`--apply` rewrites, outside CHANGELOGs and other history: the ref of a `cns @ git+...@vX` line, the `# vX = <commit>`
comment and old commit on that line, and a bare tag in a manifest, workflow, test or code file (`PINNED_TAG = "v4.3.0"`,
"Pinned to tag v4.3.0"), unless the line says the version is the past. It never touches prose in a doc, never rewrites a
Warden pin, and never commits. It was tried on copies of all 43 repositories on 2026-12-02: 31 live pins moved, none
were left behind, and every repository pin test that runs offline passed (the others skip when CNS is not installed). Make the change on a branch per
repository, run that repository's suite, then commit.

Deliberate holds are in `contracts/pin-exceptions.json` with the reason; the check reports them as `intentional`.

## The next release, step by step

1. Cut and record the release in CNS: `python -m cns_composition.release --record vX.Y.Z`, then `install_stack`, then
   `release --check`. Merge it. Merging a change to `contracts/cns-releases.json` starts the `pin-drift` workflow, which is
   red from that moment until every public repository is on the release. Its run page is the worklist.
2. Check out every public, non-archived repository into one folder (`python -m cns_composition.pin_fleet --owner NAME
   --dest DIR` does it, submodules included), then plan: `python -m cns_composition.pin_upgrade --stack DIR --owner NAME`.
3. Do it: add `--execute`. Each repository gets a branch from `origin/main`, the mechanical edits, one commit that lists
   the tests it changed, a push and a pull request. Nothing is merged.
4. A repository that vendors another one that is also moving (the plan says so) waits: merge the vendored one, then
   `git submodule update --remote` in the other. pip refuses two different `cns` pins in one install.
5. Read the prose worklist the report prints (`pin_sites --markdown`), fix what is a stale claim, leave what is history.
6. Merge. Watch `pin-drift` go green. A green run is the finish line; a document that says it is done is not.

Private repositories are the one set `pin-drift` cannot read: run the same two commands in a checkout that holds them
(no `--skip`) and keep that report in a private place, since the names must not appear in a public file.

## What is and is not guaranteed

Guaranteed by a test or a gate, not by a promise:

- Every spelling of a CNS pin this library has met (an `@tag` URL, ssh or https, `cns==`, an archive, tree or blob link,
  a workflow checkout of the CNS repository, a pin in a vendored submodule) is a case in
  `cns_composition/tests/test_pin_sites.py`, is found, is moved by `--apply`, and fails `--check` if it is behind.
- A release cannot be recorded and then forgotten: `pin-drift` runs on the record, on every tag, weekly, and by hand, over
  the owner's whole public set read from the account (a new repository is read the day it exists), and it fails if the
  list is empty or any repository cannot be cloned.
- A deliberate hold is a row with a reason in `contracts/pin-exceptions.json`, or a marker comment on a floating Warden
  checkout. Nothing else is excused.

Not guaranteed, and why:

- A new way of writing a pin that nobody has met. The fix is a failing case in the corpus first, then the pattern.
- Prose with no claim word ("pin", "install", "requires", "tested"). It is listed only when it has one.
- Private repositories, unmerged branches and pull requests (see above).
- A copy of a pin outside git: a wiki, a Docker image, a package index entry.

## Where pins hide

These are the places a grep for `pyproject.toml` misses, found in the audit. Each is a line the next upgrade must touch.

1. **Manifests with odd names.** `requirements-cns.txt` (ATS, GSA, OBSERVE), `requirements-demo.txt`
   (observe-perceive), `sentinel_os/requirements.txt`, `requirements.txt` (GSA-815). ZTS pins twice in
   `pyproject.toml`.
2. **Tests that assert the pin text.** `tests/test_cns_independence.py` in most repositories, plus `test_packaging.py`
   and `test_install_hints.py` (ASSAY), `test_pins.py` (WATCHER_MCU), `test_docs.py` (WARDEN), `test_workflow_pins.py`
   (ghost_tools), `test_readme_ledger.py` (BURNISH, JUDGE), `test_cns_pin.py` (OBSERVE). They hold the manifest to the
   same text, so they move in the same commit as the manifest.
3. **Install hints printed by code.** `assay_production/cns_connector.py`, `swizzle/cns_adapter.py`,
   `ghost_buster/cns_adapter.py`, `cns_connector.py` (OBSERVE). A user sees these on a failed import.
4. **Workflow install lines.** `.github/workflows/tests.yml` in Enforcer, GEMS, ghost_tools and ZTS install CNS with
   their own `pip install "cns @ ..."`, apart from the manifest.
5. **Warden checkouts.** `ref:` under `repository: wking53214/Warden` in the workflows of ASSAY, JUDGE, SWIZZLE and
   WATCHER_MCU, and `warden @ git+...` in BURNISH, DRAFTER and JUDGE. A checkout with no `ref:` is a floating pin.
6. **Comments that name the commit.** `# v4.4.0 = 3c3321710eba7549bd13ee4c7e227399e4021722` after a pin, and "Pinned to
   tag v4.4.0" above it. Tests in WARDEN, SWIZZLE, JUDGE, BURNISH and WATCHER_MCU assert the commit text.
7. **README and docs that say what is pinned.** Each repository's README ("Depends on", "CNS pin" rows, "Pinned
   commits"), `STACK.md` (WARDEN, WATCHER_MCU), `docs/QUICKSTART.md` and `docs/RELEASE_READINESS.md` (UAI-2),
   `docs/CNS_INTEGRATION.md` (Enforcer), `DEPENDENCIES.md` (GSA-815), `BUILD_STATUS.md` (TIE).
8. **History that must not move.** CHANGELOGs, `docs/migrations`, `docs/evidence`, `docs/decisions` and patches record
   the pin as it was. The tool lists them by file and never counts them as stale.

## CNS's own places for a release

`python -m cns_composition.release --check` holds six of them together; the rest are listed so none is forgotten.

- `pyproject.toml` version, `cns/__init__.py` `__version__`, `tests/public_shape.json` `version`
- `contracts/cns-releases.json` (the row, and `current`), `contracts/install-stack.txt` (the `cns` line and its comment)
- `contracts/spine-manifest.json` (the CNS tag the four interconnected repositories pin)
- `contracts/warden-stack.json` and `contracts/released-seats.json` (`python -m cns_composition.repin`)
- `README.md`: status line (3), pin examples (`687`, `694`), tag list and release notes (`718` to `720`), status table row (`869`)
- `CHANGELOG.md`, and the `spine-pinned` comment in `.github/workflows/chains.yml`
- `docs/STATUS.md` is dated 2026-11-06 and says it describes CNS v2.2.0. It is a snapshot, not a live pin.

## Audit, 2026-12-02

**Update, 2026-12-02, same day:** the 20 repositories below that were on `v4.3.0` were moved to `v4.4.0` on branch
`ccr-074177dc-o7ik22` of each (one commit each, not merged), together with the stale prose claims listed. The findings
are kept as they were measured. The two Warden holds (ASSAY, SWIZZLE) were then moved to `6e1d02b`, and SWIZZLE's ghost_tools and ASSAY pins to the
stack pins in `contracts/warden-stack.json`. All 27 pull requests merged the same day, so `main` of every repository
has no live pin that is not current. One checkout stays unpinned on purpose: SWIZZLE's non-blocking
"siblings at their default branch" job (an earlier step here pinned it by mistake and it was put back). It carries the
comment `pin_sites: floating on purpose`, which the scanner reads.

The correct CNS pin is `v4.4.0` (commit `3c3321710eba7549bd13ee4c7e227399e4021722`). The correct Warden pin is
`6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` (`contracts/warden-stack.json`).

**CNS is not on 4.4.0 everywhere.** Of 43 public repositories, 17 are on 4.4.0 (ASSAY, BURNISH, CNS, DRAFTER,
experimental, ghost_tools, interconnected_alpha, _beta, _delta and _zeta, JUDGE, Link, SWIZZLE, UAI-2 for its manifest,
WARDEN, WATCHER_MCU, ZTS), 20 are on `v4.3.0` and 6 take no CNS pin (RACE, Reporting, Research, STACK-Kernel,
constitution, p3-2-governance-research).

- On v4.3.0, in the manifest or workflow and the test that asserts it: ATS, CCC, CCCb, Conservation_Kernel, DGK, DIT,
  Enforcer (workflow only), GEMS (manifest and workflow), GSA, GSA-815, Governance_Gateway, HERALD, OBSERVE, PERCEIVE, TIE,
  Triad-42, URE, fortress-kernel, observe-perceive (two files), sentinel_os. `--apply` moves all of them.
- ZTS pins 4.4.0 in `pyproject.toml` but its workflow installs 3.0.0 in one job on purpose, to hold the dock's
  acceptance of major 3. Recorded as an exception, not a defect.
- Stale claims in prose, which `--apply` does not touch: UAI-2 `UAI_CNS_INTEGRATION_BOUNDARY.md:49` says `pyproject.toml`
  requires v4.0.0; Link `README.md:234` says CNS tag `v4.1.0`, commit `c84ef8c`; GSA-815 `README.md:94` says git pin
  v4.1.0; OBSERVE `README.md:16` says v4.1.0; WARDEN `README.md:104` says v4.2.0 and `docs/LIMITS.md:22` and
  `docs/VERIFICATION.md:23` say v4.3.0.

**Warden pins.** On `6e1d02b`: BURNISH, DRAFTER and JUDGE (manifest and workflow), WATCHER_MCU (both workflow jobs,
its test and its docs) and `contracts/install-stack.txt` here. Off it:

- ASSAY `.github/workflows/tests.yml:53` and SWIZZLE `.github/workflows/tests.yml:102` check Warden out at `26d8128`,
  which SWIZZLE's own notes say requires CNS v4.1.0 and is "the last set this repository's CI tested on its own".
  That is a documented hold, but it is not the stack pin, so both CIs test a Warden older than the one the rest of the
  circuit installs. Moving them is the owner's call, so the tool never rewrites a Warden pin.
- SWIZZLE `.github/workflows/tests.yml:190` checks Warden out with no `ref:`. That job is the non-blocking default-branch
  check and is meant to float (see the update above).
- Warden `main` is 7 commits past `6e1d02b` (`5c86d4e`): test re-pins, a doc link fix and the removal of an unused
  module. A `repin` would move the manifest.

## Not covered

- Five private repositories were not read by the audit below, and `pin-drift` cannot read them either. See the steps above.
- Prose is found when a line says CNS (or Warden) and also pins, installs, requires or tests something. A sentence
  that names the release without those words is not found; read the README of any repository you are unsure of.
- The tool reads default branches as cloned. A branch or open pull request that has already moved a pin is not seen.

## Every site, by repository

<!-- pin_sites:begin -->
Generated 2026-12-03 by `python -m cns_composition.pin_sites`. Current CNS release: `v4.4.0` (commit `3c3321710eba7549bd13ee4c7e227399e4021722`). Correct Warden pin: `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576`.

1379 sites in 39 repositories. 632 are live (not historical). 0 live pins are not current.

| Repository | CNS pins current | CNS pins not current | Warden pins | Prose lines to read |
|---|---|---|---|---|
| ASSAY | 7 | 0 | current | 10 |
| ATS | 2 | 0 | none | 1 |
| BURNISH | 3 | 0 | current, intentional | 42 |
| CCC | 1 | 0 | none | 4 |
| CCCb | 2 | 0 | none | 4 |
| CNS | 3 | 0 | current | 144 |
| Conservation_Kernel | 1 | 0 | none | 6 |
| DGK | 1 | 0 | none | 1 |
| DIT | 1 | 0 | none | 3 |
| DRAFTER | 1 | 0 | current | 13 |
| Enforcer | 1 | 0 | none | 5 |
| experimental | 2 | 0 | none | 3 |
| fortress-kernel | 1 | 0 | none | 1 |
| GEMS | 2 | 0 | none | 2 |
| ghost_tools | 7 | 0 | none | 14 |
| Governance_Gateway | 1 | 0 | none | 15 |
| GSA | 2 | 0 | none | 0 |
| GSA-815 | 2 | 0 | none | 5 |
| HERALD | 1 | 0 | none | 6 |
| interconnected_alpha | 2 | 0 | none | 0 |
| interconnected_beta | 2 | 0 | none | 2 |
| interconnected_delta | 2 | 0 | none | 2 |
| interconnected_zeta | 2 | 0 | none | 1 |
| JUDGE | 2 | 0 | current | 24 |
| Link | 1 | 0 | none | 0 |
| OBSERVE | 3 | 0 | none | 0 |
| observe-perceive | 2 | 0 | none | 21 |
| PERCEIVE | 1 | 0 | none | 0 |
| RACE | 0 | 0 | none | 2 |
| sentinel_os | 1 | 0 | none | 6 |
| STACK-Kernel | 0 | 0 | none | 2 |
| SWIZZLE | 7 | 0 | current, intentional | 14 |
| TIE | 2 | 0 | none | 8 |
| Triad-42 | 2 | 0 | none | 2 |
| UAI-2 | 3 | 0 | none | 12 |
| URE | 1 | 0 | none | 0 |
| WARDEN | 3 | 0 | none | 15 |
| WATCHER_MCU | 2 | 0 | current | 16 |
| ZTS | 3 | 0 | none | 16 |

### ASSAY

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| README.md:182 | doc | cns-pin | `v4.4.0` | current |
| pyproject.toml:35 | manifest | cns-pin | `v4.4.0` | current |
| .github/workflows/tests.yml:53 | workflow | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| assay_production/cns_connector.py:98 | code | cns-pin | `v4.4.0` | current |
| assay_production/cns_connector.py:136 | code | cns-pin | `v4.4.0` | current |
| tests/test_install_hints.py:21 | test | cns-pin | `v4.4.0` | current |
| tests/test_install_hints.py:77 | test | cns-pin | `v4.4.0` | current |
| tests/test_packaging.py:58 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 205 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 205 `v4.4.0`, 207 `v1.9.0` (behind), 207 `v2.0.0` (behind), 207 `v2.1.0` (behind), 207 `v2.2.0` (behind), 207 `v4.4.0`, 207 `3c3321710eba7549bd13ee4c7e227399e4021722`, 207 `b13e5d2f9e0e4291725f82794b89117c3d840ac1` (behind) |
| STACK.md | doc | 78 `v4.4.0` |
| pyproject.toml | manifest | 34 `v4.4.0`, 76 `v1.9.0` (behind) |
| .github/workflows/tests.yml | workflow | 54 `v1.0.0` (behind), 54 `v4.4.0`; 54 Warden `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` (current) |
| tests/test_cns_assay_row.py | test | 3 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 3 `v4.4.0` |
| tests/test_readme_ledger.py | test | 77 `v2.0.0` (behind) |

Historical, never rewritten (29 lines in 1 files): `CHANGELOG.md`

### ATS

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| requirements-cns.txt:2 | manifest | cns-pin | `v4.4.0` | current |
| test_ats_cns_independence.py:18 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 13 `v4.4.0`, 88 `v4.3.0` (behind) |

### BURNISH

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:31 | manifest | cns-pin | `v4.4.0` | current |
| pyproject.toml:42 | manifest | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| tests/test_cns_examples.py:17 | test | cns-pin | `v4.4.0` | current |
| tests/test_provenance.py:21 | test | cns-pin | `v2.0.0` | intentional |
| tests/test_read_only.py:194 | test | cns-pin | `v4.4.0` | current |
| tests/planted/catch-06-wrong-pin.txt:19 | test | warden-pin | `v1.0.0` | intentional |
| tests/planted/trap-06-true-claims.txt:21 | test | warden-pin | `v1.0.0` | intentional |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 70 `v1.9.0` (behind), 70 `v2.0.0` (behind), 70 `v2.1.0` (behind), 70 `v2.2.0` (behind), 535 `v2.3.0` (behind), 535 `v3.0.0` (behind), 535 `31cb6f568219ef62cf3748701c895aa086abf1b8` (behind), 557 `v2.1.0` (behind), 557 `v2.2.0` (behind), 558 `v2.2.0` (behind), 558 `v2.3.0` (behind), 558 `v3.0.0` (behind), 561 `v2.0.0` (behind), 561 `v2.1.0` (behind); 551 Warden `df212db` (other (df212db)), 551 Warden `cb45681` (other (cb45681)), 554 Warden `fade3ca` (other (fade3ca)), 554 Warden `df212db` (other (df212db)), 557 Warden `fe9c8b3` (other (fe9c8b3)), 557 Warden `fade3ca` (other (fade3ca)), 561 Warden `68f2a95` (other (68f2a95)), 561 Warden `fe9c8b3` (other (fe9c8b3)) |
| burnish/verify/drift.py | code | 699 `v2.0.0` (behind) |
| tests/test_block_has_no_snapshots.py | test | 36 Warden `9ecd1124e6c1b1c4ad7daed37b17f9009662dd9d` (other (9ecd112)) |
| tests/test_dependency_claims.py | test | 186 `3c33217` |
| tests/test_drift.py | test | 53 `v2.0.0` (behind); 49 Warden `9ecd112` (other (9ecd112)), 67 Warden `1234abc` (other (1234abc)) |
| tests/test_drift_extras.py | test | 17 `v2.3.0` (behind), 27 `v2.0.0` (behind), 27 `b13e5d2f9e0e4291725f82794b89117c3d840ac1` (behind), 52 `v2.0.0` (behind), 57 `v2.0.0` (behind), 64 `v1.9.0` (behind), 72 `v2.0.0` (behind), 146 `v2.0.0` (behind), 155 `v2.0.0` (behind), 182 `v1.9.0` (behind) |
| tests/test_evidence_gaps.py | test | 95 `v2.0.0` (behind) |
| tests/test_outcome.py | test | 56 `v1.9.0` (behind), 75 `v1.9.0` (behind) |
| tests/test_provenance.py | test | 238 `v1.0.0` (behind) |
| tests/test_readme_ledger.py | test | 112 `v2.0.0` (behind) |

Historical, never rewritten (113 lines in 1 files): `CHANGELOG.md`

### CCC

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:20 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:424 | test | cns-pin | `{PINNED_TAG}` | templated |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 139 `v2.3.0` (behind), 139 `41592fb` (behind), 183 `v4.4.0`, 258 `v4.3.0` (behind) |
| pyproject.toml | manifest | 18 `v4.3.0` (behind) |
| tests/test_cns_independence.py | test | 21 `v4.4.0` |

### CCCb

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:18 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:103 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 33 `v4.0.0` (behind), 33 `v4.1.0` (behind), 93 `v4.3.0` (behind) |
| docs/STATUS.md | doc | 11 `v3.0.0` (behind) |

### CNS

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| README.md:687 | doc | cns-pin | `v4.4.0` | current |
| README.md:694 | doc | cns-pin | `v4.4.0` | current |
| chains/spine_run.py:1769 | code | cns-pin | `v2.3.0` | intentional |
| chains/spine_run.py:3272 | code | cns-pin | `v2.3.0` | intentional |
| cns_composition/tests/test_evidence_bundle.py:38 | test | cns-pin | `{cns}` | templated |
| cns_composition/tests/test_spine_manifest.py:37 | test | cns-pin | `{cns}` | templated |
| cns_composition/tests/fixtures/spine_pyprojects/interconnected_alpha.toml:14 | test | cns-pin | `v2.3.0` | intentional |
| cns_composition/tests/fixtures/spine_pyprojects/interconnected_beta.toml:14 | test | cns-pin | `v2.3.0` | intentional |
| cns_composition/tests/fixtures/spine_pyprojects/interconnected_delta.toml:15 | test | cns-pin | `v2.3.0` | intentional |
| cns_composition/tests/fixtures/spine_pyprojects/interconnected_zeta.toml:12 | test | cns-pin | `v2.3.0` | intentional |
| contracts/install-stack.txt:13 | doc | cns-pin | `v4.4.0` | current |
| contracts/install-stack.txt:17 | doc | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| tests/test_readme_install.py:26 | test | cns-pin | `{CURRENT}` | templated |
| tests/test_readme_install.py:27 | test | cns-pin | `{CURRENT}` | templated |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 3 `3c33217`, 32 `v4.0.0` (behind), 718 `v1.5.1` (behind), 718 `v1.6.0` (behind), 718 `v1.7.0` (behind), 718 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 718 `v1.9.0` (behind), 718 `v2.0.0` (behind), 718 `v2.1.0` (behind), 718 `v2.2.0` (behind), 718 `v2.3.0` (behind), 718 `v2.4.0` (behind), 718 `v3.0.0` (behind), 718 `v4.0.0` (behind), 718 `v4.1.0` (behind), 718 `v4.2.0` (behind), 718 `v4.3.0` (behind), 869 `v0.1.0` (behind), 869 `v2.0.0` (behind), 869 `v2.1.0` (behind), 869 `v2.2.0` (behind), 869 `v2.3.0` (behind), 869 `v2.4.0` (behind), 869 `v3.0.0` (behind), 869 `v4.3.0` (behind), 869 `v4.4.0`, 969 `e638e08` (behind), 973 `v1.5.1` (behind), 973 `v1.6.0` (behind), 973 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 973 `v1.9.0` (behind), 988 `v2.0.0` (behind); 972 Warden `f31d41d` (other (f31d41d)) |
| chains/spine_run.py | code | 1761 `v2.3.0` (behind), 1763 `v2.3.0` (behind), 3286 `v2.3.0` (behind), 3288 `v2.3.0` (behind) |
| cns_composition/cns_versions.py | code | 6 `v1.9.0` (behind), 7 `v1.5.1` (behind), 7 `v1.6.0` (behind), 7 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 8 `v1.5.1` (behind), 8 `v1.9.0` (behind) |
| cns_composition/seat_pins.py | code | 7 Warden `df16da8` (other (df16da8)), 7 Warden `2cf0eec` (other (2cf0eec)), 21 Warden `df16da8` (other (df16da8)), 21 Warden `2cf0eec` (other (2cf0eec)) |
| cns_composition/spine_manifest.py | code | 156 `v2.3.0` (behind) |
| cns_composition/tests/test_cns_versions.py | test | 51 `v1.5.1` (behind), 112 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 112 `v1.9.0` (behind), 148 `v1.5.1` (behind), 148 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind) |
| cns_composition/tests/test_evidence_bundle.py | test | 17 `v2.3.0` (behind), 52 `v2.3.0` (behind), 86 `v2.3.0` (behind) |
| cns_composition/tests/test_install_rendering.py | test | 21 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 55 `v1.9.0` (behind), 334 `v1.9.0` (behind), 340 `v1.9.0` (behind) |
| cns_composition/tests/test_released_seats.py | test | 150 `v2.2.0` (behind), 151 `v2.1.0` (behind), 152 `v2.2.0` (behind) |
| cns_composition/tests/test_seat_pins.py | test | 41 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 43 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 216 `v1.9.0` (behind) |
| cns_composition/tests/test_spine_manifest.py | test | 24 `v2.3.0` (behind), 28 `v2.3.0` (behind), 67 `v2.3.0` (behind), 76 `v2.3.0` (behind), 119 `v2.2.0` (behind), 119 `v2.3.0` (behind), 189 `v2.3.0` (behind), 194 `v2.3.0` (behind), 200 `v2.3.0` (behind), 212 `v1.0.0` (behind), 212 `v2.0.0` (behind), 407 `v2.3.0` (behind) |
| contracts/install-stack.txt | doc | 11 `v4.4.0`, 11 `3c3321710eba7549bd13ee4c7e227399e4021722` |
| docs/CAMPAIGN_REPORT_2026-11-04.md | doc | 112 `v2.3.0` (behind), 133 `41592fb` (behind), 142 `v1.9.0` (behind), 145 `v2.3.0` (behind), 147 `v1.9.0` (behind), 147 `v2.3.0` (behind), 161 `v2.3.0` (behind), 175 `v1.9.0` (behind), 175 `v2.3.0` (behind) |
| docs/PRODUCTION_READINESS.md | doc | 87 `v1.0.0` (behind) |
| docs/RELEASED_SEATS.md | doc | 72 `v2.2.0` (behind), 72 `v2.3.0` (behind), 72 `41592fb` (behind), 118 `v2.1.0` (behind), 118 `v2.2.0` (behind), 119 `v2.1.0` (behind), 119 `v2.3.0` (behind), 120 `v2.1.0` (behind) |
| docs/ROADMAP.md | doc | 144 `9f8f3fed8c33d7bd299c715e1416bed9bcbd0a1c` (behind), 146 `4ffcaaacb48c12eaaf822949ce1c08a1ef6e91e0` (behind), 183 `v0.2.0` (behind) |
| docs/STATUS.md | doc | 3 `v2.3.0` (behind), 4 `v2.2.0` (behind), 4 `v2.3.0` (behind), 25 `v2.2.0` (behind), 81 `v2.2.0` (behind), 81 `ce6bd05578a7a3e3cafa0cfa1e9a2cca8a5f171f` (behind), 186 `v2.1.0` (behind), 285 `v2.0.0` (behind), 364 `v2.3.0` (behind), 364 `v2.4.0` (behind), 369 `v2.3.0` (behind), 369 `v2.4.0` (behind); 57 Warden `b57b81e` (other (b57b81e)), 93 Warden `62843b8` (other (62843b8)), 93 Warden `ad3d66f` (other (ad3d66f)), 94 Warden `836a748` (other (836a748)), 352 Warden `84cb89b` (other (84cb89b)), 352 Warden `b20c76c` (other (b20c76c)) |
| tests/test_release.py | test | 90 `v1.0.0` (behind), 90 `v1.9.0` (behind), 93 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 93 `v1.9.0` (behind), 103 `v2.0.0` (behind), 104 `v2.0.0` (behind), 107 `v2.0.0` (behind), 108 `v2.0.0` (behind), 114 `v1.9.0` (behind), 115 `v2.0.0` (behind), 116 `v2.0.0` (behind), 120 `v2.0.0` (behind), 125 `v2.0.0` (behind), 128 `v3.0.0` (behind), 130 `v3.0.0` (behind), 135 `v2.0.0` (behind), 138 `v2.0.0` (behind), 159 `v2.0.0` (behind), 166 `v2.0.0` (behind), 170 `v2.0.0` (behind), 172 `v2.0.0` (behind), 184 `v2.0.0` (behind), 189 `v2.0.0` (behind), 193 `v2.0.0` (behind), 195 `v2.0.0` (behind), 199 `v2.0.0` (behind) |
| tests/test_release_prose.py | test | 4 `v2.3.0` (behind) |
| tests/test_stack.py | test | 29 Warden `58bb3b66ecf4a91f668839f01ea5e0feae0ca739` (other (58bb3b6)), 34 Warden `58bb3b6` (other (58bb3b6)) |

Historical, never rewritten (162 lines in 21 files): `CHANGELOG.md`, `docs/decisions/2026-10-22-cns-2.0.0.md`, `docs/evidence/RACE_CNS_3.0.0_2026-11-11.md`, `docs/evidence/SELFHOSTING_2026-10-23.md`, `docs/evidence/SPINE_LOAD_TEST_2026-11-12_v1.md`, `docs/evidence/proof-2026-10-29/README.md`, `docs/evidence/proof-2026-11-11/README.md`, `docs/evidence/proof-2026-11-11/run_all.sh`, `docs/migrations/2.0.0.md`, `docs/migrations/README.md`, `docs/migrations/graph-cns-pin.patch`, `docs/migrations/gsa-815-cns-pin.patch`, `docs/migrations/sentinel_os-cns-pin.patch`, `docs/releases/v1.5.1.md`, `docs/releases/v2.0.0.md`, `docs/releases/v2.1.0.md`, `docs/releases/v2.2.0.md`, `docs/releases/v2.3.0.md`, `docs/releases/v2.4.0.md`, `docs/releases/v3.0.0-sweep-runbook.md`, `docs/releases/v3.0.0.md`

### Conservation_Kernel

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:21 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 17 `v4.0.0` (behind), 17 `v4.1.0` (behind), 17 `c84ef8c` (behind), 125 `v4.0.0` (behind), 125 `v4.2.0` (behind), 125 `v4.3.0` (behind), 125 `v4.4.0` |
| pyproject.toml | manifest | 19 `v4.4.0` |
| tests/test_cns_independence.py | test | 23 `v4.4.0` |

Historical, never rewritten (2 lines in 1 files): `CHANGELOG.md`

### DGK

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:16 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 203 `v4.1.0` (behind) |

### DIT

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:23 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 14 `v4.0.0` (behind), 14 `v4.1.0` (behind) |
| pyproject.toml | manifest | 21 `v4.3.0` (behind) |

### DRAFTER

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:31 | manifest | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| pyproject.toml:32 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 34 `v1.9.0` (behind), 34 `v2.0.0` (behind), 34 `v2.1.0` (behind), 34 `v2.2.0` (behind), 34 `v2.3.0` (behind), 34 `v3.0.0` (behind), 34 `v4.0.0` (behind), 34 `v4.1.0` (behind), 34 `v4.2.0` (behind), 34 `v4.3.0` (behind), 34 `v4.4.0`, 225 `v2.0.0` (behind), 241 `v2.3.0` (behind), 241 `v3.0.0` (behind) |
| .github/workflows/tests.yml | workflow | 101 Warden `6e1d02b` (current) |

Historical, never rewritten (105 lines in 1 files): `CHANGELOG.md`

### Enforcer

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| .github/workflows/tests.yml:45 | workflow | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 14 `v4.0.0` (behind), 14 `v4.1.0` (behind), 14 `v4.3.0` (behind), 14 `v4.4.0`, 19 `v4.0.0` (behind), 19 `v4.1.0` (behind) |
| docs/CNS_INTEGRATION.md | doc | 49 `v4.4.0`, 49 `3c3321710eba7549bd13ee4c7e227399e4021722` |

### experimental

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| requirements-cns.txt:2 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:21 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 45 `v4.0.0` (behind), 45 `v4.3.0` (behind), 45 `v4.4.0`, 112 `v4.3.0` (behind) |

### fortress-kernel

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:33 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 13 `v4.3.0` (behind) |
| pyproject.toml | manifest | 30 `v4.4.0` |
| test_fortress_cns_independence.py | test | 22 `v4.4.0` |

### GEMS

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:26 | manifest | cns-pin | `v4.4.0` | current |
| .github/workflows/tests.yml:34 | workflow | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 41 `v4.0.0` (behind), 41 `v4.1.0` (behind), 81 `v4.4.0` |
| pyproject.toml | manifest | 24 `v4.4.0` |
| .github/workflows/tests.yml | workflow | 29 `v4.4.0` |
| tests/test_cns_independence.py | test | 28 `v4.4.0` |

### ghost_tools

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| README.md:77 | doc | cns-pin | `v4.4.0` | current |
| pyproject.toml:53 | manifest | cns-pin | `v4.4.0` | current |
| .github/workflows/tests.yml:46 | workflow | cns-pin | `v4.4.0` | current |
| Tests/test_cns_independence.py:22 | test | cns-pin | `v4.4.0` | current |
| Tests/test_install_hints.py:7 | test | cns-pin | `v4.4.0` | current |
| Tests/test_install_hints.py:89 | test | cns-pin | `v4.4.0` | current |
| ghost_buster/cns_adapter.py:167 | code | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 50 `v1.6.0` (behind), 79 `v1.6.0` (behind), 114 `v1.9.0` (behind), 114 `v2.0.0` (behind), 114 `v2.1.0` (behind), 114 `v2.2.0` (behind), 114 `v2.3.0` (behind), 114 `v4.4.0`, 114 `3c3321710eba7549bd13ee4c7e227399e4021722`, 191 `v1.6.0` (behind), 192 `e638e084467354e1d1bd37fa172686c1ae9230be` (behind), 192 `v1.9.0` (behind); 224 Warden `5a9154d3c76670f5bf1f46d845acadfed46d7bc8` (other (5a9154d)) |
| Tests/test_install_hints.py | test | 3 `v1.6.0` (behind) |
| Tests/test_stack_census.py | test | 66 `3b465db` (behind) |
| Tests/test_workflow_pins.py | test | 8 `v4.4.0`, 98 `v4.4.0`, 101 `v4.4.0` |
| ghost_buster/cns_adapter.py | code | 164 `v1.6.0` (behind) |

Historical, never rewritten (37 lines in 2 files): `CHANGELOG.md`, `docs/archive/CENSUS.md`

### Governance_Gateway

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:19 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| DOCUMENTATION_CROSSWALK.md | doc | 53 `v2.3.0` (behind), 66 `v4.0.0` (behind) |
| EXECUTION_REPORT.md | doc | 48 `v1.5.1` (behind), 48 `v2.3.0` (behind), 72 `v2.3.0` (behind), 95 `v2.3.0` (behind), 107 `v2.3.0` (behind) |
| README.md | doc | 236 `v4.4.0`, 238 `v3.0.0` (behind), 238 `v4.0.0` (behind), 238 `v4.1.0` (behind), 238 `v4.2.0` (behind), 238 `v4.3.0` (behind), 262 `v4.0.0` (behind), 267 `v4.0.0` (behind), 267 `v4.1.0` (behind), 269 `v4.4.0` |
| pyproject.toml | manifest | 17 `v4.4.0` |
| tests/test_cns_independence.py | test | 25 `v4.4.0` |

### GSA

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| requirements-cns.txt:2 | manifest | cns-pin | `v4.4.0` | current |
| test_cns_independence.py:20 | test | cns-pin | `v4.4.0` | current |

### GSA-815

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| README.md:61 | doc | cns-pin | `v4.4.0` | current |
| requirements.txt:25 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| DEPENDENCIES.md | doc | 29 `v4.4.0`, 31 `v4.1.0` (behind), 31 `v4.3.0` (behind), 34 `v2.3.0` (behind) |
| README.md | doc | 72 `v2.3.0` (behind), 72 `v4.0.0` (behind), 94 `v4.4.0` |
| requirements.txt | manifest | 22 `v4.4.0` |

Historical, never rewritten (2 lines in 1 files): `docs/CHANGELOG.md`

### HERALD

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:21 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 80 `v4.4.0`, 107 `v4.1.0` (behind), 108 `v4.0.0` (behind), 108 `v4.1.0` (behind), 113 `v4.1.0` (behind), 113 `v4.2.0` (behind), 113 `v4.3.0` (behind), 113 `v4.4.0` |
| pyproject.toml | manifest | 19 `v4.4.0` |

### interconnected_alpha

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:14 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:110 | test | cns-pin | `v4.4.0` | current |

### interconnected_beta

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:14 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:24 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 15 `v0.1.0` (behind), 15 `v4.2.0` (behind) |

### interconnected_delta

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:16 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:24 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 15 `v0.1.0` (behind), 15 `v4.2.0` (behind) |

### interconnected_zeta

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:12 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:115 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 15 `v0.1.0` (behind) |

### JUDGE

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:29 | manifest | cns-pin | `v4.4.0` | current |
| pyproject.toml:45 | manifest | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| .github/workflows/tests.yml:51 | workflow | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| tests/test_readme_ledger.py:89 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 147 `v1.9.0` (behind), 147 `v2.0.0` (behind), 151 `v2.1.0` (behind), 151 `v2.2.0` (behind), 153 `v2.2.0` (behind), 153 `v2.3.0` (behind), 155 `v2.3.0` (behind), 155 `v3.0.0` (behind), 320 `v2.0.0` (behind), 320 `v4.4.0`, 353 `v4.2.0` (behind), 380 `v4.1.0` (behind), 380 `v4.2.0` (behind), 386 `v4.1.0` (behind), 398 `v2.0.0` (behind), 398 `v2.2.0` (behind); 29 Warden `40209eb` (other (40209eb)), 320 Warden `e5eccc0` (other (e5eccc0)), 338 Warden `a064cc1` (other (a064cc1)), 380 Warden `0875be4` (other (0875be4)) |
| judge/seat.py | code | 463 `v4.2.0` (behind) |
| tests/conftest.py | test | 98 `v4.2.0` (behind) |
| tests/test_circuit_run.py | test | 35 `v4.3.0` (behind) |
| tests/test_names_from_real_warden.py | test | 1 Warden `6e1d02b` (current) |
| tests/test_owner_rulings.py | test | 220 `v2.2.0` (behind) |
| tests/test_readme_ledger.py | test | 88 `v2.0.0` (behind) |

Historical, never rewritten (113 lines in 1 files): `CHANGELOG.md`

### Link

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:17 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 217 `v4.4.0`, 234 `v4.4.0`, 234 `3c33217` |

### OBSERVE

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| cns_connector.py:80 | code | cns-pin | `v4.4.0` | current |
| requirements-cns.txt:2 | manifest | cns-pin | `v4.4.0` | current |
| test_cns_pin.py:10 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 16 `v4.4.0` |

### observe-perceive

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:60 | manifest | cns-pin | `v4.4.0` | current |
| requirements-demo.txt:27 | manifest | cns-pin | `v4.4.0` | current |
| test_cns_governed_decision.py:175 | test | cns-pin | `{CNS_PIN}` | templated |
| test_cns_governed_decision_demo.py:230 | test | cns-pin | `{CNS_PIN}` | templated |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 185 `v2.2.0` (behind), 185 `v4.3.0` (behind) |
| production_profile.py | code | 56 `v4.0.0` (behind), 56 `v4.4.0` |
| pyproject.toml | manifest | 57 `v4.4.0`, 57 `3c33217`, 58 `ce6bd05` (behind) |
| requirements-demo.txt | manifest | 14 `v4.4.0`, 14 `3c33217`, 25 `v2.3.0` (behind) |
| root_admission.py | code | 92 `v4.3.0` (behind) |
| test_cns_governed_decision.py | test | 49 `v4.4.0` |
| test_cns_governed_decision_demo.py | test | 47 `v4.4.0` |
| docs/CNS_GOVERNED_DECISION_DEMO.md | doc | 9 `v4.0.0` (behind), 27 `v0.1.0` (behind), 27 `v4.0.0` (behind) |
| docs/race/DEPENDENCY_COMPATIBILITY_REPORT.md | doc | 1 `v2.3.0` (behind), 3 `v2.3.0` (behind), 11 `v0.1.0` (behind), 11 `v2.2.0` (behind), 11 `v2.3.0` (behind), 31 `v2.3.0` (behind), 31 `41592fb` (behind), 36 `v2.3.0` (behind), 41 `v2.3.0` (behind) |
| docs/race/GOVERNED_EXECUTION_PROFILE.md | doc | 17 `v2.3.0` (behind), 17 `v4.0.0` (behind), 17 `v4.3.0` (behind) |

Historical, never rewritten (3 lines in 1 files): `CHANGELOG.md`

### PERCEIVE

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:17 | manifest | cns-pin | `v4.4.0` | current |

### RACE

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| prompt_archive/campaigns/HERALD/PHASE_0/HERALD-P0-002-v1/PROMPT.md | doc | 349 `v2.2.0` (behind), 349 `v2.3.0` (behind) |

### sentinel_os

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| sentinel_os/requirements.txt:37 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 28 `v4.1.0` (behind), 37 `v2.3.0` (behind), 37 `v4.3.0` (behind), 100 `v4.3.0` (behind) |
| docs/GLOSSARY_v1.md | doc | 78 `v4.1.0` (behind) |
| sentinel_os/twin_verification_report_v2.md | doc | 6 `v4.0.0` (behind) |

### STACK-Kernel

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| docs/cns-kernel-integration.md | doc | 17 `v2.3.0` (behind), 17 `41592fb7b6735abe140f745353c09ba3eed8e7a2` (behind) |

### SWIZZLE

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| README.md:70 | doc | cns-pin | `v4.4.0` | current |
| pyproject.toml:52 | manifest | cns-pin | `v4.4.0` | current |
| .github/workflows/tests.yml:102 | workflow | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| .github/workflows/tests.yml:190 | workflow | warden-pin | `(none)` | intentional |
| Tests/test_cns_independence.py:25 | test | cns-pin | `v4.4.0` | current |
| Tests/test_docs_install_hints.py:41 | test | cns-pin | `v4.4.0` | current |
| Tests/test_docs_install_hints.py:54 | test | cns-pin | `v4.4.0` | current |
| Tests/test_docs_install_hints.py:61 | test | cns-pin | `v4.4.0` | current |
| swizzle/cns_adapter.py:151 | code | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 69 `v4.4.0`, 75 `v1.9.0` (behind), 75 `v2.0.0` (behind), 123 `v1.0.0` (behind), 123 `v4.4.0`, 123 `3c3321710eba7549bd13ee4c7e227399e4021722`, 199 `v2.0.0` (behind), 199 `v2.1.0` (behind), 199 `v2.2.0` (behind); 158 Warden `36fc4dc` (other (36fc4dc)), 212 Warden `3f35dad` (other (3f35dad)) |
| pyproject.toml | manifest | 51 `3c3321710eba7549bd13ee4c7e227399e4021722` |
| .github/workflows/tests.yml | workflow | 35 `v4.4.0`, 103 `v1.0.0` (behind); 103 Warden `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` (current) |
| docs/IMPLEMENTATION_STATUS.md | doc | 15 `v1.0.0` (behind), 15 `v4.4.0`; 15 Warden `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` (current), 15 Warden `99f0e3c` (other (99f0e3c)), 15 Warden `4da9641` (other (4da9641)), 15 Warden `26d8128` (other (26d8128)), 22 Warden `1636e1a21f124eedbf6e158db95dc75344f4308d` (other (1636e1a)) |

Historical, never rewritten (30 lines in 1 files): `CHANGELOG.md`

### TIE

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:18 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:101 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| BUILD_STATUS.md | doc | 21 `v4.1.0` (behind), 25 `v4.1.0` (behind), 25 `v4.2.0` (behind), 25 `v4.3.0` (behind), 25 `v4.4.0` |
| README.md | doc | 51 `v4.0.0` (behind), 51 `v4.1.0` (behind), 52 `v4.2.0` (behind), 52 `v4.3.0` (behind), 52 `v4.4.0` |

### Triad-42

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:20 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:111 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 31 `v4.0.0` (behind), 31 `v4.1.0` (behind) |

### UAI-2

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| README_ENGINEERING.md:411 | doc | cns-pin | `v4.4.0` | current |
| UAI_CNS_INTEGRATION_BOUNDARY.md:49 | doc | cns-pin | `v4.4.0` | current |
| pyproject.toml:15 | manifest | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| CLAIM_EVIDENCE_CROSSWALK.md | doc | 84 `v4.0.0` (behind) |
| README.md | doc | 28 `v4.4.0` |
| README_ENGINEERING.md | doc | 485 `v4.0.0` (behind) |
| UAI_CNS_INTEGRATION_BOUNDARY.md | doc | 6 `v4.0.0` (behind), 6 `eabe6c7` (behind), 50 `v4.0.0` (behind), 50 `3c3321710eba7549bd13ee4c7e227399e4021722`, 50 `eabe6c72d71557b6327b80b42b0afab572acce80` (behind) |
| pyproject.toml | manifest | 13 `v4.0.0` (behind) |
| docs/AUDIT_2026-11-17.md | doc | 18 `v4.0.0` (behind), 18 `eabe6c72d71557b6327b80b42b0afab572acce80` (behind) |
| docs/QUICKSTART.md | doc | 20 `v4.4.0` |
| docs/RELEASE_READINESS.md | doc | 37 `v0.1.0` (behind), 37 `v4.0.0` (behind), 37 `v4.4.0`, 38 `v2.3.0` (behind) |

### URE

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:39 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_cns_independence.py:96 | test | cns-pin | `v` | templated |

### WARDEN

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:29 | manifest | cns-pin | `v4.4.0` | current |
| tests/test_docs.py:186 | test | cns-pin | `v4.4.0` | current |
| tests/test_docs.py:187 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 38 `v1.0.0` (behind), 38 `v4.0.0` (behind), 38 `v4.1.0` (behind), 80 `v4.4.0`, 104 `v4.4.0` |
| STACK.md | doc | 49 `v4.4.0`, 79 `v4.4.0`, 81 `v2.3.0` (behind), 81 `v4.4.0`; 81 Warden `f16c2ec` (other (f16c2ec)), 81 Warden `b20c76c` (other (b20c76c)) |
| pyproject.toml | manifest | 27 `3c3321710eba7549bd13ee4c7e227399e4021722` |
| .github/workflows/tests.yml | workflow | 24 `v4.4.0`, 25 `v4.4.0`, 27 `v4.4.0`, 27 `3c33217` |
| docs/LIFECYCLE.md | doc | 435 `v4.3.0` (behind) |
| docs/LIMITS.md | doc | 22 `v2.0.0` (behind), 22 `v2.1.0` (behind), 22 `v4.4.0`, 76 `v4.4.0` |
| docs/STABILITY_v1.md | doc | 36 `v2.0.0` (behind) |
| docs/VERIFICATION.md | doc | 23 `v2.3.0` (behind), 23 `v4.4.0`; 23 Warden `03eca66` (other (03eca66)) |
| docs/WHAT_WORKS.md | doc | 66 `v2.0.0` (behind), 66 `v2.1.0` (behind) |
| tests/test_ghost_severity.py | test | 32 `v2.0.0` (behind) |

Historical, never rewritten (67 lines in 2 files): `CHANGELOG.md`, `docs/HISTORY.md`

### WATCHER_MCU

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:28 | manifest | cns-pin | `v4.4.0` | current |
| .github/workflows/tests.yml:41 | workflow | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| .github/workflows/tests.yml:66 | workflow | warden-pin | `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` | current |
| tests/test_pins.py:29 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 52 `670246fe5006ae15757f90e48350f57b53c56414` (behind), 55 `v3.0.0` (behind), 55 `v4.0.0` (behind), 55 `v4.1.0` (behind), 55 `v4.2.0` (behind), 55 `eabe6c7` (behind), 60 `v1.0.0` (behind), 60 `v4.2.0` (behind), 60 `670246f` (behind), 501 `v1.6.0` (behind); 45 Warden `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` (current), 60 Warden `0339c09` (other (0339c09)), 60 Warden `26d8128` (other (26d8128)), 60 Warden `a0a8e36` (other (a0a8e36)), 179 Warden `b46aea9` (other (b46aea9)), 179 Warden `26d8128` (other (26d8128)), 329 Warden `84cb89b` (other (84cb89b)) |
| STACK.md | doc | 30 `v4.4.0`, 31 `3c3321710eba7549bd13ee4c7e227399e4021722`, 33 `v4.4.0`, 33 `3c33217`; 32 Warden `6e1d02b9544c0fa96b41612f7edb9e9a4cc2b576` (current) |
| pyproject.toml | manifest | 26 `v4.4.0` |
| tests/test_pins.py | test | 12 `v4.4.0`, 26 `v4.4.0` |

Historical, never rewritten (67 lines in 1 files): `CHANGELOG.md`

### ZTS

Pins (these move in an upgrade):

| Where | Class | Kind | Value | Status |
|---|---|---|---|---|
| pyproject.toml:30 | manifest | cns-pin | `v4.4.0` | current |
| pyproject.toml:41 | manifest | cns-pin | `v4.4.0` | current |
| .github/workflows/tests.yml:147 | workflow | cns-pin | `v3.0.0` | intentional |
| tests/test_cns_independence.py:98 | test | cns-pin | `v4.4.0` | current |

Prose, comments and asserted text that claim a pin, install or dependency. Read each: some are history ("it was v4.2.0 until"), some are a stale claim.

| File | Class | Lines (the release each names) |
|---|---|---|
| README.md | doc | 193 `v4.4.0`, 193 `3c33217`, 516 `v0.1.0` (behind), 516 `v3.0.0` (behind), 516 `v4.0.0` (behind), 516 `v4.1.0` (behind) |
| pyproject.toml | manifest | 32 `v0.1.0` (behind) |
| .github/workflows/tests.yml | workflow | 130 `v3.0.0` (behind), 130 `v4.4.0`, 131 `v2.3.0` (behind), 143 `v3.0.0` (behind) |
| docs/PRODUCTION_READINESS.md | doc | 73 `v0.1.0` (behind) |
| docs/RELEASE_BOUNDARY.md | doc | 304 `41592fb7b6735abe140f745353c09ba3eed8e7a2` (behind), 306 `v2.3.0` (behind), 306 `v4.4.0`, 307 `v1.5.1` (behind) |
| src/zts/cns/adapter.py | code | 12 `v2.3.0` (behind), 12 `41592fb7b6735abe140f745353c09ba3eed8e7a2` (behind), 14 `v4.4.0` |
| tests/test_cns_version_rule.py | test | 4 `v1.5.1` (behind), 4 `v2.3.0` (behind) |

Historical, never rewritten (17 lines in 1 files): `CHANGELOG.md`

<!-- pin_sites:end -->
