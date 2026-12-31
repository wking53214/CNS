"""super_gate: the one place that says go.

WHY THIS EXISTS

`run_repo_chain` runs the gates it is given. That leaves two ways for a decision to go through with a gate
missing: the caller never put the gate in the chain, or put it in and never handed it a candidate. A caller
that wants a decision from "all the gates" has to remember all of them, every time. This module holds the
roster once. A `SuperGate` is built from named repository gates, refuses at construction any gate its
repository does not declare at that end, and from then on a decision is made on the whole roster or not at
all:

  A seat with no candidate is a TERMINAL_BREACH, not a skipped gate. A caller cannot leave a gate out of a
    decision by leaving its candidate out. A candidate for a seat that does not exist is an error, so a typo
    cannot silently drop a gate either.
  `allowed` is True only when every verdict is PASS, every verdict records what it judged, both ends ran, and
    both ends are on the roster. A pass that binds to nothing is not a go.
  Seats that judge one thing can be required to judge the same thing. Each verdict is bound to what its own gate
    judged, and nothing else makes two gates judge the same document: a gate can pass the true invoice while its
    neighbour passes an inflated one, and every verdict is bound and PASS. `same_subject` names those seats and, for
    each, how to read from its candidate WHICH document it is about and the digest of that document's content. A
    built-in gate, `CNS:same_subject`, runs first and refuses the decision unless every named seat reads the same
    identity and the same digest. It only compares what the extractors read, so an extractor is policy: write it
    beside the required roster, where it is reviewed with it.
  `root` is one digest over the whole decision (the roster, then each verdict's gate, end, outcome and what it
    bound), so a single approval can be tied to the entire run and not to one gate.

It adds no judgment. The verdicts are the gates' own, run by `run_repo_chain`, resolved fail-closed by
`cns.gate.resolve`. It imports no repository: the gates are handed in.

REPLACES composition-engine

composition-engine routed a subject through systems by declared outcome model and read only the last step's
outcome (see gate_chain: a breach in the middle was lost if the last gate passed). Its one adapter and its
vocabulary table already have CNS-side equivalents in `compose_library` and `adapters`. What it never had was a
single control point that cannot be talked out of a gate, which is this.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass, replace
from functools import partial
from typing import Callable, Iterable, Mapping, Optional, Tuple, cast

from cns.gate import Gate, GateOutcome, GatePosition, GateResult, subject_digest

from .gate_chain import ChainRun, Lazy
from .repo_gates import ends_of, run_repo_chain

__all__ = ["BindingOf", "Decision", "Judged", "MissingCandidate", "SubjectAgreement", "SuperGate", "digest_context"]

#: Process-local key. Only `SuperGate.decide` uses it, to prove it issued a Decision. It is never exported, written
#: or logged. Like HERALD's issuer key it proves origin only inside this process: a proof means nothing to another
#: process, and code in this process that is willing to read a private name can still reach it.
_ISSUER_KEY: bytes = secrets.token_bytes(32)

#: A seat on the roster: the repository the gate came from, and the gate.
Seat = Tuple[str, Gate]


class MissingCandidate(Exception):
    """A seat on the roster was given nothing to judge."""


@dataclass(frozen=True)
class Judged:
    """What a candidate is about: which document, and the digest of that document's content."""

    identity: str
    digest: str


#: How to read what a seat's candidate is about.
SubjectOf = Callable[[object], Judged]

#: How to read what a seat's verdict must be bound to for this candidate: the (subject, digest) a PASS must carry.
BindingOf = Callable[[object], Tuple[str, str]]

#: The seat the super gate adds when `same_subject` is given.
SUBJECT_REPO, SUBJECT_GATE = "CNS", "same_subject"
SUBJECT_SEAT = f"{SUBJECT_REPO}:{SUBJECT_GATE}"
UNCHANGED_GATE = f"{SUBJECT_REPO}:unchanged"


