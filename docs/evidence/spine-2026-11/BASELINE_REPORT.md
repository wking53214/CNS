# Baseline evidence report: CNS and the four interconnected repositories

Read-only. No repository was changed. No scores. Evidence labels: EXECUTED (I ran it), INSPECTED (read from a remote or a file), INFERRED, UNKNOWN. Taken 2026-11-14 (UTC).

## 1. Identity (EXECUTED: `git ls-remote`, shallow and exact clones)

| Repository | main HEAD | tag `spine-2026-11-14` | Version |
|---|---|---|---|
| interconnected_alpha | f0ec393be453a80acb75d598e48f5f01e20b0e31 | annotated, peels to f0ec393 | 0.2.0 |
| interconnected_zeta | cc200d76f518e5a48e8d39c5d47fc9673285233e | annotated, peels to cc200d7 | see pyproject |
| interconnected_beta | db8a278cf7db530966306970f957ce6a71a247b6 | annotated, peels to db8a278 | see pyproject |
| interconnected_delta | 736b91122104bce2e4b4c69d820252b203664cf6 | annotated, peels to 736b911 | see pyproject |
| CNS | c1722411800d8ae6ffd59a9db49b28c8861f5f7b (moved after the a2cfcf8 I validated: #160 to #162 by another session) | none for the label; release tag v4.0.0 = eabe6c7 | 4.0.0 |

Manifest on CNS main names exactly the four commits above (INSPECTED and EXECUTED by `spine_manifest --stack`).

## 2. Dependency pins (INSPECTED, pyproject.toml)
alpha, beta and delta pin zeta cc200d7; delta pins beta db8a278; all `cns` extras pin tag v4.0.0. The manifest check requires these to match the manifest (EXECUTED, exit 0 on clean detached checkouts).

## 3. Test results at the exact commits (EXECUTED, clean trees before and after, no bytecode, no cache)

| Repository | Python 3.13.18, CNS on path | Python 3.10.20, CNS on path | Without CNS (3.13 / 3.10) |
|---|---|---|---|
| alpha | 320 passed | 320 passed | 216 passed, 3 skipped (both) |
| zeta | 225 passed | 225 passed | 117 passed, 2 skipped (both) |
| beta | 260 passed | 260 passed | 173 passed, 2 skipped (both) |
| delta | 661 passed | 661 passed | 363 passed, 12 skipped (both) |
| CNS (c172241, pinned quartet) | 2198 passed | 2198 passed | not run |

CNS runner: 188 of 188 scenarios on both Pythons (43 checks that hold, 131 attacks, 14 recorded gaps). ruff clean and `release --check` holds (EXECUTED). The skips without CNS are tests that need CNS installed; with it, none skip. `testpaths = ["tests"]` in each quartet repo (INSPECTED); test discovery for the quartet is therefore one directory each.

## 4. CI on main (INSPECTED via GitHub Actions)
- alpha, zeta, beta, delta: the latest `CI` run on each main commit above concluded success.
- CNS c172241: `ci` success, `stack` success, **`links` failure** (job `links`, step "Every claim in the ledger holds"; later steps skipped). The `kernel-digest` job passed. I did not read why; it concerns the ledger of repositories, not the quartet, and was introduced by work I did not do.
- CNS had earlier CI experiments on the action versions (commits "CI bisect", "EXPERIMENT") that were undone; I did not review them.

## 5. What is demonstrated, with where (EXECUTED unless noted)
- Pack contract: registry keeps validated identity, parameters and Keys; rebuilds returned KeySets; observations revalidated at the pack boundary; thresholds read-only and taken from registered parameters. Held by 32 tests that failed on the reviewed code; deleting each of 19 guards in a scratch copy fails a test (one control survived by design).
- Spine rows: 5 more `domain:` rows each fail when one Alpha guard is deleted (exactly that row, 187 others pass).
- Zeta thread safety: 10 tests with real threads and a widened window; 4 failed before the fix. Per process only.
- Delta freshness: an older package verifies against its own checkpoint and is refused against the newest checkpoint held outside (3 tests).
- Pediatric outputs unchanged by the move: golden digest over 20,160 readings, the same on the pre-move commit and HEAD (reproduced independently by the reviewer).
- One independent adversarial review (Opus, high effort): 79 attempts, 3 High and 5 Medium fixed; Lows recorded, not fixed.

## 6. Not demonstrated (UNKNOWN or open)
- STACK-Kernel: not examined by me.
- Install from a built or published package (only source checkouts and `--target` installs were used); a second machine or independent environment.
- A pack written by someone other than me; a red-team by an evaluator who did not write the fixes.
- Load or soak tests; interruption of a run at each stage; multi-process or multi-host behaviour.
- The 14 spine gaps are recorded as facts, not closed: authorship, hand-built receipts, keyless content fingerprint, cited closed lock, legacy lock result, KeySet swap without recomputation, sink's own store, rewritten ledger with a fresh checkpoint when none is held outside, truncated or rewritten export when no checkpoint is held outside, a trusted-key holder forging a receipt, an older signed checkpoint, a rolled-back ledger with an older signed package, and a pack identity that is the producer's own claim.
- Producer-claimed identity (pack and origin) is not authenticated anywhere.
- Review Lows not fixed: relations between parameters, a pack omitting declared Keys, `VitalsObservation` accepting a `bool`.
- Statements in the pasted plan that I did not verify: Ecology's retired status, a "2,193 test" figure (my CNS count is 2198 at c172241), STACK-Kernel's current state, any score.

## 7. Open items in the record
- CNS `links` workflow red on main (not mine, unexplained).
- CNS #159 (bot re-pin) was open when last checked; merged or not since is not known to me.
- Optional work on hold: key custody docs, sentinel_os versus Delta anchor paragraph, shared threshold declarations plan, a Release text for CNS v4.0.0.
