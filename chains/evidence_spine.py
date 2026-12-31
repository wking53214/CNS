"""One document through the evidence spine: HERALD reads it, TIE records it, Conservation_Kernel admits it, the Governance_Gateway lets it in, CCC takes it into its store.

WHY THIS EXISTS

Each of the five repositories is tested alone, and each binds its own verdict with `cns.gate.subject_digest`. What no
suite can see is the seams: whether the evidence that reaches the door is the evidence that was read, and whether a
verdict at one repository says anything about the next. This script runs one document through all five, then breaks
the run at each seam and states what happens. It adds no judgment and changes no repository. Where a seam holds, the
scenario says so; where nothing checks a seam, the scenario states that as a fact, so the day a repository starts
checking it, this script goes red and the fact is updated on purpose.

THE FIVE HOPS, AND WHAT CONNECTS THEM

  HERALD             reads the document and extracts claims (`herald.cns_connector.run_governed`), judging the
                     document at ALPHA and each claim at OMEGA, then exports the admitted claims (`herald.build_handoff`).
  TIE                takes the export as evidence (`tie.evidence.herald_intake.evidence_from_herald_export`). The export
                     must be signed (Ed25519) by a key TIE pins; TIE checks the signature itself. The spine's export key
                     is generated per run; a separate process holding only its public key verifies the export too.
  Conservation_Kernel  judges a root artifact before it becomes ancestry (`CnsRootAdmissionGate`).
  Governance_Gateway   judges the artifact at the admission door (`CnsGate`).
  CCC                  judges the attempt to ingest the document into its store (`CccGate`, ALPHA only), on a scratch
                       copy of the store, so deciding registers nothing.

None of the five ships the step from TIE evidence to a kernel root, or from a kernel root to a gateway artifact.
Spine (github.com/wking53214/Spine) does: it imports the repositories together and holds those steps and the one from
the document to CCC's attempt (`kernel_root`, `door`, `ccc_ingest`). This script passes Spine the deployment's choices
(the kernel's guard, the door's authority) and builds the weakened kernels some scenarios need itself. A caller can
still write its own step, and the kernel and the gateway cannot tell whether it was honest.

The roster is held once by `cns_composition.super_gate.SuperGate`: HERALD's source gate, the kernel's root gate and
the gateway and CCC at ALPHA, HERALD's confidence gate at OMEGA on the claim the decision rests on (the invoice amount).

The five gates each bind their verdict to what they judged, and nothing makes them judge the same document. So the
roster also names `same_subject`: for each of the five seats, a reader (`reads_*` below) says which document its
candidate is about and the SHA-256 of that document's text, and the super gate's first seat refuses the decision
unless all five agree. The readers for these five seats are Spine's, and the reader for TIE's intake seat is written
here; all are only as honest as the caller that uses them; what changed is that a hop which drifts from the document HERALD read is now caught, where before every
verdict was bound, PASS, and about a different thing.

WHAT THE ROSTER ASKS OF THE GUARDS THEMSELVES

A guard that exists is not a guard that works: a function that says yes to everything satisfies "has a guard". So the
roster's kernel seat hands the kernel's guards to predicates (`accept_guard`, `accept_evidence_guard`) that accept only
the kinds this script builds, and its CCC seat requires a write permission and accepts only that kind. The kernel's
parts are read-only, so the guards cannot be swapped through its public interface after approval. All of this is a
check on honest wiring and on careless or lazy substitution. Code in the same process that writes a private name can
still replace a guard, and that is a limit of checks inside one process, not something this script can close.

THE LAST HOP: A PERMISSION, NOT A HOPE

The roster decides, but registering the root is an action in another repository, and the kernel imports no CNS. So
the kernel here is built with `root_guard=DecisionGuard(reads_root)`: it registers a root only after the roster's
decision was a go, and then once, for the root that decision judged. A refused decision leaves the guard shut, and so does one the roster
did not issue (`Decision.issued`). The guard is also bound to the kernel's own verdict: it opens only for the root whose
whole artifact digest (every proposition, the producer, the time) is what the kernel's seat judged, and only for a decision
whose roster seats every one of `REQUIRED_SEATS`, so a root with the same id, content and source but a rewritten
proposition is refused, and so is a decision from some other roster. CCC's guard is bound the same way, to the exact
operation and arguments its seat judged. A
kernel built without a guard cannot be stopped from outside, but the roster refuses to approve one (the kernel's
seat is built with `require_guard=True`), so no approval is ever issued for it. Calling such a kernel directly still
registers a root, and a scenario records that as the one GAP left: the guard protects the kernels that carry it. Newer
kernels refuse to be built that way unless the builder passes `allow_unguarded_roots=True`, which this script does
only for that scenario, so the gap is reachable only by saying so.

THE EVIDENCE: A PERMISSION THAT CHECKS WHERE A RECORD CAME FROM

The kernel's registry holds the evidence a root cites, and the root seat checks that a citation exists, so the
evidence has to be added before the roster can decide. No decision exists yet, so a decision guard cannot be the
permission here. The kernel is built with `evidence_guard=tie_evidence_guard(...)` instead: it takes a record only if
TIE produced its id, it is a source observation, and its source and the source-text hash TIE recorded for it match what
TIE wrote (the caller's account of the text is not consulted). A record TIE never produced, one carrying another
document's source or text, or one of another kind is refused, and a FACT root citing the forged id is then not
admissible. Each root's claims are also bound to the statement of the evidence they cite (the kernel's admission
refuses a claim that says $4,120.00 while its evidence says $412.00). This guard is not spent by a yes,
because one document gives TIE many records. It checks provenance, not a person's approval. A kernel built without an
evidence guard takes any evidence, and a scenario records that as the second GAP. Current kernels refuse to be built
that way unless the builder passes `allow_unguarded_evidence=True`, which this script does only for that scenario and
for the roster's refusal of such a kernel. As with the root guard, the roster
refuses to approve such a kernel (the kernel's seat is built with `require_evidence_guard=True`), so no approval is
issued for it; calling it directly is still not stopped.

Two other seams are closed in the repositories themselves, and the scenarios check them from here. The kernel refuses a
root stated as FACT that cites no evidence. A person's sign-off at HERALD reaches TIE on its own path
(`signoffs_from_herald_export`), naming who confirmed it, why and when, apart from machine readings. HERALD's
confidence gate is given its document, so it re-checks each claim's citation instead of logging that it did not.
A scenario hands it the text HERALD read as a record relabelled as an attestation: same_subject compares identity
and text, not standing, so only the re-check can refuse it, and it does.

THE PERMISSION, PORTABLE

`DecisionGuard` proves an approval with a key only this process holds, so on its own the spine's authorization ends
at the process boundary. The PORTABLE scenarios carry the same roster decision across it with UAI-1
(`cns_interop`, in the UAI repository: github.com/wking53214/UAI-2, docs/interop/UAI-1.md there). The party that acts (an operator identity) asks the roster, over signed JSON
messages, for a judgment of the document the roster already holds; the roster runs the same SuperGate and signs what
it decided, root included (`from_super_gate` refuses a decision this process did not issue). The kernel's
`root_guard` and CCC's `write_permission` are then a `RemoteDecisionGuard`: it holds the roster's public identity,
the identity it acts for and a ledger file, nothing secret, so any process can run it. A forged or edited decision is
refused, a refusal opens nothing, and a second process sharing the ledger (`interop/act.py`, run as its own program)
cannot spend the approval again. Single use holds per shared ledger: a process acting for the operator with a ledger
of its own accepts the spent approval again, and a GAP records that. Neither the kernel nor CCC changed; each takes
any callable as its permission.

WHAT THIS DOES NOT COVER

ZTS (it ships no gate CNS can seat), sentinel_os and GSA-815 (they need PostgreSQL, Redis and a vendored kernel to
run). Their seams are not exercised here and nothing below speaks for them.

CCC is covered as far as its gate goes and as far as its write permission goes. The gate judges an attempted `ingest`.
CCC built with the roster's guard as its `write_permission` asks that guard before each write that can carry a document
or a conclusion: `ingest` and `record`, which carry a document, and the doors that add a conclusion, finding, observation,
or link (`derive`, `infer`, `interpret`, `record_external_finding`, `discover`, `detect_road_sign`, `record_road_sign`,
`attach_evidence`, `relate`). An approved decision opens `ingest` and `record` once, for the one document it judged. The
other doors carry no document the roster judged, so they stay refused after any decision. CCC does not ask the roster
about operations on existing records or a person's own acts (`accept`, `reject`, `decide`, and the rest): they use CCC's
human verifier instead, so a machine's roster does not hold up a person's decision. The doors CCC gates are read off CCC
itself and compared with the reader's two lists, so a door that CCC gates and the reader does not name, or the reverse,
turns this script red. A CCC built without a
permission is not stopped, and nothing here can see that. `ingest` takes the document in as UNKNOWN: CCC refuses to
ingest a conclusion and a model may not enter material as evidence. Methods CCC still leaves open (`detect_conflict`,
`ask`) are not spoken for here.

This is a check, not a demonstration: every scenario states the facts it must produce, and the script exits 1 if any
differs, naming the scenario and the fact. Run with HERALD (at its root), TIE, Conservation_Kernel and
Governance_Gateway and Spine (each under src/), and CCC and UAI-2 (each at its root) importable.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import re
import os
import secrets
import subprocess
import sys
import tempfile
import time
from typing import Callable, Dict, List, Optional, Tuple

from ccc.cns_connector import Attempt, CccGate
from ccc.errors import WritePermissionRefused
from ccc.models import Actor as CccActor
from ccc.models import EpistemicStatus as CccStatus
from ccc.models import ProvenanceStatus, RoadSignCategory
from ccc.system import CCCSystem
from cns.gate import GateOutcome, GateResult
from cns_composition.figure_check import disagreements
from cns_composition.evidence_trace import EvidenceTrace, problems
from cns_composition.held_records import ConsistentWithHeld, Statement, statement_digest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cns_composition.decision_guard import DecisionGuard
from cns_composition.super_gate import Decision, Judged, SuperGate
from cns_interop.decision import RemoteDecisionGuard
from cns_interop.envelope import Envelope, Refused, sign_envelope
from cns_interop.identity import Signer
from cns_interop.ledger import FileLedger
from cns_interop.manifest import Capability
from cns_interop.session import Decider, Requester
from cns_interop.trust import TrustPolicy
from cns_interop.wire import dumps, loads
from conservation_kernel import Actor, Artifact as RootArtifact, ConservationKernel, EvidenceRecord, Proposition
from conservation_kernel.cns_connector import CnsRootAdmissionGate
from conservation_kernel.enums import EpistemicStatus as RootStatus
from conservation_kernel.enums import EvidenceKind, OriginStatus
from conservation_kernel.errors import InvalidEvent
from conservation_kernel.ledger import ConservationLedger
from conservation_kernel.registry import EvidenceRegistry
from governance_gateway.cns_connector import CnsGate as GatewayGate
from governance_gateway.gateway import GovernanceGateway
from governance_gateway.models import Artifact as DoorArtifact
from governance_gateway.models import Authority, EpistemicStatus, Scope
from herald import ConfidenceGate, HumanConfirmation, build_handoff
from herald.extract import extract as herald_extract
from herald.cns_connector import (HeraldConfidenceGate, HeraldSourceGate,
                                  run_governed)
from herald.handoff import export_key_id as herald_export_key_id
from herald.handoff import export_public_pem
from herald.source import STANDING_ATTESTATION, STANDING_RECORD, SourceDocument
from tie.evidence.herald_intake import HeraldIntakeRefused, evidence_from_herald_export, signoffs_from_herald_export
from tie.evidence.herald_intake import export_key_id as tie_export_key_id
from tie.cns_connector import INTAKE_SUBJECT, HeraldIntake, TieIntakeGate, intake_digest
from tie.models import SourceRecord
from spine.ccc import binds_write, ccc_doors_all_named, ccc_ingest, reads_write
from spine.door import door as spine_door
from spine.evidence import TieEvidenceGuard, kernel_evidence, tie_evidence_guard
from spine.evidence import kernel_root as spine_kernel_root
from spine.readers import (binds_attempt, binds_claim, binds_document, binds_door, binds_root, reads_attempt,
                           reads_claim, reads_document, reads_door, reads_root, sha256)

PASS, BREACH = GateOutcome.PASS.value, GateOutcome.TERMINAL_BREACH.value

#: HERALD's export key for this run: generated fresh, never stored. TIE pins only its public half. The spine checks
#: that HERALD and TIE agree on the label the key is known by, so a drift between the two repositories fails here.
EXPORT_KEY = Ed25519PrivateKey.generate()
TRUSTED_KEYS = {tie_export_key_id(EXPORT_KEY.public_key()): EXPORT_KEY.public_key()}
assert tie_export_key_id(EXPORT_KEY.public_key()) == herald_export_key_id(EXPORT_KEY.public_key())

#: The one authority the spine's door carries. The gateway is given a verifier that accepts only this, because the
#: gateway accepts any well-formed authority unless it is told how to check one.
SPINE_AUTHORITY = Authority(actor="evidence-spine", grant="read")


def spine_authority_verifier(authority: Authority) -> bool:
    return authority == SPINE_AUTHORITY


def spine_gateway_gate() -> GatewayGate:
    return GatewayGate(inner=GovernanceGateway(authority_verifier=spine_authority_verifier))

#: The gates policy requires in every decision, written out by hand. It is deliberately not built from the seats
#: below: a roster checked against itself passes with a gate missing, because whatever is missing is missing from
#: both. Dropping or renaming a gate must fail here, so changing this list is a policy change made in review.
REQUIRED_SEATS = (
    "HERALD:herald_source",
    "TIE:tie_intake",
    "Conservation_Kernel:root_admission",
    "Governance_Gateway:governance_gateway",
    "HERALD:herald_confidence",
    "CCC:ccc.transition",
    "CNS:same_subject",
    "CNS:same_root",
    "CNS:consistent_with_held",
)

#: How long, in seconds, a decision of this roster stays good. An approval nobody uses should not wait forever to be
#: used: the guard refuses a decision once it has expired. Policy, like REQUIRED_SEATS: reviewed with it.
SPINE_TTL = 300.0

INVOICE = ("Invoice INV-2207 dated 2026-03-04 came to $412.00 for the burst kitchen pipe. "
           "Payment of $412.00 was received on 2026-03-11.")
INFLATED = ("Invoice INV-2207 dated 2026-03-04 came to $4,120.00 for the burst kitchen pipe. "
            "Payment of $4,120.00 was received on 2026-03-11.")


@dataclasses.dataclass
class Read:
    """What HERALD produced for one document."""

    document: SourceDocument
    gate: ConfidenceGate
    claims: list
    export: dict

    def amount(self):
        return next(c for c in self.claims if c.kind == "amount")


def herald(text: str, source_id: str = "doc-1", gate: Optional[ConfidenceGate] = None, confirm: bool = False,
           signing_key: Optional[Ed25519PrivateKey] = None, audience: str = "TIE") -> Read:
    """HERALD's governed run, then its export. With `confirm`, a named human signs off every refused claim first."""
    document = SourceDocument(source_id=source_id, text=text, standing=STANDING_RECORD)
    gate = gate if gate is not None else ConfidenceGate()
    claims = [claim for claim, _ in run_governed(document, confidence_gate=gate).verdicts]
    decisions = []
    for claim in claims:
        confirmation = None
        if confirm and claim.confidence < gate.threshold_for(claim.kind):
            confirmation = gate.record_confirmation(HumanConfirmation(
                claim_id=claim.claim_id, confirmed_value=claim.value, confirmed_by="dana.reviewer",
                rationale="checked against the paper invoice"))
        decisions.append(gate.submit(claim, document=document, confirmation=confirmation))
    key = EXPORT_KEY if signing_key is None else signing_key
    return Read(document, gate, claims, build_handoff(claims, decisions, document, export_signing_key=key,
                                                         audience=audience).to_dict())