class SubjectAgreement:
    """ALPHA gate: every seat that was read judged the same document identity and the same content digest.

    Its candidate is the mapping the super gate builds, seat to `Judged` or to the reason the seat could not be
    read. A seat that cannot be read is a TERMINAL_BREACH, never a skipped comparison.
    """

    position = GatePosition.ALPHA

    def __init__(self, name: str = SUBJECT_GATE) -> None:
        #: "same_subject", or the name of one of the roster's `also_agree` comparisons, which this same gate judges.
        self.name = name

    def check(self, candidate: object) -> GateResult:
        def verdict(outcome: GateOutcome, reason: str, bound: Optional[Mapping[str, object]] = None) -> GateResult:
            return GateResult(gate=self.name, position=self.position, outcome=outcome, reason=reason,
                              subject=self.name if bound is not None else "",
                              subject_digest=subject_digest(bound) if bound is not None else "")

        if not isinstance(candidate, Mapping) or not candidate:
            return verdict(GateOutcome.TERMINAL_BREACH, "no seats were read, so there is nothing to compare")
        unread = {seat: why for seat, why in candidate.items() if not isinstance(why, Judged)}
        if unread:
            return verdict(GateOutcome.TERMINAL_BREACH, "; ".join(f"{seat}: {why}" for seat, why in sorted(unread.items())))
        views = {seat: [j.identity, j.digest] for seat, j in candidate.items()}
        groups: dict = {}
        for seat, j in candidate.items():
            groups.setdefault((j.identity, j.digest), []).append(seat)
        if len(groups) > 1:
            said = "; ".join(f"{', '.join(sorted(seats))} judged {identity} ({digest[:12]})"
                             for (identity, digest), seats in sorted(groups.items()))
            what = "judged different subjects" if self.name == SUBJECT_GATE else f"disagree on {self.name}"
            return verdict(GateOutcome.TERMINAL_BREACH, f"the seats {what}: " + said, {"views": views})
        (identity, digest), seats = next(iter(groups.items()))
        what = "judged the same subject" if self.name == SUBJECT_GATE else f"agree on {self.name}"
        return verdict(GateOutcome.PASS, f"{len(seats)} seats {what}, {identity}",
                       {"identity": identity, "digest": digest, "seats": sorted(seats)})


class _Once:
    """A Lazy candidate's build, run once: the comparison and the gate see the same object."""

    def __init__(self, build: Callable[[], object]) -> None:
        self._build = build
        self._done = False
        self._value: object = None
        self._error: Optional[Exception] = None

    def __call__(self) -> object:
        if not self._done:
            try:
                self._value = self._build()
            except Exception as exc:  # kept, and raised again for the gate that asks next
                self._error = exc
            self._done = True
        if self._error is not None:
            raise self._error
        return self._value


class _Bound:
    """A seated gate whose PASS must be bound to what its reader says this candidate is, not to anything at all."""

    def __init__(self, gate: Gate, binding_of: BindingOf) -> None:
        self.name = getattr(gate, "name", "") or type(gate).__name__
        self.position = gate.position
        self._gate, self._binding_of = gate, binding_of

    def check(self, candidate: object) -> GateResult:
        result = self._gate.check(candidate)
        if not isinstance(result, GateResult) or result.outcome is not GateOutcome.PASS:
            return result  # not a pass: nothing to lift, and the chain refuses a wrong answer type itself
        try:
            subject, digest = self._binding_of(candidate)
            matches = result.binds(subject, digest)
        except Exception as exc:  # a reader that cannot say what this is leaves the pass unproven
            return self._breach(result, f"what this candidate is could not be read ({type(exc).__name__})")
        if not matches:
            return self._breach(result, "its verdict is bound to something other than this candidate")
        return result

    def _breach(self, result: GateResult, why: str) -> GateResult:
        return GateResult(gate=result.gate, position=result.position, outcome=GateOutcome.TERMINAL_BREACH,
                          reason=f"{self.name} passed but {why}; a pass for other content is never read as a pass "
                                 "for this")


def _key(repo: str, gate: Gate) -> str:
    return f"{repo}:{getattr(gate, 'name', '') or type(gate).__name__}"


def _no_candidate(key: str):
    def build() -> object:
        raise MissingCandidate(key)
    return Lazy(build)


