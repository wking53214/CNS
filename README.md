# cns

> **Status, checked 2026-11-12 at `main` `038eae6`.** The current release is `v5.0.0` (tag at `728eda6`, recorded in
> `contracts/cns-releases.json` on 2026-12-30); the figures below were taken at `038eae6`, before the `v4.1.0` tag. Run here in a clean checkout: 2170 tests passed, none skipped (Python 3.13: as of 2026-12-10, 2565 passed, none skipped, run in CI job `test (py3.13)` of the `ci` workflow, run 48410133353 at `ebfa813` on 2026-12-09, success, and re-run here on 2026-12-10 at `ebfa813` in a clean virtual environment with the `dev` extra; the same 2565 were run by hand at `911f4b0` on 2026-12-09) (`ruff`, `mypy` and
> `release --check` were not re-run). `chains/spine_run.py` 164 of 164 and `chains/evidence_spine.py` 56 results, 3 of
> them recorded GAPs, exit 0, both against the floating `main` of the sibling repositories (those were the counts at `038eae6`; as of 2026-12-09
> the `chains` job of the `chains` workflow, run 48386342936 at `911f4b0`, success, ran `spine_run.py` with 203 `ok` lines and `evidence_spine.py` with 63 `ok` lines, 3 of them GAPs,
> and both were re-run here on 2026-12-10 with the sibling repositories cloned together at their floating `main` (SIGNET and HERALD at the commits the workflow pins): exit 0, 203 and 63, 3 GAPs; the counts are `ok` lines counted from the output, the runners print no total); for beta and delta that is
> newer than the commits `contracts/spine-manifest.json` names, and the `spine-pinned` job is the run at those commits.
> `pip install -r contracts/install-stack.txt` resolves in a clean virtual environment. **Pins, checked 2026-11-20:** the move to
> 3.0.0 is finished and the library has gone past it. `python -m cns_composition.cns_versions` over fresh checkouts of the 36
> repositories in `contracts/cns-links.json` that could be cloned read 40 pins in 35 repositories (the current release was then `v4.1.0`).
> **Every one of the 35 repositories pins `v4.1.0`**, including the four interconnected repositories (alpha, beta, delta, zeta) and
> the earlier `v4.0.0` pins, which were all moved on 2026-11-20. Those pins are older than `v4.3.0` and `v4.4.0` and are not current: on 2026-12-10, for example, UAI-2 and Spine pin `v4.4.0` on their `main`. ZTS also pins `v3.0.0` in its `cns-3` workflow job on purpose, to hold the
> dock's acceptance of major 3. No direct pin: STACK-Kernel and p3-2-governance-research. Not read: composition-engine, WATCHER and
> synapsis (not cloneable from here), and Ecology, which was retired and deleted on 2026-11-13. This list is a snapshot from the
> checker's output, not a ledger; rerun the checker for the current state. GitHub Releases exist for `v5.0.0` (latest), `v4.5.1`, `v4.5.0` (a page that says it is not a release), `v4.3.0`, `v4.0.0`, `v2.2.0`,
> `v2.1.0`, `v2.0.0` and `v1.5.1` (read from the releases API on 2027-01-01 UTC); other tags, `v4.4.0` among them, have their text in `docs/releases/` or the changelog and no Release.

The central nervous system of the library: one package holding
the contracts every repo joins on.

Where the five-repository circuit stood on 2026-11-06 (what was checked, what it found when it ran on itself, what was
still open; older than this README and not refreshed): [docs/STATUS.md](docs/STATUS.md). Which three repositories were released from the circuit, why, and what
remains to be done: [docs/RELEASED_SEATS.md](docs/RELEASED_SEATS.md).

Contents: [Role Within ≡TACK](#role-within-tack) | [The interoperability foundation](#the-interoperability-foundation-read-this-first) | [What CNS is for](#what-cns-is-for) | [The rule](#the-rule) | [What is here](#what-is-here) | [Required gate rosters](#required-gate-rosters) | [The stack manifest](#the-stack-manifest) | [Consuming it](#consuming-it) | [Anthropic model-provider adapter](#anthropic-model-provider-adapter) | [Versioning](#versioning) | [Where the six spine repositories stand](#where-the-six-spine-repositories-stand) | [What works](#what-works) | [What does not work, or is not proven](#what-does-not-work-or-is-not-proven) | [What broke and how it was fixed](#what-broke-and-how-it-was-fixed) | [Ceilings code cannot fix](#ceilings-code-cannot-fix) | [Name disagreements](#name-disagreements) | [License](#license)

## Role Within ≡TACK

- **What it is.** The shared vocabulary: one package of shapes (gate, verdict, row, run record, digest) that other ≡TACK repositories import so they can read each other's verdicts.
- **What it owns.** The shapes and pure functions of them in `cns/`, such as `cns.gate.subject_digest`. Behavior written against the shapes lives beside the package in `cns_composition/` (the circuit runner, the stack manifest, admission checks), never inside it (`CLAUDE.md` rule 3, held by `tests/test_graph.py`).
- **What it contributes.** A common verdict (PASS, RETRY, TERMINAL_BREACH), a digest that binds a verdict to the content it judged, and cross-repository checks (the spine run, the circuit install check, the links check).
- **What it does not own.** Policy definition and authentication. The `cns` package (the shapes) judges nothing and enforces nothing: `cns.gate.resolve` only combines the verdicts it is handed into one fail-closed outcome, and the caller still decides what to do with it. A digest-bound verdict says who judged what, not that anyone may act. The receiving system keeps authority (see "How it works, and where authority stays"). Signing, signature checking, freshness and replay checking of UAI-1 envelopes live in UAI-2, not here. One keyed check in `cns_composition` takes its key from the caller (the other key there is `SuperGate`'s process-local key behind its decisions; see the next item): given an `attestation_key` that the caller holds (at least 16 bytes), `ccc_admission` checks the HMAC-SHA256 stamp CCC's handoff wrote on a record (`handoff_stamp`, vectors in `contracts/handoff-stamp-vectors.json`). It shows that a key holder wrote the record; it authenticates no producer.
- **Where `cns_composition` goes beyond shapes.** Two parts of the composition package take part in a decision when a caller wires them in, as the evidence spine script does. `SuperGate` holds a roster of other repositories' gates and resolves their verdicts into one go or no-go. It adds no judgment of its own, and its module calls itself "the one place that says go". `DecisionGuard` turns an approved decision into a one-use permission that a kernel or a store asks before it writes. It answers no after a refusal, after a first use, or for a different document. Both work inside one process: the proof that a decision was issued is a process-local key, and the record of spent decisions lives in that process (the module's own notes say so). Across processes the spine script uses UAI-2's `RemoteDecisionGuard` instead. So the diagram's line "grants no permission" is true of the `cns` package and not of `DecisionGuard`.
- **Depends on.** The Python standard library for the two packages, plus the optional `anthropic` SDK for the provider adapter. The circuit checks pull sibling repositories at pinned commits. At `6e713e5` the `chains` workflow pins HERALD by commit, version and code hash, and checks out the `main` of TIE, Conservation_Kernel, Governance_Gateway, CCC and UAI-2 (INSPECTED 2026-11-17). Two chain scripts (`chains/evidence_spine.py`, `chains/uai_to_ccc.py`) and three evidence scripts under `docs/evidence/` import `cns_interop`, which lives in UAI-2 and is not in this repository or its wheel. UAI-2 in turn depends on CNS (it pinned the tag v4.0.0 then; on 2026-12-10 its `main` pins commit `3c33217`, the `v4.4.0` tag). The two repositories therefore depend on each other: UAI-2's package needs `cns`, and these CNS scripts need UAI-2. Running the evidence spine needs UAI-2 on the Python path; without it the script stops at an import error (EXECUTED 2026-11-17).
- **Depended on by.** Many repositories import it. `contracts/cns-links.json` is the ledger (42 entries per this README, checked 2026-10-22; not re-checked 2026-11-15).
- **Verified versus declared.** Verified by tests: shapes, digest, composition rules (below). A connector existing in another repository does not mean that repository's application uses it (see "CNS connection").
- **Failure behavior.** Shapes refuse bad input with an error (for example `subject_digest` refuses subclasses of builtin types). A skipped test fails the run (`conftest.py`).

EXECUTED 2026-11-15 at `5ad55ce`: `python3 -m pytest -q` in a clean checkout, 2303 passed, no skips. The status block above is dated 2026-11-12 and was not rewritten here; its repository pin counts and test figure (2170) are older than this run. `ruff`, `mypy` and `release --check` were not run. Re-run 2026-11-17 at `6e713e5` (version 4.1.0), same command: 2298 passed, no skips. At `911f4b0` on 2026-12-09 the same command gave 2565 passed, no skips. License: Apache-2.0 (`LICENSE`).

## The interoperability foundation (read this first)

CNS is meant to be the common ground that independent systems can stand on to exchange structured, checkable objects
without becoming the same system. It is **the interoperability foundation, not the intelligence, the decision-maker
or the authority of the systems it connects.** Everything below is split into what exists today and what is only an
ambition, because the two are easy to confuse.

### The problem

Systems that were never designed to work together (different languages, vendors, AI models, databases, policies,
owners) still have to hand each other things: a request, a document, evidence, a recommendation, a verdict. Today
each pair invents its own format, its own idea of identity, and its own way of knowing whether a message was altered.
The usual fix is to put everything inside one platform, which asks every participant to give up its identity, its data
model, its rules and its accountability. CNS takes the other path: agree on a small set of contracts and let each
system stay itself.

### How it works, and where authority stays

```
  Independent system A                                            Independent system B
  (its own identity, data model,                                  (its own identity, data model,
   policies, decisions, authority)                                 policies, decisions, authority)
          |                                                                 ^
          v                                                                 |
   adapter / contract                                               adapter / contract
   (A's native form  ->  CNS shape)                                 (CNS shape  ->  B's native form)
          |                                                                 ^
          +------------>   CNS interoperability foundation   ---------------+
                           - structure: is the object well formed?
                           - identity: who made it, is it the same object?
                           - integrity and provenance: was it altered, where from?
                           - transport of the object between authorized endpoints
                           It stores no verdicts of its own and grants no permission.

  Four different things travel, and CNS never merges them:

    COMMUNICATION  ->  RECOMMENDATION  ->  DECISION  ->  PERMISSION
    CNS moves the     a system or a      the responsible   the RECEIVING system's own
    object            model proposes     system or person  policy says whether the action
                                         chooses           may happen
```

A model's recommendation is not a decision. A signed decision is not permission. A valid signature proves who made an
object and that it was not changed; it does not prove the content is true or that anyone may act on it. The receiver
keeps authority: in the reference receiver (`interop/act.py`, `interop/node/act.mjs`, both in UAI-2) an action happens only if the
receiver's **own** grant allows it, and a person's approval is bound to one decision, one action and one document.

### What CNS validates, and what it deliberately does not decide

| CNS checks (explicit, contracted) | CNS never decides |
|---|---|
| The object has exactly the declared shape and value profile | Whether the contents are true |
| That it is unchanged (canonical digest, here). Who signed it (Ed25519, checked in UAI-2, not here) | Whether a recommendation is right |
| That a reply answers exactly this object (digest binding) | Whether an action should happen |
| That a message is fresh and not replayed (checked in UAI-2 against the receiver's own ledger, not here) | Who is permitted to act (the receiver's grants do that) |
| That terms, disclosures and evidence match what was agreed | Anything on behalf of a participant's own policy |
| That native and CNS-added information stay distinguishable | Truth, fairness or safety of what is exchanged |

**Which code makes these checks (checked 2026-11-17 at `6e713e5`; decision-receipt module re-checked 2026-12-17 at `6179504`).** The table describes CNS together with UAI-1. The signature row (Ed25519) and the freshness and replay row are checks made by the UAI-1 code in UAI-2 (`cns_interop`), not by this repository. A search of the `cns` and `cns_composition` packages finds no signing key, no crypto library, no replay ledger and no network transport. One module, `cns_composition/decision_receipt.py`, builds the bytes of a signed decision receipt for STACK-Kernel's issuer to verify and calls a `sign` function the deployer supplies; the Ed25519 signing itself is not done here; the one outside call is the optional Anthropic adapter, which uses the provider's SDK. Two maintenance tools added on 2026-12-03 do reach the network: `pin_fleet` asks the GitHub API for an owner's public repositories and clones them (the `pin-drift` workflow runs it), and `pin_upgrade --execute` pushes a branch to each consumer repository that is behind and opens a pull request through `gh api`, with the caller's credentials. By default `pin_upgrade` pushes a branch named `ccr-pin-upgrade` and never merges; nothing in it refuses `--branch main`, so a caller who passes that pushes to main. No workflow here runs it. "Transport" in the diagram above is likewise UAI-2's. What this repository's own packages check is shape, the content digest and digest binding (`cns.gate.subject_digest`, `GateResult.binds`).

Validation is not judgment. Integrity is not truth. Identity is not permission. Interoperability is not authority.

### How it relates to UAI-1, and how AI providers and agents connect

`cns` holds the shared shapes. **UAI-1** is the signed-message protocol built on those
shapes. It was developed here and now lives in its own repository, github.com/wking53214/UAI-2 (`docs/interop/README.md`
says what moved); its specification is `docs/interop/UAI-1.md` there. It exists so a system outside the process, in any language, can exchange requests, terms, selective disclosures and
decisions. AI models and independent agents connect through **adapters**: an adapter turns a provider's answer into a
`recommendation`, read by a strict parser that refuses anything beyond verdict, reasons, evidence and an escalation flag.
The decider's own policy may lower the recommendation, a grant decides whether anything may be done, and a person may have to approve. UAI-1 provider clients exist for Anthropic, Google Gemini, OpenAI (ChatGPT models), Copilot (through GitHub Models or Azure OpenAI), Groq and Cloudflare Workers AI. Their local wire-format tests do not establish live interoperability. On 2026-11-12 the Anthropic, Gemini, Groq and Cloudflare Workers AI routes each answered one live call, recorded in UAI-2's `docs/EVIDENCE.md`; the OpenAI, GitHub Models and Azure OpenAI routes have not been run live. The separate Anthropic composition-layer adapter documented below has been exercised with one explicitly authorized live request (REPORTED: no record of that request is kept in this repository; `scripts/anthropic_smoke_test.py --execute`, described below, makes one). That result is separate from the UAI-1 live runs above and does not establish live interoperability for other providers.

### Where it sits in ≡TACK

≡TACK is the whole library of repositories, many of which decide something. CNS gives them one vocabulary so one can read
and check another's verdict. It is not a governance engine: governance components (HERALD, TIE, Conservation_Kernel,
Governance_Gateway, CCC and the Warden circuit) make their own decisions in their own repositories, and CNS holds only the
shapes they share. The evidence spine, below, shows one document crossing five of them.