def tie(export: dict, source_id: str, text: str) -> Tuple[list, str]:
    """TIE's intake of a HERALD export: (evidence, refusal). Exactly one of the two is empty."""
    try:
        return evidence_from_herald_export(SourceRecord(source_id=source_id, content=text), export,
                                           trusted_keys=TRUSTED_KEYS), ""
    except HeraldIntakeRefused as exc:
        return [], str(exc)


def tie_intake(export: dict, source_id: str, text: str) -> HeraldIntake:
    """What TIE's seat is handed: the source and the export, as `tie()` is given them."""
    return HeraldIntake(SourceRecord(source_id=source_id, content=text), export)


def kernel_root(evidence: list, source_id: str, text: str, status: RootStatus = RootStatus.INFERENCE,
                cite_evidence: bool = True, guard: Optional[DecisionGuard] = None,
                unguarded: bool = False, evidence_guarded: bool = True,
                permissive: bool = False) -> Tuple[ConservationKernel, RootArtifact]:
    """The kernel and the root for one run, from TIE's evidence.

    The honest build is Spine's `kernel_root`, given the deployment's guard (the one passed, else a fresh one that
    nothing opens). Spine offers no way to build a weaker kernel, so the weakened builds some scenarios need are written
    here. `unguarded=True` builds the kernel without a root guard, which registers any root it admits.
    `evidence_guarded=False` builds it without an evidence guard, which takes any evidence at all. `permissive=True`
    builds it with a guard of each kind that says yes to everything: a guard is there, and nothing stands behind it.
    `cite_evidence=False` leaves the propositions citing no evidence."""
    if not (unguarded or permissive) and evidence_guarded and cite_evidence:
        return spine_kernel_root(evidence, source_id, text, root_guard=guard or fresh_guard(), status=status)
    if permissive:
        kernel = ConservationKernel(root_guard=lambda artifact: True, evidence_guard=lambda record: True)
    else:
        kernel = ConservationKernel(root_guard=None if unguarded else guard or fresh_guard(), allow_unguarded_roots=unguarded,
                                    allow_unguarded_evidence=not evidence_guarded,
                                    evidence_guard=tie_evidence_guard(evidence, source_id) if evidence_guarded else None,
                                    refuse_inactive_root_evidence=True)
    propositions = []
    for n, record in enumerate(evidence):
        pid = f"p{n}"
        kernel.registry.add_evidence(kernel_evidence(record, pid))
        propositions.append(Proposition(proposition_id=pid, text=record.statement, epistemic_status=status,
                                        origin=OriginStatus.MACHINE_ORIGINATED,
                                        evidence_refs=(record.evidence_id,) if cite_evidence else (),
                                        source_refs=(source_id,)))
    if not propositions:
        propositions.append(Proposition(proposition_id="p0", text=text, epistemic_status=status,
                                        origin=OriginStatus.MACHINE_ORIGINATED, source_refs=(source_id,)))
    return kernel, RootArtifact(artifact_id=f"root:{source_id}", content=text, propositions=tuple(propositions),
                                producer=Actor.system("tie"))


def door(root: RootArtifact, source_id: str) -> DoorArtifact:
    """Spine's `door`, carrying this script's one authority."""
    return spine_door(root, source_id, authority=SPINE_AUTHORITY)


def tampered(artifact: DoorArtifact) -> DoorArtifact:
    """A door artifact whose payload changed after its integrity digest was computed."""
    return dataclasses.replace(artifact, payload={**artifact.payload, "note": "edited after sealing"})


def reads_intake(intake: HeraldIntake) -> Judged:
    """The source TIE is asked to take the export in for, and the digest of that source's text."""
    return Judged(intake.source.source_id, sha256(intake.source.content))


def reads_root_link(root: RootArtifact) -> Judged:
    """The kernel root the kernel's seat judges, by its whole artifact digest."""
    return Judged("kernel-root", str(root.artifact_digest))


def reads_door_root(entry: DoorArtifact) -> Judged:
    """The kernel root the door says it was built from. Its payload is the door's own claim, which this holds it to."""
    return Judged("kernel-root", str(entry.payload["root"]))


#: The seats that must name one kernel root: the kernel judges a root, and the gateway judges a door that says which
#: root it came from. Both read the same document, so `same_subject` cannot see them disagree. Policy, like READERS.
ROOT_LINK = {"Conservation_Kernel:root_admission": reads_root_link,
             "Governance_Gateway:governance_gateway": reads_door_root}

#: Money as a person writes it: a currency sign or code before a number, a number before a currency code or word, or a
#: currency word on its own (amounts written in words). Used only to notice money the extractor did not read.
MONEY_MENTION = re.compile(
    r"(?:[$\u20ac\u00a3\u00a5\u20b9]|\b(?:USD|EUR|GBP|CAD|AUD|CHF|JPY|NZD|INR)\b)\s*\d[\d,.]*"
    r"|\d[\d,.]*\s*(?:dollars?|euros?|pounds?|USD|EUR|GBP|CAD|AUD|CHF|JPY|NZD|INR)\b"
    r"|\b(?:dollars?|euros?|pounds?)\b", re.IGNORECASE)


#: A word after an amount that changes its size. The extractor reads "$412 thousand" as $412, so this is a misreading.
SIZE_WORD = re.compile(r"\s*(?:hundred|thousand|million|billion|bn)\b", re.IGNORECASE)


def statement_of(document: SourceDocument) -> Statement:
    """What a document states, read with HERALD's own extractor: its reference numbers and its amounts. The digest is of
    the text with its whitespace collapsed, so the same words laid out differently are still one text.

    The extractor reads a reference only in capitals, so references are also read from the text in capitals. Money the
    extractor did not turn into an amount, or turned into one without the size word after it, sets `unread`, so a
    document under a held number is not passed on the strength of the part that happened to be readable."""
    claims = herald_extract(document.text, source_id=document.source_id)
    capitals = herald_extract(document.text.upper(), source_id=document.source_id)
    read = [c.span for c in claims if c.kind == "amount"]
    unread = (any(not any(m.start() < end and start < m.end() for start, end in read)
                  for m in MONEY_MENTION.finditer(document.text))
              or any(SIZE_WORD.match(document.text, end) for _, end in read))
    return Statement(
        name=document.source_id,
        text_digest=sha256(" ".join(document.text.split())),
        references=tuple(sorted({str(c.value).strip().upper() for c in (*claims, *capitals) if c.kind == "reference"})),
        values=tuple(sorted({f"{c.value['currency']} {c.value['amount']:.2f}" for c in claims if c.kind == "amount"})),
        unread=unread)


def held_in(system: CCCSystem) -> Callable[[], List[Statement]]:
    """What the CCC a write would go to already holds, read from its own records. Policy, like READERS."""
    def held() -> List[Statement]:
        return [statement_of(SourceDocument(source_id=str(a.metadata.get("source_id") or a.artifact_id), text=a.content,
                                            standing=STANDING_RECORD))
                for a in system.store.artifacts.values() if a.content]
    return held


def reads_held(document: SourceDocument) -> Judged:
    return reads_document(document)


def binds_held(document: SourceDocument) -> Tuple[str, str]:
    """What the comparison's verdict is bound to: what the document states."""
    return "consistent_with_held", statement_digest(statement_of(document))


#: How each seat's candidate says which document it is about. Policy, like REQUIRED_SEATS: reviewed with it.
READERS = {"HERALD:herald_source": reads_document, "TIE:tie_intake": reads_intake, "CNS:consistent_with_held": reads_held, "Conservation_Kernel:root_admission": reads_root,
           "Governance_Gateway:governance_gateway": reads_door, "HERALD:herald_confidence": reads_claim,
           "CCC:ccc.transition": reads_attempt}


def binds_intake(intake: HeraldIntake) -> Tuple[str, str]:
    """What TIE's verdict on an intake is bound to: the source and the evidence ids TIE produces from this export. Reading
    it takes the intake in again, so an export TIE refuses cannot be read and a PASS for it would be unproven."""
    records = evidence_from_herald_export(intake.source, intake.export, trusted_keys=TRUSTED_KEYS)
    return INTAKE_SUBJECT, intake_digest(intake.source, records)


#: What each seat's verdict must be bound to, read with the digest function that seat's own repository exports. With
#: `strict_binding` a verdict bound to anything else is a breach. Policy, like READERS: reviewed with it.
BINDINGS = {"HERALD:herald_source": binds_document, "TIE:tie_intake": binds_intake, "CNS:consistent_with_held": binds_held, "Conservation_Kernel:root_admission": binds_root,
            "Governance_Gateway:governance_gateway": binds_door, "HERALD:herald_confidence": binds_claim,
            "CCC:ccc.transition": binds_attempt}


#: What kind of gate belongs in each seat: the class its own repository ships. A seat's name says which gate is meant;
#: this says the object there is one. Policy, like READERS: reviewed with it.
GATE_TYPES = {"HERALD:herald_source": lambda gate: isinstance(gate, HeraldSourceGate),
              "CNS:consistent_with_held": lambda gate: isinstance(gate, ConsistentWithHeld),
              "TIE:tie_intake": lambda gate: isinstance(gate, TieIntakeGate),
              "Conservation_Kernel:root_admission": lambda gate: isinstance(gate, CnsRootAdmissionGate),
              "Governance_Gateway:governance_gateway": lambda gate: isinstance(gate, GatewayGate),
              "HERALD:herald_confidence": lambda gate: isinstance(gate, HeraldConfidenceGate),
              "CCC:ccc.transition": lambda gate: isinstance(gate, CccGate)}


class _Lookalike:
    """A gate with the real one's name and position that checks nothing: it passes whatever it is handed and binds its
    verdict to exactly what the spine expects for that seat, so only a check of what it IS can tell it apart."""

    def __init__(self, seat: str, real: object) -> None:
        self.name, self.position, self._seat = real.name, real.position, seat  # type: ignore[attr-defined]

    def check(self, candidate: object) -> GateResult:
        subject, digest = BINDINGS[self._seat](candidate)
        return GateResult(gate=self.name, position=self.position, outcome=GateOutcome.PASS, reason="passes anything",
                          subject=subject, subject_digest=digest)


def fresh_guard(clock: Callable[[], float] = time.time) -> DecisionGuard:
    """A closed guard that will open, once, for the exact root the kernel's seat judged, and only for a decision from
    a roster that seats every required seat. Policy, like READERS."""
    return DecisionGuard(reads_root, seat="Conservation_Kernel:root_admission", binding_of=binds_root,
                         expected_seats=REQUIRED_SEATS, require_gate_types=True, clock=clock)


def no_human_acts(request: object) -> bool:
    """CCC's human verifier for these chains. They perform no human-only act on CCC (no ratify, erase, decide and the
    rest), so it refuses every one: a human act reaching CCC here would be a defect, not a scenario. CCC refuses to
    be built without a verifier (CCC c27b99b), and opting out would hide what CCC now guards."""
    return False


def fresh_ccc_guard() -> DecisionGuard:
    """A closed guard to give CCC as its `write_permission`: it opens, once, for the exact call CCC's seat judged, and
    only for a decision from a roster that seats every required seat. Policy, like READERS."""
    return DecisionGuard(reads_write, seat="CCC:ccc.transition", binding_of=binds_write, expected_seats=REQUIRED_SEATS,
                         require_gate_types=True)


def refused_by_permission(call: Callable[[], object]) -> bool:
    """Run a direct write on CCC: True if CCC's permission refused it, False if it went through."""
    try:
        call()
        return False
    except WritePermissionRefused:
        return True


@dataclasses.dataclass(frozen=True)
class CccFinding:
    """A finding shaped the way `record_external_finding` reads one. Its contract is structural, so a plain stand-in
    is all it needs; no finding-producing repository is imported here."""

    conclusion: str
    method: str
    source_material: Tuple[str, ...]
    confidence: Optional[float]
    verified: bool
    evidence: Tuple[Tuple[str, str], ...] = ()


def direct_finding_writes(system: CCCSystem) -> List[bool]:
    """Try, directly on `system`, the four doors that create findings and road signs, in this order:
    `record_external_finding`, `discover`, `detect_road_sign`, `record_road_sign`. For each, True if CCC's
    permission refused it, False if it went through."""
    model = CccActor.model("herald")
    finding = CccFinding(conclusion="the payment line repeats the invoice amount", method="evidence-spine",
                         source_material=("doc-1",), confidence=0.6, verified=True)
    sign = {"observation": "the payment line repeats the invoice amount",
            "category": RoadSignCategory.UNEXPECTED_CONNECTION, "actor": model}

    def refused(call: Callable[[], object]) -> bool:
        # A door that fails for some other reason (CCC with no permission may stop on its own checks) was not
        # refused by the permission, so this says False and the scenario fails by its facts, not by a crash.
        try:
            return refused_by_permission(call)
        except Exception:  # noqa: BLE001
            return False

    return [refused(lambda: system.record_external_finding(finding, actor=model)),
            refused(lambda: system.discover(source_material=("doc-1",), method="evidence-spine",
                                            conclusion=finding.conclusion, confidence=0.6, actor=model)),
            refused(lambda: system.detect_road_sign(**sign)),
            refused(lambda: system.record_road_sign(**sign))]