@dataclass(frozen=True)
class Decision:
    """What the roster decided, and the proof of it."""

    run: ChainRun
    #: The seats of the roster, in order, as `repository:gate`.
    seats: Tuple[str, ...]
    #: One digest over the roster and every verdict.
    root: str
    #: The one document every `same_subject` seat judged, when the roster has that check and the decision passed.
    #: The `CNS:same_subject` verdict binds it, so `root` covers it. None otherwise, never a guess.
    subject: Optional[Judged] = None
    #: Proof that `SuperGate.decide` issued this decision, over everything `allowed` and the guard rely on. Empty
    #: for a decision built any other way. See `issued`.
    proof: str = ""
    #: A random number `decide` draws for this decision alone. A guard spends it, so one decision opens one action.
    nonce: str = ""
    #: When `decide` issued it, and when it stops counting (None: it does not expire). Seconds, from the roster's
    #: clock. The proof covers both, so neither can be edited after issue.
    issued_at: float = 0.0
    expires_at: Optional[float] = None
    #: The digest of the context `decide` was given (the action, the tenant, the policy version: whatever the caller
    #: decided this is a decision FOR), or "" when it was given none. CNS does not read it, it only carries it: the
    #: root and the proof cover it, so it cannot be moved to another context after issue.
    context_digest: str = ""
    #: Whether the roster was built with `strict_binding` (the default), so every PASS was checked against the candidate
    #: its own seat was handed. False means some seat's verdict was taken as the gate bound it. The proof covers it, the root
    #: does not (no root changes), so it is an in-process fact a guard can ask for, not part of a portable decision.
    strict_binding: bool = False
    #: Whether the roster was built with `gate_types` covering every seat, so each seated gate passed the builder's own
    #: check of what kind of gate it is. False means a seat's name was taken on trust. Carried like `strict_binding`: the
    #: proof covers it, the root does not, and it is an in-process fact a guard can ask for.
    gate_types_checked: bool = False

    @property
    def issued(self) -> bool:
        """Whether `SuperGate.decide` issued exactly this decision in this process. A decision written by hand,
        copied field by field, or edited after issue is not. `allowed` does not ask this; anything that acts on a
        decision (the `DecisionGuard`) should."""
        return (bool(self.proof) and self.binds(self.root)
                and hmac.compare_digest(self.proof, _proof(self.run, self.root, self.subject, self.nonce,
                                                           self.issued_at, self.expires_at, self.context_digest,
                                                           self.strict_binding, self.gate_types_checked)))

    @property
    def outcome(self) -> GateOutcome:
        return self.run.outcome

    @property
    def allowed(self) -> bool:
        """True only for a complete, all-PASS decision in which every verdict records what it judged and every
        seat on the roster has exactly one verdict. A stored root and flags are not enough on their own: a decision
        missing a seat's verdict can carry a root recomputed over what is left."""
        return (bool(self.seats) and bool(self.run.results) and self.run.outcome is GateOutcome.PASS
                and self.run.omega_ran and self.run.complete and not self.run.unbound() and self._verdict_per_seat())

    @property
    def partial(self) -> bool:
        """True when the roster has only one end: an assessment by the gates it holds, not a complete decision. It can
        read `outcome` PASS and is never `allowed`. Read this, not `outcome`, to tell the two apart."""
        return not self.run.complete

    def _verdict_per_seat(self) -> bool:
        """Whether the verdicts are one for each seat, by gate name. A seat is `repository:gate`."""
        if (any(not isinstance(key, str) for key in self.seats)
                or any(not isinstance(r.gate, str) for r in self.run.results)):
            return False  # a hand-built decision with a non-text name is not one verdict per seat; never raise here
        return (sorted(key.partition(":")[2] for key in self.seats)
                == sorted(r.gate for r in self.run.results))

    def reasons(self) -> Tuple[str, ...]:
        """Why not, one line per verdict that stopped it or does not record what it judged."""
        lines = [f"{r.gate} ({r.position.value}): {r.reason or r.outcome.value}" for r in self.run.blocking()]
        lines += [f"{name}: its verdict does not record what it judged" for name in self.run.unbound()]
        if not self.run.omega_ran:
            lines.append("the omega gates did not run because an alpha gate refused")
        if self.run.outcome is GateOutcome.PASS:
            if not self.seats or not self.run.results:
                lines.append("the decision has no seats or no verdicts, so nothing was decided")
            if not self.run.complete:
                lines.append("the roster has only one end, so this is a partial assessment and not a complete decision")
            if not self._verdict_per_seat():
                lines.append("the verdicts do not match the roster's seats, so a seat has no verdict or a verdict "
                             "has no seat")
        return tuple(lines)

    def binds(self, root: str) -> bool:
        """Whether an approval carrying `root` was issued for exactly this decision."""
        return root == self.root == _root(self.seats, self.run.results, self.context_digest)


