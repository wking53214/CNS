# RACE Campaign: STACK Evidence Spine and CNS Hardening

> **Dated record. Read this first.** This is the audit as written on 2026-10-30, restored word for word on 2026-12-31.
> Its findings describe the code of that day and most have been fixed since, so do not read them as current. The scratch
> scripts it names no longer exist.
>
> Since then, on the main branches: permissions are bound to the seat that judged and to the required roster, one use is
> held under a lock, the evidence guard compares the whole record, the kernel's parts are read-only and a roster can name
> the guards it accepts, a failed write gives its approval back, CCC's write permission can be required, decisions expire,
> a roster checks what kind of gate holds each seat, and TIE ships an intake gate that the spine seats. The door naming
> the judged root is fixed in the pull request that adds this file.
>
> Still open: replay across separate ledgers is documented as a deployment requirement, not fixed. Hostile code in the
> same process is an accepted limit.

Audit date: 2026-10-30. Inspection and design only. No repository was modified, no commit, branch push or PR was made.
Experiments ran from a scratchpad against the unmodified checkouts:
`/tmp/claude-0/-home-user/df6ad1ff-6d56-5f5f-847b-1a1a26b4f785/scratchpad/race/experiments.py` and `experiments2.py`.

Evidence labels: **EXECUTED** (ran it), **INSPECTED** (read the code), **INFERRED** (follows from inspected code, not
reproduced), **UNKNOWN** (cannot be established from what is available).

---

## 1. Executive assessment

The spine's *components* are better than its *seams*. Every native repository already computes an exact, full-object
binding for the thing it judges:

| Repo | What its CNS verdict is bound to | Source |
|---|---|---|
| Conservation_Kernel | `artifact_id` + full `artifact_digest` (every proposition, producer, time) | `cns_connector.py:253 _root_content`, `:270 root_digest` |
| CCC | `{operation, every argument}` of the attempted call | `ccc/cns_connector.py:477 attempt_digest` |
| Governance_Gateway | the whole door artifact | `governance_gateway/cns_connector.py:465 artifact_digest` |
| HERALD | the source document / the claim | `herald/cns_connector.py:363 source_digest`, `:170 claim_digest` |

The CNS `Decision` that the roster issues **contains** those exact verdicts. The `DecisionGuard` that turns the
decision into a permission then **throws them away** and binds the permission to a much weaker pair: "source id + SHA-256
of the document text" (`Judged`). That one design choice is the root cause of three of the five prior findings.

The most consequential truths, in order:

1. **An approval authorizes "something about this text", not "this action".** EXECUTED: an approval for a root made of
   INFERENCE propositions registered a root asserting, as FACT, "The invoice came to $41,200.00 and is approved for
   payment." An approval for a model's INFERENCE `ingest` into CCC was spent on a *human* `record` of the same text as
   `HISTORICAL_RECORD` with `USER_ESTABLISHED` provenance.
2. **The guard trusts any roster.** EXECUTED (new finding): a two-gate `SuperGate` built from public API with pass-all
   gates issued a decision that opened the kernel's guard. The root it registered was never judged by any kernel seat.
   `Decision.issued` proves "some SuperGate in this process said yes", not "the spine's roster said yes".
3. **Guard presence is checked, not guard identity.** EXECUTED: `lambda _: True` satisfies `require_guard` and
   `require_evidence_guard`; and reassigning the kernel's *public* `ledger` and `registry` attributes after approval
   removes both guards, contradicting the kernel's own docstring.
4. **The spine is a test, not a component.** INSPECTED: the readers, the required roster, the evidence guard and the
   caller steps all live in `CNS/chains/evidence_spine.py`, an unpackaged CI script. No production consumer can import
   the policy that the scenarios prove.
5. **In-process enforcement has a ceiling.** Every guard in the spine is a Python callable inside the caller's process.
   It reliably stops honest mistakes, substituted *data* and confused callers. It cannot stop hostile *code* in the same
   process (CCC's `store.add_artifact` is public; a kernel snapshot without a signer restores roots without the guard).
   Real enforcement against untrusted callers needs a process boundary, and nothing portable exists yet: the decision
   proof and HERALD's export MAC are process-local keys (EXECUTED: a pickled decision is `issued=False` in another
   process). This is fail-closed, which is correct, but it means the spine currently works only in one process.

What is correct and should stay: CNS canonical encoding (typed, length-prefixed, injective, pinned vectors); fail-closed
handling of every exception, missing candidate and unreadable seat (no path found where an error becomes PASS);
`same_subject` for cross-seat agreement; refusal of hand-copied decisions; TIE's deterministic evidence IDs; HERALD's
separate human sign-off path; CCC's deep-copied `WriteRequest`; the CCC doors drift check; the kernel's full
`artifact_digest`; the honest GAP-as-assertion style of the harness.

**The core fix is small and lives mostly in CNS:** bind each permission to the *seat verdict* of the repository whose
action it unlocks, using the digest function that repository already exports. That closes prior findings 1 to 3 and
most substitution scenarios without new cryptography, new services, or CNS taking on business logic.

---

## 2. Source and commit baseline (EXECUTED)

All six repositories: working tree clean, local HEAD equal to freshly fetched `origin/main`.

| Repo | Commit | Date | Version |
|---|---|---|---|
| CNS | `41592fb7b6735abe140f745353c09ba3eed8e7a2` | 2026-10-30 | 2.3.0 |
| HERALD | `d08c36fabd6b47edb82bf8ff2f60cb277c0bde14` | 2026-10-30 | 0.3.0 |
| TIE | `9d860419d51c12cd07f8831b70609d6ee6f5f798` | 2026-10-30 | 0.1.0 |
| Conservation_Kernel | `428ebf487ed787fe10bf922db5f1286261dde280` | 2026-10-30 | 0.3.0 |
| Governance_Gateway | `3f1ec497c21e0b4d5349340687cf146080c6f820` | 2026-10-30 | 0.1.0 |
| CCC | `dec7f5f1d7782aac565123f6615a9c0c7b8d0962` | 2026-10-30 | 0.1.0 |