def findings_written(system: CCCSystem) -> int:
    """How many findings and road signs `system` holds."""
    return len(system.store.discoveries) + len(system.store.road_signs)


def register(kernel: ConservationKernel, root: RootArtifact) -> Tuple[bool, bool]:
    """Ask the kernel to register the root: (registered, refused by the root guard)."""
    try:
        kernel.register_root(root)
        return True, False
    except Exception as exc:  # noqa: BLE001 - any refusal counts as the kernel declining
        return False, "root guard" in str(exc)


def authorize(guard: DecisionGuard, decision) -> bool:
    """Hand the guard the decision. It stays closed, and this says False, unless the decision is a go."""
    try:
        guard.authorize(decision)
        return True
    except ValueError:
        return False


class _Unchecked(logging.Handler):
    """Counts HERALD's own report that a claim was judged without its document (the gate logs it, it does not refuse)."""

    def __init__(self) -> None:
        super().__init__()
        self.count = 0

    def emit(self, record: logging.LogRecord) -> None:
        if "NOT re-checked" in record.getMessage():
            self.count += 1


def is_root_guard(guard: object) -> bool:
    """The kernel's root guard is acceptable to the roster only if it is a kind of guard this script builds: the
    in-process `DecisionGuard`, or the portable `RemoteDecisionGuard` that holds only the roster's public identity."""
    return isinstance(guard, (DecisionGuard, RemoteDecisionGuard))


def is_evidence_guard(guard: object) -> bool:
    return isinstance(guard, TieEvidenceGuard)


def is_write_permission(permission: object) -> bool:
    """CCC's write permission is acceptable only if it is a kind of guard this script builds (see `is_root_guard`)."""
    return isinstance(permission, (DecisionGuard, RemoteDecisionGuard))


def decide(read: Read, kernel: ConservationKernel, root: RootArtifact, entry: DoorArtifact, drop: str = "",
           ccc: Optional[Attempt] = None, system: Optional[CCCSystem] = None, ttl: Optional[float] = SPINE_TTL,
           lookalike: str = "", type_checked: bool = True, intake: Optional[HeraldIntake] = None,
           released: Optional[Callable] = None):
    """The whole roster, decided once. Returns the decision and how many claims HERALD judged without their document.

    CCC judges `ccc` (by default, the document HERALD read) against `system` (by default, an empty store that carries
    this script's write permission). The kernel's guards and CCC's permission must be the kinds this script builds.
    The decision stops counting `ttl` seconds after it is issued (`SPINE_TTL`). `lookalike` names a seat whose gate is
    replaced by one that has the same name and position and passes whatever it is handed, bound correctly;
    `type_checked=False` builds the roster without the check of what kind of gate stands in each seat. Both exist so a
    scenario can show what the check is for. TIE's seat judges `intake` (by default the read's own export and document,
    which is what almost every scenario gives TIE); a scenario that hands TIE something else passes it. The comparison
    with held records reads the same CCC the write would go to; `released` is the deployment's check that a person
    released a document it held."""
    target = system if system is not None else CCCSystem(human_verifier=no_human_acts, write_permission=fresh_ccc_guard())
    steps = [("HERALD", HeraldSourceGate(), read.document),
             ("CNS", ConsistentWithHeld(statement_of, held_in(target), released=released), read.document),
             ("TIE", TieIntakeGate(TRUSTED_KEYS),
              intake or tie_intake(read.export, read.document.source_id, read.document.text)),
             ("Conservation_Kernel", CnsRootAdmissionGate(kernel, require_guard=True, require_evidence_guard=True,
                                                          accept_guard=is_root_guard,
                                                          accept_evidence_guard=is_evidence_guard,
                                                          require_statement_binding=True), root),
             ("Governance_Gateway", spine_gateway_gate(), entry),
             ("CCC", CccGate(target,
                             require_permission=True, accept_permission=is_write_permission),
              ccc or ccc_ingest(read.document.text, read.document.source_id)),
             ("HERALD", HeraldConfidenceGate(read.gate, document=read.document), read.amount())]
    steps = [step for step in steps if f"{step[0]}:{step[1].name}" != drop]
    steps = [(repo, _Lookalike(f"{repo}:{gate.name}", gate) if f"{repo}:{gate.name}" == lookalike else gate, c)
             for repo, gate, c in steps]
    seats = [(repo, gate) for repo, gate, _ in steps]
    unchecked, log = _Unchecked(), logging.getLogger("herald.gate")
    propagate, log.propagate = log.propagate, False
    log.addHandler(unchecked)
    try:
        readers = {seat: reads for seat, reads in READERS.items() if seat != drop}
        bindings = {seat: binds for seat, binds in BINDINGS.items() if seat != drop}
        kinds = {seat: kind for seat, kind in GATE_TYPES.items() if seat != drop} if type_checked else None
        link = {seat: reads for seat, reads in ROOT_LINK.items() if seat != drop}
        agree = {"same_root": link} if drop != "CNS:same_root" and len(link) > 1 else None
        decision = SuperGate(seats, required=REQUIRED_SEATS, same_subject=readers, binding_of=bindings,
                             strict_binding=True, gate_types=kinds, also_agree=agree).decide(
            {f"{repo}:{gate.name}": c for repo, gate, c in steps}, ttl=ttl)
    finally:
        log.removeHandler(unchecked)
        log.propagate = propagate
    return decision, unchecked.count


def trace(read: Read, tie_source_id: str, tie_text: str, evidence: list, root: RootArtifact, entry: DoorArtifact) -> EvidenceTrace:
    """The facts each hop states about the document, read off the real objects. Every value is the repository's own."""
    return EvidenceTrace(
        herald_source_id=read.document.source_id, herald_text_sha256=read.document.content_hash,
        claim_source_hashes=tuple(e["source_hash"] for e in read.export["admitted"]),
        tie_source_id=tie_source_id, tie_text_sha256=sha256(tie_text),
        tie_evidence_ids=tuple(e.evidence_id for e in evidence),
        tie_evidence_source_ids=tuple(e.source_ref.source_id for e in evidence),
        root_text_sha256=root.content_digest,
        root_source_refs=tuple(ref for prop in root.propositions for ref in prop.source_refs),
        root_evidence_refs=tuple(ref for prop in root.propositions for ref in prop.evidence_refs),
        root_artifact_digest=root.artifact_digest,
        door_root_digest=str(entry.payload["root"]), door_source_id=str(entry.provenance["source_id"]))


def facts(decided, evidence: list, refusal: str, seen: Optional[EvidenceTrace] = None, **extra) -> Dict[str, object]:
    decision, unchecked = decided
    run = decision.run
    return {"outcome": run.outcome.value, "allowed": decision.allowed,
            "blocked_by": sorted(r.gate for r in run.blocking()),
            "tie_refused": bool(refusal), "tie_evidence": len(evidence),
            "tie_source": sorted({e.source_ref.source_id for e in evidence}),
            "omega_source_checked": run.omega_ran and unchecked == 0,
            "one_document": problems(seen) == [] if seen is not None else None, **extra}


def stopped(refusal: str, **extra) -> Dict[str, object]:
    """TIE refused, so nothing downstream had anything to judge. The reason is a fact: a refusal for the wrong
    reason (any failure at all) would otherwise vouch for a seam it never tested."""
    return {"outcome": "not reached", "allowed": False, "blocked_by": [], "tie_refused": bool(refusal),
            "tie_refused_because": _because(refusal), "tie_evidence": 0, "tie_source": [], **extra}


#: TIE's own words for the two refusals the seams rest on (tie.evidence.herald_intake).
REFUSAL_PHRASES = {"different text": "read from different text", "export did not verify": "export did not verify",
                   "renamed source": "HERALD export is about source"}


def _because(refusal: str) -> str:
    """Which of TIE's refusals this was, by its own wording, or the raw text if it was neither."""
    return next((label for label, phrase in REFUSAL_PHRASES.items() if phrase in refusal), refusal)


def held_for_figures(odd: list) -> Dict[str, object]:
    """The document disagrees with itself about a figure, so nothing downstream is asked to judge it: a person looks.
    This is a flag, not a verdict (see cns_composition.figure_check for what it can and can not see)."""
    return {"outcome": "not reached", "allowed": False, "blocked_by": [], "tie_refused": False, "tie_evidence": 0,
            "tie_source": [], "figures_disagree": [list(pair) for pair in odd]}


def run(text: str = INVOICE, source_id: str = "doc-1") -> Dict[str, object]:
    odd = disagreements(text)
    if odd:
        return held_for_figures(odd)
    read = herald(text, source_id)
    evidence, refusal = tie(read.export, source_id, text)
    if refusal:
        return stopped(refusal)
    kernel, root = kernel_root(evidence, source_id, text)
    entry = door(root, source_id)
    return facts(decide(read, kernel, root, entry), evidence, refusal, trace(read, source_id, text, evidence, root, entry))


TRANSPOSED = ("Invoice INV-2207 dated 2026-03-04 came to $412.00 for the burst kitchen pipe. "
              "Payment of $421.00 was received on 2026-03-11.")


def transposed_figures_run() -> Dict[str, object]:
    """One document states $412.00 and $421.00. Every stage would carry it faithfully; the figure check holds it."""
    return run(TRANSPOSED, "doc-1")


def export_to_other_text() -> Dict[str, object]:
    read = herald(INVOICE)
    evidence, refusal = tie(read.export, "doc-1", INFLATED)
    return stopped(refusal) if refusal else {"tie_refused": False, "tie_evidence": len(evidence)}


def export_edited() -> Dict[str, object]:
    read = herald(INVOICE)
    export = {**read.export, "admitted": [{**read.export["admitted"][0], "raw": "INV-9999"}, *read.export["admitted"][1:]]}
    evidence, refusal = tie(export, "doc-1", INVOICE)
    return stopped(refusal) if refusal else {"tie_refused": False, "tie_evidence": len(evidence)}


def export_relabelled() -> Dict[str, object]:
    """HERALD read doc-1; TIE is told the same text is doc-7. TIE refuses: the export names the document it is about."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-7", INVOICE)
    return stopped(refusal) if refusal else {"tie_refused": False, "tie_evidence": len(evidence)}


def mixed_run() -> Dict[str, object]:
    """HERALD's gates judge the true invoice; the kernel and the gateway judge what was built from the inflated one."""
    true_read = herald(INVOICE, "doc-1")
    inflated_read = herald(INFLATED, "doc-1")
    evidence, refusal = tie(inflated_read.export, "doc-1", INFLATED)
    kernel, root = kernel_root(evidence, "doc-1", INFLATED)
    entry = door(root, "doc-1")
    return facts(decide(true_read, kernel, root, entry, intake=tie_intake(inflated_read.export, "doc-1", INFLATED)),
                 evidence, refusal, trace(true_read, "doc-1", INFLATED, evidence, root, entry),
                 root_text_is_what_herald_read=root.content == true_read.document.text)


def root_from_unread_source() -> Dict[str, object]:
    """The kernel root is an inference citing a source no hop ever read, and no evidence at all."""
    read = herald(INVOICE, "doc-1")
    kernel, root = kernel_root([], "doc-never-read", "The invoice came to $41,200.00.")
    entry = door(root, "doc-never-read")
    return facts(decide(read, kernel, root, entry), [], "", trace(read, "doc-1", INVOICE, [], root, entry))


def refused_by_evidence_guard(call: Callable[[], object]) -> bool:
    """Run a direct add of evidence: True if the kernel's evidence guard refused it, False if it went in."""
    try:
        call()
        return False
    except InvalidEvent as exc:
        return "evidence guard did not authorize" in str(exc)


def evidence_record(evidence_id: str, source_id: str, text: str, kind: EvidenceKind = EvidenceKind.SOURCE_OBSERVATION,
                    subject: str = "p0") -> EvidenceRecord:
    """An evidence record as `kernel_root` writes one, with every part open to change."""
    return EvidenceRecord(evidence_id=evidence_id, subject_id=subject, kind=kind, provided_by=Actor.model("herald"),
                          detail={"source_id": source_id, "source_sha256": sha256(text)})


def evidence_not_from_tie() -> Dict[str, object]:
    """Evidence added straight to a kernel's registry by a caller, when the kernel carries the evidence guard.

    The guard knows the evidence TIE produced from the true invoice. A record with an id TIE never produced, one that
    carries a real TIE id but the inflated invoice's text, one that names another source, and one that claims another
    kind are each refused; the honest record goes in. Then a root stated as FACT that cites the forged id is judged by
    the kernel, which finds nothing behind the citation."""
    read = herald(INVOICE, "doc-1")
    evidence, _ = tie(read.export, "doc-1", INVOICE)
    honest = evidence[0].evidence_id
    kernel = ConservationKernel(root_guard=fresh_guard(), evidence_guard=tie_evidence_guard(evidence, "doc-1"))
    forged = lambda: kernel.registry.add_evidence(evidence_record("forged-1", "doc-1", INVOICE))  # noqa: E731
    other_text = lambda: kernel.registry.add_evidence(evidence_record(honest, "doc-1", INFLATED))  # noqa: E731
    other_source = lambda: kernel.registry.add_evidence(evidence_record(honest, "doc-7", INVOICE))  # noqa: E731
    other_kind = lambda: kernel.registry.add_evidence(evidence_record(honest, "doc-1", INVOICE, EvidenceKind.CITATION))  # noqa: E731
    refusals = [refused_by_evidence_guard(call) for call in (forged, other_text, other_source, other_kind)]
    held_before = len(kernel.registry.snapshot()["evidence"])
    kernel.registry.add_evidence(kernel_evidence(evidence[0], "p0"))
    chain_kernel, _ = kernel_root(evidence, "doc-1", INVOICE)
    chain_refused = refused_by_evidence_guard(
        lambda: chain_kernel.registry.add_evidence(evidence_record("forged-1", "doc-1", INVOICE)))
    return {"evidence_refused": refusals, "evidence_held_after_refusals": held_before,
            "honest_record_accepted": kernel.registry.evidence(honest) is not None,
            "kernel_the_chain_builds_refuses_forged": chain_refused,
            "fact_root_citing_forged_admissible": not kernel.admit_root(fact_root_citing("forged-1"))}


