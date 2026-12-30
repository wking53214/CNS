# Per-handoff attack matrix, from the 188 runner scenarios (CNS main 4be290b)

Method: I read all 188 scenario names and assigned each to the handoff and attack class it exercises. That assignment is INFERRED from the names (EXECUTED only for the one interruption probe at the end). A cell says which rows are the evidence, not that the attack is fully covered.

Handoffs: H1 Alpha to Zeta (KeySet into locks). H2 Zeta to Beta (lock results into a Decision). H3 Beta to Delta (Decision into a ledger entry). H4 Delta to the verifier (ledger, receipt, checkpoint, export, package, signature).

| Attack class | H1 Alpha to Zeta | H2 Zeta to Beta | H3 Beta to Delta | H4 Delta to verifier |
|---|---|---|---|---|
| Malformed or wrong type | covered: str-subclass ids, context changing between reads, look-alike observation, a Key's field types (domain rows, Alpha tests) | thin: a lock result filed under another lock's id; legacy lock result is a recorded gap | covered: contradictory Decision that skipped construction, legacy Decision without a content fingerprint, unbound append | covered: str-subclass heads, extra keys, null signature file, duplicate JSON keys, deep nesting, unreadable inputs |
| Substituted (another run, entity, stage) | covered: KeySet altered after evaluation, copied fingerprint, keys of one pack under another run's stages, alpha and zeta from one run with beta and delta from another | covered: results for another entity, another lock state, another subject, another context | covered: delta recorded another Decision quoting beta's digest, Decision altered after recording | covered: receipt for another entry, another ledger's checkpoint, substituted receipt, checkpoint, export |
| Stale or replayed | partial: a lock result zeta refused as stale; no row for a stale observation entering Alpha | covered: beta refuses to decide from a stale replay | covered: same Decision twice, second Decision for an event, replay under a fresh event, older after newer, backdated and datetime-subclass entries | covered: older signed checkpoint is refused by a consumer that requires OK, receipt for an older entry; GAP: an older signed checkpoint carries no freshness, rolled-back ledger with an older signed package |
| Forged identity or claim | recorded gap only: a pack identity is the producer's claim; origin claims are unauthenticated | covered: Decision cites a Key or a Lock that was never produced; GAP: cites a closed lock | covered; GAP: narrative forged by someone who recomputes the fingerprint | covered: untrusted, revoked, wrong-id keys; GAP: a trusted-key holder forges a receipt, hand-built receipt |
| Interrupted or partial failure | **no row** (an Alpha pack that raises is just an exception) | **no row** | covered: injected failure during append leaves the ledger as it was; GAP: a sink keeps a write the ledger lacks | covered: torn final line, SIGKILL of a producer, damage mid-file, restart after deletion |
| Concurrent use | **no runner row** (Zeta has its own thread and load tests) | **no runner row** | **no runner row** | **no runner row** |
| Stale sibling commit | manifest rows only (an older zeta installed beside the others; a checkout with an edited file; decoy dependency lists): checked at the manifest, not through the runtime path | same | same | same |

## What the audit found

Rows I could not assign to a cell: the 6 `oracle:` rows (they hold the runner's own oracle to account) and the 14 `domain:` rows mostly sit in H1.

Cells with no row (INFERRED): interruption in H1 and H2, and any concurrent use through the whole spine. The runner is single-threaded.

## One probe I ran (EXECUTED, Python 3.13, zeta cc200d7)

An `evaluate_all` interrupted between two locks (the second raises) leaves the first lock's dwell count already advanced. Retrying the same single observation then counts it twice: with `dwell_threshold=2` and ONE real observation, lock l1 opened after the retry (`open=True, changed=True`).

- Why it matters: the dwell debounce exists so one reading cannot open a lock; an interruption plus a retry defeats it.
- This is not a data-integrity break (nothing is forged), but it is a real way for a transient failure to change a decision.
- Fix directions (not applied): make `evaluate_all` atomic per entity (restore the entity's lock states if any lock raises), or have the caller treat a failed pass as unevaluated. Deduplicating by timestamp is not an option: two evaluations at the same timestamp are counted by design (Zeta's load test relies on that).

## Proposed rows, if you want them (each failing first)
1. zeta: interrupted evaluate_all does not advance any lock (needs the atomic fix first).
2. through the spine: an Alpha pack that raises mid-observe leaves Zeta, Beta and Delta state unchanged.
3. through the spine: two threads running the whole pipeline for different entities into one ledger produce a ledger that verifies and whose entries equal two single-thread runs (needs Delta's concurrency behaviour read first).
4. stale sibling at runtime: starting the runner with an older zeta on the path is refused or named (today only the manifest check sees it).