Integration workflow: `CNS/.github/workflows/chains.yml`, last changed at `0c13c9b` (2026-10-30). Harness
`chains/evidence_spine.py` run locally with the workflow's PYTHONPATH: **33 of 33 checks ok, exit 0** (29 scenarios,
3 roster-construction checks, 1 CCC doors check). Local Python is 3.13; CI uses 3.12.

Repository test suites: **not run** (pytest is not installed in this container and installing tooling was out of
scope). Their state is UNKNOWN here; every implementation package below requires running them.

Discrepancies with the earlier audit: the CNS root seat now has `require_evidence_guard` (Kernel #26, CNS #65), so
"evidence from any caller gets approval" is resolved for kernels *without* a guard, but not for kernels with a
permissive one (section 4, finding 4).

---

## 3. Actual architecture map

### 3.1 Responsibility map

| Repo | Native authority | Ships a CNS gate? | Writes in the spine? |
|---|---|---|---|
| HERALD | read source, extract claims, confidence, human sign-off, signed export | yes: `HeraldSourceGate` (ALPHA), `HeraldConfidenceGate` (OMEGA) | no (export only) |
| TIE | turn a verified HERALD export into evidence records | **no gate**: digests and `binds` only | no (returns records) |
| Conservation_Kernel | root admission, evidence registry, authorizations, ledger | yes: `CnsRootAdmissionGate` (ALPHA) | **yes**: `register_root`, `registry.add_evidence` |
| Governance_Gateway | artifact admission at a door | yes: `CnsGate` (ALPHA) | no |
| CCC | document and memory store, transitions, write permission hook | yes: `CccGate` (ALPHA, scratch copy) | **yes**: 9 permissioned doors |
| CNS | `GateResult`, `subject_digest`, `SuperGate`, `DecisionGuard` | adds `CNS:same_subject` | no |
| `chains/evidence_spine.py` (harness) | **all spine policy**: readers, REQUIRED_SEATS, evidence guard, caller steps | n/a | builds every cross-repo object |

### 3.2 Evidence flow (production code vs harness)

```
HERALD run_governed + build_handoff          [native]   export (HMAC, process-local key)
   -> TIE evidence_from_herald_export        [native]   verify_export callback, text-hash check, deterministic ids
      -> kernel_root()                       [HARNESS]  translates TIE records into kernel EvidenceRecords + Artifact
         -> registry.add_evidence            [native]   asks evidence_guard = tie_evidence_guard [HARNESS]
         -> door()                           [HARNESS]  wraps root as a Gateway artifact (payload.root unchecked)
         -> ccc_ingest()                     [HARNESS]  builds the CCC Attempt
```

### 3.3 Authorization flow

```
SuperGate(seats, required=REQUIRED_SEATS, same_subject=READERS)      [CNS + HARNESS policy]
  CNS:same_subject  compares Judged(source_id, sha256(text)) across 5 seats
  each native gate  returns a GateResult bound to ITS exact object
  -> Decision(run, seats, root, subject=Judged, proof=HMAC(process key), nonce, expires_at=None by default)
DecisionGuard(reads_root | reads_write)                               [CNS + HARNESS reader]
  authorize(decision): issued? allowed? subject? nonce unspent (process-global set)?
  __call__(obj): reader(obj) == decision.subject  -> True once
     ^ ignores the exact seat verdicts the decision carries
Kernel ledger.add_initial / CCC _require_write_permission ask the guard, then write.  [native hooks]
```

### 3.4 Data-structure map (security-relevant fields only)

| Object | Fields | Bound by native digest | Bound by the CNS permission today |
|---|---|---|---|
| Kernel `Artifact` | id, content, propositions, producer, parents, version, contract, created_at | all (`artifact_digest`) | `content` hash + the single `source_ref` |
| Kernel `Proposition` | text, epistemic_status, origin, authority, evidence_refs, authorization_refs, canonical_state, source_refs, conditions, metadata | all (inside artifact) | **none** |
| Kernel `EvidenceRecord` | id, subject_id, kind, provided_by, independent, active, detail, created_at | none of its own (no digest field) | id, kind, detail.source_id, detail.source_sha256 |
| TIE `EvidenceRecord` (frozen) | id, statement, epistemic_status, source_ref, provenance, segment, artifact_ids, notes | none exported per record | id only (membership in a set) |
| CCC `WriteRequest` | operation, args, kwargs (deep copy) | via `attempt_digest` for judged transitions | `metadata.source_id` + `sha256(args[0])` |
| Gateway `Artifact` | id, payload(root, content_sha256), provenance, status, authority, scope | all | provenance.source_id + payload.content_sha256 |

### 3.5 Gate roster and enforcement map

| Seat | Native gate | `require_*` flags used | `binding_of` passed by spine? |
|---|---|---|---|
| CNS:same_subject | `SubjectAgreement` | n/a | n/a |
| HERALD:herald_source | `HeraldSourceGate` | none | **no** |
| Conservation_Kernel:root_admission | `CnsRootAdmissionGate` | `require_guard`, `require_evidence_guard` | **no** |
| Governance_Gateway:governance_gateway | `CnsGate` | none | **no** |
| CCC:ccc.transition | `CccGate` | none exist (no `require_permission`) | **no** |
| HERALD:herald_confidence | `HeraldConfidenceGate(document=...)` | document given | **no** |
| (TIE) | none | n/a | n/a |

Seat identity is self-declared: `repo_gates.ENDS` checks only that the repo *name* may stand at that end
(`repo_gates.py:60`). Any object can sit in the "HERALD" chair.

### 3.6 Trust boundaries

- **Real boundaries today:** none between components. All five run in one Python process in the harness.
- **Data boundaries that hold:** HERALD export MAC (same process), TIE text-hash check, kernel `admit_root`, CCC
  constitution rules, CNS canonical digests.
- **Trust anchors that are just callables:** `root_guard`, `evidence_guard`, `write_permission`, every `same_subject`
  reader, every gate object.

### 3.7 Direct-call and bypass map

| Route | Blocked? | Label | Legitimate use? |
|---|---|---|---|
| `kernel.register_root` on guarded kernel without decision | blocked | EXECUTED (harness) | no |
| kernel built with `allow_unguarded_roots=True` | not blocked (GAP, flag is explicit) | EXECUTED (harness) | tests, tools |
| kernel with permissive `root_guard`/`evidence_guard` | **not blocked, and roster approves it** | EXECUTED | no |
| reassign `kernel.ledger` / `kernel.registry` (public attrs) | **not blocked** | EXECUTED | no |
| `ConservationKernel.from_snapshot` without `signer` | not blocked by guard (re-admission only) | INSPECTED, documented | restore, yes, if signed |
| CCC 9 doors with permission, after "no" | blocked | EXECUTED (harness) | no |
| CCC built without `write_permission` | not blocked, roster cannot see it | INSPECTED, documented | standalone CCC |
| `system.store.add_artifact` / `replace_artifact` | not blocked | INSPECTED | internal persistence |
| CCC `decide`, versioning, `attach_evidence`, `relate`, ... | ungated by design | INSPECTED | human actions, yes |
| any in-process `SuperGate` decision opening the spine's guard | **not blocked** | EXECUTED | no |

### 3.8 Cross-process dependency map

| Mechanism | Scope | Location |
|---|---|---|
| `Decision.proof` HMAC key | process (regenerated at import) | `super_gate.py: _ISSUER_KEY` |
| spent-nonce set | process memory | `decision_guard.py: _SPENT` |
| HERALD export MAC + `KEY_ID` | process | `herald/handoff.py`, `herald/gate.py` |
| guard one-use state | object memory | `DecisionGuard._spent` |
| CCC write permission | not persisted with store | `ccc/permission.py` docstring |
| kernel snapshot | unkeyed digest, optional signer | `kernel.py from_snapshot` |

---

## 4. Prior findings reassessed

### Finding 1: Incomplete EvidenceRecord binding: **CONFIRMED** (EXECUTED)
- Severity High, confidence High. Location: `chains/evidence_spine.py:181 tie_evidence_guard`.
- The guard checks id membership, `kind`, `detail.source_id`, `detail.source_sha256`. It ignores `subject_id`,
  `provided_by`, `independent`, `active`, other `detail` keys and `created_at`.
- EXECUTED: a record with a real TIE id, `provided_by=Actor.human("independent-auditor")`, `independent=True`,
  `active=False`, `created_at=1999`, extra detail note, was **accepted**. The honest record for that id was then
  **refused as a duplicate**: first writer wins, so evidence IDs can be squatted with false metadata.
- The kernel record is not TIE's record. The harness translates it; nothing carries a digest of the TIE record, so the
  kernel cannot show which TIE record its evidence came from beyond the id.
- Answers to campaign questions: TIE IDs are immutable and content-derived (good), unique per (text hash, kind, span,
  raw) at 96 bits (adequate as a label, not a MAC). The guard does not validate the exact TIE-issued record. Kernel
  fields after creation are frozen (dataclass frozen, `MappingProxyType` detail), so mutation is not the risk;
  **substitution at first insert** is.
- Disposition: full-record comparison in the adapter (P0-D) plus native kernel evidence checks (finding N2).

### Finding 2: Incomplete artifact/root authorization binding: **CONFIRMED** (EXECUTED)
- Severity High (Critical if deployed), confidence High.
  Location: `chains/evidence_spine.py:256 reads_root`, `:332 fresh_guard`; `cns_composition/decision_guard.py:94,106`.
- EXECUTED S3: after approval of root R, root R' with the same id, content and source but proposition p0 rewritten to a
  FACT "The invoice came to $41,200.00 and is approved for payment" (citing a real evidence id) was **registered**.
  The root seat's verdict in the same decision was bound to R (`True`) and not to R' (`False`). The binding existed;
  the guard did not use it.
- EXECUTED S4: a root with a different `artifact_id`, `producer=human("mallory")` and `created_at=2001` was
  **registered** under the same approval.
- Limit: the kernel still runs `admit_root` at registration, so R' must itself be admissible. That bounds the attack
  by the kernel's constitution, not by the roster's decision.

### Finding 3: Incomplete CCC write-request binding: **CONFIRMED** (EXECUTED)
- Severity High, confidence High. Location: `chains/evidence_spine.py:282 reads_write`.
- EXECUTED S5: approval for `ingest(text, actor=model, INFERENCE)` was spent on `record(text, actor=human("mallory"),
  epistemic_status=HISTORICAL_RECORD, authorization_basis="I say so")`. CCC stored it as `HISTORICAL_RECORD`,
  `USER_ESTABLISHED`.
- EXECUTED S6: same operation with `presentation_priority=100`, `topics=("payments-approved",)`,
  `metadata.approved_amount="4120.00"`, `confidence=0.99` was **written**.
- CCC's own rules still bound the damage: a model ingesting as `EVIDENCE` was refused natively (CCC-RATIFICATION-001,
  EXECUTED). The CCC seat's verdict *was* bound to the full attempt (EXECUTED); the guard did not use it.