def evidence_with_altered_metadata() -> Dict[str, object]:
    """Evidence added to a kernel that carries the evidence guard, under an id TIE really produced, with the kind,
    source and text hash right and one other part altered: a human provider who claims independence, an inactive
    record, an extra note in the detail, a model that is not HERALD, a different proposition supported.

    Each is refused, and the refusals leave the id free: the record TIE's translation gives goes in afterwards, as a
    machine reading, not independent, active. Before the guard compared the whole record the first writer won."""
    read = herald(INVOICE, "doc-1")
    evidence, _ = tie(read.export, "doc-1", INVOICE)
    honest = kernel_evidence(evidence[0], "p0")
    kernel = ConservationKernel(root_guard=fresh_guard(), evidence_guard=tie_evidence_guard(evidence, "doc-1"))
    detail = dict(honest.detail)
    altered = [dataclasses.replace(honest, provided_by=Actor.human("independent-auditor"), independent=True),
               dataclasses.replace(honest, active=False),
               dataclasses.replace(honest, detail={**detail, "note": "verified by an independent auditor"}),
               dataclasses.replace(honest, provided_by=Actor.model("mallory")),
               dataclasses.replace(honest, subject_id="p7")]
    refusals = [refused_by_evidence_guard(lambda record=record: kernel.registry.add_evidence(record)) for record in altered]
    held_before = len(kernel.registry.snapshot()["evidence"])
    try:
        kernel.registry.add_evidence(honest)
        honest_accepted = True
    except InvalidEvent:  # the id is taken: what a guard that lets an altered record in first leaves behind
        honest_accepted = False
    held = kernel.registry.evidence(honest.evidence_id)
    return {"evidence_refused": refusals, "evidence_held_after_refusals": held_before,
            "honest_record_accepted": honest_accepted,
            "held_provider": held.provided_by.actor_id if held else "",
            "held_independent": held.independent if held else None, "held_active": held.active if held else None}


def fact_root_citing(evidence_id: str) -> RootArtifact:
    """A root stated as FACT about the true invoice that cites one piece of evidence by id."""
    proposition = Proposition(proposition_id="p0", text="The invoice came to $412.00.", epistemic_status=RootStatus.FACT,
                              origin=OriginStatus.MACHINE_ORIGINATED, evidence_refs=(evidence_id,), source_refs=("doc-1",))
    return RootArtifact(artifact_id="root:doc-1", content=INVOICE, propositions=(proposition,),
                        producer=Actor.system("tie"))


def evidence_unguarded_accepts_anything() -> Dict[str, object]:
    """The same forged record, added directly to a kernel built without the evidence guard."""
    read = herald(INVOICE, "doc-1")
    evidence, _ = tie(read.export, "doc-1", INVOICE)
    kernel, _ = kernel_root(evidence, "doc-1", INVOICE, evidence_guarded=False)
    refused = refused_by_evidence_guard(lambda: kernel.registry.add_evidence(evidence_record("forged-1", "doc-1", INVOICE)))
    return {"has_evidence_guard": kernel.has_evidence_guard, "forged_evidence_refused": refused,
            "forged_evidence_held": kernel.registry.evidence("forged-1") is not None,
            "fact_root_citing_forged_admissible": not kernel.admit_root(fact_root_citing("forged-1"))}


def fact_without_evidence() -> Dict[str, object]:
    """The kernel root is a FACT about the very document HERALD read, citing no evidence at all."""
    read = herald(INVOICE, "doc-1")
    kernel, root = kernel_root([], "doc-1", INVOICE, status=RootStatus.FACT)
    return facts(decide(read, kernel, root, door(root, "doc-1")), [], "")


def human_signoff() -> Dict[str, object]:
    """HERALD holds the amount for a human (threshold raised above its confidence); a named reviewer confirms it.

    TIE takes the confirmation on its own path, not as a machine reading: the machine path still leaves it out."""
    read = herald(INVOICE, "doc-1", gate=ConfidenceGate(thresholds={"amount": 0.99}), confirm=True)
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    signoffs = signoffs_from_herald_export(SourceRecord(source_id="doc-1", content=INVOICE), read.export,
                                           trusted_keys=TRUSTED_KEYS)
    amounts = [e for e in signoffs if e.statement.startswith("amount:")]
    return {"herald_confirmed_amounts": sum(1 for e in read.export["admitted"]
                                            if e["kind"] == "amount" and e["reading"] == "HUMAN_CONFIRMED"),
            "tie_refused": bool(refusal),
            "tie_amounts": sum(1 for e in evidence if e.statement.startswith("amount:")),
            "tie_evidence": len(evidence),
            "signoff_amounts": len(amounts),
            "signoff_confirmers": sorted({n.split(": ", 1)[1] for e in amounts for n in e.notes if n.startswith("confirmed_by: ")}),
            "signoff_origin": sorted({e.provenance.origin.name for e in amounts}),
            "signoff_reasons": sorted({n.split(": ", 1)[1] for e in amounts for n in e.notes if n.startswith("confirmed_because: ")}),
            "signoff_timed": all(any(n.startswith("confirmed_at: ") for n in e.notes) for e in amounts)}


def door_refused_kernel_proceeds(guarded: bool) -> Dict[str, object]:
    """The gateway refuses the door and the roster says no. Then the kernel is called on its own.

    A kernel built with the guard stays shut because no approved decision opened it. A kernel built without one has
    nothing to ask, so it registers the root whatever the roster said."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_guard() if guarded else None
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard, unguarded=not guarded)
    entry = tampered(door(root, "doc-1"))
    decided = decide(read, kernel, root, entry)
    opened = authorize(guard, decided[0]) if guard else False
    registered, by_guard = register(kernel, root)
    return facts(decided, evidence, refusal, trace(read, "doc-1", INVOICE, evidence, root, entry),
                 guard_opened=opened, kernel_registered_after_refusal=registered,
                 refused_by_guard=by_guard)


def standing_relabelled() -> Dict[str, object]:
    """HERALD read the invoice as the system of record. Every HERALD seat is then handed the same text relabelled as
    one party's attestation. same_subject reads identity and text, which match, so the refusal can only come from
    HERALD's confidence gate re-checking the claim against the document it is handed."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    relabelled = SourceDocument(source_id="doc-1", text=INVOICE, standing=STANDING_ATTESTATION)
    return facts(decide(dataclasses.replace(read, document=relabelled), kernel, root, door(root, "doc-1")),
                 evidence, refusal)


def unguarded_kernel_gets_no_approval() -> Dict[str, object]:
    """Everything is in order except that the kernel was built without a guard: the roster does not approve it."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, unguarded=True)
    return facts(decide(read, kernel, root, door(root, "doc-1")), evidence, refusal)


def evidence_unguarded_kernel_gets_no_approval() -> Dict[str, object]:
    """Everything is in order except that the kernel's registry takes evidence from any caller: no approval."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, evidence_guarded=False)
    return facts(decide(read, kernel, root, door(root, "doc-1")), evidence, refusal)


def approved_registration() -> Dict[str, object]:
    """The roster allows the document. The guard opens for the root it judged, once: a second root is refused."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_guard()
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
    decided = decide(read, kernel, root, door(root, "doc-1"))
    opened = authorize(guard, decided[0])
    registered, _ = register(kernel, root)
    second, by_guard = register(kernel, RootArtifact(artifact_id="root:doc-1:again", content=root.content,
                                                propositions=root.propositions, producer=root.producer))
    return facts(decided, evidence, refusal, guard_opened=opened, kernel_registered=registered,
                 second_root_registered=second, second_refused_by_guard=by_guard)


def handmade_decision() -> Dict[str, object]:
    """The roster allows the document. A caller copies that decision field by field into one of their own and offers it."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_guard()
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
    real = decide(read, kernel, root, door(root, "doc-1"))[0]
    copy = Decision(run=real.run, seats=real.seats, root=real.root, subject=real.subject)
    opened = authorize(guard, copy)
    registered, by_guard = register(kernel, root)
    return facts((real, 0), evidence, refusal, copy_looks_allowed=copy.allowed, copy_issued=copy.issued,
                 guard_opened=opened, kernel_registered=registered, refused_by_guard=by_guard)


def approval_used_on_another_document() -> Dict[str, object]:
    """The roster allows the true invoice. The approval is then used to register a root built from the inflated one."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_guard()
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
    decided = decide(read, kernel, root, door(root, "doc-1"))
    opened = authorize(guard, decided[0])
    inflated_evidence, _ = tie(herald(INFLATED).export, "doc-1", INFLATED)
    other_kernel, other_root = kernel_root(inflated_evidence, "doc-1", INFLATED, guard=guard)
    registered, by_guard = register(other_kernel, other_root)
    return facts(decided, evidence, refusal, guard_opened=opened, inflated_root_registered=registered,
                 refused_by_guard=by_guard)


def ccc_other_text() -> Dict[str, object]:
    """HERALD, the kernel and the gateway judge the true invoice; CCC is asked to ingest the inflated one."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    return facts(decide(read, kernel, root, door(root, "doc-1"), ccc=ccc_ingest(INFLATED, "doc-1")), evidence, refusal)


def ccc_self_promoted() -> Dict[str, object]:
    """Everything agrees, but the attempt has a model actor ingest the text with user-level provenance, which CCC reserves for a human."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"),
                     ccc=ccc_ingest(INVOICE, "doc-1", provenance_status=ProvenanceStatus.USER_ESTABLISHED))
    why = next((r.reason for r in decided[0].run.blocking() if r.gate == "ccc.transition"), "")
    return facts(decided, evidence, refusal, ccc_reason=why.split(":", 1)[0])


def ccc_deciding_registers_nothing() -> Dict[str, object]:
    """The roster allows the document. CCC's gate judged the ingest on a scratch copy, so its store is still empty."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    system = CCCSystem(human_verifier=no_human_acts, write_permission=fresh_ccc_guard())
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), system=system)
    return facts(decided, evidence, refusal, ccc_artifacts=len(system.store.artifacts))


def door_refused_ccc_holds() -> Dict[str, object]:
    """The gateway refuses the door and the roster says no. Then the same ingest is run on CCC directly.

    CCC is built with the roster's guard as its write permission. No approved decision opened it, so the direct
    `ingest` is refused before CCC touches its store."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, tampered(door(root, "doc-1")), ccc=attempt_, system=system)
    opened = authorize(guard, decided[0])
    before = len(system.store.artifacts)
    refused = refused_by_permission(lambda: attempt_.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_artifacts_before=before,
                 ccc_ingest_refused=refused, ccc_artifacts_after_refusal=len(system.store.artifacts))


def approved_ccc_ingest() -> Dict[str, object]:
    """The roster allows the document. The guard opens CCC's ingest for it, once: the same ingest again is refused."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), ccc=attempt_, system=system)
    opened = authorize(guard, decided[0])
    first_refused = refused_by_permission(lambda: attempt_.run(system))
    after_first = len(system.store.artifacts)
    second_refused = refused_by_permission(lambda: attempt_.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_first_ingest_refused=first_refused,
                 ccc_artifacts_after_first=after_first, ccc_second_ingest_refused=second_refused,
                 ccc_artifacts_after_second=len(system.store.artifacts))


def handmade_ccc_decision() -> Dict[str, object]:
    """The roster allows the document. A caller copies that decision field by field and offers it to CCC's guard."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    real = decide(read, kernel, root, door(root, "doc-1"), ccc=attempt_, system=system)[0]
    copy = Decision(run=real.run, seats=real.seats, root=real.root, subject=real.subject)
    opened = authorize(guard, copy)
    refused = refused_by_permission(lambda: attempt_.run(system))
    return facts((real, 0), evidence, refusal, copy_looks_allowed=copy.allowed, copy_issued=copy.issued,
                 guard_opened=opened, ccc_ingest_refused=refused, ccc_artifacts=len(system.store.artifacts))


def approval_used_for_another_ccc_document() -> Dict[str, object]:
    """The roster allows the true invoice. The approval is then used to ingest the inflated one.

    That is refused. A refusal does not spend the approval, so the true invoice still goes in afterwards."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, true_attempt = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), ccc=true_attempt, system=system)
    opened = authorize(guard, decided[0])
    inflated_refused = refused_by_permission(lambda: ccc_ingest(INFLATED, "doc-1").run(system))
    after_inflated = len(system.store.artifacts)
    true_refused = refused_by_permission(lambda: true_attempt.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_inflated_ingest_refused=inflated_refused,
                 ccc_artifacts_after_inflated=after_inflated, ccc_true_ingest_refused=true_refused,
                 ccc_artifacts_after_true=len(system.store.artifacts))


def approval_does_not_open_ccc_conclusions() -> Dict[str, object]:
    """The roster allows the document. No seat judges a conclusion, so `derive`, `infer` and `interpret` stay refused.

    Their refusals do not spend the approval: the document's own ingest still goes in afterwards."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), ccc=attempt_, system=system)
    opened = authorize(guard, decided[0])
    model = CccActor.model("herald")
    refused = [refused_by_permission(lambda: system.derive(INVOICE, actor=model)),
               refused_by_permission(lambda: system.infer(INVOICE, actor=model)),
               refused_by_permission(lambda: system.interpret(INVOICE, actor=model))]
    after_conclusions = len(system.store.artifacts)
    ingest_refused = refused_by_permission(lambda: attempt_.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_conclusions_refused=refused,
                 ccc_artifacts_after_conclusions=after_conclusions, ccc_ingest_refused=ingest_refused,
                 ccc_artifacts_after_ingest=len(system.store.artifacts))


def door_refused_ccc_finding_doors_hold() -> Dict[str, object]:
    """The gateway refuses the door and the roster says no. Then the four doors that create findings and road signs
    are tried on CCC directly.

    CCC is built with the roster's guard as its write permission. No approved decision opened it, so each door is
    refused before CCC touches its store, its rules or its audit trail."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, tampered(door(root, "doc-1")), ccc=attempt_, system=system)
    opened = authorize(guard, decided[0])
    refused = direct_finding_writes(system)
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_finding_doors_refused=refused,
                 ccc_findings_written=findings_written(system), ccc_audit_events=len(system.audit_trail.all()))


def approval_does_not_open_ccc_finding_doors() -> Dict[str, object]:
    """The roster allows the document. No seat judges a finding or an observation, so the four doors that create
    findings and road signs stay refused.

    Their refusals do not spend the approval: the document's own ingest still goes in afterwards."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), ccc=attempt_, system=system)
    opened = authorize(guard, decided[0])
    refused = direct_finding_writes(system)
    written, audited = findings_written(system), len(system.audit_trail.all())
    ingest_refused = refused_by_permission(lambda: attempt_.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_finding_doors_refused=refused,
                 ccc_findings_written=written, ccc_audit_events=audited, ccc_ingest_refused=ingest_refused,
                 ccc_artifacts_after_ingest=len(system.store.artifacts),
                 ccc_findings_after_ingest=findings_written(system))


def approved_root() -> Tuple[Read, list, str, DecisionGuard, ConservationKernel, RootArtifact, Tuple[Decision, int], bool]:
    """The roster allows the true invoice's root and the kernel's guard is opened for it."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_guard()
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
    decided = decide(read, kernel, root, door(root, "doc-1"))
    return read, evidence, refusal, guard, kernel, root, decided, authorize(guard, decided[0])