### Where this fits

What goes in: a decision from any repo that joins CNS, written in the shared shapes (a record of what was decided, where it started, and what the outcome was). What comes out: a verdict (pass, retry or terminal breach) that another repo can read and check without inventing its own format. CNS does not make decisions itself. It is the shared rulebook, and it is for people who maintain a repo that has to trust another repo's verdict.

### CNS connection

CNS is shared infrastructure that several systems use, not a stage in one pipeline. Each connected repo has a connector that expresses its verdicts in CNS's shapes by importing `cns`. Nothing is sent to CNS over a network, and CNS runs no service. For some repos, CNS's composition package has a module that reads those verdicts. The ledger in `contracts/cns-links.json` lists 42 repositories: 37 two-way, 4 exempt and 1 hub (this one). A connector existing does not mean the application uses it, and a passing check is not permission to act. See "Where the six spine repositories stand" below for what was built, tested and used.

### Implemented today, and what is not

The rows about UAI-1 and provider clients describe code that now lives, and is tested, in github.com/wking53214/UAI-2.

| Implemented and tested (here, or for UAI-1 in UAI-2) | Experimental, partial or absent |
|---|---|
| UAI-1 envelope, strict wire reading, canonical digest, Ed25519 (pure Python, or OpenSSL with a frozen production profile) | No second, independently written implementation by another team has been run against the suite |
| Python and Node implementations that agree on shared vectors and on a conformance suite | Node shares the PostgreSQL ledger but not the PostgreSQL policy store or audit chain, and has no quorum-commit mode |
| Receiver-owned grants, approvals, single-use permits, hash-chained audit in Python **and** Node (differentially tested) | Delegation is deliberately not built |
| Replay protection in the real action path: file, SQLite or PostgreSQL ledgers, leases and fencing tokens | No HSM or OS keystore support (an external signer hook exists; nothing hardware-backed was tested) |
| Receiver policy and audit shared across hosts through PostgreSQL | Not distributed consensus: one PostgreSQL primary, as available as that node; asynchronous standbys can lose a write |
| Transport profiles, with TLS 1.3 mutual authentication implemented and tested over real handshakes | OCSP, certificate transparency, post-quantum and traffic-analysis resistance are not provided |
| JSON Schema, a versioned error registry and a stand-alone conformance runner (`contracts/uai1/`) | Provider interoperability: live for 4 of 7 routes (one run, 2026-11-12); OpenAI, GitHub Models and Azure OpenAI not run live |
| Provider clients for Anthropic, Gemini, OpenAI, Copilot, Groq and Cloudflare Workers AI, behind the adapter boundary | Authenticated transport is not required for same-host use (`local-process` profile) |

The honest summary and the scored assessment are in `docs/interop/UAI1_R4_ASSESSMENT.md` in UAI-2.

### Starting your own implementation

Another team can implement UAI-1 without reading CNS code. These paths are in github.com/wking53214/UAI-2:
`docs/interop/implementers/README.md` is the guide, and
`contracts/uai1/` holds the schema, the error registry, the conformance suite and `run_conformance.py`, which runs any
implementation (given a small adapter program) against the suite using only the standard library. Runnable examples are
in `interop/examples/` (Python, Node and a provider adapter). Security profiles, and which suit which deployment, are in
`docs/interop/SECURITY_PROFILES.md`.

### What CNS is not meant to become

Not a central intelligence, not a governance product, not a source of truth for the systems it connects, not an
authority that grants permission, and not a platform participants must join. If a change would move CNS into deciding
or authorizing, the right response is a separate component that sits beside it.

## What CNS is for

The library is many repositories, and many of them decide something: whether a change may merge, whether a document
may be stored, whether a claim may be used. CNS exists so that they decide in one shared vocabulary. It holds the
shapes of a decision (a gate that runs before an action, a gate that judges its result, and the three answers PASS,
RETRY and TERMINAL_BREACH), so one repository can read and check another's verdict without the two inventing a
protocol between them.

Three aims follow from that. Each is measured rather than claimed:

- **One rule, carried by a type.** The library's governing constraint is a gate with two ends: an origin condition
  checked before anything runs (ALPHA) and an outcome condition checked on the result (OMEGA), with a failing check
  aborting rather than repairing. Measured on 2026-09-12, no repository implemented both ends; the ordering had lived
  only as a convention and drifted. `cns.gate` makes the end a gate runs at a declared property, because a convention
  cannot carry an invariant across twenty repositories and a type can. The full argument is in `cns/gate.py`.
- **One copy of each shared shape.** A class two repositories share lives here once and is imported, not copied. The
  copies that remain are counted (ghost-buster's `kernel_shadow` and `drifted_contract`; the baseline was 84 sites
  across six of ten repositories on 2026-09-11), and the aim is zero. `docs/ROADMAP.md` tracks it.
- **Proof across repositories, not only within them.** Each repository's own suite proves that repository. CNS adds
  the checks no single repository can make about itself: the governance circuit (Warden and its seats, joined by
  `cns.stack`, below) checks a code change against pinned checkouts, and the evidence spine checks that a document
  stays the same document as it passes from one repository to the next.

How far this has got is in `docs/STATUS.md` and in "What works" and "What does not work, or is not proven" below.

### The evidence spine

`chains/evidence_spine.py` runs one document through five repositories, in order:

| hop | what it does with the document |
|---|---|
| HERALD | reads it and extracts claims, judging the document first and then each claim |
| TIE | records HERALD's signed export as evidence, and refuses an export that was changed; its intake gate (`TieIntakeGate`) reports which |
| Conservation_Kernel | judges a root artifact built from that evidence before it becomes ancestry |
| Governance_Gateway | judges the artifact at its admission door |
| CCC | judges the attempt to ingest the document into its store |

The table is the order the script runs, not a set of shipped handoffs. HERALD to TIE is a real handoff: TIE verifies
HERALD's signed export itself. None of the five repositories ships the step from TIE evidence to a kernel root, or from a
kernel root to a gateway artifact. The [Spine](https://github.com/wking53214/Spine) repository does, and the script takes
those steps, the one from the document to CCC's attempt, and the readings for five seats from it, at the commit
`.github/workflows/chains.yml` pins. Spine's own policy tests lock the rules they hold, and a change there reaches
this script only when the pin moves. The script passes in the deployment's choices (the kernel's guard, the door's
authority), reads TIE's intake seat itself, and builds the weakened kernels some scenarios need. Spine has no running
service.

Each of the five is tested alone and binds its own verdict to what it judged. What no single suite can see is the
seams: whether the document that reaches the last door is the one HERALD read, and whether a verdict at one hop says
anything about the next. The spine holds the six gates in one roster (`SuperGate`), TIE's intake among them, refuses a decision unless every
seat judged the same document (`same_subject`) and the kernel and the gateway's door name the same kernel root
(`same_root`, built with `SuperGate(also_agree=)`), holds for a person a document that states other amounts than
one CCC already holds under the same reference number, or money that cannot be read well enough to compare, or repeats one word for word
(`cns_composition.held_records`), and turns an approved decision into a one-use permission
(`DecisionGuard`) that the kernel needs to register a root and CCC needs to write. A refused decision, or one written
by hand, opens nothing.

Required before the held-document comparison runs for real: a way to release a held document. Nothing here lets a
person do it; the only release is the check a caller passes in, and the script passes one only to show that it works, so
a held document stays held. A release has to come from a named person, say who released it and why, and be kept with
the record.

Not yet in the Spine library: the root comparison (`same_root`) and the held-document comparison are wired up in this
repository's spine script, not in Spine. A system built from Spine's hand-offs and readers does not get either unless it
adds them to its own roster. They are to move there when a system is built on Spine.

The same approval also leaves the process. In the PORTABLE scenarios the roster signs its decision as a UAI-1
message (`cns_interop`), and the kernel and CCC act on it through a `RemoteDecisionGuard` that holds only the
roster's public identity, the identity it acts for and a shared ledger file, so a separate program can check the
approval and spend it once. Neither the kernel nor CCC changed.

One use holds per ledger, not across ledgers. A deployment must have every process that can act on one decision share
ONE ledger, and must not start a second ledger for the same operator: a process with its own ledger accepts an approval
another one already spent, and the spine records that as a GAP. CNS cannot enforce this, because a ledger's identity
belongs to the party that keeps it and to the deployment.

The script then breaks the run at each seam (a document relabelled, an inflated invoice, an export edited after it was
signed, a decision copied by hand, a direct write after a "no") and states what must happen. A seam that holds is a
scenario that must keep holding. A seam that nothing checks is stated as a GAP, an assertion and not a skip, so the day
a repository starts checking it the script goes red and the fact is updated on purpose. Three GAPs are recorded: a
kernel built without its root guard and called directly registers a root the roster refused, a kernel built
without its evidence guard takes evidence TIE never produced, and a process acting on a signed approval with a
ledger of its own (not the shared one) accepts an approval already spent. The `chains` workflow runs the spine every day and on pull requests that
touch the decision core; "Where the six spine repositories stand" below gives its latest result. The spine does not
cover ZTS, sentinel_os or GSA-815, and it speaks for CCC only as far as CCC's gate and write permission go.

### The decision spine

`chains/spine_run.py` runs `interconnected_alpha`, `interconnected_zeta`, `interconnected_beta` and `interconnected_delta`
for real (Keys, Locks, a Decision, a hash-chained ledger entry) and checks their seams with `cns_composition.spine_trace`,
in two modes. Alpha is a domain-blind core plus packs (`alpha.packs.pediatric_vitals`, the reference pack, and
`alpha.packs.service_health`, an unrelated second one); the `domain:` scenarios run the second pack through all four stages and
refuse an invalid pack, an out-of-bounds threshold, an undeclared key and a repeated name. A pack's identity travels in the existing
`origin.transformation` text, so it is bound by the digest but is the producer's own claim: nothing here authenticates it.

- **Lenient** (`problems`, `root`): takes the digests and summaries a caller read off the objects. It cannot tell a run
  from a fabricated account of one: four stages stating whatever agrees with itself return no problems and a root.