### Finding 4: Guard presence vs guard trustworthiness: **CONFIRMED, broader than stated** (EXECUTED)
- Severity High, confidence High.
- (a) `ConservationKernel(root_guard=lambda a: True, evidence_guard=lambda r: True)` gets **approval** from the full
  roster; forged evidence is held and an undecided FACT root is registered (S7).
- (b) After approval, `kernel.ledger = ConservationLedger()` and `kernel.registry = EvidenceRegistry()` (public
  attributes, no private names) flip `has_root_guard`/`has_evidence_guard` to False, and an undecided root registers
  (S8). The kernel docstring says the guard "cannot be turned off after construction" (`kernel.py:74`); that is false.
- (c) New, see N1: the guard accepts decisions from any roster.

### Finding 5: Floating integration dependencies: **CONFIRMED** (INSPECTED)
- Severity Medium, confidence High. Location: `chains.yml`, 14 `actions/checkout` steps with no `ref`.
- No commit SHA is recorded in the run output, so a green run cannot say what it tested.
- Documentation drift: `chains.yml:11` says "Twenty-four scenarios ... one gap"; the file has 29 scenarios plus 4
  construction checks and **two** GAPs (README is correct).
- A pinned-manifest pattern already exists for the circuit (`stack.yml`, `contracts/warden-stack.json`, `repin`);
  the spine does not use it.