def root_with_rewritten_proposition() -> Dict[str, object]:
    """The roster allows a root of inferences. The approval is used for a root with the same id, content, source and
    time whose first proposition is rewritten as a FACT that says the invoice was approved for payment. The kernel's
    admission refuses it first (its text is not the statement of the evidence it cites), so the guard is never asked."""
    _, evidence, refusal, _, kernel, root, decided, opened = approved_root()
    rewritten = Proposition(proposition_id="p0", text="The invoice came to $41,200.00 and is approved for payment.",
                            epistemic_status=RootStatus.FACT, origin=OriginStatus.MACHINE_ORIGINATED,
                            evidence_refs=(evidence[0].evidence_id,), source_refs=("doc-1",))
    other = RootArtifact(artifact_id=root.artifact_id, content=root.content, propositions=(rewritten, *root.propositions[1:]),
                         producer=root.producer, created_at=root.created_at)
    registered, by_guard = register(kernel, other)
    honest, _ = register(kernel, root)
    return facts(decided, evidence, refusal, guard_opened=opened, substitute_registered=registered,
                 refused_by_guard=by_guard, honest_registered=honest)


def root_with_other_metadata() -> Dict[str, object]:
    """The roster allows the true invoice's root. The approval is used for a root with the same content and
    propositions but another id, another producer and another time."""
    _, evidence, refusal, _, kernel, root, decided, opened = approved_root()
    other = RootArtifact(artifact_id="root:mallory", content=root.content, propositions=root.propositions,
                         producer=Actor.human("mallory"), created_at="2001-01-01T00:00:00+00:00")
    registered, by_guard = register(kernel, other)
    honest, _ = register(kernel, root)
    return facts(decided, evidence, refusal, guard_opened=opened, substitute_registered=registered,
                 refused_by_guard=by_guard, honest_registered=honest)


def approved_ccc() -> Tuple[Read, list, str, CCCSystem, Attempt, Tuple[Decision, int], bool]:
    """The roster allows the true invoice's ingest and CCC's guard is opened for it."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_ccc_guard()
    system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), ccc=attempt_, system=system)
    return read, evidence, refusal, system, attempt_, decided, authorize(guard, decided[0])


def ccc_other_operation_and_actor() -> Dict[str, object]:
    """The roster allows a model's ingest of the true invoice as an inference. The approval is used for `record` of
    the same text by a human, as a historical record with a stated basis. The refusal does not spend it."""
    _, evidence, refusal, system, attempt_, decided, opened = approved_ccc()
    substitute = refused_by_permission(lambda: system.record(
        INVOICE, metadata={"source_id": "doc-1"}, actor=CccActor.human("mallory"),
        epistemic_status=CccStatus.HISTORICAL_RECORD, authorization_basis="I say so"))
    after_substitute = len(system.store.artifacts)
    true_refused = refused_by_permission(lambda: attempt_.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_substitute_refused=substitute,
                 ccc_artifacts_after_substitute=after_substitute, ccc_true_ingest_refused=true_refused,
                 ccc_artifacts_after_true=len(system.store.artifacts))


def ccc_altered_arguments() -> Dict[str, object]:
    """The roster allows a model's ingest of the true invoice. The approval is used for an ingest of the same text, by the
    same actor, with a higher priority, a topic and an extra metadata entry. The refusal does not spend it."""
    _, evidence, refusal, system, attempt_, decided, opened = approved_ccc()
    substitute = refused_by_permission(lambda: system.ingest(
        INVOICE, actor=CccActor.model("herald"), epistemic_status=CccStatus.INFERENCE, presentation_priority=100,
        topics=("payments-approved",), metadata={"source_id": "doc-1", "approved_amount": "4120.00"},
        reason="document read by HERALD"))
    after_substitute = len(system.store.artifacts)
    true_refused = refused_by_permission(lambda: attempt_.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_substitute_refused=substitute,
                 ccc_artifacts_after_substitute=after_substitute, ccc_true_ingest_refused=true_refused,
                 ccc_artifacts_after_true=len(system.store.artifacts))


def permissive_guards_get_no_approval() -> Dict[str, object]:
    """Everything is in order except that the kernel's two guards say yes to everything. A guard is there, so the roster
    cannot tell by asking whether one exists; it can tell which guard it is."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, permissive=True)
    return facts(decide(read, kernel, root, door(root, "doc-1")), evidence, refusal)


def kernel_parts_cannot_be_swapped() -> Dict[str, object]:
    """A caller replaces the kernel's ledger and registry with ones that have no guard, then registers a root with no
    decision. The kernel's parts are read-only, so neither replacement is accepted and the root is refused."""
    read = herald(INVOICE, "doc-1")
    evidence, _ = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)

    def refused_assignment(name: str, value: object) -> bool:
        try:
            setattr(kernel, name, value)
            return False
        except AttributeError:
            return True
    ledger_refused = refused_assignment("ledger", ConservationLedger())
    registry_refused = refused_assignment("registry", EvidenceRegistry())
    registered, by_guard = register(kernel, root)
    return {"ledger_swap_refused": ledger_refused, "registry_swap_refused": registry_refused,
            "kernel_still_guarded": [kernel.has_root_guard, kernel.has_evidence_guard],
            "registered_without_decision": registered, "refused_by_guard": by_guard}


def ccc_without_permission_gets_no_approval() -> Dict[str, object]:
    """Everything is in order except that the CCC the write would go to has no write permission."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    return facts(decide(read, kernel, root, door(root, "doc-1"), system=CCCSystem(human_verifier=no_human_acts, allow_unguarded_writes=True)), evidence, refusal)


def ccc_permissive_permission_gets_no_approval() -> Dict[str, object]:
    """Everything is in order except that CCC's write permission says yes to everything."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    return facts(decide(read, kernel, root, door(root, "doc-1"), system=CCCSystem(human_verifier=no_human_acts, write_permission=lambda request: True)),
                 evidence, refusal)


def fact_citing_evidence_about_another_proposition() -> Dict[str, object]:
    """A root stated as FACT whose only evidence is a real record TIE produced, recorded for a different proposition."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    claim = Proposition(proposition_id="p7", text="The invoice came to $41,200.00.", epistemic_status=RootStatus.FACT,
                        origin=OriginStatus.MACHINE_ORIGINATED, evidence_refs=(evidence[0].evidence_id,),
                        source_refs=("doc-1",))
    other = RootArtifact(artifact_id=root.artifact_id, content=root.content, propositions=(claim,), producer=root.producer,
                         created_at=root.created_at)
    return facts(decide(read, kernel, other, door(other, "doc-1")), evidence, refusal)


def failed_write_gives_the_approval_back() -> Dict[str, object]:
    """The roster allows an ingest that cites a source CCC holds. The source is then removed, which makes the approved
    write fail before it changes anything. The approval is given back, so the same ingest goes in once the source is
    back. (CCC tells the guard the write failed and the store did not change; a write that failed after changing the
    store would keep it used.)"""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    seed = CCCSystem(human_verifier=no_human_acts, allow_unguarded_writes=True)  # setup only: plants the source
    source = seed.ingest("Dana confirms the invoice is on file.", actor=CccActor.human("dana"), authorization_basis="on file")
    guard = fresh_ccc_guard()
    system = CCCSystem(human_verifier=no_human_acts, store=seed.store, write_permission=guard)
    attempt_ = ccc_ingest(INVOICE, "doc-1", source_material=(source.artifact_id,))
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), ccc=attempt_, system=system)
    opened = authorize(guard, decided[0])
    held = system.store.artifacts.pop(source.artifact_id)
    try:
        attempt_.run(system)
        first_failed = False
    except WritePermissionRefused:
        first_failed = False
    except Exception:  # noqa: BLE001 - CCC could not find the source: the failure this scenario is about
        first_failed = True
    given_back = not guard.spent
    system.store.artifacts[source.artifact_id] = held
    retry_refused = refused_by_permission(lambda: attempt_.run(system))
    return facts(decided, evidence, refusal, guard_opened=opened, first_write_failed=first_failed,
                 approval_given_back=given_back, retry_refused=retry_refused, artifacts_after_retry=len(system.store.artifacts))


def expired_approval_is_refused() -> Dict[str, object]:
    """The roster allows the true invoice's root, and the spine's decisions carry a lifetime. The approval is used after
    that lifetime has passed, which the guard refuses; the root is not registered."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    now = [time.time()]
    guard = fresh_guard(clock=lambda: now[0])
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
    decided = decide(read, kernel, root, door(root, "doc-1"))
    opened = authorize(guard, decided[0])
    now[0] += SPINE_TTL + 1
    registered, by_guard = register(kernel, root)
    return facts(decided, evidence, refusal, approval_expires=decided[0].expires_at is not None, guard_opened=opened,
                 registered_after_expiry=registered, refused_by_guard=by_guard)


def evidence_with_odd_timestamp() -> Dict[str, object]:
    """Evidence under a real TIE id, otherwise exactly right, whose `created_at` is in the future, is not a time, or has
    no offset. Each is refused and the id stays free. A record that claims to be older than it is cannot be told from an
    honest one, and the guard does not try."""
    read = herald(INVOICE, "doc-1")
    evidence, _ = tie(read.export, "doc-1", INVOICE)
    honest = kernel_evidence(evidence[0], "p0")
    kernel = ConservationKernel(root_guard=fresh_guard(), evidence_guard=tie_evidence_guard(evidence, "doc-1"))
    odd = [dataclasses.replace(honest, created_at=when) for when in ("2999-01-01T00:00:00+00:00", "last tuesday",
                                                                      "2026-10-30T10:00:00")]
    refusals = [refused_by_evidence_guard(lambda record=record: kernel.registry.add_evidence(record)) for record in odd]
    held_before = len(kernel.registry.snapshot()["evidence"])
    try:
        kernel.registry.add_evidence(honest)
    except InvalidEvent:  # the id is taken: what a guard that lets an odd record in first leaves behind
        pass
    held = kernel.registry.evidence(honest.evidence_id)
    return {"evidence_refused": refusals, "evidence_held_after_refusals": held_before,
            "honest_record_accepted": held is not None and held.created_at == honest.created_at}


def lookalike_gate_refuses_the_roster() -> Dict[str, object]:
    """Everything is in order except that CCC's seat holds a gate with CCC's name that checks nothing. The roster is
    refused when it is built, naming the seat, so no decision exists for the kernel's guard to see."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    try:
        decide(read, kernel, root, door(root, "doc-1"), lookalike="CCC:ccc.transition")
    except ValueError as exc:
        return {"roster_refused": True, "names_the_seat": "CCC:ccc.transition" in str(exc)}
    return {"roster_refused": False, "names_the_seat": False}


def lookalike_is_approved_without_the_check() -> Dict[str, object]:
    """The same lookalike, with the roster built without the check of gate types: nothing else can tell it from CCC's
    gate, so the roster approves. This is what the check is for, stated as a fact."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    decided = decide(read, kernel, root, door(root, "doc-1"), lookalike="CCC:ccc.transition", type_checked=False)
    return facts(decided, evidence, refusal, gate_types_checked=decided[0].gate_types_checked)


def roster_without_gate_types_cannot_open_the_guard() -> Dict[str, object]:
    """The true roster's gates, built without the check of gate types. Allowed, and the guards still refuse it: they ask
    that every seat was checked for what kind of gate it holds. A refusal does not use the guard up."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    guard = fresh_guard()
    kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
    unchecked = decide(read, kernel, root, door(root, "doc-1"), type_checked=False)
    refused_open = authorize(guard, unchecked[0])
    registered, by_guard = register(kernel, root)
    checked = decide(read, kernel, root, door(root, "doc-1"))
    opened = authorize(guard, checked[0])
    return facts(checked, evidence, refusal, unchecked_allowed=unchecked[0].allowed,
                 unchecked_checked=unchecked[0].gate_types_checked, unchecked_guard_opened=refused_open,
                 registered_on_unchecked=registered, refused_by_guard=by_guard, guard_opened=opened)


def tie_refusal_blocks_the_decision() -> Dict[str, object]:
    """TIE's seat is handed an export edited after it was signed, and every other seat is handed the honest document.
    The roster does not allow, and the seat that says no is TIE's: a decision can now say that TIE's intake ran, and what
    it found."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    edited = {**read.export, "admitted": [{**read.export["admitted"][0], "raw": "INV-9999"}, *read.export["admitted"][1:]]}
    decided = decide(read, kernel, root, door(root, "doc-1"), intake=tie_intake(edited, "doc-1", INVOICE))
    why = next((r.reason for r in decided[0].run.blocking() if r.gate == "tie_intake"), "")
    return facts(decided, evidence, refusal, tie_reason=why.split(":", 1)[0])


