# STACK-Kernel read-only audit against the advancement plan's claims

Repository `wking53214/STACK-Kernel`, main `7c3fd6abbbb69b083ef2781158c2225369240f75` (2026-11-15). Read-only: a fresh clone in scratch; no change to the repository. Evidence labels: EXECUTED (I ran it), INSPECTED (read in source or docs), REPORTED (stated by the repo's own docs or CI, not run by me), UNKNOWN.

## 1. Baseline (EXECUTED unless marked)
- `cargo test --workspace --locked` on this machine (Linux x86_64, Rust from `~/.cargo`): exit 0. 1457 passed, 0 failed, 6 ignored, 180 test binaries. The 6 ignored are named and documented: two Sentinel cross-checks that need a `sentinel_os` checkout and Python, the e2e governed-limits test that needs a Python service, `shedding_reflects_load_only_for_balanced_dummy`, and the two open-finding ANC residual tests. Tree clean afterwards.
- CI on main (INSPECTED, run 43661602574): all 7 jobs green: crosscheck, workspace (clippy with warnings as errors, then tests), anc, p3-2, cns-vectors, cpp, anc-wall-clock.
- C++ tests: NOT run by me (Catch2 cannot be installed in this sandbox: apt signature check fails). REPORTED green by the `cpp` CI job ("run every registered test as the ordinary runner user, red-team programs included").
- CI actions are on floating tags (`actions/checkout@v4`, `setup-python@v5`, `rust-cache@v2`), as the interconnected repos were before I pinned theirs (INSPECTED, `.github/workflows/ci.yml`).

## 2. The plan's checklist against the repository

| Plan item | Finding | Label |
|---|---|---|
| Re-audit the FFI initialization race | A "C++ capability race" was fixed in PR #44 (changelog): `SetActiveCapabilities` checks the in-flight counter under a lock, `stack_host_set_capabilities` returns an int (0 applied, -1 not initialised, -2 refused while a transaction is in flight, -3 init failed), and the test that used to fail 30 of 100 launches no longer depends on scheduling. The C++ job passes in CI. I did not run it. | INSPECTED, REPORTED |
| Capacity and configuration handling in governed transactions | The use store has a fixed capacity; a review found a reusable capability consumed a slot before it was refused, so a holder of a few reusable capabilities could fill it and make honest requests fail. Fixed in `ebd8c65`; pinned by `refused_reusable_capabilities_use_no_slot_in_the_use_store` (exists, passes in my workspace run). `require_one_time_capabilities`, `refuse_arguments` and `require_execution_binding` are switches an operator must state; the recommended settings are on. | INSPECTED, EXECUTED |
| Demonstrate a successful governed FFI transaction | `a_valid_authorized_request_runs_and_verifies_with_stated_limitations` runs a real worker end to end and verifies the receipt as `VERIFIED_WITH_LIMITATIONS` (passes). | EXECUTED |
| Execution results derived from execution, not payload self-report | Partly. The outcome `Completed` is believed only when the supervisor itself observed exit 0 within the deadline and one valid result frame; a contradictory report becomes `Unknown`. But the result bytes are the worker's own claim and the receipt says so (`result_is_self_reported` on every completion). The request payload does not reach the worker: `args` and `resource` are digested and authorised but not delivered, and the worker is one of a fixed built-in set chosen by the kernel's operation map. | INSPECTED, EXECUTED |
| Wire `stack-authority` into the real execution path | Done inside the library: `SupervisedExecutor` runs only through `run_authorized` with an `AuthorizedAction` that only `Authority::authorize` mints; `run` and `run_observed` are refused. Not done at process level: there is no daemon, no IPC boundary, and nothing outside `stack-admission` calls it ("D2-C ... NOT implemented", README). | INSPECTED |
| An unauthorized request cannot reach execution | Tested: no capability, untrusted issuer, bad signature, wrong subject/decision/operation/resource/audience, revoked, expired, replayed, reusable-when-one-time-required, missing CNS gate; refusal tests also assert by a counter at the executor seam that no worker ran. All pass in my workspace run. | EXECUTED |
| An authorized request cannot bypass the required checks | Within `Admission::process` yes (write-ahead `authorized` then `attempted` records before the executor is called; ordering test reads the receipt file from inside the executor). In-process code that holds an `AuthorizedAction` (it is `Clone`), or builds its own `Authority`, can start a worker with no receipt records and can pick another worker kind or limits. The repo states this and pins it as a non-guarantee. | INSPECTED |
| Chain from signed decision to admission, enforcement, execution, independent receipt | Implemented as stages 1 to 8 in `stack-admission`, with a receipt log and an independent verifier tested with fresh trusted keys and the auditor's own expectations. "Independent" means a separate verifier call with separate expectations, not a separate process or party. The signed decision's own proof is an HMAC under a process-local key the kernel cannot check; the capability issuer is outside the repository and exists here only as a test fixture. | INSPECTED, EXECUTED |
| Reconcile `stack-receipt` and `stack-admission` claims against source and tests | I checked the 12 tests the README names for the central scenarios: all 12 exist at the stated file, and the workspace run passes. I did not check every row of the scenario table. | INSPECTED (12 of the table's rows) |
| Durable replay across restarts | `an_accepted_envelope_replayed_after_a_restart_is_refused` and the use-store and receipt-log recovery tests exist and pass. A restart closes executions a crash left open with a `Recovered` record and an `unknown` outcome. | EXECUTED |
| Multi-host | Not exercised and stated as BLOCKED: the replay store, use store and receipt log are single-writer by advisory lock, so two kernels on one set of files do not start. | REPORTED |
| aarch64 | The seccomp allowlist has an aarch64 syscall table, each entry held to the libc `__NR_*` value by a `static_assert`. CI and my runs are x86_64 only; "Not run here: other CPU architectures". | UNKNOWN (never run) |
| Concurrent and interrupted transactions | Tests for concurrent presentation of one envelope or one capability (executes once), kernel killed during execution (incomplete, unknown, worker dies with its supervisor), terminal write failure, attempt write failure. Present and passing. | EXECUTED |
| Failure at any stage cannot be represented as success | `AdmissionResult::Success` only for a `Completed` whose terminal record is durable; every other ending is typed. Tested by `every_ending_other_than_a_completion_is_recorded_as_itself_and_is_not_success`. | EXECUTED |

## 3. The plan's critical acceptance test
"A hostile caller must not be able to manufacture a successful execution receipt by supplying a convincing payload."

- Through `Admission::process`: INSPECTED and EXECUTED (existing tests). A payload cannot supply the result: it does not reach the worker, the outcome comes from the supervisor's own observations, the terminal and receipt records are written and signed by the kernel, and a one-time capability cannot be replayed. A hostile caller without a trusted-issuer capability is refused before any worker runs.
- Not covered by that statement: code running in the kernel's own process (documented), a compromised or buggy worker program (its frame is its own claim, documented as self-reported), and a compromised issuer key.

## 4. Findings

### F1 (Medium, EXECUTED). A guard on the success path is held by no test.
In `crates/stack-admission/src/executor.rs`, the mapping from the supervisor's report to a `RunOutcome` has the arm `O::Completed if !completed_conditions_hold(&report) => RunOutcome::Unknown { reason: "supervisor reported a completion without an observed exit 0 and one valid frame" }` (around line 665). I deleted the guard (`O::Completed if false =>`) in a scratch copy and ran the whole `stack-admission` suite: 14 unit tests, `tests/execution.rs` (13) and every other test file passed. The function `completed_conditions_hold` has its own unit test (lines 753 to 769), but no test sends a self-contradicting report through the arm that uses it.
- Why it matters: this arm is what stops a contradictory supervisor report (a "Completed" outcome with no observed clean exit or no valid frame) from becoming a success receipt. Today a different layer (the C++ supervisor and `stack-ffi`) should not produce such a report, so this is defence in depth, but it is the check the plan's critical test depends on, and nothing would notice its removal.
- Fix direction (not applied): make the outcome mapping a pure function over a `SupervisedReport` and test it with each contradictory combination, as the unit test does for the predicate.

### F2 (Documented limit, INSPECTED). No process boundary between a caller and the kernel
Nothing here is a daemon. The anti-misuse boundary stops accidental misuse, not hostile in-process code. The repo says so (D2-C, deferred, priority P2) and a test pins it. For the plan's 9.0+ target this is the largest remaining gap, and it is a design task, not a bug.

### F3 (Documented limit, INSPECTED). Results are self-reported and arguments are not delivered
The worker's result frame is its own claim; `args` and `resource` are recorded as intended, not as acted on; the worker set is a fixed built-in list. Receipts say so on every completion.

### F4 (Hygiene, INSPECTED). Floating CI action tags
`.github/workflows/ci.yml` uses `@v4`, `@v5`, `@v2`. The same fix I made in the interconnected repos applies.

## 5. What I did not do
- No C++ test run (Catch2 unavailable here), no aarch64, no second machine, no Python-side cross-check (needs a `sentinel_os` checkout and its dependencies), no Windows or macOS.
- I did not check every row of the README's scenario tables, only 12 names for the central scenarios.
- I did not attempt to write a new hostile payload; the evidence for the critical test is the repository's own adversarial tests passing plus the one deletion probe above.
- No change was made to the repository. Any fix needs a branch there, which needs your permission.