---

## 5. Newly discovered findings

| ID | Finding | Sev | Conf | Label | Location | Disposition |
|---|---|---|---|---|---|---|
| N1 | DecisionGuard accepts a decision from **any** in-process SuperGate. A 2-seat pass-all roster opened the kernel guard; the registered root was never judged by a kernel seat | Critical (in-process) | High | EXECUTED | `decision_guard.py:73-95` | P0-B |
| N2 | Kernel root admission checks evidence **existence** only. FACT citing inactive evidence: admissible (reasons `()`). FACT citing evidence about another proposition: admissible. `has_active_evidence`/`inactive_refs` exist but are unused here | High | High | EXECUTED | `kernel.py:105` `admit_root` | P0-E (native) |
| N3 | Permission is spent **before** the write. A write that then fails (NotFound) burns the approval; the honest retry is refused | Medium | High | EXECUTED (CCC), INFERRED (kernel) | `decision_guard.py:108`; `ccc` permission hook; `ledger.py:45` | P1-B |
| N4 | One-use check-then-act race in `DecisionGuard.__call__` (no lock). Forced scheduling: 26/100 CCC trials wrote 2-3 artifacts from one approval; 17/50 kernel trials registered more than one root. Default scheduling: 0/100, 0/50 | Medium (High on free-threaded Python) | High | EXECUTED (stressed) | `decision_guard.py:97-109` | P1-A |
| N5 | Spine roster passes no `binding_of`; seat verdicts are never checked against their candidates (`strict_binding` off) | Medium now, **prerequisite** for P0-A | High | INSPECTED | `evidence_spine.py:443` | P0-C |
| N6 | Gateway door's `payload.root` is never compared with the kernel root. A door naming root `000...0` was approved | Medium-Low | High | EXECUTED | `evidence_spine.py:227,262` | P2-E |
| N7 | TIE has no seat. The decision cannot attest that TIE verification ran | Medium | High | INSPECTED | `tie/cns_connector.py` | P2-D |
| N8 | All spine policy lives in an unpackaged CI script | High (architectural) | High | INSPECTED | `chains/evidence_spine.py` | P2-F, then SEPARATE |
| N9 | No portable authorization (process-local proof, nonces, HERALD MAC). Fail-closed: a decision in another process is `issued=False` | Strategic | High | EXECUTED | `super_gate.py`, `handoff.py` | P2-C, P3-D |
| N10 | Approvals never expire by default; harness decisions have `expires_at=None` | Low-Medium | High | EXECUTED | `super_gate.py decide(ttl=None)` | P1-F |
| N11 | CCC store public `add_artifact`/`replace_artifact`; kernel snapshot restore without signer skips root guard | Low as defects; defines the enforcement ceiling | High | INSPECTED | `ccc/store.py:103`, `kernel.py:193` | enforcement model (sec. 10) |
| N12 | `CccGate` has no `require_permission`; the roster can approve a write for a CCC with no permission hook | Medium | High | INSPECTED | `ccc/cns_connector.py:630` | P1-E |
| N13 | Duplicate delivery is reported as "unauthorized", not as "already applied" | Low | High | EXECUTED (harness) | `decision_guard.py` | P1-B |

No path was found where an exception, timeout, missing field or unreadable reader becomes approval. That is correct and
should be preserved by every change below.

---

## 6. Adversarial scenario matrix

Status: **HOLDS** (current code blocks it), **FAILS** (not blocked), **PARTIAL**, **N/M** (not modelled).