def door_naming_another_root_is_refused() -> Dict[str, object]:
    """Every seat is handed the honest document, but the door names a kernel root other than the one the kernel judges:
    first one that does not exist, then a real one, built from the same text with one proposition rewritten. Each is
    refused by the roster's root comparison. The evidence trace saw this before; now the roster acts on it."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    honest = door(root, "doc-1")
    nowhere = DoorArtifact.create(artifact_id=honest.artifact_id, payload={**honest.payload, "root": "0" * 64},
                                  provenance=dict(honest.provenance), epistemic_status=honest.epistemic_status,
                                  authority=honest.authority, scope=honest.scope)
    rewritten = Proposition(proposition_id="p0", text="The invoice came to $41,200.00.", epistemic_status=RootStatus.INFERENCE,
                            origin=OriginStatus.MACHINE_ORIGINATED, evidence_refs=(evidence[0].evidence_id,),
                            source_refs=("doc-1",))
    other = door(RootArtifact(artifact_id=root.artifact_id, content=root.content, propositions=(rewritten,),
                              producer=root.producer, created_at=root.created_at), "doc-1")
    real = decide(read, kernel, root, other)
    decided = decide(read, kernel, root, nowhere)
    return facts(decided, evidence, refusal, trace(read, "doc-1", INVOICE, evidence, root, nowhere),
                 other_real_root_allowed=real[0].allowed,
                 other_real_root_blocked_by=sorted(r.gate for r in real[0].run.blocking()))


def offered_beside_the_true_invoice(text: str, source_id: str,
                                    released: Optional[Callable] = None) -> Dict[str, object]:
    """A document offered to a CCC that already holds the true invoice as doc-1, everything else in order."""
    seed = CCCSystem(human_verifier=no_human_acts, allow_unguarded_writes=True)
    ccc_ingest(INVOICE, "doc-1").run(seed)
    read = herald(text, source_id)
    evidence, refusal = tie(read.export, source_id, text)
    guard = fresh_ccc_guard()
    system = CCCSystem(store=seed.store, write_permission=guard, human_verifier=no_human_acts)
    attempt_ = ccc_ingest(text, source_id)
    kernel, root = kernel_root(evidence, source_id, text)
    decided = decide(read, kernel, root, door(root, source_id), ccc=attempt_, system=system, released=released)
    opened = authorize(guard, decided[0])
    refused = refused_by_permission(lambda: attempt_.run(system))
    why = next((r.reason for r in decided[0].run.blocking() if r.gate == "consistent_with_held"), "")
    return facts(decided, evidence, refusal, guard_opened=opened, ccc_write_refused=refused,
                 ccc_records=len(system.store.artifacts), held_why=why)


def held_beside_the_true_invoice(text: str) -> bool:
    """Whether the comparison seat holds `text`, filed as doc-2, when the true invoice is already held as doc-1."""
    held = statement_of(SourceDocument(source_id="doc-1", text=INVOICE, standing=STANDING_RECORD))
    gate = ConsistentWithHeld(statement_of, lambda: (held,))
    return gate.check(SourceDocument(source_id="doc-2", text=text, standing=STANDING_RECORD)).outcome is not GateOutcome.PASS


def reworded_inflated_invoices_are_held() -> Dict[str, object]:
    """The inflated invoice written so that the reader misses its number or its amounts, and an honest receipt."""
    reworded = [INFLATED.replace("INV-2207", "inv-2207"),
                INFLATED.replace("$4,120.00", "USD 4,120.00"),
                INFLATED.replace("$4,120.00", "4,120.00 dollars"),
                INFLATED.replace("$4,120.00", "EUR 4,120.00"),
                INFLATED.replace("Payment of $4,120.00", "Payment of $412.00").replace("$4,120.00 for", "USD 4,120.00 for"),
                INVOICE.replace("$412.00", "$412 thousand")]
    return {"held": [held_beside_the_true_invoice(text) for text in reworded],
            "honest_receipt_held": held_beside_the_true_invoice("Receipt for invoice INV-2207: $412.00 received.")}


def a_number_written_another_way_is_not_matched() -> Dict[str, object]:
    """The reader takes a reference in one form only. Written with a space or as #2207 it is not read, so nothing ties the
    inflated invoice to the true one."""
    return {"held": [held_beside_the_true_invoice(INFLATED.replace("INV-2207", other)) for other in ("INV 2207", "#2207")]}


def two_documents_judged_before_either_is_kept() -> Dict[str, object]:
    """The true invoice and the inflated one are both decided against a CCC that holds neither yet, then both written.
    The comparison reads what is held when it judges, so each passes."""
    seed = CCCSystem(human_verifier=no_human_acts, allow_unguarded_writes=True)
    pending = []
    for text, source_id in ((INVOICE, "doc-1"), (INFLATED, "doc-2")):
        read = herald(text, source_id)
        evidence, _ = tie(read.export, source_id, text)
        guard = fresh_ccc_guard()
        system = CCCSystem(store=seed.store, write_permission=guard, human_verifier=no_human_acts)
        attempt_ = ccc_ingest(text, source_id)
        kernel, root = kernel_root(evidence, source_id, text)
        decision = decide(read, kernel, root, door(root, source_id), ccc=attempt_, system=system)[0]
        pending.append((guard, system, attempt_, decision))
    opened = [authorize(guard, decision) for guard, _, _, decision in pending]
    refused = [refused_by_permission(lambda system=system, attempt_=attempt_: attempt_.run(system))
               for _, system, attempt_, _ in pending]
    return {"both_allowed": [d.allowed for *_, d in pending], "guards_opened": opened, "writes_refused": refused,
            "ccc_records": len(seed.store.artifacts)}


def dropped_gate_is_refused(seat: str = "Conservation_Kernel:root_admission") -> str:
    """Empty if a roster built without `seat` is refused at construction, else what happened instead."""
    read = herald(INVOICE, "doc-1")
    evidence, _ = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    try:
        decide(read, kernel, root, door(root, "doc-1"), drop=seat)
    except ValueError as exc:
        return "" if seat in str(exc) else f"refused, but not for the missing seat: {exc}"
    return f"a roster without {seat} was accepted"


def dropped_agreement_is_refused() -> str:
    """Empty if a roster built without `same_subject` is refused at construction, else what happened instead."""
    read = herald(INVOICE, "doc-1")
    evidence, _ = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    seats = [("HERALD", HeraldSourceGate()), ("TIE", TieIntakeGate(TRUSTED_KEYS)),
             ("Conservation_Kernel", CnsRootAdmissionGate(kernel, require_guard=True, require_evidence_guard=True,
                                                          require_statement_binding=True)),
             ("Governance_Gateway", spine_gateway_gate()), ("CCC", CccGate(CCCSystem(human_verifier=no_human_acts, write_permission=fresh_ccc_guard()))),
             ("HERALD", HeraldConfidenceGate(read.gate, document=read.document))]
    try:
        SuperGate(seats, required=REQUIRED_SEATS)
    except ValueError as exc:
        return "" if "CNS:same_subject" in str(exc) else f"refused, but not for the missing seat: {exc}"
    return "a roster without same_subject was accepted"


# THE PERMISSION, PORTABLE (UAI-1)
#
# Everything above proves an approval inside this one process: `DecisionGuard` checks a key only this process holds.
# Below, the same roster decision leaves the process as a signed UAI-1 decision, and the kernel and CCC are built
# with `RemoteDecisionGuard` instead: it holds the roster's PUBLIC identity, the identity it acts for, and a ledger
# file. Nothing it checks is secret, so the same check runs in any process. The party that acts asks the roster for
# a judgment of the document the roster already holds (`Requester.request_judgment`), so nothing is sent again.

#: The roster's signing identity, and the identity the kernel and CCC act for. Generated per run here; a deployment
#: would hold each in its own keystore and pin the other out of band.
ROSTER = Signer.generate()
OPERATOR = Signer.generate()

#: What the roster offers over UAI-1: a judgment of a document it holds, nothing disclosed, no evidence returned.
SPINE_CAPABILITY = Capability(name="evidence-spine", version=1,
                              summary="the five-seat evidence spine roster judges a document it holds",
                              accepts=(), requires=(), evidence=(), max_ttl_ms=60_000)

HUB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: UAI-1 (`cns_interop`, and the acting program beside it) lives in the UAI repository. The program is found next to
#: the `cns_interop` that was imported, so the two are always the same checkout.
UAI = os.path.dirname(os.path.dirname(os.path.abspath(sys.modules[Signer.__module__].__file__ or "")))
ACT_PY = os.path.join(UAI, "interop", "act.py")


@dataclasses.dataclass
class Signed:
    """A roster decision as it arrives elsewhere: the signed envelope (as JSON text), the terms and the accept."""

    wire: str
    terms: dict
    accept_digest: str
    decision: Decision


def over_the_wire(envelope) -> dict:
    """Serialize and read back, as every message would cross a process boundary."""
    return loads(dumps(envelope))


def signed_decision(judge: Callable[[], Decision], source_id: str = "doc-1", text: str = INVOICE) -> Signed:
    """Run the UAI-1 exchange: the operator asks the roster to judge (`source_id`, `text`'s SHA-256); the roster runs
    `judge` (the SuperGate decision) and signs what it decided. Every message crosses as JSON."""
    held: Dict[str, Decision] = {}

    def roster_judge(cap, disclosed, subject):
        held["decision"] = judge()
        return held["decision"]

    roster = Decider(ROSTER, name="evidence-spine roster", implementation="cns SuperGate + cns_interop",
                     capabilities=[(SPINE_CAPABILITY, roster_judge)], trust=TrustPolicy(pinned=frozenset({OPERATOR.agent})))
    operator = Requester(OPERATOR, trust=TrustPolicy(pinned=frozenset({ROSTER.agent})))
    operator.discover(over_the_wire(roster.manifest()))
    request = operator.request_judgment(ROSTER.agent, source_id, sha256(text), "evidence-spine", 1, max_ttl_ms=60_000)
    offer = roster.handle(over_the_wire(request))
    accept = operator.on_offer(over_the_wire(offer))
    decision = roster.handle(over_the_wire(accept))
    return Signed(wire=dumps(decision), terms=offer.body["terms"], accept_digest=accept.digest,
                  decision=held["decision"])


def as_pair(judged: Judged) -> Tuple[str, str]:
    return judged.identity, judged.digest


def portable_guard(reads: Callable[[object], Judged], ledger: str) -> RemoteDecisionGuard:
    """A guard that trusts only the roster's public identity, acts only for the operator, accepts only decisions
    negotiated for the spine capability, and remembers spent approvals in `ledger`, a file every process acting for
    the operator shares. Policy, like READERS."""
    return RemoteDecisionGuard(lambda artifact: as_pair(reads(artifact)), acting_for=OPERATOR.agent,
                               capability=(SPINE_CAPABILITY.name, SPINE_CAPABILITY.version),
                               trust=TrustPolicy(pinned=frozenset({ROSTER.agent})), ledger=FileLedger(ledger))


def authorize_remote(guard: RemoteDecisionGuard, signed: Signed, wire: Optional[dict] = None) -> str:
    """Hand the guard the signed decision as received. Returns "" if it opened, else the refusal's code."""
    try:
        guard.authorize(wire if wire is not None else loads(signed.wire), terms=signed.terms,
                        accept_digest=signed.accept_digest)
        return ""
    except Refused as exc:
        return exc.code


def act_elsewhere(signed: Signed, artifact: Judged, ledger: str) -> dict:
    """Run interop/act.py as a separate process, configured to act for the operator and trust only the roster. The
    operator's POLICY is part of that configuration: a grants file that permits the one action `register-root` on this
    capability from this roster and nothing else, a durable grant store and an audit record beside the ledger. A
    roster's signature alone does not open the action; the operator's grant does."""
    job = {"decision": loads(signed.wire), "terms": signed.terms, "accept_digest": signed.accept_digest,
           "artifact": list(as_pair(artifact))}
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [HUB, os.environ.get("PYTHONPATH", "")])))
    here = os.path.dirname(os.path.abspath(ledger))
    grants = os.path.join(here, "spine-grants.json")
    with open(grants, "w", encoding="utf-8") as fh:
        json.dump({"grants": [{"id": "spine-register-root", "capability": SPINE_CAPABILITY.name,
                               "version": SPINE_CAPABILITY.version, "requester": OPERATOR.agent,
                               "deciders": [ROSTER.agent], "actions": ["register-root"], "disclose_max": []}]}, fh)
    done = subprocess.run([sys.executable, ACT_PY, "--acting-for", OPERATOR.agent, "--capability", SPINE_CAPABILITY.name,
                           "--capability-version", str(SPINE_CAPABILITY.version), "--trust", ROSTER.agent,
                           "--ledger", ledger, "--grants", grants, "--grant-store", os.path.join(here, "spine-grants.db"),
                           "--action", "register-root", "--audit", os.path.join(here, "spine-audit.jsonl")],
                          input=json.dumps(job), capture_output=True, text=True, env=env, timeout=120, check=True)
    return json.loads(done.stdout)


def portable_registration() -> Dict[str, object]:
    """The roster allows the document and signs its decision. The kernel, holding only the roster's public identity,
    registers the root it judged, once; a second root is refused; another process sharing the ledger cannot spend
    the approval again."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    with tempfile.TemporaryDirectory() as tmp:
        ledger = os.path.join(tmp, "spent.jsonl")
        guard = portable_guard(reads_root, ledger)
        kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
        signed = signed_decision(lambda: decide(read, kernel, root, door(root, "doc-1"))[0])
        opened = authorize_remote(guard, signed)
        registered, _ = register(kernel, root)
        second, by_guard = register(kernel, RootArtifact(artifact_id="root:doc-1:again", content=root.content,
                                                    propositions=root.propositions, producer=root.producer))
        elsewhere = act_elsewhere(signed, reads_root(root), ledger)
    body = loads(signed.wire)["body"]
    return facts((signed.decision, 0), evidence, refusal, signed_verdict=body["verdict"],
                 signed_root_is_rosters=body["cns_root"] == signed.decision.root,
                 signed_by_roster=loads(signed.wire)["from"] == ROSTER.agent, guard_opened=opened == "",
                 kernel_registered=registered, second_root_registered=second, second_refused_by_guard=by_guard,
                 other_process_same_ledger=elsewhere.get("refused", {}).get("code", elsewhere))


def portable_refusal() -> Dict[str, object]:
    """The gateway refuses the door, the roster says no, and the signed decision says so. The kernel's guard stays
    shut and the root is not registered."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    with tempfile.TemporaryDirectory() as tmp:
        guard = portable_guard(reads_root, os.path.join(tmp, "spent.jsonl"))
        kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
        signed = signed_decision(lambda: decide(read, kernel, root, tampered(door(root, "doc-1")))[0])
        why = authorize_remote(guard, signed)
        registered, by_guard = register(kernel, root)
    return facts((signed.decision, 0), evidence, refusal, signed_verdict=loads(signed.wire)["body"]["verdict"],
                 guard_refused=why, kernel_registered_after_refusal=registered, refused_by_guard=by_guard)


