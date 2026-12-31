# Changelog

Every release of CNS. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The version is
written in `pyproject.toml` and `cns/__init__.py`, and `python -m cns_composition.release --check` (run by
`tests/test_release.py`) holds those, this file's newest entry, the README's tag list and pin examples,
`contracts/cns-releases.json` and `contracts/install-stack.txt` to one another. "Current" is the newest tagged
release and "floor" the lowest a consumer may pin; both are defined in `cns_composition/release.py`.

Tagging is the owner's decision. An entry whose heading says "not yet tagged" describes this tree; after the tag
exists, `python -m cns_composition.release --record vX.Y.Z` adds its row to the table and moves `current`.

The entry is changed to "tagged" in a commit after the tag, so the copy of this file inside `v2.0.0`, `v2.1.0`, `v2.2.0` and
`v2.3.0` still says "not yet tagged". A tag is never moved to fix that, because a pin to it would then install
different code. This file on `main` says what is true now, and so does the GitHub Release of each tag that has
one; the text for every tag is kept in `docs/releases/`. A heading's date is the day the tag was made; where the tagged commit is older, the
entry says so.

## [5.0.0] - 2026-12-30, tagged

Breaking. The checks a caller had to ask for are what it gets, and the weaker mode has to be chosen by name. It also contains steps 1 to 3 of the same work under [Unreleased]. The shapes in `cns/` are unchanged except `__version__`. What each consumer does: `docs/migrations/5.0.0.md`.

### Breaking