- **Strict** (`strict_problems`, `strict_root`): takes each stage's content as its connector produces it with a pipeline
  context (`spine-context/1`: `schema`, `entity_id`, `event_id`, `run_id`), recomputes every digest itself, and
  requires one context across all four stages, each stage naming the digest of the stage before it (zeta's results and
  beta's Decision name alpha's KeySet, beta names each of zeta's lock results, delta names beta's Decision, whose
  fields its embedded copy must equal), the Decision citing only Keys alpha listed as present (`present_names`) and
  Locks zeta evaluated, and the ledger entry recorded under the same run and event. A missing field is a problem, not
  a skip. The strict root is domain-separated (`spine-trace/2`) and is never a native digest of any stage.

CNS applies no decision policy here: it does not say which Key should be present, which Lock should open or whether
the Decision is right, and `present_names` is stated by alpha so CNS never re-implements zeta's confidence rule. What
the strict check takes, and what each part is worth:

- **A delta verification receipt** (`chain=`; the `chain_verified` boolean is a deprecated alias that warns and is never
  evidence). Delta issues the receipt (`delta.cns_connector.verification_receipt`) only when its own chain verifies and a
  checkpoint held outside the ledger is still contained in it; an empty, mistyped or foreign checkpoint gets none. CNS
  reads the receipt once and checks it against the contents it already holds: exactly ten plain-str keys (`schema`,
  `entry_digest`, `index`, `entry_hash`, `previous_hash`, `ledger_length`, `ledger_head`, `checkpoint_length`,
  `checkpoint_head`, `context`), each value of its exact type (a str or int subclass is refused), the entry digest is the
  digest of the delta content given, `entry_hash` and `previous_hash` are the delta content's own, the context is the
  run's, `0 <= index < checkpoint_length <= ledger_length`, the heads are 64 lowercase hex digits, the ledger head is the
  entry's hash when the entry is the last, and the checkpoint head is the ledger head when the checkpoint covers the whole
  ledger, and the checkpoint head is the entry's own hash when the entry is the last one the checkpoint covers. Without a
  signature (next bullet) the receipt is not authentic: a hand-built consistent one passes.
- **An optional signature on the receipt** (`receipt_signature=`, `verify_receipt_signature=`, `require_signed_receipt=`; all
  keyword-only and off by default, so an unsigned run and its root are exactly what they were). `receipt_signature` is an
  exact non-empty `bytes` over `receipt_signing_input(chain)` (the domain `delta-ledger-receipt-signature/1\n` then the
  receipt as canonical JSON, identical to delta's function; a string with no strict UTF-8 encoding is refused). The
  deployer hands CNS `verify_receipt_signature`, a callable(signing_input, signature) -> bool built from the keys it
  trusts; CNS holds no key, no trust list and no crypto, calls it once per evaluation, and counts only the answer `True`.
  Each of these is a named problem: a signature without a verifier, a verifier that raises or answers anything but `True`
  ("receipt signature does not verify"), a malformed signature, a verifier supplied with no signature (with or without `require_signed_receipt`: supplying
  one says the receipt is meant to be authentic, so stripping the signature is not a downgrade), and
  `require_signed_receipt=True` with no signature and no verifier. A root
  issued with a verified signature records it and differs from the unsigned root of the same receipt. With
  `require_signed_receipt=True` and a verifier that trusts only the real key, a hand-built consistent receipt is refused,
  because its author cannot sign it. What remains: a holder of the key can sign a receipt for a ledger that does not exist
  (the signature says who vouched, not that the ledger is real), and the key, the trust list and its revocation are the
  deployer's, outside CNS.
- **An optional checkpoint held outside the ledger** (`held_checkpoint=(length, head)` or `{"length": ..., "head": ...}`,
  supplied by the caller from storage the ledger's producer cannot write). The receipt's `checkpoint_length` and
  `checkpoint_head` must then equal it exactly; a ledger that was tampered with, rechained and given a fresh checkpoint is
  refused (it is read and validated once per call, and that one snapshot is both compared and recorded in the root). Without it nothing CNS holds can tell that receipt from an honest one, and behaviour is exactly as before (a
  recorded gap). With it, what stays undetectable is a tampering the held checkpoint does not cover (entries after its
  length), a held checkpoint the attacker can also write, and a checkpoint taken from the ledger being checked.
- **An optional recomputation of alpha's KeySet fingerprint** (`keyset_fingerprint_of`, built by the caller from zeta, which
  owns the rule; CNS imports nothing from zeta). The runner supplies it. Without it only the fingerprint strings alpha,
  zeta and beta carry are compared, and substituted alpha content that copies the original string passes. The callable is
  asked once per evaluation (each `strict_problems` or `strict_root` call asks afresh and remembers nothing; a verifier that lies across two separate calls is the caller's trust), a root issued with it says so, and
  `require_keyset_verifier=True` makes its absence a named problem (the default keeps existing callers working).
- **A KeySet fingerprint and a content fingerprint compared as carried.** Zeta records the fingerprint of the KeySet it
  evaluated; beta's `content_fingerprint` (13 of a Decision's 16 fields; `decision_fingerprint` covers five and is
  unchanged) is compared between beta's content and delta's embedded copy and never recomputed in CNS.
- **A `content_fingerprint` on every Decision.** Strict verification refuses beta's content, or delta's embedded copy,
  that carries none: a legacy Decision, or one whose fingerprint was blanked, has lost the claim that its fields were not
  edited. This is strict mode only; the lenient `problems` and `root` are unchanged.
- **An optional alpha `origin`** (source, producer, observed_at, collection_context, transformation), checked for form and
  for `observed_at` not being later than the Decision. It is the producer's own claim.

Recorded limits, none of them hidden, each one a scenario marked GAP or stated here:

1. There is no authorship key in CNS. Contents made up by someone who recomputes every digest and fingerprint (all public and
   keyless) and writes a consistent receipt pass unless the caller requires a signed receipt and trusts only the real key
   (`require_signed_receipt`), so an unsigned receipt detects mistakes and partial forgeries, not an author. The signature
   closes the forged-receipt gap only for a verifier that trusts only real keys (limit 8).
2. `LockResult` fields (`keyset_fingerprint`, `stale`, `entity_id`) are caller-settable, and an empty `entity_id` is
   accepted as legacy: a lock result for another entity with the id stripped is decided. Beta refuses one that names
   another entity.
3. CNS holds no checkpoint, no ledger and no storage. Delta has a file store and a checkpoint store (a process kill is
   tested, with a real `SIGKILL`; an OS crash or power loss is not), but a checkpoint is only as trustworthy as the place its
   holder keeps it: one kept in the same directory as the ledger file is not independent, because whoever can rewrite one
   can rewrite the other and the two then agree (limit 10). A ledger with no context does not check fingerprints at
   append; its entries cannot be bound to a run.
4. `content_fingerprint` is keyless: a forger who rewrites a narrative and recomputes it (its function is public) passes.
5. `origin` is the producer's own claim; CNS checks its form and order only.
6. A Decision records the union of the locks its rule cited, not which the rule required open and which closed, so a
   Decision citing a closed lock passes. And a native stage can still compute a result from a foreign input in memory;
   the result is refused when it is bound, recorded or verified, not when it is computed.
7. A ledger's sink runs before the ledger changes, so a sink that writes to its own store and then fails leaves a write the
   ledger does not have (a scenario shows it). Delta's contract: the sink must be idempotent, keyed by the entry's hash, and
   the caller reconciles; a retry hands it the same entry. And an unsigned receipt written by hand with fields that fit
   each other (limit 1) passes: only where the checkpoint is kept, or a signature the deployer's key made, tells it from delta's.
8. A signature says who vouched, not that the ledger is real. With `require_signed_receipt` and a verifier that trusts only
   the deployer's real keys, a hand-built receipt is refused; a holder of a trusted key can still sign a receipt for a ledger
   that does not exist (a `signed: GAP` scenario), and the keys, the trust list, rotation and revocation are the deployer's,
   outside CNS. A key identifier is a label, not a secret.
9. A signature carries no freshness. An older, complete, validly signed package (checkpoint, receipt signature, contents)
   put back with the ledger file cut to match verifies and yields a root for the older state, and an older signed
   checkpoint over a longer ledger is reported by delta's `reconcile` as `UNWITNESSED_TAIL`, not refused (two `store: GAP`
   scenarios). A counter, a clock or a monitor that remembers the newest checkpoint is the deployer's.
10. Independence is the caller's. `held_checkpoint`, delta's `reconcile` and `verify_package.py` are only as strong as the
   storage the checkpoint came from, and the trust list the keys came from. A checkpoint beside the ledger file it protects,
   or a trust list from the producer, agrees with whatever the producer wrote.

The `chains` workflow runs 209 scenarios (counted from the runner; as of 2026-12-09 the `chains` job, run 48386342936, success, printed 203 `ok` lines for `spine_run.py`, and a local run on 2026-12-30, after six `rules:` scenarios were added, printed 209): seven lenient, and 202 more (the strict ones, the oracle and
the manifest checks held to account with real objects, the signed receipts, the durable store, the verify command and the
domain packs). Of the
209 in all, 51 are checks that hold, 145 are attacks (63 problems, 82 refusals)
each stating the problem or refusal that must answer it (the boundary that should refuse it, the problems it must name, the
only extras it may add; four of them, a context that changes between reads, a list a caller mutates after recording, a list
that changes between reads and a checkpoint that answers honestly once, must come out clean because the record must not
change), and the thirteen gaps stated as facts that go red the day they close (authorship, a hand-built receipt, a keyless content
fingerprint, a cited closed lock, a KeySet swapped when no recomputation is supplied, the sink's
own store, a rewritten ledger with a fresh checkpoint when none is held outside it, a truncated export and a rewritten, rechained export
when no checkpoint is held outside, a holder of a trusted key signing a forged receipt, an older signed checkpoint, and a
ledger rolled back to an older signed package: limits 1, 8 and 9, and a pack identity that is the producer's own claim); 13 of the first 106 verify delta's public `export` with `verify_export` and a checkpoint held
outside the ledger, or follow zeta's entity check. Fourteen scenarios (`signed:`, with two `keys:`) sign the receipt through delta's hook with the
reference keys of `chains/receipt_keys.py` and hold the trust list, revocation, rotation, an edit of each of ten fields after
signing, and the byte-equality of CNS's and delta's signing inputs; nineteen (`store:`) use delta's file store and a separately kept signed checkpoint: fourteen run a producer and a fresh
consumer as separate processes, including a `SIGKILL` and a hand-off damaged in four ways, which only the consumer's CNS step can refuse (its printed root is also compared with a `strict_root` computed in-process), and five make the store with a producer process and then try a restart and a checkpoint write in-process (a restart after entries were deleted or the history rewritten is refused, a checkpoint that does not extend the stored one is refused, the README's own restart recipe after the file was deleted cannot launder the loss, an honest restart carries on); twenty-six
(`package:`) run `make_package.py` and `verify_package.py` as two processes. The scenarios attack the receipt itself
from delta's real one, and delta's refusal of a checkpoint (one sentence for five causes) is explained by the runner's own
wrapper, which works the cause out from the ledger and the checkpoint it was given. That label is the runner's inference, not
delta's statement, so it can name the intended cause while a different guard did the refusing. The empty-checkpoint scenarios
are built so that removing the length-0 guard turns them red (a checkpoint of length 0 with the ledger's real head; delta's
coverage check may still refuse such a checkpoint, and then they fail on the missing cause label instead), and each guard they
depend on was removed in a scratch copy of delta to see them fail. A scenario table row must be an `Expect`; a plain string is a `TypeError`
when the script loads.
Each scenario declares an `Expect` (`chains/spine_oracle.py`): the problems it requires, the only extras it may add, texts it
forbids, and whether it is clean, a problem, a refusal or a gap. A missing required problem, an unlisted extra problem, an
unexpected success, an undeclared crash, a refusal that changed the ledger it guarded, or a `refused` scenario with no refusal of its own attack call (recorded per scenario and per thread, so another scenario's or another thread's refusal does not count) fails the scenario; the oracle has
its own tests in `tests/test_spine_oracle.py`. The scenario run on the manifest's commits is `spine-pinned`: a second job runs
the same scenarios on exactly the four commits `contracts/spine-manifest.json` names, after `cns_composition.spine_manifest`
has held every pin and checkout to that file, on Python 3.10 (the floor) and 3.12. The checkout check refuses an edited, untracked, index-hidden (--skip-worktree, --assume-unchanged) or ignored importable file
(a planted `__pycache__/x.pyc`); the 3.10 TOML fallback refuses any line separator TOML does not know (U+2028 and the like).