def _proof(run: ChainRun, root: str, subject: Optional[Judged], nonce: str = "", issued_at: float = 0.0,
           expires_at: Optional[float] = None, context_digest: str = "", strict_binding: bool = False,
           gate_types_checked: bool = False) -> str:
    """HMAC over what a decision's `allowed` turns on: the root (roster and every verdict), the run's own
    outcome and flags, the agreed subject, the context it was decided for, and the nonce and times that make it one
    decision for one moment."""
    body = subject_digest({"root": root, "outcome": run.outcome.value, "omega_ran": run.omega_ran,
                           "complete": run.complete,
                           "subject": [subject.identity, subject.digest] if subject is not None else None,
                           "nonce": nonce, "issued_at": repr(issued_at),
                           "expires_at": repr(expires_at) if expires_at is not None else None,
                           "context": context_digest, "strict_binding": strict_binding,
                           "gate_types_checked": gate_types_checked})
    return hmac.new(_ISSUER_KEY, body.encode("utf-8"), hashlib.sha256).hexdigest()


def _root(seats: Tuple[str, ...], results: Tuple[GateResult, ...], context_digest: str = "") -> str:
    """One digest over the roster and every verdict, recomputed wherever a root is checked. The context is in it
    only when there is one, so every root issued without a context is the digest it always was."""
    body: dict = {"seats": list(seats), "verdicts": [_verdict(r) for r in results]}
    if context_digest:
        body["context"] = context_digest
    return subject_digest(body)


def digest_context(context: Optional[Mapping[str, str]]) -> str:
    """The digest of a decision context, or "" for none. A context is a non-empty mapping of non-empty text to
    non-empty text (the action, the tenant, the policy version). CNS does not interpret it; it binds it. An empty or
    malformed one is a ValueError, because a context that binds nothing would read as one that was checked."""
    if context is None:
        return ""
    if not isinstance(context, Mapping) or not context:
        raise ValueError("context must be a non-empty mapping of non-empty text to non-empty text, or None")
    items = list(context.items())  # read once: what is validated is exactly what is digested
    if any(not isinstance(k, str) or not k or not isinstance(v, str) or not v for k, v in items):
        raise ValueError("context must be a non-empty mapping of non-empty text to non-empty text, or None")
    try:
        return subject_digest(dict(items))
    except (TypeError, KeyError) as exc:  # a lone surrogate, or text that is not text once digested
        raise ValueError(f"context cannot be digested: {exc}") from None


def _verdict(r: GateResult) -> Mapping[str, object]:
    return {"gate": r.gate, "position": r.position.value, "outcome": r.outcome.value,
            "subject": r.subject, "digest": r.subject_digest}