- Step 4 (strict binding by default): `SuperGate(strict_binding=)` and `DecisionGuard(require_strict_binding=)` default to True and take only True or False. Every seat needs a `binding_of` reader or the roster is refused, naming the seats; a missing required seat is still the refusal reported first. `build_receipt` refuses a decision whose roster was built with `strict_binding=False`, so a receipt means every verdict was checked against its own candidate. `chains/full_chain.py` and `chains/ecology_answer.py` gained their readers, made from the digest functions the repositories export; `chains/evidence_spine.py` already had them.
- Step 5 (the CCC door needs a key): `attestation_key` has no default on `CccRecordGate`, `admit`, `GuardedCccRecordGate`, `guarded_admit`, `admit_candidates`, `admit_with_receipts`, `recheck` and `use`. `ACCEPT_UNVERIFIED_RECORD_KEEPER`, a value of its own type, takes the record keeper's word on purpose; None and unset settings are a ValueError. `AdmissionReceipt.attested` says which it was.
- Step 6 (the retired composers): `LibraryComposer()` and `Composer()` raise a RuntimeError that names `SuperGate`, unless the caller passes `legacy=True`. Both modules stay importable.
- Step 7 (one receipt per decision): `build_receipt` refuses a second receipt for a decision. The decision is marked under a lock just before the signer is asked, so a refusal before that does not use it and a signer that fails does. Step 9 makes this one use in all.
- Step 9 (one use per decision, the owner's decision of 2026-12-30): a receipt and a `DecisionGuard` share one list of used decisions, so a decision opens one guard or gets one receipt, never both. An action that needs both needs two decisions. The list is the issuing process's own, as before.

### Added

- Step 1 (decision rules): `strict_problems` and `strict_root` take `decision_rule` and `require_decision_rule` (both off by default). With the verifier's own rules, a Decision must carry its rule's verdict and cite exactly its rule's locks, and each lock must be recorded open or closed as the rule requires. This closes recorded gap C1 for a verifier that holds the rules. Six `rules:` scenarios (209 in all) and `cns_composition/tests/test_spine_trace_rules.py`.

### Changed

- Step 1 (spine re-pin): `contracts/spine-manifest.json` moves only `interconnected_alpha`, from ad5bd37 to 8705bbb (the pediatric pack declares every limit it applies; its detections are unchanged). Zeta, beta and delta stay where they were.

### Pre-existing tests edited, by step

- Step 4, a reader for every seat, or the opt-out by name, and no assertion changed: `test_super_gate`, `test_decision_guard`, `test_decision_receipt`, `test_gate_types`, `test_roster_enforcement`, `test_decision_evidence_binding`, `test_chain_fail_closed`. In `test_roster_enforcement` the lenient gate of the recorded roster gap now binds the candidate it was handed, so the gap is still shown under the new default.
- Step 5, the opt-out by name, and no assertion changed: `test_ccc_admission`, `test_ccc_admission_source`, `test_ccc_admission_stamp`, `test_guarded_admission`, `test_guarded_admission_source`, `test_triad_admission`, `test_admission_receipts`, `test_admission_receipts_source`.
- Step 6, the switch: `test_composer_refuses`, `test_ghost_status_agreement`, `test_library_composition`, `test_swizzle_verdict_agreement`, `test_adapters_runner`. In `test_library_composer_retired`, "building one warns" became "building one is refused", with the warning kept under the switch.
- Step 7: in `test_decision_receipt`, the test that every receipt has its own nonce takes each receipt from a fresh decision.
- Step 9: none that predates this release.
- Step 8 (version and docs): `tests/public_shape.json` records the new version and nothing else.
- Step 1 (decision rules): in `test_composition_public_shape`, the snapshot of the strict check lists the two new keyword parameters, and nothing else in it changed.

### Checked

- The chains `full_chain.py`, `evidence_spine.py` and `uai_to_ccc.py` were run against the sibling repositories before and after step 4 with identical output. `ecology_answer.py` was run only in part (its DIT roster), because Ecology_reborn is private; the `chains` workflow runs it whole. `spine_run.py` uses none of the changed calls and was not run here.

## [4.5.1] - 2026-12-20

Decision receipts and the pin tools. Tagged `v4.5.1` at `37e336a` on 2026-12-20; the tagged commit, the merge of #222, is from 2026-12-18. It contains the entries under [Unreleased].

- Step 1 (version): 4.5.1. The tag `v4.5.0` was created on 2026-12-17 at `fc4ef86`, a tree that declares 4.4.0, so `python -m cns_composition.release --record v4.5.0` refuses it ("a tag's text is v plus the version it points at"; EXECUTED 2026-12-17). By the owner's decision of 2026-12-17 that tag stays where it is and is not a release: it has no row in `contracts/cns-releases.json` and nothing should pin it. 4.5.1 is the release after 4.4.0. No shape changed: `cns/` differs from `v4.4.0` only in `__version__`. Test data edited for this step: the `version` line of `tests/public_shape.json`.

## [4.4.0] - 2026-11-30

The claim test: the evidence can carry the result of a test the claimant named. Tagged `v4.4.0` at `3c33217`. It contains 4.3.0 (tagged `v4.3.0`) and the entries under [Unreleased].

- Step 1 (evidence claim test): `cns.seat.Evidence.claim_test: Optional[Mapping[str, object]] = None`, keyword-only, the result of a claim test the governor ran before the change and on the final tree (`{"sha256", "before", "after"}`, each result `{ran, passed, failed, errors, skipped, xfailed, exit_code, reason}`). Shape only; how to judge it belongs to the judge. Reason: the CIRCUIT benchmark of 2026-11-29 found that nothing in the evidence says whether a change does what it claims. `tests/public_shape.json` regenerated (one added field, a minor change); new `tests/test_evidence_claim_test.py`; no test edited.
- Step 2 (version): 4.4.0, because 4.3.0 on `main` is already the inspection-result release without `Evidence.claim_test` (found by the independent review of the upgrade, CIRCUIT-benchmark runs/REVIEW-upgrade.md, B1). The claim test shape gains `xpassed` (a count, optional; a judge reads a missing one as 0).

## [4.3.0] - 2026-11-29

The inspection result: the row an inspector hands back, and what is done with one. Tagged `v4.3.0` at `3f033c3`. The entries under [Unreleased] below are in this release too and have not been moved here.

- Step 1 (acceptance tests, written first): `tests/test_inspection_shape.py` and `cns_composition/tests/test_inspection_result.py`, committed before any code and failing on that commit.
- Step 2 (roadmap 2.1, the inspection-result contract): `cns.inspection` adds `InspectionResult`, `InspectionFinding`, `InspectionStage` (`before_cleaning`, `final_text`) and `InspectionState` (`not_inspected`, `inspected`), a new module, so the minor version moves. The row is findings only: no verdict, signature or authority field, no behaviour beyond `problems`, and every field but `schema` is required, so nothing is clean by omission. `cns_composition/inspection_result.py` makes the fingerprint of the exact text (`text_ref`), reads and writes the wire form (`from_dict`, `loads`, `to_dict`), fingerprints a result (`fingerprint`), and says whether a result is about a given text (`verifies`), whether the inspector looked and found nothing (`found_nothing`) and whether it can count toward release (`release_eligible`: this text, final stage, inspected; not a pass). A missing, null, unknown, mistyped or out-of-range field is refused with a ValueError and never read as clean; JSON that names a key twice is refused; a bare digest is refused so one result has one wire form; text a digest cannot describe (a lone surrogate) is refused where it is read, so no result can verify and yet never be bindable. `contracts/inspection-vectors.json` is the answer key (9 vectors, 24 refusals, each naming what it must be refused for); the tests reproduce every fingerprint with a renderer written from `contracts/DIGEST.md` that loads no CNS code. Design decisions are the owner's (roadmap 2.1 a to d): findings only; each result carries a stage and only final text can count toward release; no signature in CNS, because roadmap 2.2 binds the result fingerprint into the release request that Enforcer verifies; released as 4.3.0. `tests/public_shape.json` gains the new module and nothing else moves. `consumers.REQUIRED` is unchanged: no repository imports the module yet, and ZTS gets its row in 2.2. Pre-existing tests edited: none. `test_rows_do_not_mutate_themselves` passes unchanged. The version moves to 4.3.0 in `pyproject.toml` and `cns/__init__.py` and the README names the module; `contracts/cns-releases.json` and `contracts/install-stack.txt` still name v4.2.0, the newest tag, because tagging is the owner's decision.

## [Unreleased]

- The README says the root comparison and the held-document comparison are not yet in the Spine library, so a system built from Spine does not get them unless it adds them. Documentation only; pre-existing tests edited: none.
- The README says what must exist before the held-document comparison runs for real: a release by a named person, recording who and why. Nothing provides one yet. Documentation only; pre-existing tests edited: none.
- The held-document comparison holds what it cannot compare. Under a shared reference a document now passes only when its money can all be read and matches: an amount written "USD 4,120.00", "4,120.00 dollars", "EUR 4,120.00" or "$412 thousand" was passing, and so was a reference in small letters. `Statement.unread` carries it, and the spine reads references from a capitalised copy of the text. More documents are held for a person as a result. Still passing, and recorded as a GAP: a reference written "INV 2207" or "#2207". Pre-existing tests edited: in `cns_composition/tests/test_held_records.py`, a record with no values under a held reference is now held rather than passed; in `tests/test_chains.py`, the GAP count (4 to 5) and SEAM HOLDS count (54 to 56).
- A document that clashes with one already held is held for a person: `cns_composition.held_records.ConsistentWithHeld` compares reference numbers, amounts and a whitespace-collapsed text digest with the held records, and the evidence spine requires it as `CNS:consistent_with_held`. Before, one invoice number at ten times the amount was approved, and an exact copy under a new name counted twice. Limits: a reworded or rescanned copy has another digest; a document with no reference number cannot clash on amounts; a partial payment naming another amount is held too; two documents judged before either is kept do not see each other (a recorded GAP); and every held record is read again at each decision. Pre-existing tests edited: the GAP count (3 to 4) and SEAM HOLDS count (51 to 54) in `tests/test_chains.py`.
- The door has to name the root the kernel judged: `SuperGate(also_agree=)` adds a further comparison as its own `CNS:<name>` seat, and the evidence spine requires `CNS:same_root`. Before, a door naming a kernel root that does not exist, or another root built from the same text, was allowed and only the evidence trace noticed. A roster without `also_agree` is unchanged. Pre-existing tests edited: the `SuperGate` parameter pin (one entry), and in `tests/test_chains.py` the SEAM HOLDS count (50 to 51) and the two policy-table pins (the new built-in seat is left out of the tables, like `same_subject`).
- Step 1 (record v5.0.0): `contracts/cns-releases.json` gains the v5.0.0 row (728eda6) and `current` moves to it; the install file, the spine manifest, the README and `docs/migrations/5.0.0.md` name the tag. The page gains a row for Triad-42.
- Step 2 (the spine on v5.0.0): `contracts/spine-manifest.json` names the four commits that pin CNS v5.0.0 (alpha 9a62551, zeta 374d3ff, beta d92ca3b, delta d05dfcf), and both chains jobs check out SIGNET at 7942892, which pins the same spine commits.
- Step 3 (the circuit on v5.0.0): `contracts/warden-stack.json`, `contracts/install-stack.txt` and `contracts/released-seats.json` name the commits that pin CNS v5.0.0, written by `python -m cns_composition.repin --converge` (ghost_tools f2ec2f1, SWIZZLE 56121fb, ASSAY dabdfc8, JUDGE 17fd9fd, WARDEN b5f2b99; released: DRAFTER ef0e923, BURNISH f9f0c32, WATCHER_MCU 78cdd6a). ghost_tools stays at 1.11.0 and Warden's code is that of 1.3.0; only pin text moved in both.
- Steps 1 to 5 (the evidence spine chain takes its hand-offs from Spine): `chains/evidence_spine.py` imports the TIE to
  kernel, kernel to gateway and document to CCC steps and five seat readings from Spine, checked out at one exact commit.
  It keeps the TIE intake seat and the weakened kernels. Five tests in `tests/test_chains.py` that read the script's
  source now assert that it takes those rules from Spine and keeps no copy; the rules are locked in Spine's
  `tests/test_policy.py`. A sixth, new test holds the pin. `scripts/spine_load/flood.py` loads the script as
  `evidence_spine`, since `spine` is now a package.
- Step 3 (words only): the README says that an approval is compared with the item it was given for only under `strict_binding=True`, that single use covers guards and not receipts, and what `ccc_admission` accepts without an `attestation_key`; `COMPOSITION_IMPLEMENTATION_STATUS.md` no longer says that the retired `LibraryComposer` prevents reuse or that its `converged` covers every step.
- Step 2 (a recheck is never weaker than the admission): `AdmissionReceipt.attested` (default False) records whether the item was admitted with an `attestation_key`; `recheck` answers TERMINAL_BREACH, and `use` raises, when such an item is asked about without a key. Additive for items admitted without one. Pre-existing tests edited: none.
- Step 1 (the agreement seat is CNS's own): `SuperGate` refuses a gate seated by hand as `CNS:same_subject` on every roster; before, only a roster with `same_subject` readers refused it. `build_receipt` refuses a decision that lists that seat and records no agreed subject. Another gate under the `CNS` name may still be seated. Pre-existing tests edited: none.
- Step 4 (the merged heads): the same three files name the merge commits of the v4.5.1 pull requests (SWIZZLE 4588abb, ASSAY 853567e, JUDGE 89b6d6a, DRAFTER bc06ed0, BURNISH 3b2e35a, WATCHER_MCU 84b836d), written by `python -m cns_composition.repin --converge`. The code at each is what step 3 named.
- Step 3 (the circuit on v4.5.1): `contracts/warden-stack.json`, `contracts/install-stack.txt` and `contracts/released-seats.json` name the commits that pin CNS v4.5.1, written by `python -m cns_composition.repin --converge` (ghost_tools 2a550dd and WARDEN 2911c47 among them).
- Step 2 (the spine on v4.5.1): `contracts/spine-manifest.json` names the four commits that pin CNS v4.5.1 (alpha ad5bd37, zeta ba6cf8b, beta e98d156, delta a9dd39b), and both chains jobs check out SIGNET at 6c59ff6, which pins the same spine commits.
- Step 1 (pin tool, a commit pin): `pin_sites.apply` moves a CNS pin that is written as the release's commit (UAI-2 writes it so) and keeps it a commit pin. Before, it wrote the tag over the commit, and stopped with a KeyError when the line held a hyphen, so no later repository was moved. The test failed first.
- Step 1 (record the v4.5.1 tag; made after the tag, so not in `v4.5.1` itself): `contracts/cns-releases.json` gains the v4.5.1 row (37e336a) and `current` moves to it, through `python -m cns_composition.release --record v4.5.1`; `python -m cns_composition.install_stack` moved the CNS line of `contracts/install-stack.txt`; `contracts/spine-manifest.json` names the CNS tag v4.5.1, which `cns_composition/tests/test_spine_manifest.py` holds to `current`, with its four interconnected commits unchanged; the README's status line, pin examples, tag list, "newest tag" sentence, "the release is now" sentence and status row follow. Nothing was re-pinned: the five circuit repositories and the four interconnected ones still pin v4.4.0. Known consequences until they move and are re-pinned, each reproduced on 2026-12-20 on a throwaway copy: `stack` is red because pip refuses the install file (Warden at its pinned commit requires CNS v4.4.0), the `spine-pinned` job of `chains` is red because each `cns` extra pins v4.4.0, and `pin-drift` is red after merge until every public repository is on v4.5.1. The `cns` package is unchanged. Suite 2607 passed (2607 before). Pre-existing tests edited: none.
- Step 1 (decision receipt vectors): `contracts/decision-receipt-vectors.json` holds two receipts in the format STACK-Kernel's `CnsReceiptVerifier` reads (stack-issuer, STACK-Kernel #94), computed from the format description with Python's `cryptography` package, independently of both implementations. The first is the known-answer receipt in STACK-Kernel's `crates/stack-issuer/tests/receipt.rs`. The key is a test fixture derived from a public label. No code.
- Step 2 (CNS signs decision receipts): `cns_composition/decision_receipt.py` (`build_receipt`, `key_id_of`, `signed_bytes`, `encode`, `ReceiptRefused`) writes the 193-byte signed statement the issuer verifies before it signs a capability. It takes the deployer's `sign` function and imports no crypto library, so CNS still holds no key. It refuses a decision this process did not issue, one that is not allowed, one made for a context, and one with no expiry; the subject is the decision's recorded subject, or the one digest every verdict bound. The receipt is stamped when it is made and never outlives the decision. Additive: the `cns` package and every existing behaviour are unchanged, and no existing test was edited. 42 new tests in `cns_composition/tests/test_decision_receipt.py`.
- Step 3 (docs): the README says what a receipt is and is not, and this entry. Checked for steps 1 to 3: the CNS suite 2607 passed (2565 before); ruff 0.17.2 and `mypy cns_composition` clean; 23 mutations of the producer, all caught; a receipt built here from a real `SuperGate` decision is accepted end to end by the Rust issuer and refused after a bit flip, without a receipt and after expiry (a temporary test, not committed). Not independently reviewed. Nothing in a deployment signs receipts until a deployer supplies a signer and the issuer pins its key.
- Step 1 (OBSERVE's registry entry follows its source): OBSERVE retired its vendored `sentinel_os/` copy to the Graveyard on 2026-12-02, and with it every static import of `cns.gate` names and of `cns.perception`. What remains is `cns_connector.py`, which loads `cns.gate` on demand, so `cns_composition.consumers.REQUIRED["OBSERVE"]` becomes `{"cns.gate": ()}`, as for the other on-demand connectors. This is what turned the `links` job red on `main` after #206. The `cns` package is unchanged.
- Step 1 (Ecology returns as Ecology_reborn): the owner deleted the Ecology repository on 2026-11-13 but kept a local copy, and on 2026-12-02 pushed it unchanged as `Ecology_reborn` (same 48 commits, same `ecology_cns_connector.py`). Its row in `contracts/cns-links.json` is two-way again under the new name (`to_cns` `ecology_cns_connector.py`, `from_cns` `cns_composition/consumers.py`, `private` because the repository is private), replacing the retired `Ecology` row, and `Ecology_reborn` rejoins `cns_composition.consumers.REQUIRED` with the `cns.gate` entry Ecology had. The ledger now reads 37 two-way, 4 exempt, 1 hub. The `cns` package is unchanged.
- Step 2 (Ecology's chain runs again): `chains/ecology_answer.py` is restored from before its removal (c6f1495) unchanged, and the `chains` workflow checks out `Ecology_reborn` and runs it. The repository is private, so its checkout uses `secrets.ECOLOGY_READ_TOKEN`, a fine-grained token with read-only Contents on Ecology_reborn only, and has no continue-on-error: without the secret the job fails instead of skipping the chain. The four tests deleted with the script are restored (the checkout path now reads `stack/Ecology_reborn`).
- Step 1 (re-pin on Judge 0.28.0): `python -m cns_composition.repin --stack ../stack --converge --released ../released` moved JUDGE in `contracts/warden-stack.json` and `contracts/install-stack.txt` from c455556 (0.27.2) to 1004385 (0.28.0, JUDGE #69: the missing-package skip exception is removed, from the CIRCUIT benchmark's U3 finding). Nothing else moved.
- Step 1 (record the v4.4.0 tag and re-pin the stack): `contracts/cns-releases.json` gains the v4.4.0 row (3c33217) and `current` moves to it, through `python -m cns_composition.release --record v4.4.0`; `python -m cns_composition.repin --stack ../stack --converge --released ../released` moved `contracts/warden-stack.json`, `contracts/released-seats.json` and `contracts/install-stack.txt` to ghost_tools 09612f9, SWIZZLE c55b4dc, ASSAY f16c2ec, JUDGE c455556, WARDEN 6e1d02b, DRAFTER 04b817e, BURNISH a5a68c2 and WATCHER_MCU 6b751ba; `contracts/spine-manifest.json` names alpha 5a33b46, zeta 7069e7f, beta d42475b and delta e635b4a on CNS v4.4.0.
- Step 2 (the canary claims a fix with a claim test): the Judge holds a code change that comes with no claim test, so `circuit_canary` now claims the fix of a square's area written as a doubling and hands Warden a claim test of its own that fails on the base and passes with the fix (`--claim-test`, written outside the throwaway repository). Without it the circuit ends `ACCEPT_UNVERIFIED` and the canary exits 1. It still needs gitleaks 8 on the path, as Ghost's secrets check does.
- Step 3 (SIGNET on the same spine commits): both chains jobs check out SIGNET at 5ccad9c (its `main`, which pins zeta 7069e7f, beta d42475b and delta e635b4a; SIGNET #20) instead of 3ca9785. Without it the spine run fails "signet: signet's pins are the spine manifest's".
- Step 1 (SIGNET trust memory): `chains/signet_live.py` checks each registry through `signet.trust.TrustStore` (one memory file per run), keeping the version floor check, so a rollback, fork or resurrected key is refused. A new `signet:` scenario hands a checker that accepted version 2 the older version 1 and is refused by the memory (203 scenarios: 50 checks that hold, 140 attacks [58 problems, 82 refusals], 13 gaps; `signet:` is 8). SIGNET's pin does not move: e0d7c60 already has `signet.trust`. Only the chains harness changed, not the `cns` package. Step 2 updates the counts in the workflow and README.
- Step 2 (spine manifest on the v4.2.0 commits): `contracts/spine-manifest.json` names alpha e771509, zeta 3ab587a, beta af99433 and delta a8f4ffc, each its repository's move of the `cns` extra to v4.2.0 (interconnected_alpha #36, zeta #25, beta #29, delta #37, merged as merge commits so each commit is on its `main`). Alpha moves past a54d1dc to include its later work on `main`. The `spine-pinned` comment in `.github/workflows/chains.yml` names the new commits.
- Step 3 (SIGNET on the same commits): both chains jobs check out SIGNET at e0d7c60 (its `main`, which pins zeta 3ab587a, beta af99433 and delta a8f4ffc; SIGNET #11) instead of 75c994e. With the old ref, `spine_run.py`'s `signet: signet's pins are the spine manifest's` scenario fails on the new manifest (3 named); with the new ref all 202 scenarios hold on Python 3.10 and 3.12.
- Step 4 (re-pin the circuit on the v4.2.0 seats): `python -m cns_composition.repin --stack ../stack --converge` moved `contracts/warden-stack.json` and `contracts/install-stack.txt` to ghost_tools 491b870, SWIZZLE 8793807, ASSAY 74c5c3f, JUDGE 447c5ea (0.15.0) and WARDEN a0a8e36, the five seats' moves to CNS v4.2.0 (ghost_tools #140, SWIZZLE #44, ASSAY #41, JUDGE #54, WARDEN #84); `--converge` found that set already a fixpoint. On those checkouts `circuit_canary` says ACCEPT and `circuit_refusals` refuses 17 of 17. `released-seats.json` is unchanged: DRAFTER, BURNISH and WATCHER_MCU still pin CNS v4.1.0, and BURNISH and DRAFTER pin Warden 26d8128, so `seat_pins` with `--consumers` still names them.
- Step 1 (record the v4.2.0 tag): `contracts/cns-releases.json` gains the v4.2.0 row (670246f) and `current` moves to it, through `python -m cns_composition.release --record v4.2.0`; the install file, the README's pin examples, tag list and status row, and `contracts/spine-manifest.json`'s CNS tag follow. Why: v4.2.0 was tagged without a row, so in a checkout that has the tag 10 tests failed on main (`tests/test_release.py`, 2, and the `release` cases of `cns_composition/tests/test_delivery.py`, 8), and the `links` job refused the Warden and BURNISH pins at v4.2.0. The `cns` package is unchanged. Known consequence: the spine manifest's four interconnected commits pin the v4.1.0 extra, so the `spine-pinned` job holds until they are re-pinned. Suite 2308 passed. Pre-existing tests edited: none.

## [4.2.0] - 2026-11-26

Evidence edit sources: a governor can say where each listed edit came from. Not yet tagged.

- Step 1 follow-up (stack workflow): the `stack` job installs this checkout's CNS over the pinned release just before `circuit_canary`, so Warden and its isolated seats run one CNS. Found by Step 1's own run: Warden starts each seat with `python -I`, which ignores the canary's PYTHONPATH, so the Judge's seat imported CNS 4.1.0 and could not rebuild an `Evidence` that carried `edit_sources`; the run ended `SeatFailed`. Reproduced locally (SeatFailed before, ACCEPT after). This also qualifies Step 1's line below: a reader that does not know the field ignores it only when it reads attributes; Warden's seat wire rebuilds the whole row, so a seat on an older CNS refuses it. A real install has one CNS, so this arises only when two versions share a run. `tests/test_stack_workflow.py::test_the_circuit_runs_this_checkouts_cns_after_the_release_checks_and_before_the_canary`. Pre-existing tests edited: none. The `cns` package is unchanged.
- Step 1 (evidence edit sources): `cns.seat.Evidence.edit_sources: Optional[Tuple[Union[int, str], ...]] = None`, where each entry of `changed` came from, in the same order: the number of the cycle whose applied proposal made it, or the word `"finish"` for an edit the finisher made after the loop converged; `None` when the governor does not say. Added last and with a default, so every existing construction, by keyword or positionally, still works, and a reader that does not know the field ignores it: a minor change under this package's versioning rule. Why: `finisher_ran` settles only a run in which no cycle applied anything; with one applied cycle the judge cannot tell a padded `changed` list from a real one (JUDGE 0.8.0, KNOWN DEFECTS 1). Warden fills the field and JUDGE checks it in their own changes. `tests/test_seat_contract.py::test_evidence_names_where_each_listed_edit_came_from_and_not_said_is_none`; the public shape is regenerated (`tests/test_public_shape.py`). Pre-existing tests edited in this step: `tests/test_seat_contract.py::test_evidence_says_whether_the_finisher_ran_and_not_said_is_none` now asserts `finisher_ran` is the second-to-last field instead of the last (this step adds a field after it); nothing else in it changed.
- Step 2: The evidence spine now holds a document that states two dollar figures that look like one mis-typed (`$412.00` and `$421.00`, or `$412.00` and `$4,120.00`) for a person before anything downstream runs. The new `cns_composition/figure_check.py` is a flag, not a verdict: it reads one document, so an invoice that is consistently wrong still passes, and two unrelated figures that merely resemble each other are flagged too. One scenario added to `chains/evidence_spine.py`; `tests/test_chains.py` updated from 45 to 46 `SEAM HOLDS` scenarios (the one count that scenario changes).
- Step 1: Ecology is retired. The repository was deleted on 2026-11-13 and the owner decided on 2026-11-16 that it will not be restored. Its row in `contracts/cns-links.json` is exempt with that reason, as composition-engine's and synapsis's are; it leaves `cns_composition.consumers.REQUIRED`; and the `chains` workflow no longer checks it out or runs its chain, so `chains/ecology_answer.py` and the tests that read it are removed (they stay in this repository's git history). The `cns` package is unchanged.
- The consumers ledger (`cns_composition/consumers.py`) lists two imports it was missing, found by the `links` job's `consumers` step: Link's `UnrecordedTriadOutput` and `text_digest` from `cns_composition.ccc_admission` (Link's front door calls CNS's admission door since Link#21), and ZTS's `TrustLevel` from `cns.governance`. Both are facts read from those repositories' source; nothing in CNS changed. Checked with `consumers --stack` over 36 checkouts (exit 0 after, 1 before) and the other three steps of the job (`link_ledger`, `digest_vectors`, `cns_versions`, exit 0); the CNS suite 2303 passed on Python 3.11; ruff and `release --check` hold.
- Signed lock results: the spine manifest moves to the signed lock results commits (alpha a54d1dc, zeta 0ab30b2, beta 9cabc93, delta 525217b), and the runner gains three `signed lock results:` scenarios (195 scenarios: 47 checks that hold, 135 attacks, 13 gaps). A run with a signer and a checker plugged in decides and equals the unsigned Decision; a lock result signed by an untrusted key is refused and the lock states are put back; a checker with no signer is refused before any lock state changes. The limits are stated in the README: the signer runs in the same process, so code there can still sign a fake; no checker means unprotected; keys are the deployer's. Pre-existing tests edited in this step: none.
- Signing through SIGNET: the runner gains seven `signet:` scenarios (202 scenarios: 50 checks that hold, 139 attacks [58 problems, 81 refusals], 13 gaps), run against a real SIGNET started as its own process by `chains/signet_live.py`. The whole strict spine signs zeta's lock results and delta's receipt through SIGNET and checks them through its signed registry; a lock result from another SIGNET, SIGNET down, and a key revoked in the next registry are each refused by beta with the lock states put back; zeta's key cannot sign a delta receipt; the runner loads none of SIGNET's key-side modules; SIGNET's zeta, beta and delta pins must be the manifest's. The `chains` and `spine-pinned` jobs check SIGNET out at `75c994e`. `stages()` gains `engine_options` (default unchanged). Limits are in the README: one account here, so the wiring is proven and the account separation is not. Pre-existing tests edited in this step: `tests/test_chains.py::test_every_repository_the_chains_use_is_checked_out` now includes SIGNET in the exact set of checked-out repositories (Step 3); nothing else in it changed.

## [4.1.0] - 2026-11-15

Domain packs: the spine is no longer a pediatric tool. Not yet tagged.

- Step 6.1: `chains/spine_run.py` imports the reference pack from `alpha.packs.pediatric_vitals`. Alpha moved its vitals code there (clean break: the old top-level names are gone) and now holds a domain-blind core (`alpha.core`: `DomainPack`, `Parameter`, `PackRegistry`, total fail-loud validation, `pack_identity`) beside two packs.
- Step 6.2: `contracts/spine-manifest.json` names alpha `4c3e122` and delta `e722497`. Zeta stays `7cee0a3` and beta stays `b247397`: their later mains (`57e8c3e`, `f716990`) are docs only, and the other repositories still pin the older commits, which the manifest check requires to match. Checked on detached exact checkouts: `spine_manifest --stack` exits 0; the runner passes on Python 3.13 and 3.10.20.
- Step 6.3: a `domain:` scenario group, nine rows (183 scenarios, was 174: 40 checks that hold, 129 attacks, 14 gaps). The `service_health` pack runs through all four stages with free-form decisions; its identity is recorded in `origin.transformation` and bound by alpha's digest; an out-of-bounds threshold, an unapproved parameter, an undeclared key, a repeated pack name and keys of one pack under another run's stages are each refused; one new recorded gap states that a pack identity is the producer's claim.
- Step 7.1: five more `domain:` rows (188 scenarios: 43 checks that hold, 131 attacks, 14 gaps), each written to fail when one guard of Alpha's pack contract is deleted. An independent review of the pack work found that 5 of the 9 first rows still passed with all four pack guards removed. Now a pack whose name changes after the check cannot replace a registered pack; a version edited after registration does not change the recorded identity; a `KeySet` that hides an undeclared key from `all_keys` is refused; a declared threshold is the one the pack applies; a look-alike observation is refused at the pack. Checked by deleting each guard in a copy of Alpha: exactly that row fails and the other 187 pass. The runner reads a pack's identity from `PackRegistry.identity`, the value read at registration. The row about keys of one pack under another run's stages is renamed to say it tests the strict check, not the pack contract.
- Step 7.2: `contracts/spine-manifest.json` names alpha `f0ec393`, zeta `cc200d7`, beta `db8a278` and delta `736b911`. Since the first re-pin Alpha gained the independent review's fixes (the registry keeps what it validated and rebuilds what a pack returns; read-only thresholds that the detectors take from the pack's registered parameters; the observation re-validated at the pack boundary), Zeta gained thread safety (a reentrant lock around the registry, the state store and each evaluation; per process only), and alpha, beta and delta re-pinned to that Zeta (delta also to that beta). Checked on detached exact checkouts of the four commits, each clean: `spine_manifest --stack` exits 0; `chains/spine_run.py` 188 of 188 on Python 3.13 and 3.10.20; the CNS suite 2172 passed; ruff and `release --check` hold.
- The floating `chains` job writes the commit of every repository it tested to the job summary, so a red run can be pinned on the repository that moved. One step, one test. Pre-existing tests edited for it: none.
- `SuperGate(gate_types=)` checks what kind of gate stands in each seat, `Decision.gate_types_checked` records whether every seat was covered (the proof covers it), and `DecisionGuard(require_gate_types=True)` refuses a decision from a roster that left it out. The spine passes an isinstance check per seat and both its guards require it, with three scenarios. It stops substitution by name, not code in the same process that makes an object pass an isinstance check. Pre-existing tests edited: the three public-shape pins in `test_composition_public_shape.py` (one entry each) and the SEAM HOLDS count in `tests/test_chains.py` (44 to 47).
- The README and `DecisionGuard`'s docstring state the replay requirement: one use holds per ledger, so a deployment must share one ledger among every process that can act on a decision (the recorded gap C). Documentation only; the scenario and its limit tests are unchanged. Pre-existing tests edited: none.
- TIE's intake is a seat: `repo_gates` declares TIE at ALPHA, and the spine seats `TieIntakeGate` (TIE Step 1, committed first), reads its source, binds its verdict to the source and the evidence ids TIE produced, type-checks it and makes both guards expect the seat. A decision can now say that TIE's verification ran, and a refused export blocks it from TIE's own seat. One scenario, and a check that a roster built without the seat is refused. Pre-existing tests edited: the SEAM HOLDS count in `tests/test_chains.py` (47 to 48).
- The CCC record gate takes the source it asks about (Source parameter, Steps 1 to 3). `CccRecordGate`, `GuardedCccRecordGate`, `guarded_admit`, `admit_with_receipts` and `admit_candidates` gain the keyword-only `source`, default `triad42`, so another advisory source (a scanner, another model) can be admitted under its own machine identity in the same `TriadOutput` shape; the source is part of what a verdict binds, the resubmission guard counts per source, and the stamp is checked for the named source. `AdmissionReceipt` gains a last field `source` (default `triad42`) so `recheck` and `use` ask under the name the item was admitted under; a receipt moved to another source, or with an empty one, is a TERMINAL_BREACH. Nothing changes for a caller that does not pass `source`: subjects and digests are identical. No pre-existing test was edited. Checked on Python 3.13 only: the CNS suite 2193 passed (2172 before, 21 new in `test_ccc_admission_source.py`, `test_guarded_admission_source.py` and `test_admission_receipts_source.py`); ruff and `release --check` hold. The 3.10 job and `chains/spine_run.py` were not run. Link's `door.py` can become a thin call to this once a release carries it and Link re-pins.
- Step 8: `contracts/spine-manifest.json` names alpha `cf390ea` (zeta `cc200d7`, beta `db8a278` and delta `736b911` unchanged). Alpha closed the independent review's three recorded Lows: a pack states relations between its parameters (`parameter_problems`) and the registry refuses a pack that breaks them (critical latency below high latency; `hr_low` not below `hr_high`); the registry refuses an observation that omits a declared Key; `VitalsObservation` refuses a `bool`, a subclass, a non-finite or huge number and a bad `age_months`. The `domain:` row "a declared threshold is the one the pack uses" declared `latency_high` 2000 above `latency_critical` 1000, which the new relation refuses; it now declares 800 and reads 500 ms (stock 300 would fire, declared 800 does not). The old row, run against the new Alpha, fails with that refusal; the new one passes. Checked on detached exact checkouts of the four manifest commits, each clean: `spine_manifest --stack` exits 0; `chains/spine_run.py` 188 of 188 on Python 3.13 and 3.10.20; the CNS suite 2198 passed; ruff and `release --check` hold.
- Step 9: `contracts/spine-manifest.json` names alpha `fb3c722` (zeta `cc200d7`, beta `db8a278` and delta `736b911` unchanged). Alpha's registry now checks the field types of every Key a pack returns (`present` an exact `bool`, `confidence` an exact `int` or `float` and never a `bool`, `reason` a `str`) and refuses a returned `min_confidence` other than 0.0, because a pack that raised its own floor would hide its Keys from every lock. A third pack, a cold-chain pack written by an independent author from Alpha's README and core contract alone, registered and ran the whole spine without changing Alpha, and is what found both gaps. No `domain:` row needed a change. Checked on detached exact checkouts of the four manifest commits, each clean: `spine_manifest --stack` exits 0; `chains/spine_run.py` 188 of 188 on Python 3.13 and 3.10.20; the CNS suite 2198 passed on both; ruff and `release --check` hold.
- Step 10: `contracts/spine-manifest.json` names alpha `1d7d354`, zeta `cd22c2d`, beta `c321174` and delta `5c2fffa`. Zeta now makes evaluation all or nothing: if `evaluate` or `evaluate_all` raises, the entity's lock states are restored, so a retry of the same observation counts once (before this, an interrupted `evaluate_all` left earlier locks advanced and one real observation could open a lock whose dwell threshold is 2), and it carries load tests; alpha, beta and delta re-pinned to that Zeta (delta also to that beta); alpha also pins its public API in a test. Checked on detached exact checkouts of the four manifest commits, each clean: `spine_manifest --stack` exits 0; `chains/spine_run.py` 188 of 188 on Python 3.13 and 3.10.20; the CNS suite 2207 passed on both; ruff and `release --check` hold. No row or test edited.
- Step 11: `cns_composition.evidence_bundle`, a reproducible JSON record of what was checked on which commits (see the README). It reuses the manifest check's own reads of the four checkouts, records tags and cleanliness, and optionally runs the spine runner and each repository's suite under the named interpreters. Run on the validated set (alpha `1d7d354`, zeta `cd22c2d`, beta `c321174`, delta `5c2fffa`) under Python 3.13 and 3.10.20 it recorded no problem, 188 of 188 runner scenarios and the four suites passing (alpha 382, beta 260, delta 661, zeta 237), and a second run gave the identical record and digest. 18 tests on synthetic git repositories; deleting each of 9 guards in a copy fails a test.
- Pre-existing tests edited under the standing rule 5: `cns_composition/tests/test_delivery.py::COMMANDS` (Step 11, the list of command modules that must end through `delivery.run` gains `evidence_bundle`; nothing else about the test changes). The new command follows that convention: a record that cannot be delivered is exit 2, never 0.
- Not changed: any digest or vector (the manifest pins moved, which is a pin and not a contract). The pediatric pack's output is held identical by a golden digest over 20,160 readings in Alpha's tests.

- Step 12: four `handoff:` rows for the cells the handoff attack matrix had empty (192 scenarios: 46 checks that hold, 132 attacks, 14 gaps). An interrupted lock pass changes nothing and the retry of one observation counts once (Zeta's atomic evaluation). A pack that raises mid-observation leaves no lock state, no Decision and no ledger entry. A stale sibling checkout is named by the evidence record, which is then not a pass: this holds at the check, not at run time, because nothing in the runner itself reads the installed commits. Six threads running the whole pipeline into one ledger, with the interpreter forced to switch threads constantly, give a ledger that verifies and holds the same Decisions as a single-thread run. Checked by deleting each guard in a copy (Zeta's restore, Alpha's propagation of a pack's failure, the manifest's head comparison, Delta's ledger lock): each deletion fails exactly its own row (the Alpha deletion also fails the older look-alike observation row). The `chains` workflow's path filter now lists `cns_composition/evidence_bundle.py`, which the runner imports; `tests/test_chains.py` requires every module the chains import to be listed. Pre-existing tests edited in this step: none.
- Step 13: the owner's decisions on the 14 recorded spine gaps are recorded in `docs/decisions/2026-11-14-spine-recorded-gaps.md`: ACCEPT A1, A2, A4, A5 and C4; DOCUMENT A3 and B1 to B5; CLOSE C1 with the next Beta change, C2 with the next major version of CNS, C3 via an opt-in flag (which turned out to exist already: `require_keyset_verifier=True`, so no code was needed; the record and the README name it). The README gains a production profile paragraph for the strict check. Docs only; no code and no test changed.

## [4.0.0] - 2026-11-12

The work merged to `main` after the `v3.0.0` tag (`31cb6f5`, the merge of #132): the decision-spine capability build of
2026-11-11 (the ledger receipt signing hook, a verify-a-package command, delta's durable store scenarios, the Python 3.10
leg, the digest exact types) and its independent reviews, the CNS v3.0.0 sweep's last re-pins, and the follow-up to two further
reviews (#137, #141, #144). A major version by the owner's decision of 2026-11-12, because `subject_digest` now refuses
input it used to digest (see Breaking). Tagged `v4.0.0` by the owner on 2026-11-12, a lightweight tag at
`eabe6c72d71557b6327b80b42b0afab572acce80` (the merge of #148).

### Breaking

- `cns.gate.subject_digest` refuses a `Mapping` that is not a `dict` and a non-text `Sequence` that is not a `list` or
  `tuple` (`MappingProxyType`, `UserDict`, `deque`, `range`, ...) with a `TypeError` naming the type. At `v3.0.0` and
  before they digested. Plain values digest exactly as before (`contracts/digest-vectors.json` is unchanged).

### Changed

- **Follow-up to an independent review of the merged store and verify command (CNS side).** The review found one High in delta
  (a checkpoint could be laundered after entries were deleted; fixed in delta, where `load(attach=True)` now has to say what
  it compares with and `CheckpointStore.write(history=...)` checks that a new checkpoint extends the stored one) and four Low.
  Here: `chains/spine_run.py` gains ten scenarios (174 in all, 37 clean, 57 problems, 67 refusals, 13 gaps): `store:` a
  restart after entries were deleted, a restart after the history was rewritten, a checkpoint that does not extend the stored
  one, and an honest restart; `package:` a `signature.json` holding `null`, the same under `--allow-unsigned`, one with an
  extra key, and a verifier that answers differently the second time. Each failed before its fix. `chains/verify_package.py`:
  a signature file that is there but wrong is no longer taken for a missing one (it was accepted under `--allow-unsigned`),
  and an unstable verifier ends in a named refusal instead of a traceback. A second independent review of the fix found a path the first fix left open (a fresh ledger recording to the same store after the file was deleted, checkpointed without `history=`); delta (its PR #20) now refuses to replace a stored checkpoint without `history=` (the `store:` recipe scenario), and `verify_package` treats a dangling link named `signature.json` as unreadable (exit 2), not as a missing file. The manifest names delta `717b614`, Delta `main` after its PR #21 (the symlink and `against=` hardening).
- **Three existing scenarios changed their input (not their expectation).** The empty-checkpoint scenarios (`strict: an empty
  checkpoint against an honest ledger`, `strict: a complete rewrite against an empty checkpoint`, `strict: an export checked
  against an empty checkpoint is refused`) used the empty ledger's head, which another check also refuses, so removing delta's
  length-0 guard did not turn them red. They now carry the ledger's own head, and removing the guard in a scratch copy of delta
  fails all three. The README and the runner docstring no longer say each scenario "requires its own cause": the label is the
  runner's inference.

- **One more existing scenario changed its input (recorded 2026-12-30, after the tag).** `store: a checkpoint with no
  signature when one is required` passes `history=` when it writes the stored value again without a signature, because
  delta (its PR #20) refuses that write without it. Its expectation is unchanged.

- **Owner decision, 2026-11-12: a major version.** This release refuses input 3.0.0 accepted: `subject_digest` refuses a
  `Mapping` that is not a `dict` and a `Sequence` that is not a `list` or `tuple` (Step 2, N8, below). Under the rule
  `tests/test_public_shape.py` states (a meaning change is a major version) it is 4.0.0. The impact scan found no caller
  that passed such a type (the CNS repository, the four spine repositories and 14 other repositories; seven could not run
  here and were read only).
- README: the banner, the "newest tag" sentence and the spine-repository status section now describe v3.0.0, the
  measurements of 2026-11-11 at `27b0bad` (2150 tests; spine runner 164 of 164; evidence spine 56, 3 GAPs), that the
  3.0.0 move is in progress, and why `pip install -r contracts/install-stack.txt` does not resolve until the circuit
  is re-pinned. `tests/test_release_prose.py` holds those sentences and the CNS status row to
  `contracts/cns-releases.json` and checks that every path the current documents cite exists here or is said to be in
  UAI-2 (on the README before this change, four of its five tests fail).
- `contracts/DIGEST.md`: the subject digest written out for an implementer, with the float text as an exact rule
  instead of "Python repr" (a JavaScript `String(x)` gives `1e-7` and `100`), and a warning that a JSON reader which
  turns `1.0` into `1` gets a different digest. The vectors file is unchanged.
- `conformance/independent_consumer/digest.py`: a stdlib-only consumer written from `DIGEST.md`.
  `tests/test_independent_consumer.py` runs it under `python -I` with an import hook that refuses `cns`: 38 of 38
  vectors agree, the five refusals that can arrive as JSON are refused, and its float text equals CPython's `repr` on
  20 edge cases and 40,000 sampled doubles. It was written here, in Python; a third-party implementation is not proven.
- The `chains` workflow runs `chains/node_digest_agreement.py`: UAI-2's Node digest, read through UAI-2's own strict
  reader, against the vectors (27 agree, 10 refused, 1 digested alike within UAI-1's depth limit, 0 different, at UAI-2
  `7745e59`), and runs on changes to `contracts/digest-vectors.json`.
- `chains/evidence_spine.py`: the root-guard and evidence-guard GAP labels say the kernel was built with the explicit
  `allow_unguarded_*` opt-out, and each GAP names its owner. `test_decision_guard_limits.py` records DecisionGuard's
  limits as assertions: one spend per process, a second copy of the module has its own spent set, a Decision carried
  to another process is refused there.
- Fixes from an independent review of the above: the Node digest check runs in its own `chains` job
  (`digest-second-language`), after proving it fails a stub that digests wrongly; `test_decision_guard_limits.py` adds
  a LIMIT for `os.fork` (a forked child spends a decision again); `DIGEST.md` adds duplicate-key, size and depth rules
  and says any domain value renders; the consumer refuses duplicate keys.
- `docs/evidence/RACE_CNS_3.0.0_2026-11-11.md`: the record of this campaign (baseline, changes, interoperability,
  evidence-spine red team, review findings, scorecard). It concludes 9.0, not 9.2: the stack does not install until
  the sweep and the circuit re-pin, the Unreleased breaking change awaits the owner, and no third party has run
  `DIGEST.md`.
- Pre-existing tests edited in this wave: none.

- `cns_composition/repin.py` reads checkouts with `GIT_NO_REPLACE_OBJECTS=1` (its one git helper, `_git_env`), so a `git replace` ref cannot make a checkout look clean at a pinned commit while holding other content. Test: `cns_composition/tests/test_repin.py::test_a_replace_ref_does_not_make_a_checkout_look_clean`. The git helpers of `circuit_canary`, `circuit_refusals` and `release` are separate and were not changed.
- The circuit manifest, the released-seats file and the install file are re-pinned (`repin --stack ... --released ...`, then the install renderer) to the heads the repositories pin: WARDEN 0.16.6 (`4869ca3`), JUDGE 0.5.7 (`92c2888`), ghost_tools `48d1a0f` (1.10.14), DRAFTER 0.2.20 (`7231bba`), BURNISH 0.3.22 (`edeee84`), WATCHER_MCU 0.3.17 (`2218473`). The `cns` package is unchanged. The CNS pin the repositories carry (`v2.3.0`) was not moved; `seat_pins` still reports it against the install file's `v2.4.0`, which is the owner's step.
- The ledger receipt can be signed (Step 1 of the 2026-11-11 capability build). `strict_problems` and `strict_root` take the keyword-only `receipt_signature` (exact non-empty `bytes`), `verify_receipt_signature` (a callable(signing_input, signature) -> bool the deployer builds from the keys it trusts) and `require_signed_receipt` (default False), and `cns_composition.spine_trace` gains `receipt_signing_input` (identical to delta's; a string with no strict UTF-8 encoding is refused by field name). The verifier is asked once per evaluation and only `True` counts; each failure is a named problem; a root issued with a verified signature records it and differs from the unsigned root, and an unsigned root is unchanged (pinned to the value the code at `4237577` produced). No key, trust list or crypto in `cns` or `cns_composition`. With `require_signed_receipt=True` and a verifier that trusts only the real key a hand-built consistent receipt is refused; a holder of the key can still sign a lie, and the key and trust list are the deployer's. Tests: `test_spine_trace_signature.py` (a real Ed25519 key from `cryptography`, used only there) and `test_receipt_signing_input_utf8.py`.
- `cns.gate.subject_digest` refuses any `Mapping` that is not a `dict` and any non-text `Sequence` that is not a `list` or `tuple` (`MappingProxyType`, `UserDict`, `deque`, `range`, ...) with a `TypeError` naming the type (Step 2, N8). Nothing in the spine, in CNS or in any other repository whose suite runs here passed one, and a `Sequence` whose `__getitem__` never raised `IndexError` made the old code loop forever. Plain values digest as before; `contracts/digest-vectors.json` is untouched. Breaking only for such a caller, who converts with `dict(...)` or `list(...)`.
- The `spine-pinned` job runs on Python 3.10 and 3.12 (Step 3). The origin check no longer uses `datetime.fromisoformat`, which differs between 3.10 and 3.11+ (trailing `Z`, fractions that are not 3 or 6 digits, basic format, week dates): `_parse_iso` reads the extended calendar forms with one regular expression, so both give the same verdict. The basic format and week dates are no longer accepted on any version. Measured here with CPython 3.10.20 and 3.13: the CNS suite and `chains/spine_run.py` give the same results on both (2133 passed, 0 skipped, 113 scenarios, exit 0 each); the workflow itself was not run.
- The runner exercises the signing hook, delta's file store and a verify command with the real components (the second CNS part of the 2026-11-11 capability build). `chains/spine_run.py` runs 164 scenarios (it ran 113): 35 checks that hold, 116 attacks (57 problems, 59 refusals) and 13 recorded gaps, counted from the runner itself. New: `chains/receipt_keys.py` (a reference deployer using `cryptography` Ed25519: a trust list, a revocation set, `make_signer`, `make_verifier`, rotation; the `key_id:` signature envelope is the deployer's choice and not part of delta or CNS); 16 `signed:` and `keys:` scenarios (an honest signed receipt and a root that differs from the unsigned one; unsigned, hand-built, untrusted, revoked, wrong-receipt and edited-after-signing receipts, each of ten fields; rotation; a drift scenario holding `receipt_signing_input` byte-equal to delta's); 14 `store:` scenarios in separate processes (a producer and a fresh consumer through `FileLedgerStore` and a separate signed `CheckpointStore`: LOST, DIVERGED, a torn final line recovered and reported, mid-file damage, an older signed checkpoint, a missing checkpoint signature, a real `SIGKILL`); `chains/make_package.py` and `chains/verify_package.py` (`verify_package.py PACKAGE_DIR --checkpoint FILE --public-keys TRUST_JSON [--require-signed]`, exit 0 verified, 1 refused with each named problem, 2 unreadable) with 21 `package:` scenarios that run both commands as processes; a README section "Verify a package". The runner found one drift and it is fixed: delta's `receipt_signing_input` refuses a negative index or length and CNS's did not; CNS now refuses it too (`test_receipt_signing_input_negative.py`).
- Seven findings of an independent review of that work are fixed, one commit each (F1 to F7). CNS: `_read_receipt` copies the nested context and the root records the very signing-input bytes that were verified, so a verifier that edits the caller's receipt cannot change what the root binds; a verifier supplied without a signature is the named problem "a verifier was supplied but the receipt has no signature" with or without `require_signed_receipt` (three pre-existing tests in `test_spine_trace_signature.py` and three runner rows updated for it, listed in the F3 commit). `verify_package.py`: a missing signature is exit 1 unless `--allow-unsigned` (summary `receipt_signature=absent (allowed)`); a `--checkpoint` or `--public-keys` whose real path is inside the package is exit 2; the summary names the entry, run and event verified, `--entry INDEX` (default: the last) picks it and a receipt for another entry is refused; duplicate JSON keys are refused; RecursionError and MemoryError are exit 2 or a named refusal. `receipt_keys.py` refuses a key under two ids, a revoked id that names no trusted id, a duplicate id and a non-ASCII id. The store rows now fail if the consumer's CNS step is removed (checked on scratch copies of the worker). The runner now has 164 scenarios.
- The recorded limits are updated (README, limits 1, 3 and 8 to 10). Signing closes the forged-receipt gap only for a verifier that trusts only real keys; a holder of a trusted key can still sign a forged receipt; a signed checkpoint carries no freshness (an older signed package, with the ledger cut back to match, verifies); a checkpoint kept beside the ledger file, or a trust list from the producer, is not independent. Three new scenarios marked GAP hold them.
- `contracts/spine-manifest.json` names alpha `09bb3a1`, zeta `f778be1`, beta `06001df` and delta `d84db7c` (the CNS entry is unchanged). Checked on detached worktrees at exactly those commits: `python -m cns_composition.spine_manifest --stack` exits 0, and `chains/spine_run.py` ran 151 of 151, exit 0. The `chains` workflow comments carry the new counts.
- Pre-existing tests edited in this wave: none.
- Pre-existing tests edited under the standing rule 5: `test_composition_public_shape.py::test_the_spine_record_keeps_its_eleven_fields_and_the_strict_check_is_a_separate_function` (Step 1, the three new keyword-only parameters) and `tests/test_gate.py::test_a_list_and_a_tuple_and_other_sequences_still_digest_alike` (Step 2, `range` and `deque` now refuse).

## [3.0.0] - 2026-11-11

The work merged to `main` after the `v2.4.0` tag (`2736dee`, the merge of #127): PR #128 and its follow-up #129, the
2026-11-05 retest's remediation of the decision-spine check. A major version, by the owner's decision of 2026-11-11,
tagged `v3.0.0` by the owner on 2026-11-11, an annotated tag at `31cb6f568219ef62cf3748701c895aa086abf1b8` (the merge of #132),
because `subject_digest` now refuses input it used to digest (see Breaking). The impact scan found no consumer
affected: the own suites of the 36 repositories with tests give the same result against `v2.3.0` and against this
tree, apart from three that do not come from the digest change (BURNISH's test that checks a pin comment against the
installed release, observe-perceive's one test that pins the old `resolve` behaviour, and fortress-kernel's known
lone-surrogate case, which did not reproduce on a second run). `v2.4.0` does not contain any of this; the tag points
at the commit before #128 merged.

### Breaking

- `cns.gate.subject_digest` refuses a subclass of `str`, `int`, `float`, `dict`, `list` or `tuple` (an `Enum` that is a
  `str` or an `int`, an `OrderedDict`, a `defaultdict`, a `namedtuple`) with a `TypeError` naming the type. At `v2.4.0` and
  before they digested. Plain values digest exactly as before. See the first remediation entry below.

### Changed

- In the strict check, `strict_problems` and `strict_root` gained keywords (`chain=`, whose absence is now a problem, then
  `held_checkpoint` and `require_keyset_verifier`), `chain_verified` no longer counts as evidence, and a root issued with a
  `keyset_fingerprint_of` carries that fact (a root issued without one, and every lenient `root`, is unchanged). `subject_digest`
  also refuses a subclass of `str`, `int`, `float`, `dict`, `list` or `tuple` (a deliberate change limited to subclass inputs;
  plain values digest as before).
- `contracts/spine-manifest.json` names the four spine repositories and the CNS tag the `spine-pinned` job runs. It is
  held by `cns_composition.spine_manifest`, which now reads each pyproject as TOML and refuses a checkout with any
  uncommitted, untracked, skip-worktree, assume-unchanged or ignored importable file (see below).
- `chains/spine_run.py` runs 113 scenarios (it ran 83 at `v2.4.0`): the strict ones, the independent-verification and
  zeta-entity ones, and 17 that hold the oracle, the manifest checks, the held checkpoint and the verifier to account.

### Remediation of the 2026-11-05 retest (CNS part two)

- `cns.gate._canonical` (and so `subject_digest`) renders exact types only (D-C(a); attack: `r7/reviewer/f1.py`). A `str`,
  `int`, `float`, `dict`, `list` or `tuple` subclass (an `IntEnum` or a `str` Enum included), as a value, a member or a key, is
  refused with a `TypeError` naming the type. Before, `_canonical` rendered a subclass through `__format__`, `__repr__`,
  `keys` or `__iter__`, which it can override, while the ledger hash and a component's own fingerprint read the raw data
  through `json`, so one value carried two renderings. This is a deliberate digest-contract change limited to subclass
  inputs: the digest of every plain value is unchanged (`contracts/digest-vectors.json` and its tests pass untouched, and the
  Node implementation under `interop/node` reads those vectors, which hold plain values only). A mapping's keys and a
  sequence's items are read once. Only the canonicalisation function changed; the `cns` package still decides nothing.
- `chains/spine_run.py`: the runner follows zeta's new entity check (the "bound to another subject" scenario now builds the
  other patient's own results), and gains the independent-verification scenarios built on delta's `export`, `verify_export`
  and a checkpoint held outside the ledger.

### Remediation of the 2026-11-05 retest (CNS part one)

Each item names the attack it answers. Nothing in `cns/` changed in part one.

- `cns_composition/spine_manifest` (F-05, F-16). The pyproject is read as TOML (`tomllib` on 3.11 and later; on 3.10 a strict
  fallback that refuses what it cannot read completely: a multi-line string, a repeated section or key, a bracket in a comment
  inside a list, and, since Step 7a, any character Python's `splitlines` breaks a line on but TOML does not (U+2028, U+2029,
  U+0085, CR alone, VT, FF, FS, GS, RS), any other control character, and a key it cannot split exactly). A comment ending in `]` ended the dependency list early for the old reader, and a decoy list in a
  multi-line string hid a dependency pinned to another owner at a branch; both are now named or refused. A checkout is
  refused when `git status --porcelain` lists anything, untracked files included, because HEAD at the pinned commit said
  nothing about the files imported. Since Step 7c it is also refused when an index entry is marked --skip-worktree or
  --assume-unchanged (`git ls-files -v`), or when an ignored file Python can import (.py, .pyc, .so, .pth and the like,
  `__pycache__` included, whether hidden by .gitignore or .git/info/exclude) is present; ignored logs and other tools' caches
  are not named, and a checkout that was imported from before may need `git clean -fdx`. Messages show whole 40 character commits. `--installed` holds each installed
  distribution's `direct_url.json` commit (importlib.metadata, no network) to the manifest, and that the package imported
  is the installed one; it does not see an installed tree edited in place.
- `chains/spine_oracle.py` and `chains/spine_run.py` (F-08). A `SystemExit` or `KeyboardInterrupt` from a scenario fails that
  scenario and never ends the run; a refusal's returned text counts only when `refused()` recorded, in that scenario's own
  record and on its own thread, a refusal that carries a text the scenario requires (Step 7e: a refusal of something else, an
  earlier scenario's, or another thread's does not count; a thread the scenario starts is handed the record explicitly); the state a refusal must leave alone is a digest of the whole content of every entry, not its hash;
  `Expect` texts are exact, non-blank `str`; a checkpoint row cannot pass on a refusal for another reason; a same-ledger
  rewrite is no longer labelled a wrong ledger. Not changed: `raises` still matches by class name.
- `strict_problems` and `strict_root` (F-04). Optional `held_checkpoint`, a checkpoint the caller keeps where the ledger's
  producer cannot write: the receipt must carry exactly it. A tampered, rechained ledger with a fresh checkpoint (macg2 A4)
  is refused with it and, as recorded, undetectable without it. A receipt whose entry is the last one its checkpoint
  covers must name that entry's hash as the checkpoint head (macg2 A1). A root issued against a held checkpoint carries
  that fact; without it every root is what it was. Since Step 7b `strict_problems` and `strict_root` each read and validate
  the held checkpoint once and use that one snapshot for the comparison and for what the root records.
- `strict_problems` and `strict_root` (F-07). The keyset verifier is asked once per evaluation: one `strict_problems` call
  asks once, and one `strict_root` call evaluates once and uses that answer, so inside `strict_root` a verifier cannot
  say yes to the check and no to the root (hacker1 E55). Nothing is remembered between calls (an earlier version of this
  change kept a process-wide memo, which made a revoked verifier keep its stale pass and a transient failure permanent;
  removed in Step 7d, N5). Two separate public calls are two evaluations, so a verifier that lies across them is the
  caller's trust and E55 is not claimed fixed across calls. A root issued with a verifier says so. `require_keyset_verifier=True` makes the
  absence a named problem. An echo verifier (hacker1 E54) is still the caller's trust.
- Documentation (F-17): "13 of a Decision's 15 fields" is 16 (README, `chains/spine_run.py`); the manifest docstring's
  Python floor and its success message; the scenario counts; the statement that no signature moved.
- Pre-existing tests edited, each by the step named: `tests/test_spine_oracle.py` (two refusal tests build their refusal
  inside the scenario, F-08); `cns_composition/tests/test_spine_manifest.py` (two messages carry 40 character commits, F-05);
  `cns_composition/tests/test_spine_trace_strict.py` (two receipts name the entry's own hash as the checkpoint head, F-04);
  `cns_composition/tests/test_composition_public_shape.py` (the strict signature gained `held_checkpoint` and
  `require_keyset_verifier`, F-04, F-07). `chains/spine_run.py` rows edited: the zeroed-heads row allows the checkpoint-head
  problem (F-04) and the checkpoint cause is worded "unmatched checkpoint" (F-08).
  Step 7d (N5), edited because they encoded the process-wide verifier memo: in `test_spine_trace_strict.py`,
  `test_a_verifier_that_lies_on_its_second_call_cannot_let_problems_report_and_root_issue` (now
  `test_a_verifier_is_asked_once_inside_one_strict_root_evaluation`: one `strict_root` call asks once),
  `test_the_verifier_is_asked_exactly_once_for_one_evaluation` (`strict_root` after `strict_problems` is a second
  evaluation, so two questions in all, not one) and `test_a_verifier_that_is_a_bound_method_is_asked_once_too` (one
  question per public call); and the `chains/spine_run.py` row "a verifier that answers differently the second time cannot
  split problems from root" (now "a verifier is asked once inside one root evaluation", `strict_root` alone).

### Changed

- **The release floor moves from 1.9.0 to 2.0.0** (`contracts/cns-releases.json`, owner decision of 2026-11-05). All eight circuit repositories pin `v2.3.0`, so no consumer sits below the new floor; `cns_versions` now fails a pin below 2.0.0. `docs/FUTURE_DEVELOPMENT.md` gains a status header saying it is a list of leads for the anti-gaming research run, not a work order for a build run.

- Tightened, for input that was already wrong: `Decision.allowed` also requires one verdict per seat (by gate name), at
  least one seat and one verdict; before, a decision missing a seat's verdict, or with none, could read `allowed` once
  its root was recomputed over what was left (it was never `issued`). `cns.gate.resolve` and `run_chain` treat a verdict
  whose outcome is not a `GateOutcome` member as a breach; the text "terminal_breach" equals the member but is not it,
  and a set holding one resolved to PASS. `Decision.reasons()` says when a roster is partial. No
  signature changed and no existing root moved. `PASS`, `RETRY`, `TERMINAL_BREACH` and ALPHA/OMEGA mean what they meant.
- `consumers.REQUIRED` lists the sixteen repositories that imported CNS and were not registered (ASSAY, BURNISH, CCC,
  Conservation_Kernel, DIT, DRAFTER, GEMS, Governance_Gateway, HERALD, JUDGE, PERCEIVE, SWIZZLE, WARDEN, WATCHER_MCU,
  fortress-kernel, ghost_tools), read from their source, and observe-perceive's use of `super_gate` and `decision_guard`.
- Contract change in `cns_interop`: `RemoteDecisionGuard` takes a required keyword `capability=(name, version)` and
  `authorize` raises `Refused("terms")` when the terms name a different capability or version. Before, a decision
  negotiated for one capability (`ingest`, say) opened a guard protecting any other action on the same document. A
  caller that built a guard without the keyword now gets a `TypeError`. `interop/act.py` takes `--capability` and
  `--capability-version`, and `chains/evidence_spine.py` and `interop/demo.py` pass them. UAI-1 section 7.
- `cns_composition.spine_trace.context_problems` reads the mapping once (`dict(context)`) and judges that snapshot, and
  requires every value to be exactly `str`: a str subclass is a named problem. The four connectors already did both; the
  runner's `CONTEXT_CASES` drift guard now holds them to it with a str-subclass case, a mapping that changes between
  reads, and a check that an accepted context comes back as the plain first-read snapshot.

- The strict check refuses a legacy Decision. `strict_problems` names a problem when beta's content, or delta's embedded
  copy of the Decision, carries no `content_fingerprint` (a full lowercase SHA-256): "carries no content_fingerprint
  (a full lowercase SHA-256): strict verification refuses a legacy Decision, because a blanked fingerprint is a downgrade
  that removes the integrity claim", and `strict_root` raises. A Decision whose fingerprint was blanked has lost the claim
  that its fields were not edited, and delta's `DecisionLedger(require_context=True)` already refuses to record one. The
  lenient `problems` and `root` are unchanged, so a legacy Decision is refused only in strict mode. The fingerprint is
  still compared as carried and never recomputed in CNS.

- The ledger receipt `chain=` accepts is now exactly ten fields (delta's `verification_receipt` added `entry_hash` and
  `previous_hash`): `schema`, `entry_digest`, `index`, `entry_hash`, `previous_hash`, `ledger_length`, `ledger_head`,
  `checkpoint_length`, `checkpoint_head`, `context`. A receipt of the earlier eight fields is refused with a named problem.
  `strict_problems` and `strict_root` read the receipt once into a snapshot (an exact `Mapping` with exactly those ten plain
  `str` keys; an extra, missing or non-`str` key is a named problem and never a `KeyError`), require every field to be of
  its exact type (a `str` or `int` subclass is refused, including `entry_digest`, `schema` and the heads), and read the
  receipt's context from that snapshot only. New cross-checks, each a named problem: `entry_hash` and `previous_hash` equal
  the delta content's `immutable_hash` and `previous_hash`; `0 <= index < checkpoint_length <= ledger_length`; the ledger
  head is the entry's own hash when the entry is the last; the checkpoint head is the ledger head when the checkpoint covers
  the whole ledger. Before, a receipt with heads of `"0" * 64`, or an index of 4 in a ledger of 9, produced no problem and a
  root, a `str` subclass for `entry_digest` let one run's receipt be relabelled with another's context, and a key that only
  printed like `index` passed or raised. The receipt is still unsigned: a hand-built receipt whose fields fit one another
  passes (a recorded GAP).
- The strict signature is unchanged: `strict_problems(alpha, zeta, beta, delta, *, chain=None, chain_verified=<unset>,
  keyset_fingerprint_of=None)` and the same for `strict_root`. What `chain=` accepts changed (above), and the strict check
  now also refuses a Decision with no `content_fingerprint` (above).
- `chains/spine_oracle.py` accepts an `Expect` and nothing else: the plain-string expectation is removed, `judge` raises
  `TypeError` for one, and `check_table` refuses a scenario row that is not `(name, callable, Expect)` when the script
  loads. The two "complete rewrite" scenarios now actually rewrite the ledger and the exports before presenting an empty or
  always-equal checkpoint. The runner's own wrapper names why delta refused a checkpoint (delta's message is one sentence for
  empty, mistyped, foreign, truncated and reordered), `ledger_state` compares length, head and a digest of every entry hash,
  and the scenario that required the generic "not contained in this ledger" text requires its own cause.

### Fixed

- `cns.gate.resolve` read a verdict whose outcome was the text "terminal_breach" as no objection at all, and
  `run_repo_chain` reported such a chain PASS, complete and bound. It is a breach now.
- `consumers --stack` exited 1 on observe-perceive's `super_gate` and `decision_guard` imports, which `REQUIRED` did not list.
- `cns_composition.spine_manifest` now ends `main` with `delivery.run`, as every command in the package must; on
  `main` (8bd1ca2) `test_every_command_in_the_package_ends_with_deliver` failed because it did not. The one existing
  test edit is the command's registration in that test's list (Step 8a).
- `cns_composition.spine_manifest` accepted a SHA or tag followed by a newline (`$` matched before it), a manifest with a
  repeated JSON key (the last one won), a pin owned by anyone (only the repository name was compared), and any
  dependency that was not a `git+https://github.com/` URL (a plain requirement, or a URL on another host, was
  invisible). It now matches with `fullmatch`, refuses a repeated key naming it, requires every pin to be owned by
  `OWNER` (`wking53214`), and names any dependency in the runtime list or in any extra that `EXPECTED_RUNTIME` and
  `ALLOWED_EXTRAS` do not list. The committed manifest and the four repositories' pyprojects at its commits still pass.
- `FileLedger.spend` truncated the ledger file and rewrote it, so a write that failed partway (EFBIG, a full disk)
  lost earlier entries and a spent decision was accepted again. It now appends one line and fsyncs, and when it drops
  expired entries it writes a temp file, replaces the ledger with it atomically and fsyncs the directory.
- `RemoteDecisionGuard` checked trust only in `authorize`, so it still opened after its decider was revoked. Calling
  the guard now returns False once the decider is in the guard's `trust.revoked`.
- `interop/act.py` read its job with `json.loads`, which keeps the last of a repeated key and accepts floats and NaN.
  It now uses `cns_interop.wire.loads`, so those are refused (`malformed`, `profile`) before anything is verified, and
  a job that is not JSON is refused instead of crashing the process.

### Pre-existing tests edited, recorded 2026-12-30

Added after the tag: the Python 3.10 fix (Steps CI-1 and CI-2, in PRs #129 and #131) edited existing tests and this entry
did not say so. All are in `cns_composition/tests/test_spine_manifest.py`. Only how each obtains the reference TOML reader
changed (`tomllib`, or `tomli` on 3.10); no assertion changed.

- Step CI-1: the `parser` fixture and `test_both_readers_agree_on_an_ordinary_pyproject`.
- Step CI-2: `test_n2_the_probe_text_is_what_the_reviewer_reproduced`,
  `test_n2_the_real_pyprojects_read_the_same_through_both_readers` and
  `test_n2_this_repositorys_own_pyproject_is_never_read_differently_by_the_fallback`.

## [2.4.0] - 2026-11-11

The work merged to `main` after the `v2.3.0` tag (`41592fb`), plus the independent review's fixes. A minor version, by
the owner's decision of 2026-11-05, tagged `v2.4.0` by the owner on 2026-11-11, an annotated tag at
`2736deecd6dce60e6cbfe18b8f2869856388c010` (the merge of #127): it added a package (UAI-1) that has since moved to its own repository (see Moved),
strengthens the strict decision-spine check, adds optional arguments to `SuperGate.decide` and `DecisionGuard`, fixes
one command that failed its own test, and tightens a few checks for input that was already wrong (see Changed). One
behaviour change is a refusal that was an acceptance at `v2.3.0`: `subject_digest` no longer digests a `bytearray`,
`memoryview` or `array.array`. Every other root and outcome for valid input is unchanged. The `cns` package gains no
new shape.

### Moved

- UAI-1 left this repository for github.com/wking53214/UAI-2, unchanged, from commit `03eca66`: `cns_interop/`,
  `interop/`, `contracts/uai1/`, `contracts/uai-vectors.json`, `contracts/uai-interop-vectors.json`, `docs/interop/`
  and the three `docs/migrations/uai-1-revision-*.md` notes. It was never in a tagged release, so no pin of this
  repository could import it. `docs/interop/README.md` is the pointer left behind. The wheel is `cns` and
  `cns_composition` again; the `postgres` extra and the `psycopg` and `jsonschema` development dependencies, which
  only UAI-1 used, are gone. Entries below that describe `cns_interop` or `interop/` describe that code as it was
  developed here; it is now maintained there.
- `chains/evidence_spine.py` still signs its roster decision with UAI-1. It imports `cns_interop` from a UAI-2 checkout,
  which the chains workflow now makes, and finds `interop/act.py` beside it.
- `cns_composition.consumers` no longer counts `cns_interop` as a package this repository provides.

### Added

- Strict verification of the decision spine in `cns_composition/spine_trace.py` (`strict_problems`, `strict_root`,
  `context_problems`, `CONTEXT_SCHEMA`, `TRACE_SCHEMA`). `problems` takes digests and summaries a caller read off the
  objects and cannot tell a run from a fabricated account of one. The strict check takes each stage's content (as the
  connectors of `interconnected_alpha`, `_zeta`, `_beta` and `_delta` produce it with a pipeline context), recomputes
  every digest itself, and requires one subject, event and run across the four stages, each stage naming the digest of
  the stage before it, a Decision that cites only Keys alpha listed as present and Locks zeta evaluated, and a ledger
  entry recorded under the same run. A missing field is a problem, not a skip. `problems`, `root` and `SpineRecord`
  are unchanged. The `cns` package is untouched.
- `chains/spine_run.py` gains 76 strict scenarios beside its seven lenient ones (83 in all, counted from the runner): six
  checks that hold (a sick and a well patient, a run with an origin record, roots that differ by run and never equal a
  lenient root, and the four connectors' own copies of the context check held to `context_problems`, with a str-subclass
  case and a mapping that changes between reads); 63 real attacks each stating the problem or refusal the boundary that
  should answer it must name (another subject, event or run, an altered stage, a stale result, a mislabelled lock, a stale
  replay, a repeat, a truncated ledger, a missing context, a made-up run, content that does not match the receipt,
  a chain broken after the run, an unbound append, a second Decision for a recorded event, a run spanning two events, an
  older Decision after a newer one, a KeySet digest of another KeySet, a KeySet substituted under a copied fingerprint,
  an origin observed after the Decision, a content fingerprint altered or stale, a forged `chain_verified`, an empty or
  always-equal checkpoint, a replayed or backdated record, a failed append, another entity's lock results, a str-subclass
  or changing context, an aliased list, a list that changes between reads, a legacy Decision with no `content_fingerprint`,
  a replay with the fingerprint blanked, a lying entity id, a datetime subclass, a sink that appends, a checkpoint that
  answers honestly once, a receipt for an entry the checkpoint does not cover, and the receipt itself altered in eight ways
  from delta's real one: zeroed heads, an index beyond the ledger or the checkpoint, another entry's hashes, a lying
  str-subclass digest or head, an extra or replaced key that only prints like a field name; a rolled-back ledger, an empty
  checkpoint and a checkpoint from another ledger each have their own required cause); four of those attacks must come out
  clean because the record must not change; and seven marked GAP that record what the strict check does not catch
  (authorship, including a consistent forged receipt and recomputed fingerprints; a receipt written by hand over real
  contents; a narrative forged by someone who recomputes the keyless `content_fingerprint`; a cited lock that is closed; a
  legacy lock result with no entity id; a KeySet substituted under a copied fingerprint when no recomputation is
  supplied; a sink whose own store keeps a write the ledger does not have) as facts that go red the day they close. Every scenario
  declares an `Expect` (`chains/spine_oracle.py`): the problems it requires, the only extras it may add, texts it
  forbids, and whether it is clean, a problem, a refusal or a gap. An unlisted extra problem, an unexpected success,
  a crash that is not a declared refusal, or a refusal that changed the ledger it guarded fails the scenario (the
  earlier oracle passed any scenario one of whose problems held the expected text). The oracle is tested in
  `tests/test_spine_oracle.py`. Recorded limits (README, "The decision spine"): no authorship key, caller-settable
  `LockResult` fields, no checkpoint custody or file durability (delta is in memory), a keyless `content_fingerprint`,
  and an `origin` that is the producer's own claim.
- `strict_problems` and `strict_root` take `chain=`, a delta verification receipt (`delta.cns_connector.verification_receipt`,
  schema `ledger-receipt/1`: issued only after delta's chain check and a check against a checkpoint held outside the
  ledger), and the keyword-only `keyset_fingerprint_of`. CNS checks the receipt against what it already holds: its
  `entry_digest` must be the digest of the delta content given, its context the run's, its `index`, `ledger_length` and
  `checkpoint_length` ints (not bools) with `0 <= index < ledger_length` and `1 <= checkpoint_length <= ledger_length`, and
  its heads 64 lowercase hex digits; each failure is a named problem. Without a valid receipt the entry is reported as not
  shown to belong to a verified chain and no root is issued. `chain_verified` is a deprecated alias: passing it warns
  (`DeprecationWarning`) and is always the problem "chain_verified is a bare assertion and is not evidence", whatever
  its value. The receipt is not signed, so a forger who writes a consistent one passes; that stays a recorded limit.
  `keyset_fingerprint_of`, when a caller supplies it (the runner builds it from zeta's `KeySet`), recomputes alpha's
  KeySet fingerprint from alpha's keys; a result that differs, or a function that raises, is the problem "alpha's KeySet
  fingerprint does not match a recomputation from alpha's keys". CNS never implements the rule and imports nothing from
  zeta; without the function, substituted alpha content that copies the original fingerprint string passes (a recorded
  gap).
  When alpha content carries an `origin` (alpha's optional `keyset_content(origin=...)`), the strict check requires exactly
  its five fields (`source`, `producer`, `observed_at`, `collection_context`, `transformation`), each a non-empty exact
  `str`, `observed_at` ISO 8601 text and not later than the Decision's timestamp; a malformed origin, a time zone mixed
  with none, or an unreadable Decision time is a named problem, never a crash. It checks form and order only: the
  origin is the producer's own claim, and CNS makes no authenticity, authorization or truthfulness claim about it.
  Content with no origin is unchanged and every digest and root stays as it was.
  The KeySet fingerprint must agree across alpha, zeta, beta and delta. `decision_fingerprint` and beta's
  `content_fingerprint` are compared as beta's content and delta's embedded copy carry them, and never recomputed in
  CNS. alpha's run is the reference the other stages are judged against.
- `contracts/spine-manifest.json` names the four commits and the CNS tag the `spine-pinned` job runs and
  `cns_composition.spine_manifest` holds the repositories' pins and checkouts to.
  It names the hardened tips (alpha `ac34eec`, zeta `10b5ba7`, beta `c9afa4e`, delta `e3a9d70`); `v2.3.0` and its
  commit are unchanged. Delta's `pyproject.toml` at `e3a9d70` still pins zeta `10b5ba7` and beta `c9afa4e`. The manifest
  check was verified on detached worktrees at exactly those commits and `chains/spine_run.py` ran 83 of 83 on them, with
  every component imported from its worktree.

- `cns_interop`, the universal AI interface layer (UAI-1, `docs/interop/UAI-1.md`): signed envelopes over the CNS
  subject digest with self-certifying Ed25519 identities, receiver-owned trust (pinning, domain-scoped expiring
  endorsements, revocation), capability manifests, terms negotiation, salted selective disclosure, portable decisions
  (`decision.from_super_gate` exports a SuperGate decision with its root), receiver ledgers including a `FileLedger`
  shared by processes, and `RemoteDecisionGuard`. Standard library only; it ships in the wheel beside `cns` and
  `cns_composition`, and `cns` does not import it.
- An independent Node implementation (`interop/node/`), the shared answer key `contracts/uai-vectors.json`, and
  `interop/demo.py`, which runs Python and Node against each other in both directions, with a third process acting
  once on the result. `docs/interop/SCORECARD.md` maps it to the 2026-10-30 assessment and lists the ten findings
  of an independent review made before merge, all fixed and kept as tests.
- The evidence spine carries the roster's approval across the process boundary: four PORTABLE scenarios in
  `chains/evidence_spine.py` sign the SuperGate decision with UAI-1 and give the kernel and CCC a
  `RemoteDecisionGuard`, with `interop/act.py` as a second process sharing the ledger, and a third GAP records that
  single use holds per shared ledger. `Requester.request_judgment` asks for a judgment of a document the decider
  already holds, disclosing nothing.
- `RemoteDecisionGuard.revoke(agent)`: a running guard can be told to stop trusting a decider. Before, revocation only
  reached a guard if its frozen `TrustPolicy` was altered in place. A decider revoked before `authorize` is refused
  (`untrusted`), one revoked after closes the guard, and the policy the guard was built with is not changed.
- Roster pinning at the point of action. `DecisionGuard(expected_seats=..., expected_context=..., require_strict_binding=...)`:
  the party that acts holds a decision to the seats it needs (written by hand, never built from the roster being
  checked), to the context it is for, and to a roster that checked each seat against its own candidate. A refusal names
  the missing seats and does not spend the decision. Left out, each check is simply not made, and `expected_seats` is
  None so a test can assert it was set. `SuperGate.decide(..., context={...})` binds a context into the root (only when
  given, so every existing root is unchanged) and the proof. `Decision.context_digest`, `Decision.strict_binding` and
  `Decision.partial` expose what a guard asks. A name on a roster is still not the code behind it; a recorded GAP test says so.
- `consumers.drift(..., expect=...)` names a repository the ledger says is connected that imports CNS and is not in
  `REQUIRED`. The command passes the ledger's repositories, so the registry can no longer miss a consumer nobody listed.
- `chains/full_chain.py` seats `CNS:same_subject` over the gateway and DGK's perimeter, so one cannot judge a request the
  other was not shown; a scenario holds it. `chains/evidence_spine.py` pins its two guards to its `REQUIRED_SEATS`.

### Changed

- **The release floor moves from 1.9.0 to 2.0.0** (`contracts/cns-releases.json`, owner decision of 2026-11-05). All eight circuit repositories pin `v2.3.0`, so no consumer sits below the new floor; `cns_versions` now fails a pin below 2.0.0. `docs/FUTURE_DEVELOPMENT.md` gains a status header saying it is a list of leads for the anti-gaming research run, not a work order for a build run.

- Tightened, for input that was already wrong: `Decision.allowed` also requires one verdict per seat (by gate name), at
  least one seat and one verdict; before, a decision missing a seat's verdict, or with none, could read `allowed` once
  its root was recomputed over what was left (it was never `issued`). `cns.gate.resolve` and `run_chain` treat a verdict
  whose outcome is not a `GateOutcome` member as a breach; the text "terminal_breach" equals the member but is not it,
  and a set holding one resolved to PASS. `Decision.reasons()` says when a roster is partial. No
  signature changed and no existing root moved. `PASS`, `RETRY`, `TERMINAL_BREACH` and ALPHA/OMEGA mean what they meant.
- `consumers.REQUIRED` lists the sixteen repositories that imported CNS and were not registered (ASSAY, BURNISH, CCC,
  Conservation_Kernel, DIT, DRAFTER, GEMS, Governance_Gateway, HERALD, JUDGE, PERCEIVE, SWIZZLE, WARDEN, WATCHER_MCU,
  fortress-kernel, ghost_tools), read from their source, and observe-perceive's use of `super_gate` and `decision_guard`.
- Contract change in `cns_interop`: `RemoteDecisionGuard` takes a required keyword `capability=(name, version)` and
  `authorize` raises `Refused("terms")` when the terms name a different capability or version. Before, a decision
  negotiated for one capability (`ingest`, say) opened a guard protecting any other action on the same document. A
  caller that built a guard without the keyword now gets a `TypeError`. `interop/act.py` takes `--capability` and
  `--capability-version`, and `chains/evidence_spine.py` and `interop/demo.py` pass them. UAI-1 section 7.
- `cns_composition.spine_trace.context_problems` reads the mapping once (`dict(context)`) and judges that snapshot, and
  requires every value to be exactly `str`: a str subclass is a named problem. The four connectors already did both; the
  runner's `CONTEXT_CASES` drift guard now holds them to it with a str-subclass case, a mapping that changes between
  reads, and a check that an accepted context comes back as the plain first-read snapshot.

- The strict check refuses a legacy Decision. `strict_problems` names a problem when beta's content, or delta's embedded
  copy of the Decision, carries no `content_fingerprint` (a full lowercase SHA-256): "carries no content_fingerprint
  (a full lowercase SHA-256): strict verification refuses a legacy Decision, because a blanked fingerprint is a downgrade
  that removes the integrity claim", and `strict_root` raises. A Decision whose fingerprint was blanked has lost the claim
  that its fields were not edited, and delta's `DecisionLedger(require_context=True)` already refuses to record one. The
  lenient `problems` and `root` are unchanged, so a legacy Decision is refused only in strict mode. The fingerprint is
  still compared as carried and never recomputed in CNS.

- The ledger receipt `chain=` accepts is now exactly ten fields (delta's `verification_receipt` added `entry_hash` and
  `previous_hash`): `schema`, `entry_digest`, `index`, `entry_hash`, `previous_hash`, `ledger_length`, `ledger_head`,
  `checkpoint_length`, `checkpoint_head`, `context`. A receipt of the earlier eight fields is refused with a named problem.
  `strict_problems` and `strict_root` read the receipt once into a snapshot (an exact `Mapping` with exactly those ten plain
  `str` keys; an extra, missing or non-`str` key is a named problem and never a `KeyError`), require every field to be of
  its exact type (a `str` or `int` subclass is refused, including `entry_digest`, `schema` and the heads), and read the
  receipt's context from that snapshot only. New cross-checks, each a named problem: `entry_hash` and `previous_hash` equal
  the delta content's `immutable_hash` and `previous_hash`; `0 <= index < checkpoint_length <= ledger_length`; the ledger
  head is the entry's own hash when the entry is the last; the checkpoint head is the ledger head when the checkpoint covers
  the whole ledger. Before, a receipt with heads of `"0" * 64`, or an index of 4 in a ledger of 9, produced no problem and a
  root, a `str` subclass for `entry_digest` let one run's receipt be relabelled with another's context, and a key that only
  printed like `index` passed or raised. The receipt is still unsigned: a hand-built receipt whose fields fit one another
  passes (a recorded GAP).
- The strict signature is unchanged: `strict_problems(alpha, zeta, beta, delta, *, chain=None, chain_verified=<unset>,
  keyset_fingerprint_of=None)` and the same for `strict_root`. What `chain=` accepts changed (above), and the strict check
  now also refuses a Decision with no `content_fingerprint` (above).
- `chains/spine_oracle.py` accepts an `Expect` and nothing else: the plain-string expectation is removed, `judge` raises
  `TypeError` for one, and `check_table` refuses a scenario row that is not `(name, callable, Expect)` when the script
  loads. The two "complete rewrite" scenarios now actually rewrite the ledger and the exports before presenting an empty or
  always-equal checkpoint. The runner's own wrapper names why delta refused a checkpoint (delta's message is one sentence for
  empty, mistyped, foreign, truncated and reordered), `ledger_state` compares length, head and a digest of every entry hash,
  and the scenario that required the generic "not contained in this ledger" text requires its own cause.

### Fixed

- `cns.gate.resolve` read a verdict whose outcome was the text "terminal_breach" as no objection at all, and
  `run_repo_chain` reported such a chain PASS, complete and bound. It is a breach now.
- `consumers --stack` exited 1 on observe-perceive's `super_gate` and `decision_guard` imports, which `REQUIRED` did not list.
- `cns_composition.spine_manifest` now ends `main` with `delivery.run`, as every command in the package must; on
  `main` (8bd1ca2) `test_every_command_in_the_package_ends_with_deliver` failed because it did not. The one existing
  test edit is the command's registration in that test's list (Step 8a).
- `cns_composition.spine_manifest` accepted a SHA or tag followed by a newline (`$` matched before it), a manifest with a
  repeated JSON key (the last one won), a pin owned by anyone (only the repository name was compared), and any
  dependency that was not a `git+https://github.com/` URL (a plain requirement, or a URL on another host, was
  invisible). It now matches with `fullmatch`, refuses a repeated key naming it, requires every pin to be owned by
  `OWNER` (`wking53214`), and names any dependency in the runtime list or in any extra that `EXPECTED_RUNTIME` and
  `ALLOWED_EXTRAS` do not list. The committed manifest and the four repositories' pyprojects at its commits still pass.
- `FileLedger.spend` truncated the ledger file and rewrote it, so a write that failed partway (EFBIG, a full disk)
  lost earlier entries and a spent decision was accepted again. It now appends one line and fsyncs, and when it drops
  expired entries it writes a temp file, replaces the ledger with it atomically and fsyncs the directory.
- `RemoteDecisionGuard` checked trust only in `authorize`, so it still opened after its decider was revoked. Calling
  the guard now returns False once the decider is in the guard's `trust.revoked`.
- `interop/act.py` read its job with `json.loads`, which keeps the last of a repeated key and accepts floats and NaN.
  It now uses `cns_interop.wire.loads`, so those are refused (`malformed`, `profile`) before anything is verified, and
  a job that is not JSON is refused instead of crashing the process.

## [2.3.0] - 2026-10-30

The work merged to `main` after the `v2.2.0` tag (`ce6bd05`). A minor version, by the owner's decision of 2026-10-30:
every addition below is an optional argument, a new function or a new file, the `cns` package's shapes are unchanged
(`tests/public_shape.json` moves only its version), and the changed behaviours refuse what was wrongly allowed. Tagged
`v2.3.0` by the owner, an annotated tag at `41592fb7b6735abe140f745353c09ba3eed8e7a2` (the merge of #65, 2026-10-30);
`contracts/cns-releases.json` had `current` at `v2.3.0` and the floor at 1.9.0 at the tag (the floor is 2.0.0 after the Unreleased change below). Work merged after the tag is under
Unreleased. Each line names the commit that holds it.

### Added

- `DecisionGuard` binds a permission to one seat's verdict and to a required roster: `seat=` and `binding_of=` open it
  only for the exact object that seat's PASS verdict is bound to, `expected_seats=` refuses a decision from a roster
  that lacks them, and the guard answers under a lock so one use is one yes. Without the new arguments it behaves as
  before. CCC's `write_request_digest` is the matching helper (CCC, committed first). The spine binds its two
  permissions this way and checks every seat's verdict against what it was given (`strict_binding`), with four new
  scenarios, each shown failing against the unbound guards first. Pre-existing test edited, by this step:
  `tests/test_chains.py::test_every_gap_the_evidence_script_records_is_an_assertion_with_a_stated_fact`, the count of
  SEAM HOLDS scenarios, 26 to 39 over the whole of this work (each step that adds scenarios adds to it; its commit message
  says by how many), and nothing else about it.
- The spine's evidence guard compares the whole record with what TIE's translation gives for that id (`kernel_evidence`),
  not only its id, kind, source and text hash. Before, a record under a real TIE id with a human provider claiming
  independence, an inactive flag or an extra note was accepted, and the honest record was then refused as a duplicate.
  Only `created_at` is left out. One scenario, shown failing against the old guard first; a structural test pins it.
- A permission can be given back when the write it allowed failed before changing anything: `DecisionGuard.commit()` and
  `abort()`, called by the Kernel's ledger and by CCC on a guard that offers them. CCC calls `abort()` only if the store
  is exactly as it was (record counts in every section) and `commit()` if anything was written, so a retry never lands
  on a partial write. A guard with neither method behaves as before. One scenario: an approved ingest whose source
  vanishes fails, the approval comes back, and the same ingest goes in once the source returns.
- The roster can tell which guard a kernel or a CCC holds, not only that one exists: the Kernel's
  `CnsRootAdmissionGate(accept_guard=, accept_evidence_guard=)` and CCC's `CccGate(require_permission=, accept_permission=)`
  hand the guard to a predicate the roster supplies, and `kernel.root_guard`, `kernel.evidence_guard` and
  `CCCSystem.write_permission` read them. The Kernel's `registry` and `ledger` are read-only, so reassigning them after
  approval no longer removes the guards. The spine accepts only its own guard kinds and requires a CCC permission.
- The Kernel refuses a root's fact or observation that cites evidence recorded for another proposition, and, when asked
  (`refuse_inactive_root_evidence=True`, off by default, never applied on restore), one that cites inactive evidence.
  The spine asks. Behaviour change in the Kernel: a snapshot holding a root whose fact cites evidence about another
  proposition no longer restores.
- The spine's decisions expire after `SPINE_TTL` (300 seconds), and the evidence guard requires `created_at` to be a time
  with an offset that is not in the future. A record that claims to be older than it is cannot be told from an honest
  one, and the guard does not try.
- CCC joins the evidence spine as the fifth hop: `CCC:ccc.transition` is a required seat in
  `chains/evidence_spine.py`, and `cns_composition.repo_gates` declares CCC's gate end (`902638f`, `b4c56a2`).
- CCC's write permission is the roster's `DecisionGuard`: after a roster no, a direct ingest is refused and CCC's
  store stays empty (#57: `18ed1f7`, `90932dd`, `0c13c9b`, `c3540dc`).
- `SuperGate(..., binding_of=..., strict_binding=...)`: a PASS bound to anything but the candidate it was given is a
  breach; with neither argument nothing changes (CNS-006, `ae1604e`).
- A decision carries a nonce and an issue time, and `SuperGate.decide` takes an optional `ttl`; `DecisionGuard`
  refuses a spent nonce and an expired decision (CNS-007, `c4f1ef7`).
- `contracts/released-seats.json`, written by `repin` and compared by `seat_pins` (`d47c8cd`, `98fd724`).
- The roster's write reader names CCC's four finding and road sign doors (`record_external_finding`, `discover`,
  `detect_road_sign`, `record_road_sign`), none of which any decision opens, and the spine goes red if CCC gates a
  door the reader does not name; two scenarios hold them refused after a roster no and after a roster yes (#61:
  `2d7abe7`, `9f091fc`, `5e57eb8`, docs in `ec99502`; the SEAM HOLDS count in `tests/test_chains.py` went from 22
  to 24 under rule 5).
- `cns_composition.triad_admission.admit_with_receipts` returns an `AdmissionReceipt` per admitted item; `use(receipt,
  lookup)` asks CCC again at the moment of use and returns the item only if it still passes, and `recheck` asks the
  same question without raising. `admit_candidates` behaves as before (CNS-012, `446051d`).
- `CccRecordGate(..., attestation_key=...)`: with a key, the admission door does not take "held" on the store's word;
  it checks a stamp the handoff wrote (`StampLookup.stamps`, `handoff_stamp`), pinned by
  `contracts/handoff-stamp-vectors.json`. Without a key nothing changes (CNS-013, `b5a3608`).
- The spine builds its kernel with Conservation_Kernel's new `evidence_guard`: `tie_evidence_guard` takes an evidence
  record only if TIE produced its id from the verified export of the document, it is a source observation, and it
  names that source and the SHA-256 of that text. One scenario holds forged, other-document, other-source and
  other-kind records refused; a second recorded GAP states that a kernel built without the guard takes any evidence
  (#64: `210af87` to `955191c`; the SEAM HOLDS count in `tests/test_chains.py` went from 24 to 25 and the GAP count
  from 1 to 2 under rule 5).
- The roster's kernel seat is built with `require_evidence_guard=True` beside `require_guard=True` (Conservation_Kernel
  #26), so a kernel whose registry takes evidence from any caller gets no approval, even when every other gate
  passes. One new scenario holds it (`76beb50`, `7a3083f`; the SEAM HOLDS count in `tests/test_chains.py` went from 25 to
  26 under rule 5). Calling such a kernel directly is still not stopped, which the second GAP keeps stating.

### Changed

- `run_chain`: a verdict whose gate name differs from the seated gate's is a breach (CNS-004, `d4076ea`).
- `SuperGate.decide` reads every `same_subject` seat again after the gates run; a candidate changed meanwhile is a
  `TERMINAL_BREACH` with no subject recorded (CNS-005, `cfeafee`).
- `cns.gate.subject_digest`: a mapping key that is not text is a `TypeError` before any lookup (it was a `KeyError`);
  output for every valid input is unchanged (CNS-008, `ce4e966`).
- `cns.gate.subject_digest` refuses `bytearray`, `memoryview` and `array.array` with a `TypeError`. At `v2.3.0` they were
  digested as a list of integers (`bytearray(b"ab")` and `[97, 98]` gave one digest), which let a mutable buffer stand in
  for a sequence. `bytes` and `str` are unchanged. Found by the independent review of this work.
- `Decision.allowed` and `reasons()` return False and a reason, and never raise, for a hand-built decision whose seat or
  gate name is not text; `digest_context` reads a mapping's items once and raises `ValueError` for text it cannot
  digest; `DecisionGuard(expected_seats=...)` raises `ValueError` for a non-collection or a mapping;
  `consumers.drift(expect=...)` refuses a single string.
- `repo_gates.ENDS`: GEMS stands at ALPHA as well as OMEGA (its transport's `CnsInputGate` is an ALPHA gate). Two tests
  that used GEMS as the example of an OMEGA-only repository now use DIT; no assertion about GEMS's omega end changed.
- `ResubmissionGuard`: a full table refuses a new subject instead of forgetting the oldest, and the same content is
  counted across names (`max_same_content`, default 12) (CNS-009, `3b29b38`; one test updated under rule 5).
- The CCC admission door names CCC's rejected, superseded and unattested answers; each is still a `TERMINAL_BREACH`
  (CCC-002, `d68d47a`).
- Building a `LibraryComposer` raises a `DeprecationWarning` that names `SuperGate`; nothing is removed (CNS-011,
  `47b8e27`).
- The manifest names five repositories (seven at `v2.2.0`); DRAFTER, BURNISH and WATCHER_MCU are released from the
  circuit and not installed (Pin22, Stages 3 to 5).
- `release --check` and `circuit_canary` exit 2 with one line when they cannot be set up (`2960409`).
- `release --check` on the tag's own tree treats the missing row for that tag as a note naming the `--record` step,
  because a tree cannot record its own commit; any later commit with the tag unrecorded is still a problem (CNS-010,
  `55248af`; one test updated under rule 5).
- CI: the chains run when the decision core changes, and the repin proposal runs the whole suite before it opens a
  pull request (CNS-003 `6a8865c`, CNS-002 `7b0226e`).

## [2.2.0] - 2026-10-29

The decision guard, in `cns_composition` only. The `cns` package is untouched: no shape changed, so `tests/public_shape.json`
moves only its version. Tagged `v2.2.0` by the owner, a lightweight tag at `ce6bd05578a7a3e3cafa0cfa1e9a2cca8a5f171f`;
its row in `contracts/cns-releases.json` was recorded after the tag (`521e6ce`). The 2.x line lacked main's SuperGate work, so this also
carries the required-roster fix; merged by #48.

### Added

- `cns_composition.decision_guard.DecisionGuard(subject_of)`: a one-use guard that authorizes a super gate decision for
  the one subject it judged. `cns_composition/tests/test_decision_guard.py`.
- `SuperGate(..., same_subject=...)`: readers for each seat; the gate adds `CNS:same_subject` as the first ALPHA seat and
  refuses a roster whose seats judged different documents. `Decision.subject` names what they agreed on.
- `Decision.proof` and `Decision.issued`: an issuance proof (a process-local HMAC) so a decision cannot be assembled by
  hand. It means nothing to another process. `cns_composition/tests/test_super_gate.py`.
- `chains/evidence_spine.py`: the spine run end to end, held by `tests/test_chains.py`.

### Changed

- `SuperGate(..., required=...)`: a roster that lacks a required seat is refused at construction.
- `HeraldCompositionResult.all_pass()` is false for an empty flow.

## [2.1.0] - 2026-10-29

Three optional fields, nothing removed, renamed or retyped. Tagged `v2.1.0` by the owner (the annotated tag object is
`0cc90472f7edc46c3bf40079e69fb03a06718e29`, peeling to `fde931ffa89aebec95647742256ad53033bd3d02`, a commit of
2026-10-28; the tag was made 2026-10-29): `contracts/cns-releases.json` then moved `current` to `v2.1.0` and kept the floor at 1.9.0, which is the owner's decision. A reader built against 2.0.0 ignores every field below, because each has a default and `cns.run/1`
already allowed extra keys. Each entry names the test that holds it.

### Added

- `cns.seat.Evidence.ghost_severity: Optional[Mapping[str, str]] = None`: finding id -> the scanner's own severity
  word (Ghost: critical, major, minor, informational); `None` means the writer did not say. The bare ids stay in
  `ghost_before` and `ghost_after`. Declared right after `ghost_after` and keyword-only, so every existing
  `Evidence` construction, by keyword or positionally, still works. `tests/test_seat_contract.py`.
- `cns.run.RunRecord.claim: Optional[Mapping[str, object]] = None`: the row that names the change a run governed
  (which commit, which diff, which actor). Warden writes its keys; this contract types it no further than a
  mapping. `RunRecord.evidence: Optional[Mapping[str, object]] = None`: the Judge's input as written. Both are
  read by `from_dict` when present, `None` when absent or null, refused by name when neither an object nor null.
  The schema stays `cns.run/1`. `tests/test_run.py`.

## [2.0.0] - 2026-10-22

The release built from five audit rounds of the circuit. Tagged `v2.0.0` by the owner on 2026-10-22 (the annotated
tag object is `bb220f65d4629abc8073b976d1ea23f76d090e5e`, peeling to `b13e5d2f9e0e4291725f82794b89117c3d840ac1`). The decision record is
`docs/decisions/2026-10-22-cns-2.0.0.md`; the migration guide for the eight circuit repositories is
`docs/migrations/2.0.0.md`. Every change below names the test or workflow job that holds it.

### Breaking

- `cns.stack.StackPin.commit` must be exactly 40 lowercase hex characters (it accepted 7 to 40), and
  `StackPin.pins()` matches the full commit only (it matched a prefix of seven or more). This is the one change
  that gives a field a narrower meaning, and the reason the version is 2.0.0 rather than 1.10.0. Who it reaches:
  no circuit repository imports `cns.stack` (Warden reads the manifest JSON itself and has required a full commit
  since 0.13.7; the stack workflow's checkout step and `install_stack` require it too), so no consumer code
  changes; a hand-written manifest with a short pin is now refused by CNS as it is already refused by Warden.
  `tests/test_stack.py`. This is the last commit on the branch, labelled BREAKING, so the owner can drop it and
  release 1.10.0 instead.

### Added

- `cns.run.RunRecord` names what a reader of a run record had no field for: `reobserved` (the findings still
  reported at the end), `declined` (read from `ghost_scan.declined`: a check the scanner was told to leave out,
  so it did not run) and `swizzle_sound`. Pure functions of the row: `gaps()` (every reason the run was less than
  fully measured, declined checks and dirty parts included), `participants()` (the commit set that took part,
  with each part's `dirty` flag), `dirty_parts()`, `findings_remaining` and `clean` (ACCEPT, converged, nothing
  put back, no gap, nothing remaining: the claim ACCEPT alone does not make). The schema stays `cns.run/1`; a
  reader of 1.9.0 records keeps reading them. Held by `tests/test_run.py` on a real Warden 0.13.6 record
  (`tests/fixtures/warden_0_13_6_declined_record.json`) that said `unmeasured: []` beside seven declined checks.
- `cns.seat.Evidence.finisher_ran`: whether the finisher was called after the loop converged; `None` when the
  governor does not say. JUDGE 0.4.8's own docstring names this as the field it needs to close its known limit.
  `tests/test_seat_contract.py`.
- `cns_composition.delivery`: a report that could not be delivered (stdout closed, the reader gone, a full
  device) is said on stderr and is exit 2, never 0; a file a tool writes goes to a temporary name and is renamed
  into place only over a regular file or into an empty place (a symbolic link, a named pipe, a device or a folder
  is refused by name); a file named on the command line that is a pipe is refused instead of read. Every command
  in the package ends with `delivery.run(_main, argv, name)`, and `cns_composition/tests/test_delivery.py` holds
  that structurally.
- `cns_composition.install_stack`: `contracts/install-stack.txt` is a rendering of the manifest, the release table
  and the lines a person owns; `--check` holds the committed file to it, `--installed` holds each version comment
  to the distribution pip installed, and `repin` re-renders the file when it moves a pin.
  `cns_composition/tests/test_install_rendering.py`; the `stack` workflow runs both checks.
- `cns_composition.circuit_refusals`: on throwaway clones of the stack, the circuit must refuse a dirty member
  (a modified tracked file, an untracked file), a seat the manifest does not name, a short, uppercase or wrong
  pin, a modified seat file hidden from `git status` by `assume-unchanged`, `skip-worktree` or the caller's global
  git configuration, and must not accept a target whose suite is red from the start (INCONCLUSIVE exit 6,
  FINISH_REJECTED exit 1 or JUDGE_REJECTED exit 1, as Warden 0.13.8 documents them). Exit 0 only when every case
  is refused. `cns_composition/tests/test_circuit_refusals.py`; the `stack` workflow runs it after the canary.
- `cns_composition.release`: `--check` holds the six places the release is written to one another;
  `--record vX.Y.Z` is the step after the owner tags. `tests/test_release.py`.
- `seat_pins --install FILE` reads the install file as one more member of the pin agreement and names a URL
  spelled differently for the same repository and commit; `cns_versions --spelling tag` fails a CNS pin spelled
  as a commit; `seat_pins` and `repin` note a stack folder the manifest does not name.
  `cns_composition/tests/test_seat_pins.py`, `test_cns_versions.py`, `test_repin.py`.
- `tests/test_checkout_boundary.py`: the maintenance tools run from a checkout; from the installed layout (no
  `contracts/` beside the package) each exits 2 and says so, with no traceback. The `packaging` job asserts the
  tools ship in the wheel and `contracts/` does not.
- This file, the decision record and the migration guide.

### Changed

- `repin` asks git the way Warden 0.13.8 does: no user or system configuration, every untracked file counted
  (only the repository's own `.gitignore` can hide one), the executable bit compared, and a tracked file flagged
  `assume-unchanged` or `skip-worktree` counted as uncommitted work. Before, a seat file edited and then flagged
  was pinned as clean. An untracked file now makes a checkout dirty, which it did not before.
  `cns_composition/tests/test_repin.py`.
- `consumers`, `digest_vectors` and `link_ledger` follow a symlinked stack folder, as `repin`, `seat_pins` and
  `cns_versions` already did, so one stack folder gives every tool the same repositories.
- `consumers --stack` exits 2 when the ledger cannot be read, instead of reporting the private repositories as
  missing checkouts.
- The `stack` workflow installs with the install file and then runs, in order: `install_stack --installed`,
  `seat_pins --install`, `cns_versions --spelling tag`, `install_stack --check`, `repin --check`,
  `circuit_canary`, `circuit_refusals`. With the manifest at Warden 0.13.7 four refusal cases are red (an omitted
  seat and the three git hides), because that Warden runs on; Warden 0.13.8 refuses them. The red is the finding.
- The `repin` workflow's proposal carries `contracts/install-stack.txt` with the manifest and re-checks the
  rendering before it opens the pull request.

### Fixed

- Seven commands exited 0 with their report lost when file descriptor 1 was closed, and ended in a traceback
  (exit 120) when the reader of their pipe had gone. (`delivery`, above.)
- `repin` and `digest_vectors --write` wrote in place, so an interrupted write left half a file, a symbolic link
  was followed, and a named pipe at the destination blocked forever. `repin --manifest`, `seat_pins --manifest`,
  `cns_versions --table` and `link_ledger --ledger` blocked forever on a pipe. (`delivery`, above.)
- `repin` pinned a tampered checkout as clean under `assume-unchanged`, `skip-worktree`, a global excludes file
  or `status.showUntrackedFiles=no`. (Changed, above.)
- The delivery guard did not hold with unbuffered stdout. Found by running the suite on a machine that sets
  `PYTHONUNBUFFERED=1`, after this candidate's own CI was green: with a gone reader or a full device, all ten
  commands ended in a traceback and exit 1 instead of exit 2, and a lost first print stopped the work after it.
  Every command ended with `delivery.deliver(_main(argv), name)`, so `_main` printed before `deliver` could
  protect it. CI missed it because a CI runner's stdout is buffered, and with buffered stdout the failure waits
  for the flush `deliver` makes. `delivery.run` now guards stdout while `_main` runs; the tests run each of the
  ten commands in both buffering modes, set in the child's environment, for a gone reader, a closed descriptor 1
  and a full device.

### Tests edited, and the step that caused each

- `cns_composition/tests/test_repin.py`: `test_an_untracked_file_does_not_make_a_checkout_dirty` became
  `test_an_untracked_file_makes_a_checkout_dirty_and_an_ignored_one_does_not` (Step 5: untracked files count).
- `tests/test_stack_workflow.py`: the list of commands the `stack` job runs and their order (Steps 7 and 8: the
  install-file checks, `--install`, `--spelling tag`, `circuit_refusals`).
- `cns_composition/tests/test_delivery.py`: the tuple of commands grows with each new command (Steps 7, 8, 10).
- `cns_composition/tests/test_delivery.py`: `test_every_command_in_the_package_ends_with_deliver` asserted the call
  shape the unbuffered fix changes (`delivery.deliver(..., name)` as the last statement); it now asserts
  `delivery.run(_main, argv, name)` and nothing else about it changed (the unbuffered delivery fix).
- `cns_composition/tests/test_cns_versions.py`: `test_the_committed_table_is_held_to_the_cns_package_itself` now
  allows the package to be ahead of `current` between a version bump and its tag, and never behind it (Step 10).
- `tests/test_stack.py`: `test_a_pin_matches_exactly_or_by_a_prefix_of_seven_or_more` became
  `test_a_pin_matches_exactly_and_never_by_a_prefix`, and the problem text in `test_every_problem_is_named`
  says "40 lowercase hex characters" (Step 12, BREAKING).

### Not changed

- The distribution name is still `cns`, which on PyPI belongs to an unrelated project (2.3.50). The owner deferred
  the rename to `cns-contracts` (import name unchanged) on 2026-10-22; the decision record says why: every pin and
  document uses a git URL, so the collision only bites a bare `pip install cns`, and a later rename is itself a
  breaking change, to be decided before outside users arrive.
- The floor stays 1.9.0. It is raised after the eight circuit repositories re-pin, not before.

## Earlier releases, from the git history

`v1.4.0`, `v1.5.1`, `v1.6.0`, `v1.7.0` and `v1.8.0` are lightweight tags (as is `v2.2.0`), so their date is the
commit's; the others are annotated, and their date is the day the tag was made.

| tag | version | date | commit | what it added |
|---|---|---|---|---|
| `v1.9.0` | 1.9.0 | 2026-10-21 (commit of 2026-10-17) | `da18e411743d4e3b0e783105394d845fb1c16746` | `cns.assay` (the ASSAY answer-key summary row); the cns_composition tools that followed on main (`cns_versions`, 2026-10-21) are not in this tag |
| `v1.8.0` | 1.8.0 | 2026-10-15 | `5252ceebe98185f7be81212d988055ccf9884568` | `cns.attack` and `cns.finding` |
| `v1.7.0` | 1.7.0 | 2026-10-15 | `84ee0f491b06a2b746c374e76b14d1952addebd7` | the seat contract: `cns.seat`, `cns.defect`, `cns.epistemic`, `cns.suite` |
| `v1.6.0` | 1.6.0 | 2026-10-15 | `0a4d385b8ec48f11522ced33761b6f0ac28eaa97` | `cns.run`, the run record contract |
| `v1.5.1` | 1.4.0 | 2026-10-09 | `da9ab8c8c47097b38ad9792dec23fed45d31ae3f` | a tag that points at a tree older than v1.5.0 whose package says 1.4.0; recorded as it is. It is the merge of #12 on the 1.4.0 line and has neither `cns.stack` nor `contracts/`, so a pin to `v1.5.1` installs 1.4.0, not something newer than 1.5.0. It is left where it is, because moving it would change what an existing pin installs; the table's row carries a note |
| `v1.5.0` | 1.5.0 | 2026-10-15 | `f212c00e43cfad76d641a8d04523ad12f789de2a` | `cns.stack` and the circuit's manifest in `contracts/` |
| `v1.4.0` | 1.4.0 | 2026-09-30 | `3b465dbcc1a6a4ab6f1040f93d44483196abd737` | `cns.gate`; the composition layer moved out of the package to `cns_composition` |
| `v1.0.0` | 1.0.0 | 2026-09-11 | `01e9522387265445bbad2d8edc24eea05dd36b7a` | every enum a `RowEnum`; `CallerState.default_likelihoods` removed |
| `v0.2.0` | 0.2.0 | 2026-09-11 | `4ffcaaacb48c12eaaf822949ce1c08a1ef6e91e0` | caller, governance, perception |
| `v0.1.0` | 0.1.0 | 2026-09-11 | `9f8f3fed8c33d7bd299c715e1416bed9bcbd0a1c` | the graph substrate, and the rule |