**Signed lock results.** Zeta can sign each lock result it makes, and beta can check those signatures before it decides. Both take a callable the deployer supplies and hold no key. Three scenarios (`signed lock results:`) run it with the reference keys of `chains/receipt_keys.py`: a run with a signer and a checker plugged in decides, every lock result verifies, and the Decision equals the unsigned run's; a lock result signed by a key the checker does not trust is refused, no Decision is made and the lock states are put back; a checker with no signer is refused before any lock state changes. What this does not show: signer and checker run in the same process here, so code in that process can still sign a fake (the `signet:` scenarios below move the signer into its own process); with no checker plugged in beta behaves as before and that setup is unprotected; keys, trust and revocation are the deployer's; and nothing authenticates the readings alpha was given. The delta side (the outside anchor for signed checkpoints) is documented in that repository and is not exercised by this runner.

**Evidence record.** `python -m cns_composition.evidence_bundle --stack STACK [--python PY ...] [--out FILE]` writes one JSON record of what was checked: the manifest as read, the CNS commit and whether its checkout is clean, each repository's expected and actual commit, cleanliness and tags, every problem the manifest check finds, and, for each interpreter named, the runner's counts and each repository's own suite summary. It carries no clock, host or path, so the same checkouts give the same record, and `bundle_digest` (SHA-256 of the canonical JSON) lets `verify` refuse an edited one. The digest is a label for comparison, not a MAC: anyone can write a record and its digest, so the record shows what was run on one machine, not that the machine reported truthfully. Exit 0 when the check is empty, the CNS checkout is clean and every run exited 0. The record's own `not_established` list says what it cannot show.