| # | Scenario | Seam manipulated | Status | Label | Fault lies in | Fix |
|---|---|---|---|---|---|---|
| 1 | Evidence ID reuse, altered non-hash metadata | kernel `EvidenceRecord` | FAILS | EXECUTED | adapter + native kernel | P0-D, P0-E |
| 2 | Evidence substitution keeping checked fields | first insert of an id | FAILS (squatting) | EXECUTED | adapter | P0-D |
| 3 | Proposition substitution after approval | `Artifact.propositions` | FAILS | EXECUTED | CNS guard + adapter | P0-A |
| 4 | Artifact metadata substitution | id, producer, created_at | FAILS | EXECUTED | CNS guard + adapter | P0-A |
| 5 | CCC operation substitution | `ingest` -> `record`, model -> human | FAILS | EXECUTED | CNS guard + adapter | P0-A |
| 6 | CCC argument substitution | kwargs | FAILS (CCC rules still apply) | EXECUTED | CNS guard + adapter | P0-A |
| 7 | Permissive caller-supplied guard | `root_guard`, `evidence_guard` | FAILS | EXECUTED | native kernel + adapter | P1-D |
| 8 | Guard replacement after construction | `kernel.ledger`, `kernel.registry` | FAILS | EXECUTED | native kernel | P1-C |
| 9 | Direct kernel root registration | `register_root` | HOLDS if guarded; GAP if `allow_unguarded_roots`; restore path unguarded | EXECUTED / INSPECTED | native | P1-C, enforcement model |
| 10 | Direct CCC write | 9 doors / store | HOLDS at doors; store methods open | EXECUTED / INSPECTED | native CCC | enforcement model |
| 11 | Reuse of one-use authorization | guard | HOLDS (sequential) | EXECUTED (harness) | none | keep |
| 12 | Concurrent consumption | guard `_spent` | FAILS under adverse scheduling | EXECUTED (stressed) | CNS | P1-A |
| 13 | Replay across processes | `Decision` | HOLDS (fail-closed) | EXECUTED | none (but no portability) | P2-C |
| 14 | Replay after restart | process key, `_SPENT` | HOLDS (new key per process) | INFERRED | none | P3-D when durable |
| 15 | Expired authorization | `expires_at` | HOLDS when ttl given; default never expires | EXECUTED | adapter | P1-F |
| 16 | Revoked issuer or key | issuer identity | N/M: decisions have no issuer id or key id | INSPECTED | CNS contract | P2-C |
| 17 | Unknown contract version | `Decision`, `Judged`, `GateResult` | N/M: no version fields | INSPECTED | CNS contract | P2-B |
| 18 | Serialization ambiguity | `subject_digest`, TIE id key, `sha256(text)` | HOLDS (injective encoding); TIE `"|"` join safe given fixed fields; no Unicode normalization (NFC vs NFD mismatch fails closed) | INSPECTED / INFERRED | none urgent | note only |
| 19 | Missing evidence or unavailable gate | candidates, roster | HOLDS | EXECUTED (harness) | none | keep |
| 20 | Downstream failure after approval | consume-before-write | FAILS (approval burned) | EXECUTED | CNS guard + native hooks | P1-B |
| 21 | Evidence revoked after approval, before consumption | `active` flag | FAILS (inactive evidence still admissible) | EXECUTED | native kernel | P0-E, P3-B |
| 22 | Stale approval after artifact changes | artifact | PARTIAL: text change caught, proposition change not | EXECUTED | CNS guard | P0-A |
| 23 | Duplicate delivery | guard | PARTIAL: no double write, but reported as refusal | EXECUTED (harness) | CNS guard | P1-B |
| 24 | Conflicting evidence, independent issuers | registry | N/M end to end (kernel has CONFLICTED state; CCC `detect_conflict` ungated) | INSPECTED | native | P3-E |
| N1 | Roster substitution | `Decision.issued` | FAILS | EXECUTED | CNS guard | P0-B |
| N6 | Door names a different root | Gateway payload | FAILS | EXECUTED | adapter / CNS agreement | P2-E |

---

## 7. CNS-specific recommendations

1. **Seat-bound permits (P0-A, INTEGRATE).** `DecisionGuard` gains keyword-only `seat=` and `binding_of=`. On
   `authorize`, it finds that seat's PASS verdict in `decision.run.results` and stores its `(subject, subject_digest)`.
   On call, it permits only if `binding_of(obj)` equals that pair. Existing `DecisionGuard(subject_of)` keeps working.
   Why CNS: it is generic (any repo, any action), adds no business logic, and uses only `GateResult` shapes.
2. **Roster-bound permits (P0-B, INTEGRATE).** The guard takes `required_seats=`; `authorize` refuses a decision whose
   `seats` do not include them and the bound seat. `seats` are already covered by `root` and `proof`, so no new
   cryptography. P1 adds gate-type pinning to raise the bar further.
3. **One-use under a lock (P1-A, INTEGRATE).** Three lines in `__call__`.
4. **Two-phase consumption (P1-B, ADAPT).** Optional duck-typed `commit()`/`abort()` on the guard, so a failed write
   releases the reservation and a re-sent identical request after success can be reported as already applied.
5. **Versioned shapes (P2-B, PARTIAL).** A `DecisionReceipt` shape in `cns/` (shapes-only fits CNS rule 3): schema id,
   policy fingerprint, seat bindings, root, nonce, issued/expiry. No behaviour in `cns/`.
6. **Authorization envelope contract (P2-C, PARTIAL; signing DEFER).** Schema plus canonical vectors only (section 10).
7. **Named agreement groups (P2-E, PARTIAL).** Generalize `same_subject` to several named axes (document, root),
   so door-to-root linkage is a CNS agreement and not a bespoke check.

Keep out of CNS: key custody, durable nonce stores, provenance storage, logging, policy decisions, the spine's
concrete readers (they import native repos; CNS composition imports none).

## 8. Native repository recommendations

| Repo | Change | Priority | Class |
|---|---|---|---|
| Conservation_Kernel | `admit_root`: refuse FACT/OBSERVATION evidence refs that are inactive (P0-E); subject match after suite review | P0 / P1 | INTEGRATE / PARTIAL |
| Conservation_Kernel | `registry`, `ledger` become read-only properties; fix docstring | P1-C | INTEGRATE |
| Conservation_Kernel | read-only `root_guard`/`evidence_guard` accessors; `CnsRootAdmissionGate(accept_guard=...)` | P1-D | PARTIAL |
| CCC | `write_request_digest(request)` in `cns_connector` (same content as `attempt_digest`) | P0-A helper | INTEGRATE |
| CCC | `CCCSystem.has_write_permission`; `CccGate(require_permission=True)` | P1-E | INTEGRATE |
| TIE | `evidence_record_digest(record)`; later a TIE intake gate | P1 / P2-D | ADAPT |
| HERALD | none for P0. Export MAC portability belongs to the envelope work | P3 | DEFER |
| Governance_Gateway | none; door linkage is a composition concern | n/a | NO ACTION |

## 9. Adapter and integration recommendations

- Readers become **bindings** using native exports: `root_digest`, `write_request_digest`, `artifact_digest`,
  `source_digest`, `claim_digest`. Spine roster passes `binding_of` for every seat with `strict_binding=True` (P0-C).
- Evidence guard compares the **whole** kernel record against the one translation `kernel_root` uses (P0-D).
- Spine decisions use a TTL (P1-F).
- Pinned manifest, floating canary, SHA report, scenario-count fix (P2-A).
- Conformance contract test per action repo: "the verdict digest equals `binding_of(candidate)` for the object the
  repo will consume" (P2-F).