class SuperGate:
    """A roster of repository gates that decides on all of them or none of it.

    The caller must provide a non-empty required roster from policy/configuration
    independent of candidates passed to decide. This API makes omission explicit;
    it cannot authenticate who supplied the policy configuration, and a caller who builds a smaller roster with a
    matching `required` gets a decision that is complete for THAT roster. The party that acts on a decision holds it
    to the roster it needs with `DecisionGuard(expected_seats=...)`, and to what it is for with `expected_context`
    (see `decide`'s `context`). Neither can tell that a seat's gate is the repository's own code.

    `same_subject` maps two or more seats to a reader of what each one's candidate is about (a `Judged`). The
    super gate then adds `CNS:same_subject` as the first ALPHA seat, built from those candidates, and the decision
    is refused unless they all agree. Add `CNS:same_subject` to `required` so dropping `same_subject` is refused
    too. A candidate for a named seat that is `Lazy` is built when the comparison runs, once.

    `binding_of` maps seats to a reader of what that seat's verdict must be bound to for the candidate it was given,
    as (subject, digest). A PASS bound to anything else is a breach, so a gate that ignores its input cannot pass it
    with an unrelated fingerprint. Every seat must have a reader, or the roster is refused, unless the builder passes
    `strict_binding=False`; a decision from such a roster gets no receipt, and a guard refuses it unless it was built
    to accept one. A reader must work its answer out from the candidate: one that returns a fixed value checks nothing.

    `also_agree` names further comparisons, each mapping two or more seats to a reader of what that seat's candidate
    says about one thing (which kernel root it is about, for example). Each becomes its own built-in ALPHA seat,
    `CNS:<name>`, judged like `same_subject` from the very candidates those seats judge, so it cannot be handed something
    else; a reader that cannot read is a breach, and the candidates are read again after every gate has run. Add
    `CNS:<name>` to `required` so dropping the comparison is refused.

    `gate_types` maps seats to a predicate the builder supplies for what kind of gate belongs there (an isinstance check
    on the real class, for example). A seated gate that does not pass its predicate, a predicate that raises and an
    answer other than exactly `True` each refuse the roster at construction. The decision records whether every seat was
    covered (`gate_types_checked`) and a guard can require it. A name on the roster is then backed by a check that the
    object behind it is the kind the name says, which stops substitution by name and not code in the same process that
    makes an object pass an isinstance check.

    Raises ValueError for invalid or incomplete rosters and KeyError for a
    repository with no row in repo_gates.
    """

    def __init__(self, seats: Iterable[Seat], *, required: Iterable[str],
                 require_complete: bool = True, same_subject: Optional[Mapping[str, SubjectOf]] = None,
                 binding_of: Optional[Mapping[str, BindingOf]] = None, strict_binding: bool = True,
                 gate_types: Optional[Mapping[str, Callable[[object], bool]]] = None,
                 also_agree: Optional[Mapping[str, Mapping[str, SubjectOf]]] = None,
                 clock: Callable[[], float] = time.time) -> None:
        if not callable(clock):
            raise ValueError("clock must be a function that returns the time in seconds")
        self._clock = clock
        self._seats: Tuple[Seat, ...] = tuple(seats)
        self._require_complete = require_complete
        if not self._seats:
            raise ValueError("a roster with no gates decides nothing")
        required_keys = tuple(required)
        if not required_keys:
            raise ValueError("required must name at least one policy-required seat")
        if any(not isinstance(key, str) or not key for key in required_keys):
            raise ValueError("required seat names must be non-empty strings")
        if len(set(required_keys)) != len(required_keys):
            raise ValueError("required contains a duplicate seat")
        keys = [_key(repo, gate) for repo, gate in self._seats]
        twice = sorted({k for k in keys if keys.count(k) > 1})
        if twice:
            raise ValueError("a seat appears twice: " + ", ".join(twice))
        for repo, gate in self._seats:
            allowed = ends_of(repo)
            if gate.position not in allowed:
                raise ValueError(f"{_key(repo, gate)}: {repo} declares "
                                 f"{'/'.join(sorted(p.value for p in allowed))}, not {gate.position.value}")
        ends = {gate.position for _, gate in self._seats}
        if require_complete and ends != {GatePosition.ALPHA, GatePosition.OMEGA}:
            absent = "alpha" if GatePosition.ALPHA not in ends else "omega"
            raise ValueError(f"the roster has no {absent} gate, so it is a stratum and not a complete gate; "
                             "pass require_complete=False if that is intended")
        if SUBJECT_SEAT in keys:  # whether or not the comparison is on, so the seat's name always means it ran
            raise ValueError(f"{SUBJECT_SEAT} is added by the super gate and cannot be seated by hand")
        self._subject_of = dict(same_subject) if same_subject is not None else {}
        if same_subject is not None:
            if len(self._subject_of) < 2:
                raise ValueError("same_subject must name at least two seats; one seat agrees with itself")
            if any(not callable(of) for of in self._subject_of.values()):
                raise ValueError("same_subject must map each seat to a function that reads its subject")
            off = sorted(set(self._subject_of) - set(keys))
            if off:
                raise ValueError("same_subject names seat(s) not on the roster: " + ", ".join(off))
        # The further comparisons, each a seat of its own built from the candidates the named seats judge.
        self._agreements: dict = {}
        for name, readers in dict(also_agree or {}).items():
            if not isinstance(name, str) or not name or ":" in name or name in (SUBJECT_GATE, "unchanged"):
                raise ValueError(f"also_agree has a comparison name that cannot be a seat: {name!r}")
            readers = dict(readers)
            if len(readers) < 2:
                raise ValueError(f"also_agree {name}: name at least two seats; one seat agrees with itself")
            if any(not callable(of) for of in readers.values()):
                raise ValueError(f"also_agree {name}: each seat maps to a function that reads what it says")
            off = sorted(set(readers) - set(keys))
            if off:
                raise ValueError(f"also_agree {name} names seat(s) not on the roster: " + ", ".join(off))
            key = f"{SUBJECT_REPO}:{name}"
            if key in keys:
                raise ValueError(f"{key} is added by the super gate and cannot be seated by hand")
            self._agreements[key] = readers
        # Added after the completeness check above, so they never stand in for a real ALPHA gate.
        added = [(SUBJECT_SEAT, SUBJECT_GATE)] if same_subject is not None else []
        added += [(key, key.split(":", 1)[1]) for key in self._agreements]
        self._seats = tuple((SUBJECT_REPO, SubjectAgreement(name)) for _, name in added) + self._seats
        keys = [key for key, _ in added] + keys
        self._built = frozenset(key for key, _ in added) | {SUBJECT_SEAT}
        self._keys = tuple(keys)
        self._binding_of = dict(binding_of) if binding_of is not None else {}
        if any(not callable(of) for of in self._binding_of.values()):
            raise ValueError("binding_of must map each seat to a function that reads what its verdict must bind")
        off = sorted((set(self._binding_of) - set(keys) - {SUBJECT_SEAT}) | (set(self._binding_of) & self._built
                                                                             - {SUBJECT_SEAT}))
        if off or SUBJECT_SEAT in self._binding_of:
            raise ValueError("binding_of names seat(s) not on the roster or added by the super gate: "
                             + ", ".join(off or [SUBJECT_SEAT]))
        self._gate_types_checked = False
        if gate_types is not None:
            types = dict(gate_types)
            if any(not callable(kind) for kind in types.values()):
                raise ValueError("gate_types must map each seat to a function that says whether its gate is the right kind")
            stray = sorted((set(types) - set(keys)) | (set(types) & self._built))
            if stray:
                raise ValueError("gate_types names seat(s) not on the roster or added by the super gate: " + ", ".join(stray))
            seated = dict(zip(keys, (gate for _, gate in self._seats)))
            for key, kind in sorted(types.items()):
                try:
                    right = kind(seated[key]) is True
                except Exception:  # a predicate that cannot answer never accepts
                    right = False
                if not right:
                    raise ValueError(f"{key}: the gate seated there is not one the roster accepts for that seat")
            self._gate_types_checked = set(types) >= set(keys) - self._built
        missing = sorted(set(required_keys) - set(keys))
        if missing:
            raise ValueError("the roster lacks required seat(s), refusing to decide without them: "
                             + ", ".join(missing))
        if not isinstance(strict_binding, bool):  # an unset setting handed through is not an opt-out
            raise ValueError("strict_binding must be True or False")
        self._strict_binding = strict_binding
        if strict_binding:
            unread = sorted(set(keys) - self._built - set(self._binding_of))
            if unread:
                raise ValueError("strict_binding needs a binding reader for every seat; none for: "
                                 + ", ".join(unread) + ". Name what each verdict must be bound to in binding_of, or "
                                 "pass strict_binding=False to take the verdicts on their gates' word")

    @property
    def seats(self) -> Tuple[str, ...]:
        return self._keys

    def _read_subjects(self, given: Mapping[str, object],
                       readers: Optional[Mapping[str, SubjectOf]] = None) -> Mapping[str, object]:
        """Each named seat's subject, or the reason it could not be read, by `same_subject` unless `readers` says."""
        views: dict = {}
        for key, subject_of in (self._subject_of if readers is None else readers).items():
            if key not in given:
                views[key] = "has no candidate, so there is nothing to compare"
                continue
            try:
                candidate = given[key]
                seen = subject_of(candidate.build() if isinstance(candidate, Lazy) else candidate)
            except Exception as exc:  # a seat that cannot be read is a breach, whatever it raised
                views[key] = f"its subject could not be read ({type(exc).__name__})"
                continue
            if not (isinstance(seen, Judged) and isinstance(seen.identity, str) and isinstance(seen.digest, str)
                    and seen.identity and seen.digest):
                views[key] = "its subject does not name a document identity and a content digest"
                continue
            views[key] = seen
        return views

    def decide(self, candidates: Mapping[str, object], *, ttl: Optional[float] = None,
               context: Optional[Mapping[str, str]] = None) -> Decision:
        """Decide on the whole roster. `candidates` maps each seat (`repository:gate`) to what it judges.

        The decision carries a fresh nonce and the time it was issued. `ttl`, in seconds, makes it stop counting
        that long after issue (a guard refuses it); None means it does not expire. A ttl that is not a positive
        number is a ValueError, before any gate runs.

        `context` says what the decision is FOR (see `digest_context`): the root and the proof cover it, so a
        decision made for one action, tenant or policy version cannot be presented for another to a guard that asks.
        None leaves the decision without one, and its root is the digest it always was.

        A candidate may be `Lazy`. A seat with no entry is a TERMINAL_BREACH. An entry for no seat is a
        ValueError, before any gate runs.
        """
        if ttl is not None and not (isinstance(ttl, (int, float)) and not isinstance(ttl, bool) and ttl > 0):
            raise ValueError("ttl must be a positive number of seconds, or None for no expiry")
        context_digest = digest_context(context)
        unknown = sorted(set(candidates) - set(self._keys))
        if unknown:
            raise ValueError("candidates for seats that are not on the roster: " + ", ".join(unknown))
        supplied = sorted(set(candidates) & ({SUBJECT_SEAT} if self._subject_of else set()) | set(candidates) & set(self._agreements))
        if supplied:
            raise ValueError(f"{', '.join(supplied)} is built by the super gate from the other candidates, not supplied")
        given = dict(candidates)
        compared = set(self._subject_of).union(*self._agreements.values())
        if compared:
            for key in compared:
                seat = given.get(key)
                if isinstance(seat, Lazy):
                    given[key] = Lazy(_Once(seat.build))
        views = _Once(lambda: self._read_subjects(given))
        if self._subject_of:
            given[SUBJECT_SEAT] = Lazy(views)
        agreed = {key: _Once(partial(self._read_subjects, given, readers))
                  for key, readers in self._agreements.items()}
        for key, read_axis in agreed.items():
            given[key] = Lazy(read_axis)
        steps = [(repo, _Bound(gate, self._binding_of[key]) if key in self._binding_of else gate,
                  given[key] if key in given else _no_candidate(key))
                 for (repo, gate), key in zip(self._seats, self._keys)]
        run = run_repo_chain(steps, require_complete=self._require_complete)
        subject: Optional[Judged] = None
        if self._subject_of and run.outcome is GateOutcome.PASS:
            # Every gate ran, so the readings were taken; this is the agreement the gate passed, not a second reading.
            read = set(cast(Mapping[str, object], views()).values())
            only = next(iter(read)) if len(read) == 1 else None
            if isinstance(only, Judged):
                subject = only
        if run.outcome is GateOutcome.PASS and (subject is not None or agreed):
            # A gate may have edited a shared candidate after a comparison and before a later gate judged it. Read every
            # compared seat again, now that all the gates have run, and refuse the decision unless nothing moved.
            moved = subject is not None and set(cast(Mapping[str, object],
                                                     self._read_subjects(given)).values()) != {subject}
            for key, read_axis in agreed.items():
                again = self._read_subjects(given, self._agreements[key])
                moved = moved or dict(cast(Mapping[str, object], read_axis())) != dict(again)
            if moved:
                changed = GateResult(
                    gate=UNCHANGED_GATE, position=GatePosition.OMEGA, outcome=GateOutcome.TERMINAL_BREACH,
                    reason="a candidate changed while the gates were running, so the verdicts do not describe "
                           "what it is now")
                run = replace(run, results=run.results + (changed,), outcome=GateOutcome.TERMINAL_BREACH)
                subject = None
        root = _root(self._keys, run.results, context_digest)
        nonce = secrets.token_hex(16)
        issued_at = float(self._clock())
        expires_at = issued_at + ttl if ttl is not None else None
        return Decision(run=run, seats=self._keys, root=root, subject=subject,
                        proof=_proof(run, root, subject, nonce, issued_at, expires_at, context_digest, self._strict_binding,
                                     self._gate_types_checked),
                        nonce=nonce, issued_at=issued_at, expires_at=expires_at, context_digest=context_digest,
                        strict_binding=self._strict_binding, gate_types_checked=self._gate_types_checked)