**A production profile for the strict check.** The strict check verifies that four contents agree and chain; it does not show who produced them. A deployer who uses it as a gate sets three things, none of which is the default: a signed receipt (`require_signed_receipt=True` with a `verify_receipt_signature` built from the keys the deployer trusts; `--require-signed` in `chains/verify_package.py`), a checkpoint kept where the producer cannot write it and handed to the check as `held_checkpoint` (and to `verify_export` as `checkpoint=`), updated only forward with `CheckpointStore.write(cp, history=ledger)`, and Zeta's own recomputation of Alpha's KeySet fingerprint as `keyset_fingerprint_of`, with `require_keyset_verifier=True` so that leaving it out is a named problem instead of a silent skip. That closes the rewritten-ledger, truncated-export and hand-built-receipt gaps for whoever sets it. It does not close freshness by itself (the held checkpoint must be the newest one the deployer has, see Delta's README), key custody (a trusted-key holder can still sign a forged receipt), or authorship (the digests are keyless). The owner's decision on each recorded gap is in `docs/decisions/2026-11-14-spine-recorded-gaps.md`.

**Holding a Decision to its rule.** A Decision records the locks its rule cited, not which the rule required open and which closed, so the four contents alone cannot show that a cited lock was in the wrong state. A verifier that has the decision rules passes `decision_rule` (a callable from `decision_id` to that rule's `decision`, `open_locks` and `closed_locks`, built from rules the verifier trusts) and `require_decision_rule=True` to `strict_problems` or `strict_root`. The verdict must then be the rule's, the cited locks exactly the rule's, and each lock recorded in the state the rule requires. Off by default. It holds the Decision to the lock states the contents record, so a forger who rewrites those records as well is not caught by it: that is the fabricated-contents gap, which signing closes (the production profile above). It does not re-run rule priority, and `chains/verify_package.py` does not take rules.

### Verify a package

A run of the spine can be handed to someone else as files and checked there, by a command that trusts no object the
producer ran. `chains/make_package.py` is the producer (it runs the real pipeline); `chains/verify_package.py` is the consumer.

```
python chains/make_package.py PACKAGE_DIR --checkpoint-dir CHECKPOINT_DIR --trust-out TRUST_JSON
python chains/verify_package.py PACKAGE_DIR --checkpoint CHECKPOINT_DIR/checkpoint.json --public-keys TRUST_JSON --require-signed [--entry INDEX]
```

`PACKAGE_DIR` holds `export.json` (delta's ledger export), `receipt.json`, `signature.json` and `contents.json` (the four
stages' contents). The checkpoint is written to a separately named directory because a checkpoint beside the ledger it
protects is not independent; the consumer must be given it from storage the producer cannot rewrite. `TRUST_JSON` is
`{"keys": {key_id: 64 hex characters of an Ed25519 public key}, "revoked": [key_id, ...]}`; the keys and the signature
envelope (`key_id:` then the signature) are the reference deployer's in `chains/receipt_keys.py`, not delta's or CNS's.
Revocation is by id, so a trust file that could be read two ways is refused (exit 2): one public key under two ids, a
revoked id that names no trusted id, an id twice in the JSON, or an id outside ASCII.
Run from a checkout with the four spine repositories importable (the same `PYTHONPATH` the runner uses).

The command verifies one entry of the ledger: the last, or the one `--entry INDEX` names (0-based). A receipt for any
other entry is refused, naming both indexes, so a validly signed receipt for an older entry cannot be presented as the
newest; the summary line says which entry and run it verified. A JSON object with a key twice in any package file (or
the checkpoint) is refused with exit 1, naming the file and the key.

The rule is enforced, not a convention: if the real path of `--checkpoint` or `--public-keys` is inside `PACKAGE_DIR`
(a copy, a symlink in the package to a file outside, a symlink outside to a file inside, a `..` path, or a hard link to a
file the package holds), the command exits 2 with a message saying so, before it reads anything.

Exit codes: `0` verified, with one line (`verified: root=... entries=N checkpoint=N entry=I run_id=... event_id=... receipt_signature=verified`, or `absent (allowed)` under `--allow-unsigned`); `1`
refused, each named problem on stderr; `2` a usage error or an input that cannot be read (a missing file, text that is not
JSON, a trust file of the wrong shape, JSON nested too deeply to parse); a nesting the digest steps cannot walk is a named
refusal (exit 1), never a traceback. The command reads the checkpoint with delta's `CheckpointStore` (its signature is
verified under `--require-signed`, and whenever the file carries one), rebuilds the ledger with `delta.verify_export` against
that checkpoint, asks delta for the receipt it would issue for that ledger and requires `receipt.json` to equal it, and then
runs `strict_problems` on the four contents with that receipt, the checkpoint as `held_checkpoint`, zeta's own KeySet
fingerprint rule (built from the real Zeta classes) and the receipt signature checked against the trust list. The
receipt must be signed: a package with no `signature.json` is refused (exit 1, naming why) unless `--allow-unsigned` is
passed, in which case it verifies and the summary says `receipt_signature=absent (allowed)`. A signature that is present
must verify either way, and `--require-signed` (which also requires a signed checkpoint) cannot be combined with
`--allow-unsigned`. CNS itself behaves the same way: `verify_receipt_signature` supplied without a `receipt_signature` is a
named problem ("a verifier was supplied but the receipt has no signature"), with or without `require_signed_receipt`.

What a pass does prove: the four stages' contents agree with each other and with the receipt; the ledger in the export is
intact and contains the history the checkpoint names; and a holder of a trusted, unrevoked key signed that receipt. That is
content agreement and ledger integrity, given a checkpoint and a trust list the caller obtained independently.

What it does not prove: that the Decision was right; that the key holder is honest (a holder of a trusted key can sign a
receipt for a ledger that does not exist, and a ledger cut back to an older, complete, signed package verifies, since a
signed checkpoint carries no freshness); or that the checkpoint and the trust list were independent of the producer, which
only the caller can know. The runner holds each of these refusals with the two commands as separate processes
(`package:` scenarios) and records the two limits above as gaps (`signed: GAP` and `store: GAP` scenarios).

**Signing through SIGNET.** [SIGNET](https://github.com/wking53214/SIGNET) is the keyholder: one program, running as its own process, that holds the private keys, signs only bytes that start with each purpose's label, writes every signature to a hash-chained log before it releases it, and publishes one signed registry of keys that every checker reads. Eight scenarios (`signet:`) start a real SIGNET through its own command line (`chains/signet_live.py`) and plug its `sign` and `verify` callables into the same slots, so zeta, beta and delta do not change. The whole strict spine runs with zeta's lock results and delta's receipt signed by SIGNET and checked through its registry, yields the same Decision as an unsigned run, and leaves one log line per signature that verifies. A lock result signed by another SIGNET is refused by beta; with SIGNET down, beta makes no Decision; a key revoked in the next registry version is refused, although SIGNET still signs with it until it is restarted; zeta's key cannot sign a delta receipt (SIGNET refuses the wrong label); the runner loads none of SIGNET's key store, server, log or config, so it holds no key; and SIGNET's own zeta, beta and delta pins must be the commits `contracts/spine-manifest.json` names. CI checks SIGNET out at a pinned commit, the way it pins HERALD. What this does not show: SIGNET and the runner run as one account here (SIGNET prints its same-account warning), so this proves the wiring and fail-closed behaviour, not the separation between accounts, which needs a second account or container; a caller SIGNET allows can still get a real signature over false content, now logged and attributable but not stopped; revocation reaches a checker only if it is handed the new registry and remembers the highest version it accepted; and SIGNET's keys are still files, not a hardware device. SIGNET's own README states these limits in full.

## The rule

`cns` carries **row shapes and interfaces**: dataclasses, enums,
protocols. No I/O, no subprocess, no network, no state, no dependency
outside the standard library.

A row may carry a **pure function of itself**: it reads only its own
fields, returns a value, writes nothing, and calls nothing outside the
standard library. `graph_to_dict`, `CallerState.snapshot` and
`EmotionalState.deteriorating` are those, and consumers already call
them. Anything a class might *do* beyond that stays in the repo that
owns it, and the CNS carries its interface as a Protocol instead.

Three tests enforce the rule rather than describing it (`tests/test_graph.py`):
`test_the_package_carries_shapes_and_nothing_else` (no forbidden import, no file opened),
`test_no_module_level_state` (no module-level name) and `test_rows_do_not_mutate_themselves` (no method that
assigns to `self`).

`CallerState.default_likelihoods` was the one real exception, a hard-coded
intent prior rather than a property of the row. It was removed in 1.0.0,
having had no caller anywhere in the library.

A repo joins the organism by importing a shape from here instead of
re-typing it. It needs no knowledge of the other members. That is what
makes any combination of repos joinable on these keys: `cns` is the
schema, each repo is a table, and the shared classes are the join columns.

A class earns a place here by being a shape at least two repos already
share. A behaviour never does; the CNS carries its interface as a
Protocol and the implementation stays in the repo that owns it.

One exception is recorded, not hidden. `cns.assay` (`AssaySummary`, 1.9.0) has one
writer and one reader, both ASSAY, because ASSAY's answer-key summary is the shape it
already publishes and reads back through this row. It stays because removing it would
break ASSAY's main. It does not meet the two-repo rule, so the next shape added to CNS
must. Revisit this entry when a second repository reads the summary.

## What is here

| module | shapes | extracted from |
|---|---|---|
| `cns.graph` | `Node`, `Edge`, `Graph`, `GraphExtractor` (Protocol), `graph_to_dict` | Ecology, GRAPH, GSA-Master-Kernel, sentinel_os |
| `cns.perception` | `CallOutcome`, `FrictionEvent`, `EmotionalState`, `CallPercept` | GSA-815, OBSERVE (Ecology diverged) |
| `cns.caller` | `DynamicState`, `CallerState` | GSA-815, OBSERVE |
| `cns.governance` | `ExecutionDomain`, `TrustLevel`, the `GovernanceError` family, `KernelMetadata`, `KernelComponent`, `IdentityContext`, `IntentCategory`, `QueueType`, `RoutingDecision` | GSA-815, OBSERVE (Ecology diverged) |
| `cns.rowenum` | `RowEnum` | new in 1.0.0; the serialisation guarantee every enum above inherits |
| `cns.suite` | `SuiteRun` | new in 1.7.0; what one run of a target's suite reported, with `green` and `describe` |
| `cns.epistemic` | `EpistemicState` | new in 1.7.0; the vocabulary for what kind of claim a finding makes |
| `cns.defect` | `Defect`, `DefectSeverity`, `DefectLifecycle` | new in 1.7.0; one defect as the scanner, governor and drafter share it |
| `cns.seat` | `FileEdit`, `Facts`, `Evidence`, `Verdict` | new in 1.7.0; the rows the governor hands the seats and the seats return. 2.0.0 adds `Evidence.finisher_ran` (None when the governor does not say); 2.1.0 adds `Evidence.ghost_severity` (finding id -> the scanner's own severity word, None when the writer did not say); 4.2.0 adds `Evidence.edit_sources` (where each entry of `changed` came from: a cycle number or "finish", None when the governor does not say) |
| `cns.run` | `RunRecord` | new in 1.6.0; the record one circuit run leaves behind (Warden writes it, the Watcher reads it). 2.0.0 adds `reobserved`, `declined`, `swizzle_sound` and the pure functions `gaps`, `participants`, `dirty_parts`, `findings_remaining`, `clean`; 2.1.0 adds the optional mappings `claim` and `evidence`; the schema stays `cns.run/1` |
| `cns.assay` | `AssaySummary` | new in 1.9.0; the one-line summary ASSAY reports on an answer key (all claims hold, status, counts, failures) |
| `cns.attack` | `AttackResult` | new in 1.8.0; one attack SWIZZLE reported against the governor (scenario, severity, status) |
| `cns.inspection` | `InspectionResult`, `InspectionFinding`, `InspectionStage`, `InspectionState` | new in 4.3.0; what an inspector reports about one exact text: who inspected, at which stage (`before_cleaning` or `final_text`), whether it looked (`not_inspected` or `inspected`), and what it found. Findings only: no verdict, signature or authority. Reading, fingerprinting and checking a result against text are in `cns_composition.inspection_result`; the answer key is `contracts/inspection-vectors.json` |
| `cns.finding` | `Finding` | new in 1.8.0; one defect Ghost Tools reported, as Warden, the Drafter and the Finisher read it |
| `cns.stack` | `StackPin`, `StackManifest` | new in 1.5.0; which checkouts belong together, the join key the governance circuit (Warden) reads |
| `cns.gate` | `GatePosition`, `GateOutcome`, `RetryKind`, `GateResult`, `Gate` (Protocol), `GateChain`, `resolve`, `subject_digest`, `unbound`, `DigestRef` | the ordered two-ended decision contract (an origin condition before execution, an outcome condition on the result); see `cns/gate.py` |
| `cns.authority` | `AuthorityKind` | what a statement rests on, so a person's judgement is never confused with a machine's; the vocabulary HERALD and TIE already use, as one shape (see `cns/authority.py`) |

2.1.0 adds three optional fields and nothing else. `cns.seat.Evidence.ghost_severity` maps a finding id to the
scanner's own severity word (Ghost: critical, major, minor, informational), so a judge can tell a new minor finding
from a new critical one without the governor renaming the ids; the bare ids stay in `ghost_before` and `ghost_after`.
`cns.run.RunRecord.claim` is the row that names the change a run governed (which commit, which diff, which actor;
Warden writes its keys, CNS types it no further than a mapping), and `RunRecord.evidence` is the Judge's input as
written. Every one defaults to `None`, which means the writer did not say. A reader built against a CNS before 2.1.0
ignores all three: a dataclass field with a default costs an older constructor nothing, and `cns.run/1` already
allowed extra keys, so a 2.0.0 Watcher reads a 2.1.0 record as it always did. 2.1.0 is tagged `v2.1.0`; see
`CHANGELOG.md`.

The composition layer is a sibling package in this repository, not part of
`cns`. It ships in the same wheel as a second top-level package, because other
repositories import it (Link does), and `cns` never imports it. It is behaviour
written against `cns.gate`, so the purity test would reject it inside the package:

| package | modules | role |
|---|---|---|
| `cns_composition` | `compose`, `compose_library`, `adapters`, `herald_passthrough` | orchestrators, adapters and outcome translation over `cns.gate`; tests in `cns_composition/tests`. The SWIZZLE and ghost_tools adapters run nothing of their own: they take the real run as a function from the caller and refuse without one |
| `cns_composition` | `ccc_admission` | rule 2 of the Triad governance design, no CCC record, no use: the door Triad output passes through. CNS asks CCC through a one-method lookup CCC supplies (`ccc.record_status.MachineRecords`) and refuses anything CCC does not hold with exactly that text. Every way in needs an `attestation_key`, and a record then also needs a stamp written under that key; a caller that means to take the lookup's word passes `ACCEPT_UNVERIFIED_RECORD_KEEPER` by name, and the receipt says so |
| `cns_composition` | `resubmission` | makes RETRY mean "come back changed": an ALPHA gate that passes first and changed submissions, allows an unchanged resubmission up to a cap (default 3 in a row) and refuses it after, and refuses a return to an earlier version as oscillation. Ported from innovation_os `retry_guard` |
| `cns_composition` | `gate_chain` | runs the gates the repositories ship (ghost_tools, SWIZZLE, ASSAY, the Judge, and any object with a `name`, a `position` and a `check`) on real candidates and resolves them with `cns.gate.resolve`. Every ALPHA gate runs, OMEGA runs only if they all passed, a gate that raises or answers at the wrong end is a recorded breach, a misplaced gate is refused before anything runs. `LibraryComposer` is not used because it canonicalizes only the last step. CNS imports no repository |

The table names 7 of the 37 modules in `cns_composition` (at `ebfa813`). The others, grouped by what each module's own docstring says it does:

- decisions and admission: `super_gate`, `decision_guard`, `guarded_admission`, `triad_admission`, `repo_gates`, `authority`;
- spine, circuit and evidence checks: `spine_trace`, `spine_manifest`, `evidence_trace`, `evidence_bundle`, `watcher_oath`, `circuit_canary`, `circuit_refusals`;
- the digest contract: `digest_ref`, `digest_vectors`, `digest_differential`, `fallback_parity`, `inspection_result`;
- releases, pins and the consumer ledger: `release`, `repin`, `install_stack`, `seat_pins`, `cns_versions`, `pin_sites`, `pin_fleet`, `pin_upgrade`, `consumers`, `link_ledger`;
- a document check: `figure_check`;
- shared by the command-line tools: `delivery`, which writes a report whole or not at all.

The optional Anthropic adapter is the subpackage `cns_composition/providers/`.

Every class is extracted by syntax tree from its canonical source and
verified structurally identical at extraction; the module docstrings
name the source and the agreement.

### Talking to systems outside CNS: UAI-1

`cns_interop` is the universal AI interface layer. It was a third sibling package here and has moved, unchanged, to
github.com/wking53214/UAI-2; **every path in the table below is a path in that repository** (`docs/interop/README.md`
here says what moved). Everything above works inside one
process. UAI-1 is how a system that does not import CNS, in any language, exchanges a request, agrees terms,
discloses only the agreed fields, and receives a decision it can verify on its own, without either side giving up its
own identity, rules or authority. Decisions are Ed25519-signed envelopes over the CNS subject digest, so a SuperGate
decision can leave the process with its root and be checked anywhere.

| piece | where |
|---|---|
| the specification | `docs/interop/UAI-1.md` |
| the Python reference | `cns_interop`: `envelope`, `identity`, `trust`, `manifest`, `negotiate`, `disclosure`, `decision`, `ledger`, `session` |
| an independent Node implementation | `interop/node/uai.mjs` (OpenSSL Ed25519, no shared code) and `agent.mjs` |
| the shared answer key | `contracts/uai-vectors.json` (`python -m cns_interop.vectors` keeps it current) |
| the two-language demonstration | `python interop/demo.py`; `interop/act.py` is a separate process that acts once on a remote decision |
| what moved and what did not | `docs/interop/SCORECARD.md`, and for revision 4 `docs/interop/UAI1_R4_ASSESSMENT.md` |
| the stand-alone package for another implementer | `contracts/uai1/` (schema, errors, conformance suite and runner) and `docs/interop/implementers/README.md` |
| the receiver (action runner) in each language | `interop/act.py` and `interop/node/act.mjs`, with `interop/node/grants.mjs` |
| runnable examples | `interop/examples/` |

`cns` never imports it, and it imports only `cns`, `cns_composition` and the standard library. Node 20 or later is
needed to run the second implementation's tests; without it they fail and say so.

## Required gate rosters

The behavior layer in cns_composition.SuperGate requires callers to pass a
non-empty required-seat roster separately from the candidate mapping. Build
that roster from trusted policy/configuration, not from the candidate being
evaluated. A missing argument or empty roster is an error. The API enforces
that every required seat is present in the configured gates; it cannot
authenticate the source of the policy configuration. Existing callers must
add the required keyword when constructing SuperGate.

That is half of it. A caller who builds a smaller roster with a matching
`required` gets a decision that is complete for the smaller roster, so the
party that ACTS holds the decision to the roster it needs:
`DecisionGuard(reads, expected_seats=REQUIRED_SEATS)` refuses, and names, a
decision whose roster lacks a seat, and `expected_context` does the same for
what the decision is for (`decide(..., context={...})`). A guard built without
`expected_seats` accepts whatever roster its issuer chose; `guard.expected_seats`
is None then, so a test can assert it was set. A roster binds the name of a seat,
not the code behind it. A roster with one end (`require_complete=False`) is an
assessment: its `outcome` can read PASS while `Decision.allowed` is False and
`Decision.partial` is True. What a digest proves and does not, how a roster is
established, and what each level of "connected" means:
[docs/CONNECTION_INTEGRITY.md](docs/CONNECTION_INTEGRITY.md).

### The same subject

Every verdict binds to what its own gate judged, and nothing else makes two
gates judge the same document. `SuperGate(..., same_subject={seat: reader})`
names two or more seats and, for each, a reader that says which document its
candidate is about and the digest of that document's content (a `Judged`). The
super gate adds `CNS:same_subject` as its first ALPHA seat and refuses the
decision unless every named seat reads the same identity and the same digest.
A seat that cannot be read is a refusal, not a skipped comparison. Put
`CNS:same_subject` in `required` so that dropping the check is refused too.
The super gate refuses a gate seated by hand under that name, whether or not the comparison is on, so the seat on a
decision means the comparison ran.
The readers are policy: write them beside the required roster. The check
compares what the readers say, so it is only as honest as they are.
`chains/evidence_spine.py` uses it across HERALD, the kernel, the gateway and CCC.

This compares what the seats were handed, not what each approval is stamped with. That is strict binding, on by default
since 5.0.0: every seat needs a `binding_of` reader, and a PASS bound to anything but the candidate its own seat was
handed is a refusal. A roster without a reader for each seat is not built. A builder can opt out with
`strict_binding=False`; a guard refuses a decision made that way unless it was built with
`require_strict_binding=False`, and no receipt is made for one, so a signed receipt means strict binding was on. A
`binding_of` reader has to compute its answer from the candidate's content; one that returns a fixed label checks
nothing, and CNS cannot tell. Use the digest function the seat's own repository exports, as `chains/full_chain.py` does.

The spine also builds CCC with a guard as its `write_permission`, so a direct `ingest` after a roster "no" is
refused and an approved decision opens it once, for the one document it judged. The doors that create a conclusion,
a finding or a road sign (`derive`, `infer`, `interpret`, `record_external_finding`, `discover`, `detect_road_sign`
and `record_road_sign`) stay refused after any decision, because no seat judges those; the spine reads the gated
doors off CCC and goes red if CCC gates one its reader does not name.
The spine also builds the kernel with an evidence guard, which takes a record only if TIE produced it from the verified
export of the document: a forged record, one with another document's text or source, or one of another kind is refused.
A kernel built without that guard takes any evidence, and the spine records that as its second GAP. The roster's kernel
seat is built with `require_evidence_guard=True` as well, so a kernel like that gets no approval.
Asking whether a guard exists is satisfied by a function that says yes to everything, so the seat also hands the
guard to a predicate (`accept_guard`, `accept_evidence_guard`; CCC's `require_permission`, `accept_permission`) that
accepts only the guards the spine builds. The kernel's `registry` and `ledger` are read-only, so replacing them after
approval is refused. The spine's decisions expire after five minutes. A direct call that is not stopped here is still
not stopped: a private name can be written, and a kernel or CCC built without a guard and called directly is the
recorded GAP.

A passing decision records the one document its seats agreed on (`Decision.subject`).
`cns_composition.decision_guard.DecisionGuard` turns that into a permission for
another repository's action: hand it to a kernel as its `root_guard`, call
`authorize(decision)` once the decision is a go, and the kernel registers a root
only if it reads as exactly the approved document, and only once. A guard that
was never authorized, or was given a refused decision, stays shut, and so does
one given a decision the roster did not issue: `Decision.issued` is a
process-local proof that `SuperGate.decide` made it, so a decision written or
copied by hand cannot open a guard. The proof means nothing to another process.
Reading the same document is not the same as being the same object, so a guard can also be bound to one seat:
`DecisionGuard(reader, seat="Conservation_Kernel:root_admission", binding_of=...)` opens only for the object whose
`binding_of` equals what that seat's PASS verdict is bound to, so an approval for one root or one CCC call cannot be
spent on another with the same source and text. Use the digest function the seat's own repository exports as
`binding_of`, and pass `expected_seats` so a decision from a roster that lacks the seats you require, such as a short
roster of gates that pass anything, cannot open it. `expected_seats` checks seat names, not what stands behind a
name. One use means one yes: the guard answers under a lock. A signed
receipt (`build_receipt`, below) is a use too: a decision opens one guard or gets
one receipt, never both, so an action that needs both needs two decisions. That
is counted inside the process that issued the decision. How often one receipt is honoured is up to the issuer that reads it. A guard protects
the kernels built with it. A roster can insist on that: seat the kernel's root
gate with `require_guard=True` and a kernel built without a guard gets no
approval. Add `require_evidence_guard=True` and a kernel whose registry takes evidence
from any caller gets none either. A caller who builds an unguarded kernel and calls it directly is
still not stopped.

A decision's proof is an HMAC under a key that never leaves the process, so another process cannot check it.
`cns_composition.decision_receipt.build_receipt(decision, sign, key_id, receipt_life_s=...)` is how a decision crosses that
line: for a decision this process issued, that is allowed, came from a roster with strict binding, has an expiry, was not made for
a context and has not been used, it writes a
193-byte statement (CNS decided this root about this subject, between these two times) and has the caller's `sign` function
sign it. STACK-Kernel's issuer (`CnsReceiptVerifier`) checks the receipt before it signs a capability. CNS holds no key and
imports no crypto library for this: the signer, its key (a different one from the issuer's) and its custody are the
deployer's. A receipt is evidence that CNS decided, not permission to act; CNS is still not an authority.
`contracts/decision-receipt-vectors.json` holds both sides to the same bytes. Not supported yet: decisions made for a context
(the issuer's root recompute has no context entry), and any rotation or revocation of the receipt key.

## The stack manifest

`cns.stack` is the contract for a claim no single repository can make
about itself: these checkouts, at these commits, are the whole. The
governance circuit found the gap on 2026-10-14 when it ran on its own
seven repositories (the circuit of that date; it is five since 2026-10-29) and four could not be fully measured, each importing
a sibling the scanner had not been shown. Warden 0.11.2 can be told the
siblings (`--join`, `--stack-manifest`); this is the shape of what it is
told, held here so every consumer reads it the same way.

`StackPin(name, commit)` and `StackManifest(schema, contract, repos)` are
rows with pure functions of themselves: `problems()` is the validation,
`pin_for(name)` the case-blind lookup a stack folder uses, `to_dict()` the
wire shape `{"schema": "warden-stack/1", "contract": "1", "repos":
{name: commit}}`. Reading the file is I/O and stays in the consumer.

The circuit's current pins live beside the package in
`contracts/warden-stack.json`, outside the wheel, because a pin is state
and the package holds none. `tests/test_stack.py` checks that file against
the shape on every run. Warden reads it with `--cns PATH` (a checkout of
this repository) in place of a file a person wrote.

### Keeping the pins true

Warden refuses a stack whose checkout is at any commit but the pinned one, so every merge to any of the five
circuit repositories used to make the manifest wrong until someone edited it. Two programs beside the package
(behaviour, so not inside it) and one workflow now do that:

```
python -m cns_composition.repin --stack DIR [--check]      # move the pins to the HEAD of each checkout in DIR
python -m cns_composition.circuit_canary --stack DIR --cns .   # run the whole circuit; exit 0 only on ACCEPT
python -m cns_composition.circuit_refusals --stack DIR --cns .  # run it on stacks it must refuse; exit 0 only if it does
python -m cns_composition.install_stack [--check|--installed]   # contracts/install-stack.txt is a rendering of the manifest
python -m cns_composition.release --check                   # every place the release is written agrees
```

These run from a checkout: `contracts/` is beside the package and not in the wheel, and a tool run from an
installed wheel exits 2 and says so (`tests/test_checkout_boundary.py`, which now runs `release --check`, `seat_pins`
with `--install` and `--consumers`, and `cns_versions --spelling tag` from that layout). Exit codes of the maintenance
tools: 0 the check passed; 1 the check ran and found a problem (a stale pin, a disagreement, a circuit that did not
ACCEPT); 2 the question could not be asked or answered (not a checkout, a missing stack folder, a checkout, a module or
an interpreter, a file that cannot be read, a report that could not be delivered), with one line on stderr and no
traceback. `circuit_canary` exits 2 for a missing stack folder, checkout or module, as `circuit_refusals` does, and keeps
1 for a circuit that did not ACCEPT (`cns_composition/tests/test_circuit_canary.py`). `repin` renders the install file when it
moves a pin, so the two contract files cannot drift by one tool and not the other
(`cns_composition/tests/test_install_rendering.py`). Every command ends by checking its report was delivered: with
stdout closed or the reader gone the exit is 2, never 0 (`cns_composition/tests/test_delivery.py`).

`repin` only moves commits. It never adds or removes a repository, never touches `schema` or `contract`,
refuses a dirty or unreadable checkout, and writes the format the committed file already has, so an unchanged
stack gives an unchanged file. `circuit_canary` builds a throwaway repository and passes only on a clean
ACCEPT; a refusal over a stale pin is a failure that names the pin.

`.github/workflows/repin.yml` runs both every six hours and on demand. The canary runs every time, so a red run
means a merge to one of the five broke the others. When a pin moved and the circuit still ends ACCEPT it opens
or updates one pull request (branch `auto/repin`) that changes nothing but the commits. A person merges it.
The canary needs `pytest`, `numpy`, `matplotlib` and an installed `cns` in the interpreter (the workflow installs them; the canary says so if they are missing). The job that runs the other repositories' code has a read-only token; the job that can write runs none of it
and re-checks the manifest before using it. One setting is needed once: Settings > Actions > General >
"Allow GitHub Actions to create and approve pull requests". A pull request opened with the workflow's own
token does not start `ci.yml`; the canary has already run the circuit on that exact manifest. A third job, `pins`, runs `python -m cns_composition.seat_pins --stack DIR`: it reads every repository's
`pyproject.toml` as text and fails when two repositories pin the same package at different direct URLs or refs
(JUDGE, DRAFTER and BURNISH all pin Warden, and pip refuses to install them together if one moves alone; a pin
that merely lags the checkout it names is only a note). The job is independent of the other two. `seat_pins` and `cns_versions` follow a stack folder that is a symlink, as `repin` does, say how many repositories they read, and exit 2 when a repository the manifest names was not read. Adding a
repository to the manifest also needs a checkout step in the workflow, and a test fails until both are done.

`.github/workflows/stack.yml` is the check that all of this works together as a consumer would get it. On pushes and
pull requests to `main` and the horsemen branch, and weekly, it installs the circuit with
`pip install -r contracts/install-stack.txt` on Python 3.12, runs `pip check`, asserts exactly one `cns` distribution
is installed, checks out the repositories `contracts/warden-stack.json` names at the commits it names, and runs the checks listed
below on them. It reads the repository list from the
manifest, so a new repository needs no edit there; `tests/test_stack_workflow.py` holds it to the manifest and runs its
checkout step against local fixtures.

The job's steps, in order: install the circuit; `pip check`; assert exactly one `cns` distribution;
`install_stack --installed` (each version comment in the install file is the version pip installed, and each commit in it is the commit pip recorded; the installed `cns` is the commit the release table records for the pinned tag); check out the
repositories at the manifest's commits; `seat_pins`; `cns_versions --spelling tag`; `install_stack --check` (the install
file is the rendering of the manifest and the release table); `repin --check`; `circuit_canary`; `circuit_refusals`.

## Consuming it

Pin a tag, the way sentinel_os already pins Conservation_Kernel. In a requirements file or a
`pyproject.toml` dependency list the line is:

```
cns @ git+https://github.com/wking53214/CNS.git@v5.0.0
```

and to put it in an environment by hand:

```
python3 -m venv .venv
.venv/bin/pip install "cns @ git+https://github.com/wking53214/CNS.git@v5.0.0"
```

Then `from cns.graph import Node, Edge, Graph` and delete the vendored
copy. Your own tests are the check that can fail.

To install the whole circuit (CNS and the five circuit repositories, each at the commit
`contracts/warden-stack.json` names; DRAFTER, BURNISH and WATCHER_MCU are released from it and not installed) from a
checkout of this repository:

```
python3 -m venv .venv
.venv/bin/pip install -r contracts/install-stack.txt
.venv/bin/pip install 'pytest>=8' "numpy==2.4.6; python_version < '3.12'" "numpy==2.5.4; python_version >= '3.12'" matplotlib==3.11.2
```

The last line is what running Warden on a target also needs: pytest, because Warden runs the target's own suite,
and numpy and matplotlib, because ASSAY grades Ghost with them (numpy 2.5 needs Python 3.12 or newer, hence the two
markers). `tests/test_install_stack.py` holds `contracts/install-stack.txt` equal to the manifest.

Released tags: `v0.1.0` (graph only), `v0.2.0` (adds caller, governance,
perception), `v1.0.0`, `v1.4.0` (adds `cns.gate`; the composition layer
moved out of the package to `cns_composition`), `v1.5.0` (adds `cns.stack`
and the circuit's manifest in `contracts/`), `v1.5.1` (an oddity: it points at a commit older than `v1.5.0` whose
package says 1.4.0, so pinning it installs 1.4.0; it is left where it is and recorded so, see `CHANGELOG.md`), `v1.6.0` (adds `cns.run`, the run record contract), `v1.7.0` (adds the seat contract: `cns.seat`, `cns.defect`, `cns.epistemic`, `cns.suite`), `v1.8.0` (adds `cns.attack` and `cns.finding`, the SWIZZLE attack row and the Ghost finding row), `v1.9.0` (adds `cns.assay`, the ASSAY answer-key summary row), `v2.0.0` (the breaking `StackPin` change and the run-record additions; see `CHANGELOG.md`), `v2.1.0` (the three optional fields `Evidence.ghost_severity`, `RunRecord.claim` and `RunRecord.evidence`), `v2.2.0` (the decision guard: `DecisionGuard`, `same_subject`, `Decision.subject` and the issuance proof; see `CHANGELOG.md`). `v2.3.0` (the evidence spine's fifth hop, CCC's write permission and the evidence guard, `SuperGate` binding and decision expiry; see `CHANGELOG.md`). `v2.4.0` (the strict decision-spine check, roster and context pins on `DecisionGuard`, `consumers.drift(expect=)`, and the `resolve` and `subject_digest` refusals; see `CHANGELOG.md`). `v3.0.0` (`subject_digest` refuses subclasses of `str`, `int`, `float`, `dict`, `list` and `tuple`, and the decision-spine check is hardened; see `CHANGELOG.md`). `v4.0.0` (the decision-spine capability build and its reviews, a major version because `subject_digest` now refuses input it used to digest; see `CHANGELOG.md`). `v4.1.0` (the keyword-only `source` on the CCC record gate and the admission functions, so a source other than the Triad can be admitted; see `CHANGELOG.md`). `v4.2.0` (the optional `Evidence.edit_sources`, where each listed edit came from; see `CHANGELOG.md`). `v4.3.0` (the inspection result contract: `cns.inspection` and `cns_composition.inspection_result`; see `CHANGELOG.md`). `v4.4.0` (the optional `Evidence.claim_test`, the result of a claim test the claimant named; see `CHANGELOG.md`). `v4.5.1` (decision receipts, `cns_composition.decision_receipt`, and the pin tools, with no change to the shapes in `cns`; see `CHANGELOG.md`). `v5.0.0` (breaking in `cns_composition`: strict binding by default, a key at the CCC door and one use for each decision, with no change to the shapes in `cns`; see `CHANGELOG.md`). A raw commit SHA still
works, but a tag says which contract you are joining on. The newest tag, `v5.0.0`, is the release a consumer pins; it is a
breaking release, its `[5.0.0]` entry in `CHANGELOG.md` says what changes and `docs/migrations/5.0.0.md` what each
consumer does. What 4.5.1 adds is in
the `[4.5.1]` entry of `CHANGELOG.md`, what 4.4.0 adds is in the `[4.4.0]` entry, what 4.3.0 adds is in the `[4.3.0]` entry, what 4.2.0 adds is in the `[4.2.0]` entry, what 4.1.0 adds is in the `[4.1.0]` entry, what 4.0.0 adds is in the `[4.0.0]` entry, what 3.0.0 adds is in `CHANGELOG.md`, and
`docs/migrations/2.0.0.md` says what each consumer does about 2.0.0.

Which scripts need sibling repositories (checked 2026-12-09 by importing each script in a clean copy of this repository with only `cns` installed): `chains/spine_run.py`, `chains/make_package.py` and `chains/store_worker.py` stop at `ModuleNotFoundError: alpha`; `chains/evidence_spine.py` and `chains/uai_to_ccc.py` at `ccc`; `chains/ecology_answer.py` at `dit`; `chains/full_chain.py` at `dgk`; `chains/verify_package.py` at `delta`. The `cns` and `cns_composition` packages and their tests need no sibling. Who pins which release is in [docs/CNS_PINS.md](docs/CNS_PINS.md), a dated audit, and `contracts/cns-links.json`, the ledger of links; rerun `python -m cns_composition.cns_versions` for the current state.

## Anthropic model-provider adapter

CNS now includes an optional Anthropic adapter in
`cns_composition.providers.anthropic`. It translates the provider-neutral
CNS `ModelRequest` and `ModelResponse` contract to and from the Anthropic
Messages API.

This is a composition-layer adapter, separate from the UAI-1 signed-message
protocol described above. It does not make provider-selection, routing,
authorization, governance, policy, or orchestration decisions. The host
application supplies the SDK client and remains responsible for credentials.

### Install and configure

The Anthropic SDK is optional. The base CNS installation does not install it:

    python -m pip install ".[anthropic]"

For an interactive shell, enter the key without displaying it or putting the
secret itself in shell history:

    read -rsp "Anthropic API key: " ANTHROPIC_API_KEY; echo
    export ANTHROPIC_API_KEY

For deployed applications, supply the key through the deployment's approved
secret manager or environment configuration. Do not commit API keys, place
them in source files, log them, or store them in CNS request records.

### Use from an application

The official SDK reads `ANTHROPIC_API_KEY` when the client is constructed
without an explicit `api_key`. The application injects that client into CNS:

    import anthropic

    from cns_composition.providers.protocol import ModelRequest
    from cns_composition.providers.anthropic import AnthropicProvider

    client = anthropic.Anthropic(max_retries=0)
    provider = AnthropicProvider(client)

    request = ModelRequest(
        model="claude-haiku-4-5-20251001",
        system_instruction="Be concise.",
        user_messages=("Explain what CNS does in one sentence.",),
        max_output_tokens=100,
        generation_settings={},
    )
    response = provider.generate(request)
    print(response.content)

The adapter does not load credentials or create the SDK client itself.
The adapter does not implement retries. The injected SDK client controls
retry behavior and timeouts. Hosts requiring a single attempt must set
`max_retries=0` when constructing the SDK client.

### Verify connectivity

A safe-mode check makes no API request:

    python scripts/anthropic_smoke_test.py

To authorize one short live request, run:

    python scripts/anthropic_smoke_test.py --execute

The script asks for explicit confirmation and reads the key through a hidden
prompt. A live request can incur provider charges. Ordinary tests use
controlled clients and do not require a live key.

See [the adapter architecture note](docs/architecture/MODEL_PROVIDER_ADAPTERS.md)
for the contract boundary and current limitations.

## Versioning

A field added with a default is a minor version. A field removed,
renamed, or given a new meaning is a major version, and every consumer
moves deliberately. `drifted_copy` in ghost_tools has nothing left to
report for a class once it lives here.

Two words in `contracts/cns-releases.json` have one meaning each. **Current** is the newest release that is
tagged; it moves when a tag exists, never before, so between a version bump and its tag the package is ahead of
it and `python -m cns_composition.release --check` calls that state unreleased. **Floor** is the lowest release a
consumer may pin; `cns_versions` fails a pin below it, so raising the floor to a version forces every consumer
below it to move at once, and it is raised after they move, not before. The tag text is `v` plus the version the
tagged tree declares. `release --check` holds `pyproject.toml`, `cns.__version__`, the newest CHANGELOG entry,
this file's tag list and pin examples, the table and the install file to one another, and `tests/test_release.py`
runs it; after tagging, `release --record vX.Y.Z` adds the row and moves current.

### Moving to 1.0.0

Two breaking changes, both narrow. Nothing else about any shape moved: the
same classes carry the same fields in the same order with the same defaults.

**Every enum is now a `RowEnum`.** `str(x)`, `f"{x}"`, `json.dumps(x)` and
`x == "value"` all give the member's value, on every Python from 3.10 to
3.13. Before this, `cns.perception.CallOutcome` was a plain `Enum`, so
`json.dumps` on any `CallPercept` raised `TypeError` and
`CallOutcome.RESOLVED == "resolved"` was `False`. The four `cns.governance`
enums were serialisable but rendered differently under an f-string on 3.10
than on 3.11 and later.

- Code that compares to the member (`x == CallOutcome.RESOLVED`) is
  unaffected. That is how every consumer in the library uses them.
- Code that relied on `str(x)` giving `"CallOutcome.RESOLVED"`, or on a
  comparison to a string being `False`, needs changing. Grep for
  `str(` and `f"{` around enum members.
- Code that wrote its own `.value` everywhere can keep doing so, or stop.

**`CallerState.default_likelihoods` is gone.** It returned a hard-coded
intent prior, which is a business constant rather than a property of the
row. No repository in the library called it.

`tests/test_serialization.py` is the guarantee, and it is meaningful only
because CI runs it on all four interpreters.

**The shape is on record.** `tests/public_shape.json` holds every
exported class with its fields in order, their annotations and defaults,
its enum members and its methods. Any change fails
`tests/test_public_shape.py` and prints what moved. Record it in the same
commit:

```
python tests/test_public_shape.py --update
```

The shape is allowed to change. It is not allowed to change without a
diff, because CI cannot reach the private repositories that pin this one,
and their tests find out too late.

**CI runs before a pin can move**: the suite on Python 3.10 through 3.13,
`mypy --strict` over the package, `ruff check .` (rules named in `pyproject.toml`, ruff pinned in the dev extra),
`mypy cns_composition` (not strict, clean), and a check that `cns/py.typed` really
ships inside the built wheel. Every action in every workflow is pinned to a full commit with its version in a
comment (`tests/test_workflow_pins.py`). The marker is what tells a consumer's type
checker to trust these annotations, so it is asserted rather than assumed.

## Where the six spine repositories stand

HERALD, TIE, Conservation_Kernel, Governance_Gateway, CCC and this repository. The CNS pins were read from each
repository's `main` on 2026-11-11. This section is a snapshot of that date and is not current: the release is now `v5.0.0`, and the status block at the top of this file records that every repository it lists had moved to `v4.1.0` by 2026-11-20. The test counts and CI results of the five consumers are from 2026-10-30 and have
not been re-measured since; CNS's own row was measured on 2026-11-11. For the consumers the first count is the
repository's own suite with CNS absent, the second with the `cns` extra installed.

| Repository | Version | Tag and GitHub Release | CI on main | Tests (no CNS / with CNS) | CNS pin |
|---|---|---|---|---|---|
| CNS | 5.0.0, tagged | Tags `v0.1.0` to `v5.0.0`. Releases: `v5.0.0` (latest), `v4.5.1`, `v4.5.0` (a page that says it is not a release), `v4.3.0`, `v4.0.0`, `v2.2.0`, `v2.1.0`, `v2.0.0` and `v1.5.1` (read from the releases API on 2027-01-01 UTC; `v4.4.0` has no Release); `v2.3.0`, `v2.4.0` and `v3.0.0` have their text in `docs/releases/` and no Release. | `ci` and `links` green at `27b0bad` on 2026-11-11; `stack` red then (the install file does not resolve until the circuit is re-pinned); `stack` green at `ebfa813` on 2026-12-09 (run 48410133566) | 2150 passed, 0 skipped (measured 2026-11-11 at `27b0bad` in a clean worktree); 2565 passed, 0 skipped at `911f4b0` (measured 2026-12-09) | not applicable |
| HERALD | 0.3.0 | none | green | 436 / 464 | the tag `v2.3.0` |
| TIE | 0.1.0 | none | green | 61 and 1 skipped / 182 | the tag `v2.3.0` |
| Conservation_Kernel | 0.3.0 | none | green | 177 and 2 skipped / 320 | the tag `v2.3.0` |
| Governance_Gateway | 0.1.0 | none | green | 230 and 1 skipped / 417 | the tag `v2.3.0` |
| CCC | 0.1.0 | none | green | 409, 1 skipped and 1 xfailed / 924 and 1 xfailed | the tag `v2.3.0`; its `cccb` library is pinned to a commit |

What this means, plainly:

- The five consumers all pin the same tag, `v2.3.0`, so their pins agree with each other but are two releases behind
  the `v3.0.0` that was current then. They run 2.3.0's behaviour until each moves; the move is part of the 3.0.0 sweep
  ([runbook](docs/releases/v3.0.0-sweep-runbook.md)). Tagging and the version are the owner's decision.
- Only this repository has tags and releases. The other five have a version in their package and nothing tagged.
- The evidence spine (`chains/evidence_spine.py`) ran end to end on 2026-11-11 at CNS `main` `27b0bad`, with the five
  consumer repositories at their `main` heads of that day (HERALD `c856899`, TIE `e0347af`, Conservation_Kernel
  `02406f8`, Governance_Gateway `46b4602`, CCC `332d953`; UAI-2 `7745e59`), not their pins: 56 results, 3 of them
  recorded GAPs (listed in the evidence spine section above), no failures, exit code 0. Earlier runs (52 on
  2026-11-08, 30 on 2026-11-04) are superseded.
- Where a repository writes records, who may call each door is its own README's business. CCC gates eleven
  doors with a caller's permission: the two that write a document, and nine that write a conclusion, finding, observation, or link. Conservation_Kernel guards its roots and lists the doors that are
  not yet protected. HERALD, TIE and Governance_Gateway create no governed record.

## What works

Each line names the test or workflow job that holds it. A claim without one is not made.

- `cns` carries shapes and pure functions of them, nothing else: no forbidden import, no file opened, no
  module-level name, no method that assigns to `self` (`tests/test_graph.py`, three tests), and `mypy --strict`
  over the package in the `ci` job on Python 3.10, 3.11, 3.12 and 3.13.
- Every exported class, field, default, enum member and method is pinned to `tests/public_shape.json`; a change
  fails `tests/test_public_shape.py` until it is regenerated in the same commit.
- Every enum serialises and compares the same way on all four interpreters (`tests/test_serialization.py`, the
  `ci` matrix).
- `cns.run.RunRecord` reads a real Warden record and names its gaps: the seven declined checks beside
  `unmeasured: []`, the dirty flags, the findings left at the end (`tests/test_run.py`, on
  `tests/fixtures/warden_0_13_6_declined_record.json`).
- What each registered repository takes from CNS is still there (`cns_composition/tests/test_consumers.py`), and
  the `links` job re-reads their source daily to keep the registry a fact. The ledger of 42 repositories is held to
  the files it names by the same job (`contracts/cns-links.json`: 37 two-way, 4 exempt, 1 hub on 2026-10-22).
- `subject_digest` renders exact types only: a subclass of `str`, `int`, `float`, `dict`, `list` or `tuple` is refused with a
  `TypeError` naming the type, because it would be rendered through methods it can override while the ledger hash reads the
  raw data. No plain value digests differently (a deliberate contract change, for subclass inputs only; see CHANGELOG).
  Only the builtin containers are rendered: any other `Mapping` or `Sequence` (`MappingProxyType`, `UserDict`, `deque`,
  `range`, a class of the caller's own) is refused the same way, naming the type; convert it with `dict(...)` or `list(...)`
  first. No caller read for this change passed one.
- The digest answer key is exactly what `cns.gate.subject_digest` produces (`cns_composition/tests/test_digest_vectors.py`)
  and STACK-Kernel's vendored copy is compared with it in the `links` job.
- The whole circuit installs from `contracts/install-stack.txt` with `pip check` clean and exactly one `cns`, runs on
  a throwaway repository and ends ACCEPT (the `stack` job, on every push and weekly; the run for any commit is on the
  repository's Actions page, and `docs/STATUS.md` names the run it read).
- The circuit refuses a dirty member, a short, uppercase or wrong pin (the `stack` job's `circuit_refusals` step,
  cases held by `cns_composition/tests/test_circuit_refusals.py`), and a red target suite is not accepted.
- The install file is the rendering of the manifest and the release table, and each version comment in it is the
  version pip installed (`cns_composition/tests/test_install_rendering.py`, the `stack` job).
- A report that could not be delivered is exit 2, a file is written whole or not at all, a pipe named on the
  command line is refused instead of read (`cns_composition/tests/test_delivery.py`).
- `repin` cannot be talked out of a dirty checkout by an index flag or the caller's git configuration
  (`cns_composition/tests/test_repin.py`).
- The six places the release is written agree (`tests/test_release.py`).
- The three 2.1.0 fields are additive: an `Evidence` built the 2.0.0 way, by keyword or positionally, reads
  `ghost_severity` as None and keeps `finisher_ran` after the fields a 2.0.0 construction names, followed only by `edit_sources`, which reads None when it is not given (`tests/test_seat_contract.py`); a record with or without
  `claim` and `evidence` reads, the extra-keys rule still holds and the schema is still `cns.run/1`
  (`tests/test_run.py`); the public shape records all three (`tests/test_public_shape.py`).
- No test skips; a skip fails the run (`conftest.py`, held by `tests/test_no_skips.py`).

## What does not work, or is not proven

- The circuit cannot be proven ACCEPT on a machine where ASSAY's verifier cannot `unshare` (measured 2026-10-22 in
  a sandbox: "unshare: fork failed", 27 of 60 claims unscorable, Warden INCONCLUSIVE). Only the `stack` job proves
  it. The same limit applies to the red-suite refusal case.
- `pip install cns` installs an unrelated project (2.3.50 on PyPI). Nothing in the circuit installs CNS by name,
  so nothing breaks today; the owner deferred the rename on 2026-10-22 (the decision record says why).
- `release --check` sees a tag only where it is visible; a shallow CI checkout has none, so "the tag exists but
  the table has no row" is caught in a local checkout, not in CI.
- The `links` job names as unverified the to_cns proofs of the entries `contracts/cns-links.json` marks private that it cannot check out. On 2026-12-09 (run 48385615983) those were Ecology_reborn and Resume_OS. Resume_OS is private. ATS is also marked private but is public (VERIFIED on GitHub, 2026-11-19), so the job checks it out and checks its proof.
- `consumers` reads imports. A repository that takes `cns.gate` as a module and uses its names as attributes is
  registered with the module only, so a rename of such a name is not caught for it.
- The circuit is run on Python 3.12 only (the `stack` job); the four-interpreter matrix covers the shapes.
- The repin workflow's proposing job runs only from the default branch, and nothing on a branch exercises it. Of
  the two pull requests it produced, #18 was opened by hand (the workflow pushed the branch; the setting that lets
  it open pull requests was off) and #31 was opened by the workflow's own token (`github-actions[bot]`).
- `cns.assay` has one writer and one reader (ASSAY); it does not meet the two-repository rule and is recorded
  above as the one exception.
- 2.1.0 is tagged, and the circuit pins `v2.3.0`, which carries its three fields, but the tests here prove the
  shapes, not a circuit run that carries `ghost_severity`, `claim` or `evidence`: no CI job here asserts a writer
  filling them or a reader joining on them. `docs/evidence/proof-2026-10-29` holds the run records of three such runs; they are records, not checks.

## What broke and how it was fixed

From the git history and the sibling changelogs. Each row names the commit or the 2.0.0 step that closed it.

| when | what broke | how it was found | fixed |
|---|---|---|---|
| 2026-09-11 | `CallOutcome` was not JSON-serialisable while the governance enums were; `str(x)` differed between 3.10 and 3.11 | the readiness scorecard measured it | 1.0.0, every enum a `RowEnum` (`01e9522`); `tests/test_serialization.py` on the matrix |
| 2026-09-12 | four of eleven repositories put the precondition after the outcome check | measured across the library | `cns.gate` declares the order in the type (`3747bad`); `GateChain.complete` |
| 2026-09-12 | 25 skips in a sibling hid a gap that had closed | a skip cannot notice | `conftest.py` fails the run on a skip (`042a762`); every test directory in `testpaths` (`84d3680`) |
| 2026-09-30 | the composition layer lived inside the shapes package | the purity test | moved out to `cns_composition`, 1.4.0 (`08a96a3`) |
| 2026-10-11 | composition stubs returned placeholder outcomes | review | they refuse instead (`92224bd`, `7447eed`) |
| 2026-10-14 | the circuit on its own seven repositories could not measure four of them | the circuit's own run | `cns.stack` and the manifest, 1.5.0 (`512f9aa`) |
| 2026-10-15 | the run record had no contract; a null reason read as the word None | the Watcher | `cns.run`, 1.6.0 (`c2c53d2`, `89427c2`) |
| 2026-10-16 | the wheel lacked `cns_composition`, so Link's pinned install could not import it | Link's install | shipped beside `cns` (`e638e08`); the `packaging` job asserts it |
| 2026-10-17 | the manifest went stale twice on the day it merged | Warden refused the stack | `repin`, `circuit_canary`, the repin workflow (`8262691`, `7ba3c10`, `838f85c`) |
| 2026-10-17 | the canary ended SUITE_RED and INSUFFICIENT on a clean CI interpreter, naming neither cause | the first run on GitHub | the interpreter check names what is missing (`8ef643c`, `4b9ee82`); numpy and matplotlib for ASSAY (`ed18013`) |
| 2026-10-17 | pip refused JUDGE and DRAFTER together: each pinned a different Warden commit | a person hit the error | `seat_pins` (`f31d41d`), the pins job |
| 2026-10-21 | 7 repositories pinned CNS 1.9.0, 14 pinned 1.8.0, 10 pinned a 1.4.0 commit, one 1.6.0, and the ledger was green | reading every pin | `cns_versions` and the release table (`56e2d0b`); floor 1.9.0 (`7777c9e`) |
| 2026-10-22 | the README told a consumer to pin `@v1.0.0` for a month | the audit | `9f29b76`; `tests/test_readme_install.py` |
| 2026-10-22 | `seat_pins` and `cns_versions` skipped a symlinked stack folder and said "every pin agrees" about six | the audit | `df27f45`; the read count |
| 2026-10-22 | a record said `unmeasured: []` and a narrator "gaps: none" beside seven declined checks | the audit, on a real record | Step 2: `RunRecord.declined`, `gaps()` |
| 2026-10-22 | seven commands exited 0 with the report lost when stdout was closed, and exit 120 with a traceback when the reader had gone | reproduced on the base commit | Step 4: `delivery` |
| 2026-10-22 | `repin` and `digest_vectors --write` wrote in place; a pipe named on the command line blocked forever | reproduced | Step 4 |
| 2026-10-22 | `repin` pinned a tampered checkout as clean under `assume-unchanged` | reproduced | Step 5 |
| 2026-10-22 | `consumers`, `digest_vectors` and `link_ledger` still skipped a symlinked stack folder | reading the code | Step 6 |
| 2026-10-22 | the install file was edited by hand after every re-pin and drifted six times | the git history | Step 7: `install_stack`; `repin` renders it |
| 2026-10-22 | the circuit had never been run on a stack it must refuse | the audit | Step 8: `circuit_refusals`; four cases were red at Warden 0.13.7, which was the finding, and the manifest has since moved to a Warden that refuses all ten (the `stack` job) |
| 2026-10-22 | the installed `v1.9.0` lacked `cns_versions`; a tool run from a wheel gave a traceback | the audit | Step 9: the boundary is said and tested; the `packaging` job asserts the tools ship |
| 2026-10-22 | the version was written in six places by hand | the audit | Step 10: `release --check`, `tests/test_release.py` |
| 2026-10-22 | with `PYTHONUNBUFFERED=1` the delivery guard did not hold: a gone reader or a full device ended all ten commands in a traceback and exit 1, and a lost first print stopped the work after it. The candidate's own CI was green because a CI runner's stdout is buffered, where the failure waits for the flush the guard makes | running the suite on a machine that sets `PYTHONUNBUFFERED=1`, after the 2.0.0 candidate's CI had passed | `delivery.run` guards the call that prints; `cns_composition/tests/test_delivery.py` runs all ten commands in both buffering modes for a gone reader, a closed descriptor 1 and a full device |
| 2026-10-24 | `repin --manifest` and `install_stack --install` given a binary file ended in a traceback and exit 1, the code a stale pin gets; `release --root <absent>` exited 1; `StackPin("WARDEN", 5).problems()` raised `TypeError` | the round-6 audit | Step 13: an undecodable file is a `DeliveryError`, so every command that reads one ends exit 2 with one line; `release` exits 2 for a root that is not a folder; `problems()` reports a field that is not text. `cns_composition/tests/test_tool_exit_codes.py`, `tests/test_stack.py` |
| 2026-10-30 | `release --check` from an installed wheel ended in a raw `[Errno 2]` and exit 1, and `circuit_canary` exited 1 for a missing stack folder, checkout or module, the code of "the circuit did not ACCEPT"; `circuit_refusals` already exited 2 | the round-8 audit | Stage 5 Wave 4: both exit 2 with one line; `tests/test_checkout_boundary.py`, `cns_composition/tests/test_circuit_canary.py` |
| 2026-10-24 | the hand-edited `watcher-mcu` line of `contracts/install-stack.txt` was held only by its version comment: its commit could be changed, or cut short, and `install_stack --check` and the suite passed. Nothing compared the installed `cns` with the release table's commit for the pinned tag either, so a force-moved `v2.0.0` with the same version would have passed | the round-6 audit | Step 14: `render` refuses a line outside the manifest that is not a full lowercase 40-character commit; `install_stack --installed` compares every installed commit (`direct_url.json`) with the commit named, and the installed `cns` with the table's commit for its tag. `cns_composition/tests/test_install_rendering.py` (the mutated-commit and force-moved-tag cases). The tag-moved case is proven on fake distributions; it fires in the `stack` job on a real install |
| 2026-10-24 | no linter ran in CI (it would have found unused imports, an ambiguous name, an unused variable and an import below code), `mypy cns_composition` reported 8 errors, every workflow named its actions by a moving tag (`actions/checkout@v4`, including the job that holds a write token), and the release check cut both commits of a mismatch to 12 characters so two commits that differ in the tail read as equal | the round-6 audit | Step 15: `ruff check .` and `mypy cns_composition` are `ci` steps and clean; every `uses:` is a full commit with a version comment; the mismatch message prints both commits whole. `tests/test_workflow_pins.py`, `tests/test_release.py` (the tail-difference case). The commits for upload-artifact and download-artifact were read from the action repositories with `git ls-remote`, because no sibling repository uses them |

## Ceilings code cannot fix

- The repositories are weeks old: the first CNS commit is 2026-09-11, the circuit's manifest is from 2026-10-15.
- One maintainer. Every repository in the ledger has the same author, and no second person has reviewed a change
  to a contract here.
- No outside user. Every consumer is in the same account; the ledger has nothing to say about anyone else.
- Every circuit repository pins CNS by its tag and every other circuit pin is a full commit. What the other
  repositories have tagged is for their own tags and releases pages to say; a statement here would go stale.
- Three repositories are marked private in `contracts/cns-links.json`: Resume_OS, Ecology_reborn, and ATS, which is public (VERIFIED on GitHub, 2026-11-19). The `links` job did not verify Ecology_reborn and Resume_OS on 2026-12-09 (run 48385615983).

<!-- ghost_buster:name-disagreements:begin -->
## Name disagreements

One value carried under two names. Every row is a bijection: the
parameter receives that variable and no other, and the variable reaches
that parameter and no other. That is the only case where the two names
provably denote one thing, and the only case where substituting one for
the other cannot capture a name that is legitimately in use elsewhere.

Nothing here has been renamed. Which name should win is a judgement:
the parameter is the contract, the variable is the caller's local, and
neither is automatically right.

| parameter | variable | call sites | files |
| --- | --- | --- | --- |
| `a` | `sig` | 1 | `docs/evidence/cns_map.py` |
| `repo` | `k` | 1 | `docs/evidence/cns_map.py` |

2 disagreement(s).

Regenerated by `ghost_buster <path> --annotate-names`, which also writes
the same note inline on each signature and each call. Edit the code, not
this block: it is rewritten whole every run and contains no timestamp, so
a run that changes nothing produces no diff.
<!-- ghost_buster:name-disagreements:end -->

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
Copyright 2026 William N. King.