- Package the spine policy only when a second consumer needs it (SEPARATE, deferred). Until then, P0 keeps it in
  `chains/` but makes it bind exactly.

## 10. Distributed-systems and operational recommendations

**Enforcement model (three tiers).**

1. *Integrity of data* (all tiers): canonical digests. Already sound in CNS.
2. *In-process honest wiring*: guards, exact bindings, one-use, locks, TTL. Stops bugs, substituted data and
   confused callers. Does **not** stop hostile code in the same process. P0 and P1 live here.
3. *Process boundary*: a native component that runs as its own service, owns its store, and accepts only a verifiable
   permit. This is the only real defence against untrusted callers. Direct APIs inside that service (store methods,
   snapshot restore, CCC human `decide`) then become legitimate internal or administrative operations, not bypasses.

**Portable authorization envelope (contract now, crypto later).**

| Field | Purpose | Threat addressed |
|---|---|---|
| `typ` = `cns.permit/1`, `crit` | schema and version; `crit` lists fields a verifier must understand or reject | silent misinterpretation of new security fields |
| `iss`, `kid` | issuer identity and key id | forged issuer; rotation |
| `aud` | target component and instance | permit for kernel A used on kernel B |
| `seat`, `sub`, `dig` | the bound seat, subject label, subject digest | substitution (S3 to S6) |
| `policy` | roster fingerprint | roster substitution (N1) |
| `root` | decision root | link to full verdict set |
| `jti` | nonce | replay |
| `iat`, `nbf`, `exp` | validity window, verifier applies small leeway | stale approvals, clock skew |
| `sig` | signature over the canonical encoding of all of the above | authenticity across processes |

- **HMAC vs asymmetric.** HMAC is fine inside one trust domain (one service verifies its own permits). Across
  processes or organizations, every verifier would need the secret and could therefore mint permits. Ed25519 lets
  verifiers hold only a public key. Recommendation: Ed25519 for cross-process, keep HMAC in-process. Adding a crypto
  dependency to CNS is a human decision (section 15).
- **Replay.** The consumer records `jti` in **the same transaction** as the write (unique constraint). That is also the
  fix for N3 at the distributed tier. A Python lock does not solve this across processes.
- **Revocation.** Prefer short `exp` plus a `kid` deny list over per-permit revocation lists.
- **Failure behavior.** Any verification failure, unknown `crit` field, unknown `typ`, expired or not-yet-valid permit
  is a refusal with a reason code; never a pass.
- **Placement.** CNS: schema, canonical encoding, test vectors, a pure `verify(envelope, key_resolver, now)` signature.
  Native repo: consumption and durable `jti`. Deployment: keys, rotation, trust lists.

**Concurrency.** In-process: lock (P1-A). Kernel `add_initial` and CCC doors are check-then-write; once the guard is
locked only one caller gets a yes, which is sufficient in-process. Across processes: atomic consume-with-commit.

**Reproducibility.** `contracts/spine-stack.json` (repo -> SHA). `chains` job "pinned" checks out those SHAs; a nightly
"canary" job keeps floating `main`; both print a SHA table into the job summary; a repin PR bumps the manifest when the
canary is green. Failure attribution: the canary red plus pinned green means an upstream change; scenario names already
point to the seam.

**Observability.** Each consumer records the decision reference it consumed (nonce, root, policy fingerprint, bound
digest) in its own audit trail. Correlation is by digests and nonces, not by text, which keeps source material out of
logs. CNS defines the shape only.

## 11. New architectural opportunities

| Capability | Placement | Class | Why / why not |
|---|---|---|---|
| Seat-bound permits for every STACK action | CNS | INTEGRATE | One generic mechanism any repo can adopt by exporting a digest function |
| Policy fingerprint in decisions | CNS | INTEGRATE | Makes "which roster approved this" checkable |
| Named agreement axes (document, root, action) | CNS | PARTIAL | Fixes N6 and generalizes `same_subject` |
| Stale-approval detection (re-check evidence active at consume time) | native kernel | ADAPT | Kernel already has `registry.at(as_of)` and revocations |
| Decision receipts recorded by consumers | CNS shape, native storage | ADAPT | Reconstruction months later without logs |
| Forensic reconstruction tool over native ledgers + receipts | separate tool (`tools/` or new repo), read-only | SEPARATE | Kernel and TIE already have reconstruction engines to reuse |
| Corroboration vs duplication | TIE / kernel | CONCEPT ONLY | Count distinct (issuer, source hash); `independent` flag exists |
| Conflicting evidence without forced resolution | kernel CONFLICTED, CCC conflicts | NO ACTION in CNS | Native support exists; keep it native |
| Confidence never becomes authority | HERALD | NO ACTION | Already correct: confidence is an OMEGA verdict; human sign-off is a separate path |
| Structured reason codes on verdicts | CNS shape | CONCEPT ONLY | Native codes exist (CCC-PROVENANCE-002); wait for a consumer |
| Human override that preserves history | native (kernel authorizations, CCC decide) | CONCEPT ONLY | Override receipt references the original decision root |
| TIE as a seat | TIE + roster | ADAPT | Lets the decision attest verification |
| Selective disclosure (Merkle over propositions) | n/a | REJECT for now | Complexity without a consumer |
| Evidence lifecycle CREATED..CONSUMED..REVOKED in CNS | n/a | REJECT | Evidence is not consumed; **permits** are. Keep VERIFIED/ADMITTED/REVOKED native (kernel `active` + revocations) |
| Central authorization service | n/a | REJECT | Defeats the decentralized design |
| CNS as logging framework or warehouse | n/a | REJECT | Out of role |

## 12. Prioritized upgrade roadmap