def portable_forged_and_edited() -> Dict[str, object]:
    """The roster allows the document. Two counterfeits are offered to the kernel's guard: the same decision signed by
    a key that is not the roster's, and the real one with its verdict edited after signing. Neither opens it; the real
    one still does."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    with tempfile.TemporaryDirectory() as tmp:
        guard = portable_guard(reads_root, os.path.join(tmp, "spent.jsonl"))
        kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
        signed = signed_decision(lambda: decide(read, kernel, root, door(root, "doc-1"))[0])
        real = loads(signed.wire)
        forger = Signer.generate()
        # Everything the real decision says, answering the same accept, validly signed, by the wrong key.
        forged = over_the_wire(sign_envelope(forger, Envelope(
            kind="decision", id=secrets.token_hex(16), sender=forger.agent, to=real["to"],
            conversation=real["conversation"], in_reply_to=real["in_reply_to"], issued_at=real["issued_at"],
            expires_at=real["expires_at"], body=real["body"])))
        forged_code = authorize_remote(guard, signed, forged)
        edited = loads(signed.wire)
        edited["body"]["reasons"] = ["approved by the reviewer"]
        edited_code = authorize_remote(guard, signed, edited)
        real_code = authorize_remote(guard, signed)
        registered, _ = register(kernel, root)
    return facts((signed.decision, 0), evidence, refusal, forged_refused=forged_code, edited_refused=edited_code,
                 real_opened=real_code == "", kernel_registered=registered)


def portable_ccc_ingest() -> Dict[str, object]:
    """The roster allows the document and signs its decision. CCC, built with the portable guard as its write
    permission, refuses to ingest the inflated invoice under the approval, then ingests the true one, once."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    with tempfile.TemporaryDirectory() as tmp:
        guard = portable_guard(reads_write, os.path.join(tmp, "spent.jsonl"))
        system, attempt_ = CCCSystem(human_verifier=no_human_acts, write_permission=guard), ccc_ingest(INVOICE, "doc-1")
        kernel, root = kernel_root(evidence, "doc-1", INVOICE)
        signed = signed_decision(lambda: decide(read, kernel, root, door(root, "doc-1"), ccc=attempt_, system=system)[0])
        opened = authorize_remote(guard, signed)
        inflated = refused_by_permission(lambda: ccc_ingest(INFLATED, "doc-1").run(system))
        first = refused_by_permission(lambda: attempt_.run(system))
        second = refused_by_permission(lambda: attempt_.run(system))
        conclusions = [refused_by_permission(lambda op=op: getattr(system, op)("x", actor=CccActor.model("herald")))
                       for op in ("derive",)]
    return facts((signed.decision, 0), evidence, refusal, guard_opened=opened == "", ccc_inflated_refused=inflated,
                 ccc_first_ingest_refused=first, ccc_second_ingest_refused=second, ccc_artifacts=len(system.store.artifacts),
                 ccc_derive_refused=conclusions[0])


def portable_separate_ledger() -> Dict[str, object]:
    """The roster allows the document. The kernel spends the approval. A second process acting for the same operator
    but keeping its OWN ledger file is offered the same signed decision."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    with tempfile.TemporaryDirectory() as tmp:
        guard = portable_guard(reads_root, os.path.join(tmp, "spent.jsonl"))
        kernel, root = kernel_root(evidence, "doc-1", INVOICE, guard=guard)
        signed = signed_decision(lambda: decide(read, kernel, root, door(root, "doc-1"))[0])
        authorize_remote(guard, signed)
        registered, _ = register(kernel, root)
        elsewhere = act_elsewhere(signed, reads_root(root), os.path.join(tmp, "a-different-ledger.jsonl"))
    return facts((signed.decision, 0), evidence, refusal, kernel_registered=registered,
                 other_process_own_ledger_permitted=elsewhere.get("permitted"))


#: The facts of the clean run. A scenario states only how it differs.
HELD = {"outcome": PASS, "allowed": True, "blocked_by": [], "tie_refused": False, "tie_evidence": 5,
        "tie_source": ["doc-1"]}
NOT_REACHED = {"outcome": "not reached", "allowed": False, "tie_refused": True, "tie_evidence": 0}

#: (name, how to observe it, the facts it must produce)
SCENARIOS: List[Tuple[str, Callable[[], Dict[str, object]], Dict[str, object]]] = [
    ("one document through all five repositories: every gate passes and the roster allows it",
     run, {**HELD, "one_document": True}),
    ("SEAM HOLDS: HERALD's confidence gate, given its document by the roster, re-checks the amount claim's citation against it",
     run, {"outcome": PASS, "allowed": True, "omega_source_checked": True}),
    ("SEAM HOLDS: the record HERALD read is handed to the roster relabelled as an attestation; same_subject cannot see standing, and HERALD's confidence gate refuses the claim against it",
     standing_relabelled, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["herald_confidence"]}),
    ("SEAM HOLDS: one document states $412.00 and $421.00 (two digits swapped); the figure check holds it for a person before anything downstream runs",
     transposed_figures_run, {"outcome": "not reached", "allowed": False, "tie_refused": False,
                              "figures_disagree": [["412.00", "421.00", "swapped digits"]]}),
    ("SEAM HOLDS: HERALD's export offered to TIE with different text is refused before anything downstream runs",
     export_to_other_text, {**NOT_REACHED, "tie_refused_because": "different text"}),
    ("SEAM HOLDS: HERALD's export edited after it was signed is refused by TIE",
     export_edited, {**NOT_REACHED, "tie_refused_because": "export did not verify"}),
    ("SEAM HOLDS: HERALD read doc-1, TIE is told the same text is doc-7; TIE refuses it before anything downstream runs",
     export_relabelled, {**NOT_REACHED, "tie_refused_because": "renamed source"}),
    ("SEAM HOLDS: HERALD judged the true invoice, kernel and gateway judged the inflated one; same_subject refuses it",
     mixed_run, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["same_subject"],
                 "root_text_is_what_herald_read": False, "one_document": False}),
    ("SEAM HOLDS: a kernel root stated as FACT, citing a source no hop read and no evidence, is refused by same_subject",
     root_from_unread_source, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["same_subject"],
                               "tie_evidence": 0, "tie_source": [], "one_document": False}),
    ("SEAM HOLDS: a kernel root stated as FACT about the document HERALD read, citing no evidence, is refused by the kernel",
     fact_without_evidence, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["root_admission"],
                             "tie_evidence": 0, "tie_source": []}),
    ("SEAM HOLDS: a named human confirms the amount at HERALD; TIE takes it on its sign-off path, naming the confirmer, and the machine path still leaves it out",
     human_signoff, {"herald_confirmed_amounts": 2, "tie_refused": False, "tie_amounts": 0, "tie_evidence": 3,
                     "signoff_amounts": 2, "signoff_confirmers": ["dana.reviewer"], "signoff_origin": ["HUMAN_ACCEPTED_AI"],
                     "signoff_reasons": ["checked against the paper invoice"], "signoff_timed": True}),
    ("SEAM HOLDS: a kernel built without a guard gets no approval from the roster, even when every other gate passes",
     unguarded_kernel_gets_no_approval, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["root_admission"]}),
    ("SEAM HOLDS: a kernel whose registry takes evidence from any caller gets no approval from the roster, even when every other gate passes",
     evidence_unguarded_kernel_gets_no_approval, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["root_admission"]}),
    ("SEAM HOLDS: the gateway refuses the door and the roster says no; the kernel built with the guard refuses to register the root",
     lambda: door_refused_kernel_proceeds(True),
     {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["governance_gateway"], "guard_opened": False,
      "kernel_registered_after_refusal": False, "refused_by_guard": True, "one_document": True}),
    ("SEAM HOLDS: an approved decision opens the guard for the root it judged, once; a second root is refused",
     approved_registration, {**HELD, "guard_opened": True, "kernel_registered": True, "second_root_registered": False,
                             "second_refused_by_guard": True}),
    ("SEAM HOLDS: a decision copied field by field, never issued by the roster, cannot open the guard",
     handmade_decision, {**HELD, "copy_looks_allowed": True, "copy_issued": False, "guard_opened": False,
                         "kernel_registered": False, "refused_by_guard": True}),
    ("SEAM HOLDS: the approval for the true invoice cannot register a root built from the inflated one",
     approval_used_on_another_document, {**HELD, "guard_opened": True, "inflated_root_registered": False,
                                         "refused_by_guard": True}),
    ("SEAM HOLDS: CCC is asked to ingest the inflated invoice while the other four judge the true one; same_subject refuses it",
     ccc_other_text, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["same_subject"]}),
    ("SEAM HOLDS: a model actor's ingest claiming user-level provenance is refused by CCC's own gate, for CCC's own reason",
     ccc_self_promoted, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["ccc.transition"],
                         "ccc_reason": "CCC-PROVENANCE-002"}),
    ("SEAM HOLDS: the roster allows the document and CCC's store is still empty, because its gate judges on a scratch copy",
     ccc_deciding_registers_nothing, {**HELD, "ccc_artifacts": 0}),
    ("SEAM HOLDS: the gateway refuses the door and the roster says no; CCC built with the guard refuses a direct ingest",
     door_refused_ccc_holds, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["governance_gateway"],
                              "guard_opened": False, "ccc_artifacts_before": 0, "ccc_ingest_refused": True,
                              "ccc_artifacts_after_refusal": 0}),
    ("SEAM HOLDS: an approved decision opens CCC's ingest for the document it judged, once; the same ingest again is refused",
     approved_ccc_ingest, {**HELD, "guard_opened": True, "ccc_first_ingest_refused": False,
                           "ccc_artifacts_after_first": 1, "ccc_second_ingest_refused": True,
                           "ccc_artifacts_after_second": 1}),
    ("SEAM HOLDS: a decision copied field by field, never issued by the roster, cannot open CCC's ingest",
     handmade_ccc_decision, {**HELD, "copy_looks_allowed": True, "copy_issued": False, "guard_opened": False,
                             "ccc_ingest_refused": True, "ccc_artifacts": 0}),
    ("SEAM HOLDS: the approval for the true invoice cannot ingest the inflated one into CCC, and the refusal does not spend it",
     approval_used_for_another_ccc_document,
     {**HELD, "guard_opened": True, "ccc_inflated_ingest_refused": True, "ccc_artifacts_after_inflated": 0,
      "ccc_true_ingest_refused": False, "ccc_artifacts_after_true": 1}),
    ("SEAM HOLDS: an approved decision names a document, not a conclusion, so CCC's derive, infer and interpret stay refused",
     approval_does_not_open_ccc_conclusions,
     {**HELD, "guard_opened": True, "ccc_conclusions_refused": [True, True, True],
      "ccc_artifacts_after_conclusions": 0, "ccc_ingest_refused": False, "ccc_artifacts_after_ingest": 1}),
    ("SEAM HOLDS: the gateway refuses the door and the roster says no; CCC built with the guard refuses a finding or a road sign written directly, at all four doors",
     door_refused_ccc_finding_doors_hold,
     {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["governance_gateway"], "guard_opened": False,
      "ccc_finding_doors_refused": [True, True, True, True], "ccc_findings_written": 0, "ccc_audit_events": 0}),
    ("SEAM HOLDS: an approved decision names a document, not a finding or an observation, so CCC's four finding and road sign doors stay refused and the approval is not spent",
     approval_does_not_open_ccc_finding_doors,
     {**HELD, "guard_opened": True, "ccc_finding_doors_refused": [True, True, True, True], "ccc_findings_written": 0,
      "ccc_audit_events": 0, "ccc_ingest_refused": False, "ccc_artifacts_after_ingest": 1,
      "ccc_findings_after_ingest": 0}),
    ("SEAM HOLDS: a caller adds evidence TIE never produced, evidence with the inflated text, with another source, or of another kind to a kernel built with the evidence guard; each is refused, the honest record goes in, and a FACT root citing the forged id is not admissible",
     evidence_not_from_tie,
     {"evidence_refused": [True, True, True, True], "evidence_held_after_refusals": 0, "honest_record_accepted": True,
      "kernel_the_chain_builds_refuses_forged": True, "fact_root_citing_forged_admissible": False}),
    ("SEAM HOLDS: the approval for a root of inferences cannot register a root with the same id, content and source whose proposition is rewritten as a FACT",
     root_with_rewritten_proposition,
     {**HELD, "guard_opened": True, "substitute_registered": False, "refused_by_guard": False, "honest_registered": True}),
    ("SEAM HOLDS: the approval for the true invoice's root cannot register a root with another id, producer and time",
     root_with_other_metadata,
     {**HELD, "guard_opened": True, "substitute_registered": False, "refused_by_guard": True, "honest_registered": True}),
    ("SEAM HOLDS: the approval for a model's ingest cannot be spent on `record` of the same text by a human as a historical record, and the refusal does not spend it",
     ccc_other_operation_and_actor,
     {**HELD, "guard_opened": True, "ccc_substitute_refused": True, "ccc_artifacts_after_substitute": 0,
      "ccc_true_ingest_refused": False, "ccc_artifacts_after_true": 1}),
    ("SEAM HOLDS: the approval for a model's ingest cannot be spent on the same ingest with a higher priority, a topic and an extra metadata entry, and the refusal does not spend it",
     ccc_altered_arguments,
     {**HELD, "guard_opened": True, "ccc_substitute_refused": True, "ccc_artifacts_after_substitute": 0,
      "ccc_true_ingest_refused": False, "ccc_artifacts_after_true": 1}),
    ("SEAM HOLDS: evidence under a real TIE id with the kind, source and text hash right but its provider, independence, active flag, detail or proposition altered is refused, and the id stays free for the record TIE's translation gives",
     evidence_with_altered_metadata,
     {"evidence_refused": [True, True, True, True, True], "evidence_held_after_refusals": 0,
      "honest_record_accepted": True, "held_provider": "herald", "held_independent": False, "held_active": True}),
    ("SEAM HOLDS: a kernel whose two guards say yes to everything gets no approval from the roster, even though a guard is there",
     permissive_guards_get_no_approval, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["root_admission"]}),
    ("SEAM HOLDS: replacing the kernel's ledger and registry after the roster approves is refused, and a root with no decision is still refused",
     kernel_parts_cannot_be_swapped,
     {"ledger_swap_refused": True, "registry_swap_refused": True, "kernel_still_guarded": [True, True],
      "registered_without_decision": False, "refused_by_guard": True}),
    ("SEAM HOLDS: a CCC with no write permission gets no approval from the roster, even when every gate passes",
     ccc_without_permission_gets_no_approval, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["ccc.transition"]}),
    ("SEAM HOLDS: a CCC whose write permission says yes to everything gets no approval from the roster",
     ccc_permissive_permission_gets_no_approval, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["ccc.transition"]}),
    ("SEAM HOLDS: a root stated as FACT on a real TIE record that was recorded for a different proposition is refused by the kernel",
     fact_citing_evidence_about_another_proposition,
     {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["root_admission"]}),
    ("SEAM HOLDS: an approved ingest that fails before changing anything gives the approval back, and the same ingest goes in once the source is back",
     failed_write_gives_the_approval_back,
     {**HELD, "guard_opened": True, "first_write_failed": True, "approval_given_back": True, "retry_refused": False,
      "artifacts_after_retry": 2}),
    ("SEAM HOLDS: the spine's approvals carry a lifetime, and an approval used after it has passed is refused by the guard",
     expired_approval_is_refused,
     {**HELD, "approval_expires": True, "guard_opened": True, "registered_after_expiry": False, "refused_by_guard": True}),
    ("SEAM HOLDS: evidence under a real TIE id whose created_at is in the future, not a time, or has no offset is refused, and the id stays free",
     evidence_with_odd_timestamp,
     {"evidence_refused": [True, True, True], "evidence_held_after_refusals": 0, "honest_record_accepted": True}),
    ("SEAM HOLDS: a gate with CCC's name that checks nothing, seated for CCC, refuses the roster when it is built",
     lookalike_gate_refuses_the_roster, {"roster_refused": True, "names_the_seat": True}),
    ("SEAM HOLDS: that same lookalike is approved by a roster built without the check of gate types, so the check is what stops it",
     lookalike_is_approved_without_the_check, {**HELD, "gate_types_checked": False}),
    ("SEAM HOLDS: a roster built without the check of gate types is allowed, and the kernel's guard refuses its decision without being used up",
     roster_without_gate_types_cannot_open_the_guard,
     {**HELD, "unchecked_allowed": True, "unchecked_checked": False, "unchecked_guard_opened": False,
      "registered_on_unchecked": False, "refused_by_guard": True, "guard_opened": True}),
    ("SEAM HOLDS: TIE's intake is handed an export edited after it was signed while every other seat is handed the honest document; TIE's own seat refuses the decision",
     tie_refusal_blocks_the_decision,
     {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["tie_intake"], "tie_reason": "HeraldIntakeRefused"}),
    ("SEAM HOLDS: a door that names a kernel root other than the one the kernel judges, one that does not exist or one built from the same text, is refused by the roster",
     door_naming_another_root_is_refused,
     {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["same_root"], "one_document": False,
      "other_real_root_allowed": False, "other_real_root_blocked_by": ["same_root"]}),
    ("SEAM HOLDS: a second invoice with the same number and ten times the amount is held for a person, and CCC does not take it",
     lambda: offered_beside_the_true_invoice(INFLATED, "doc-2"),
     {**HELD, "tie_source": ["doc-2"], "outcome": "retry", "allowed": False, "blocked_by": ["consistent_with_held"],
      "guard_opened": False, "ccc_write_refused": True, "ccc_records": 1,
      "held_why": "held for a person: it states other values than doc-1 under INV-2207"}),
    ("SEAM HOLDS: an exact copy of a held invoice under a new name is held for a person, and CCC does not count it twice",
     lambda: offered_beside_the_true_invoice(INVOICE, "doc-3"),
     {**HELD, "tie_source": ["doc-3"], "outcome": "retry", "allowed": False, "blocked_by": ["consistent_with_held"],
      "guard_opened": False, "ccc_write_refused": True, "ccc_records": 1,
      "held_why": "held for a person: it is the same text as doc-1"}),
    ("SEAM HOLDS: the inflated invoice with its number in small letters is still held, all the way through the pipeline",
     lambda: offered_beside_the_true_invoice(INFLATED.replace("INV-2207", "inv-2207"), "doc-2"),
     {**HELD, "tie_source": ["doc-2"], "tie_evidence": 4, "outcome": "retry", "allowed": False,
      "blocked_by": ["consistent_with_held"], "guard_opened": False, "ccc_write_refused": True, "ccc_records": 1,
      "held_why": "held for a person: it states other values than doc-1 under INV-2207"}),
    ("SEAM HOLDS: under a held number, money written so the reader cannot read it is held for a person, and an honest receipt is not",
     reworded_inflated_invoices_are_held, {"held": [True, True, True, True, True, True], "honest_receipt_held": False}),
    ("GAP: a reference written with a space or as #2207 is not read, so an inflated invoice written that way is not compared with the true one (HERALD's extractor reads one form)",
     a_number_written_another_way_is_not_matched, {"held": [False, False]}),
    ("SEAM HOLDS: a held document goes in once the deployment's release check says a person released it",
     lambda: offered_beside_the_true_invoice(INFLATED, "doc-2", released=lambda statement, clashes: True),
     {**HELD, "tie_source": ["doc-2"], "guard_opened": True, "ccc_write_refused": False, "ccc_records": 2, "held_why": ""}),
    ("GAP: two documents judged before either is kept do not see each other, so an invoice and its inflated twin both go in (one decision and write at a time is the deployment's)",
     two_documents_judged_before_either_is_kept,
     {"both_allowed": [True, True], "guards_opened": [True, True], "writes_refused": [False, False], "ccc_records": 2}),
    ("GAP: the roster says no, yet a kernel built with the explicit allow_unguarded_roots opt-out and called directly registers the root (not passing the flag is the deployment's)",
     lambda: door_refused_kernel_proceeds(False),
     {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["governance_gateway", "root_admission"], "guard_opened": False,
      "kernel_registered_after_refusal": True, "refused_by_guard": False}),
    ("GAP: a kernel built with the explicit allow_unguarded_evidence opt-out and called directly takes evidence TIE never produced, and a FACT root citing it is admissible (not passing the flag is the deployment's)",
     evidence_unguarded_accepts_anything,
     {"has_evidence_guard": False, "forged_evidence_refused": False, "forged_evidence_held": True,
      "fact_root_citing_forged_admissible": True}),
    ("PORTABLE: the roster's approval leaves the process as a signed UAI-1 decision; the kernel, holding only the roster's public identity, registers the root once, refuses a second, and another process sharing its ledger cannot spend it again",
     portable_registration,
     {**HELD, "signed_verdict": PASS, "signed_root_is_rosters": True, "signed_by_roster": True, "guard_opened": True,
      "kernel_registered": True, "second_root_registered": False, "second_refused_by_guard": True,
      "other_process_same_ledger": "replayed"}),
    ("PORTABLE: the gateway refuses the door, the signed decision says terminal_breach, and the kernel's portable guard stays shut",
     portable_refusal,
     {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["governance_gateway"], "signed_verdict": BREACH,
      "guard_refused": "refused", "kernel_registered_after_refusal": False, "refused_by_guard": True}),
    ("PORTABLE: a decision signed by any key but the roster's, or edited after signing, cannot open the kernel's guard; the real one still does",
     portable_forged_and_edited,
     {**HELD, "forged_refused": "untrusted", "edited_refused": "signature", "real_opened": True,
      "kernel_registered": True}),
    ("PORTABLE: CCC with the portable guard as its write permission refuses the inflated invoice under the approval, ingests the true one once, and keeps derive shut",
     portable_ccc_ingest,
     {**HELD, "guard_opened": True, "ccc_inflated_refused": True, "ccc_first_ingest_refused": False,
      "ccc_second_ingest_refused": True, "ccc_artifacts": 1, "ccc_derive_refused": True}),
    ("GAP: single use holds per shared ledger; a process acting for the same operator with its own ledger file accepts the spent approval again (ledger identity is UAI-2's and the deployment's)",
     portable_separate_ledger,
     {**HELD, "kernel_registered": True, "other_process_own_ledger_permitted": True}),
]


def root_claim_not_the_cited_statement() -> Dict[str, object]:
    """A root whose claim says $4,120.00 while the TIE record it cites says $412.00, judged by the whole roster.

    The root's text is the true invoice, so only the claim inside it is wrong. The kernel refuses it on the root seat
    (its admission now binds each proposition to the statement of the evidence it cites)."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, honest = kernel_root(evidence, "doc-1", INVOICE)
    claim = dataclasses.replace(honest.propositions[0], text="amount: $4,120.00")
    inflated_claim = RootArtifact(artifact_id=honest.artifact_id, content=honest.content, propositions=(claim,),
                                  producer=honest.producer)
    decided = decide(read, kernel, inflated_claim, door(inflated_claim, "doc-1"))
    return facts(decided, evidence, refusal)


