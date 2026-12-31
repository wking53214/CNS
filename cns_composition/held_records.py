"""held_records: a new record must not quietly contradict, or repeat, one already held.

WHY THIS EXISTS

Every seat of a roster judges one document. Two documents that cannot both be right, the same invoice number at two
amounts, each pass on their own, and so does the same text filed again under another name, where it counts as a second
record of what is one source. `ConsistentWithHeld` is the seat that looks at what is already held.

It reads nothing itself. `statement_of` reads from a candidate what it states (`Statement`), and `held` lists the
statements of the records already kept; both are policy, written by whoever builds the roster. The gate compares:

  the same text digest           the record is a copy of one already held;
  a shared reference, and the    the two state different values for one thing, or one of them states money the
  values not shown to agree      reader could not read (`Statement.unread`), so they cannot be shown to agree.

A clash is not decided here. It is a RETRY that waits (`RetryKind.WAIT`): the same candidate may pass once a person has
released it. `released(statement, clashes)` is the caller's check that a person did, and only `True` releases. A reader
that fails is a TERMINAL_BREACH.

WHAT IT DOES NOT DO

It compares what the readers say. A reworded or rescanned copy has another digest, a record that states no reference
cannot clash on values, money written in a way the reader neither reads nor notices (amounts in words with no currency
word) is not seen, and two records that share a number by chance, an order number for one, are held for a person. It reads `held` when it
judges, so two records judged before either is kept do not see each other. It imports no repository.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Tuple

from cns.gate import GateOutcome, GatePosition, GateResult, RetryKind, subject_digest

__all__ = ["ConsistentWithHeld", "Statement", "statement_digest"]

GATE_NAME = "consistent_with_held"


@dataclass(frozen=True)
class Statement:
    """What one record states: the name it is filed under, a digest of its text, its reference numbers and its values.
    `unread` says the text mentions money the reader did not turn into a value."""

    name: str
    text_digest: str
    references: Tuple[str, ...] = ()
    values: Tuple[str, ...] = ()
    unread: bool = False


def statement_digest(statement: Statement) -> str:
    """What a verdict of `ConsistentWithHeld` on this statement is bound to, with the subject `consistent_with_held`."""
    return subject_digest({"name": statement.name, "text": statement.text_digest,
                           "references": list(statement.references), "values": list(statement.values),
                           "unread": statement.unread})


class ConsistentWithHeld:
    """ALPHA gate: the candidate's statement does not contradict or repeat a held one, or a person released it."""

    name = GATE_NAME
    position = GatePosition.ALPHA

    def __init__(self, statement_of: Callable[[object], Statement], held: Callable[[], Iterable[Statement]], *,
                 released: Optional[Callable[[Statement, Tuple[Statement, ...]], bool]] = None) -> None:
        if not callable(statement_of) or not callable(held) or not (released is None or callable(released)):
            raise ValueError("statement_of, held and released (when given) must be functions")
        self._statement_of, self._held, self._released = statement_of, held, released

    def check(self, candidate: object) -> GateResult:
        try:
            statement = self._statement_of(candidate)
            held = tuple(self._held())
            if not all(isinstance(item, Statement) for item in (statement, *held)):
                raise TypeError("a statement_of or held answer is not a Statement")
            bound = statement_digest(statement)
        except Exception as exc:  # what cannot be read is never a PASS
            return GateResult(gate=self.name, position=self.position, outcome=GateOutcome.TERMINAL_BREACH,
                              reason=f"the record or the held records could not be read ({type(exc).__name__})")
        clashes, reasons = [], []
        for other in held:
            shared = sorted(set(statement.references) & set(other.references))
            if other.text_digest == statement.text_digest:
                clashes.append(other)
                reasons.append(f"it is the same text as {other.name}")
            elif shared and (statement.unread or other.unread):
                clashes.append(other)
                reasons.append(f"money in it or in {other.name} could not be read, so they cannot be compared under "
                               f"{', '.join(shared)}")
            elif shared and set(statement.values) != set(other.values):
                clashes.append(other)
                reasons.append(f"it states other values than {other.name} under {', '.join(shared)}")

        def verdict(outcome: GateOutcome, reason: str, retry_kind: Optional[RetryKind] = None) -> GateResult:
            return GateResult(gate=self.name, position=self.position, outcome=outcome, reason=reason,
                              subject=self.name, subject_digest=bound, retry_kind=retry_kind)

        if not clashes:
            return verdict(GateOutcome.PASS, f"nothing among {len(held)} held records clashes with it")
        said = "; ".join(reasons)
        try:
            released = self._released is not None and self._released(statement, tuple(clashes)) is True
        except Exception:  # a release check that cannot answer releases nothing
            released = False
        if released:
            return verdict(GateOutcome.PASS, f"released by the deployment's check although {said}")
        return verdict(GateOutcome.RETRY, f"held for a person: {said}", RetryKind.WAIT)