**P0: integrity and authorization**
- P0-A Seat-bound permits (CNS guard + CCC helper + harness wiring). Closes S3 to S6, S22. INTEGRATE.
- P0-B Roster-bound permits (`required_seats`). Closes N1 for public-API rosters. INTEGRATE.
- P0-C Spine passes `binding_of` with `strict_binding=True`. Prerequisite for P0-A to mean anything. INTEGRATE.
- P0-D Full-record evidence guard. Closes S1, S2. INTEGRATE.
- P0-E Kernel refuses inactive evidence at root admission. Closes S21 at admission. INTEGRATE.

**P1: reliability and trust**
- P1-A Lock in guard. INTEGRATE.
- P1-B Two-phase consume (reserve, commit, abort) and idempotent re-delivery. ADAPT.
- P1-C Kernel `registry`/`ledger` read-only. INTEGRATE.
- P1-D Guard identity checks in the kernel seat; gate-type pinning in SuperGate. PARTIAL.
- P1-E CCC `require_permission`. INTEGRATE.
- P1-F Spine TTL. ADAPT.

**P2: interoperability and reproducibility**
- P2-A Pinned spine manifest, canary, SHA report, doc drift. INTEGRATE.
- P2-B Versioned `DecisionReceipt` shape. PARTIAL.
- P2-C Permit envelope schema and vectors. PARTIAL.
- P2-D TIE seat. ADAPT.
- P2-E Named agreement axes (door to root). PARTIAL.
- P2-F Binding conformance tests per action repo. INTEGRATE.

**P3: strategic**
- P3-A Consumer-recorded receipts. ADAPT.
- P3-B Consume-time dependency re-check. ADAPT.
- P3-C Forensic reconstruction tool. SEPARATE.
- P3-D Signed envelopes and durable `jti`. DEFER until a cross-process deployment exists.
- P3-E Corroboration accounting. CONCEPT ONLY.

## 13. Implementation dependency order

```
P0-A.1 CCC write_request_digest (helper, native)        independent
P0-A.2 CNS DecisionGuard(seat=, binding_of=)            independent
P0-B   CNS DecisionGuard(required_seats=)               after P0-A.2 (same file)
P1-A   lock                                             same file; may ride with P0-A.2
P0-C   harness binding_of + strict_binding              after P0-A.2 (needs the native digest exports, which exist)
P0-A.3 harness: fresh_guard / fresh_ccc_guard use seats  after P0-A.1, P0-A.2, P0-C
P0-D   harness evidence guard full record               independent of A to C
P0-E   kernel inactive evidence                         independent; run before P0-D's scenarios are finalized
P1-C, P1-D, P1-E                                        after P0 (native, independent of each other)
P1-B                                                    after P1-A; needs small native hook changes in kernel and CCC
P2-*                                                    after P0; P2-A can start any time
```

Independent work streams: (CNS guard), (CCC helper), (Kernel admission), (harness evidence guard), (workflow pinning).

---

## 14. Copy-ready implementation packages

Every package carries the CNS standing rules (`CNS/CLAUDE.md`) into every repository it touches: branch, one commit
per numbered step naming the step, helper committed first and said so, minimal diffs, run the affected suite after
every step, stop and report on an unrelated failure, list every pre-existing test edited and why, no em dashes,
phase status at the end. Only CNS ships a `CLAUDE.md`; the others inherit these rules by this package.

### Package P0-1: Seat-bound and roster-bound permits

**Repositories:** CCC, CNS. **Order:** CCC first (helper), then CNS.

**CCC, Step 1 (helper):** `ccc/cns_connector.py`, add `write_request_digest(request) -> str`, returning
`_cns_gate().subject_digest(_judged_content(request.operation, tuple(request.args), dict(request.kwargs)))`. It must
equal `attempt_digest(attempt(op, *args, **kwargs))` for the same call. It must not require `operation in
TRANSITIONS` (so `record` gets a digest that simply differs from any `ingest` verdict).
Tests: equality with `attempt_digest` for `ingest`; differs when operation, actor, any kwarg or text differs; raises
`TypeError` for content `_judged_content` refuses.

**CNS, Step 1:** `cns_composition/decision_guard.py`, `DecisionGuard.__init__` gains keyword-only
`seat: Optional[str] = None`, `binding_of: Optional[Callable[[object], Tuple[str, str]]] = None`,
`required_seats: Tuple[str, ...] = ()`. `seat` and `binding_of` are given together or not at all (ValueError).
`authorize` additionally refuses unless: every name in `required_seats` and `seat` is in `decision.seats`; exactly one
verdict in `decision.run.results` has `gate == seat.split(":", 1)[1]`, and it is PASS and `bound()`. Store its
`(subject, subject_digest)`.
**CNS, Step 2:** `__call__` additionally requires `binding_of(obj) == stored pair` (a raising reader is False). With
`subject_of` also given, both must match. Wrap the spent check and set in a lock (P1-A).

Invariants: existing `DecisionGuard(subject_of)` behaviour unchanged; a refusal never spends; any exception is False;
one decision still opens one guard.
Tests to add (`cns_composition/tests/test_decision_guard.py`): seat missing from decision; seat verdict not PASS; two
verdicts with the seat's gate name; binding mismatch on one field; binding match permits once; `required_seats`
missing refuses; concurrent calls (8 threads, `sys.setswitchinterval(1e-6)`, 200 trials) yield exactly one True.
Acceptance: all CNS tests green; new tests fail on current main and pass after.
Non-goals: no change to `SuperGate`, `Decision`, proof, or `_SPENT`.
Rollback: revert the two commits; callers not using the new keywords are unaffected.

### Package P0-2: Spine binds exactly (harness)

**Repository:** CNS, `chains/evidence_spine.py`. **After:** P0-1.