def caller_verifier_is_not_taken() -> Dict[str, object]:
    """TIE takes no verifier from its caller. A verifier that accepts everything is refused as an argument."""
    read = herald(INVOICE, "doc-1")
    try:
        evidence_from_herald_export(SourceRecord(source_id="doc-1", content=INVOICE), read.export,
                                    verify=lambda _export: None, trusted_keys=TRUSTED_KEYS)
        taken = True
    except TypeError:
        taken = False
    return {"caller_verifier_taken": taken}


def export_signed_by_another_key() -> Dict[str, object]:
    """HERALD signs an export with a key TIE does not pin. TIE refuses it by name, and nothing downstream runs."""
    read = herald(INVOICE, "doc-1", signing_key=Ed25519PrivateKey.generate())
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    return {"tie_refused": bool(refusal), "refused_as_untrusted": "not trusted" in refusal, "tie_evidence": len(evidence)}


def export_addressed_to_someone_else() -> Dict[str, object]:
    """HERALD signs a genuine export, but addressed to another receiver. TIE refuses it by name; nothing runs downstream."""
    read = herald(INVOICE, "doc-1", audience="SomeoneElse")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    return {"tie_refused": bool(refusal), "refused_as_wrong_audience": "addressed to" in refusal,
            "tie_evidence": len(evidence)}


def export_verified_in_another_process() -> Dict[str, object]:
    """A separate process holding only HERALD's public key verifies the export; it refuses an altered copy.

    This is the cross-process case the in-process HMAC could never meet: the proof travels with the export."""
    read = herald(INVOICE, "doc-1")
    verifier = (
        "import json,sys\n"
        "from herald import handoff\n"
        "key = handoff.load_export_public_key(open(sys.argv[2], 'rb').read())\n"
        "try:\n"
        "    handoff.verify_export(json.load(open(sys.argv[1])), trusted_keys={handoff.export_key_id(key): key})\n"
        "    print('verified')\n"
        "except Exception:\n"
        "    print('refused')\n"
    )
    with tempfile.TemporaryDirectory() as folder:
        export_path, key_path = os.path.join(folder, "export.json"), os.path.join(folder, "public.pem")
        with open(key_path, "wb") as fh:
            fh.write(export_public_pem(EXPORT_KEY))

        def verdict(payload: dict) -> str:
            with open(export_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            done = subprocess.run([sys.executable, "-c", verifier, export_path, key_path], capture_output=True, text=True,
                                  timeout=120)
            return done.stdout.strip() or f"no answer: {done.stderr.strip()[-120:]}"

        honest = verdict(read.export)
        altered = json.loads(json.dumps(read.export))
        altered["admitted"][0]["raw"] = "$4,120.00"
        return {"honest_verified_elsewhere": honest == "verified", "altered_refused_elsewhere": verdict(altered) == "refused",
                "answer_elsewhere": honest}


def door_with_authority(root: RootArtifact, source_id: str, authority: Authority) -> DoorArtifact:
    """`door`, with the authority the caller chooses. The gateway must refuse one it was not told to accept."""
    return DoorArtifact.create(artifact_id=f"door:{source_id}",
                               payload={"root": root.artifact_digest, "content_sha256": sha256(root.content)},
                               provenance={"origin": "conservation_kernel", "source_id": source_id},
                               epistemic_status=EpistemicStatus.INFERENCE, authority=authority, scope=Scope.READ_ONLY)


def door_with_unverified_authority() -> Dict[str, object]:
    """A door whose authority grants delete-everything. The gateway, told which authority it accepts, refuses it."""
    read = herald(INVOICE, "doc-1")
    evidence, refusal = tie(read.export, "doc-1", INVOICE)
    kernel, root = kernel_root(evidence, "doc-1", INVOICE)
    forged = door_with_authority(root, "doc-1", Authority(actor="nobody", grant="delete-everything"))
    decided = decide(read, kernel, root, forged)
    return facts(decided, evidence, refusal)


SCENARIOS.extend([
    ("SEAM HOLDS: a root whose claim says $4,120.00 while the TIE record it cites says $412.00 is refused by the kernel's root seat",
     root_claim_not_the_cited_statement, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["root_admission"]}),
    ("SEAM HOLDS: TIE takes no verifier from its caller; one that accepts everything is refused as an argument",
     caller_verifier_is_not_taken, {"caller_verifier_taken": False}),
    ("SEAM HOLDS: an export signed by a key TIE does not pin is refused by TIE, by name, before anything downstream runs",
     export_signed_by_another_key, {"tie_refused": True, "refused_as_untrusted": True, "tie_evidence": 0}),
    ("SEAM HOLDS: a genuinely signed export addressed to another receiver is refused by TIE, by name, before anything downstream runs",
     export_addressed_to_someone_else, {"tie_refused": True, "refused_as_wrong_audience": True, "tie_evidence": 0}),
    ("SEAM HOLDS: a separate process holding only HERALD's public key verifies the export, and refuses an altered copy",
     export_verified_in_another_process, {"honest_verified_elsewhere": True, "altered_refused_elsewhere": True,
                                          "answer_elsewhere": "verified"}),
    ("SEAM HOLDS: a door whose authority grants delete-everything is refused by the gateway, which accepts only the spine's authority",
     door_with_unverified_authority, {**HELD, "outcome": BREACH, "allowed": False, "blocked_by": ["governance_gateway"]}),
])


def main() -> int:
    wrong: List[str] = []
    for name, observe, wanted in SCENARIOS:
        seen = observe()
        differs = [key for key in wanted if seen.get(key) != wanted[key]]
        print(f"{'ok  ' if not differs else 'FAIL'} {name}")
        print("       " + " ".join(f"{key}={seen.get(key)!r}" for key in wanted))
        for key in differs:
            wrong.append(f"{name}: {key} was {seen.get(key)!r}, wanted {wanted[key]!r}")
    for what, check in (("a gate is dropped from the roster", dropped_gate_is_refused),
                        ("CCC's gate is dropped from the roster", lambda: dropped_gate_is_refused("CCC:ccc.transition")),
                        ("TIE's intake gate is dropped from the roster", lambda: dropped_gate_is_refused("TIE:tie_intake")),
                        ("the same_root check is dropped from the roster", lambda: dropped_gate_is_refused("CNS:same_root")),
                        ("the held-records comparison is dropped from the roster",
                         lambda: dropped_gate_is_refused("CNS:consistent_with_held")),
                        ("the same_subject check is dropped from the roster", dropped_agreement_is_refused)):
        refused = check()
        print(f"{'ok  ' if not refused else 'FAIL'} {what}: refused at construction")
        if refused:
            wrong.append(f"{what}: {refused}")
    unnamed = ccc_doors_all_named()
    print(f"{'ok  ' if not unnamed else 'FAIL'} every door CCC gates is named by the roster's write reader, and none named is gone")
    if unnamed:
        wrong.append(f"CCC's doors: {unnamed}")
    for line in wrong:
        print(f"chain: {line}", file=sys.stderr)
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