**Step 1:** `decide()` passes `binding_of` for all five seats using native exports (`source_digest`, `root_digest`,
Gateway `artifact_digest`, `attempt_digest`, `claim_digest`) paired with each gate's subject label, and
`strict_binding=True`.
**Step 2:** `fresh_guard()` becomes `DecisionGuard(reads_root, seat="Conservation_Kernel:root_admission",
binding_of=lambda a: (DEFAULT_ROOT_SUBJECT, root_digest(a)), required_seats=REQUIRED_SEATS)`.
`fresh_ccc_guard()` likewise with seat `CCC:ccc.transition` and
`binding_of=lambda r: (r.operation, write_request_digest(r))`.
**Step 3:** new scenarios, each stated as SEAM HOLDS: proposition substitution (S3), metadata substitution (S4), CCC
`record` by a human (S5), CCC altered kwargs (S6), weak-roster decision (N1). Port the scratchpad experiments.
**Step 4:** update `chains.yml` comment counts (29 becomes 34; GAPs stay two) and README counts.

Pre-existing scenario edits expected: none should change outcome. `approved_registration` second root is refused today
by spending; after the change it is refused by spending *and* binding; facts unchanged. If any existing fact changes,
stop and report.
Acceptance: harness exits 0; each new scenario fails against current main (prove by running it before Step 2).
Non-goals: packaging the spine; TIE seat; door linkage.

### Package P0-3: Evidence binding

**Repositories:** Conservation_Kernel, then CNS harness.

**Kernel, Step 1:** `kernel.py admit_root`: for a proposition with status in `STRONG_EPISTEMIC`, refuse any
`evidence_refs` entry in `self.registry.inactive_refs(...)` with reason
`"<pid>: evidence_refs inactive: [...]"`. Do **not** add subject matching in this step (impact on existing tests is
UNKNOWN; propose separately after reading the suite).
Tests: FACT citing inactive evidence refused; active evidence still admitted; reverify of a snapshot holding such a
root now fails (state this as an intended behaviour change in the delivery record).

**CNS harness, Step 2 (helper):** extract `kernel_evidence(record, pid, source_id, text) -> EvidenceRecord` used by
`kernel_root`.
**Step 3:** `tie_evidence_guard` builds `expected = {kernel_evidence(...).evidence_id: kernel_evidence(...)}` and
permits only if `record.to_dict()` without `created_at` equals the expected one without `created_at`.
**Step 4:** scenarios: altered provider, `independent=True`, `active=False`, extra detail key, other `subject_id`: each
refused; honest record accepted; squatting no longer possible.
Acceptance: harness exits 0; kernel suite green. Non-goals: TIE digest in detail (P1, needs a TIE helper).

### Package P1-1: Kernel hardening

**Repository:** Conservation_Kernel.
**Step 1:** `registry` and `ledger` become read-only properties over `_registry`/`_ledger` (only `__init__` assigns
them today; grep tests for assignment first and stop if any exist).
**Step 2:** read-only `root_guard` and `evidence_guard` accessors.
**Step 3:** `CnsRootAdmissionGate(..., accept_guard=None, accept_evidence_guard=None)`: when given, a guard the
predicate does not accept is a TERMINAL_BREACH with a reason.
**Step 4:** fix the `has_root_guard` docstring to say what is now true.
Harness follow-up (CNS): pass `accept_guard=lambda g: isinstance(g, DecisionGuard)`; add a "permissive lambda guard
gets no approval" scenario.

### Package P1-2: CCC permission presence

**Repository:** CCC. `CCCSystem.has_write_permission` property; `CccGate(system, require_permission=False)`; with True,
a system without a permission is TERMINAL_BREACH. Harness: CCC seat built with `require_permission=True` against the
system that will be written. Note the current harness CCC seat sometimes judges a separate scratch `CCCSystem()`; the
seat must judge the system that will be written for this flag to mean anything.

### Package P1-3: Two-phase consumption

**Repositories:** CNS, Conservation_Kernel, CCC. Guard gains `commit()` and `abort()`; `__call__` reserves. Kernel
`ledger.add_initial` and CCC's permission wrapper call `commit()` after a successful write and `abort()` on exception,
only if the guard has those attributes (duck-typed, no CNS import). A re-sent identical request after commit returns a
distinct refusal reason "already applied". Tests: S20 retry succeeds after abort; duplicate after commit says
"already applied".

### Package P2-1: Reproducible spine runs

**Repository:** CNS. `contracts/spine-stack.json` (repo to SHA); `chains.yml` job `pinned` (checkout with `ref:` from
the manifest) and job `canary` (floating main, nightly); both write a SHA table to `$GITHUB_STEP_SUMMARY`; reuse
`cns_composition.repin` for bumps; a test asserting the workflow and manifest agree, as `stack.yml` does.

---

## 15. Outstanding unknowns and human decisions

**Unknowns**
- Repository test suites were not run here (no pytest). Impact of P0-E and P1-C on existing kernel tests: UNKNOWN.
- Whether any production deployment of these repos exists outside the harness: UNKNOWN. This report assumes none.
- Behaviour of conflicting evidence end to end: UNKNOWN (not modelled).
- Whether HERALD's source gate and confidence gate subject labels are stable constants suitable for `binding_of`:
  INSPECTED only partly; confirm while writing P0-2.

**Decisions for you**
- (A) Approve P0 as scoped (packages P0-1, P0-2, P0-3)? Recommended: yes. Small diffs, closes the highest-impact
  findings, no new dependencies.
- (B) Kernel evidence subject matching (a FACT may cite only evidence about that proposition). Recommended: yes, but
  as a separate step after reading the kernel suite, because it may change intended behaviour.
- (C) Crypto dependency for portable permits: (a) none until a cross-process deployment exists (recommended);
  (b) add `cryptography` to CNS for Ed25519 now; (c) keep HMAC and accept shared-secret trust.
- (D) Where the spine policy should live long term: (a) stay in `chains/` until a second consumer (recommended);
  (b) a new `evidence-spine` adapter package now; (c) split readers into each native repo now.
- (E) Default TTL for spine decisions: recommended 300 seconds; your call on the value.
