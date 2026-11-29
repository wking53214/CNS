"""cns.inspection: what an inspector reports about a piece of text, as every reader of it sees it.

WHY THIS EXISTS

The release path checks AI output with word-pattern filters and, later, with an Output Inspector that reads
meaning. Until now there was no shared record of "this inspector looked at this exact text and found this". An
ADVISORY from a filter counted as a pass, and nothing could say "this text was never inspected" as a fact of its
own. This is the row an inspector hands back, so that a later step can bind it to the text it covers and refuse a
release when a required inspection is missing.

WHAT IT CARRIES

`InspectionResult` names who inspected (`producer` and `producer_version`), the exact text inspected (`text`, a
fingerprint, never the text), at which `stage`, in which `state`, and what was found. Six decisions shape it:

  - Findings only. The inspector reports what it found and nothing more: no verdict, no signature, no authority.
    Whether a finding holds the text is the customer's policy, and what may be released is Enforcer's grant.
  - `stage` is `before_cleaning` or `final_text`. A result about text that cleaning later changed says nothing
    about the text that leaves, so only a `final_text` result can count toward release.
  - `state` is `not_inspected` or `inspected`. "The inspector did not look" and "the inspector looked and found
    nothing" are different facts, and the first is never read as the second. A result that was not inspected carries
    no findings.
  - Nothing is clean by omission. Every field but `schema` is required, and `findings` has no default: an empty
    tuple is written out, never assumed.
  - `schema` names the contract (`cns-inspection/1`), so a later change of shape cannot produce the same fingerprint.
  - No signature. The fingerprint of a result is computed in `cns_composition.inspection_result`; binding it into a
    release request is the release layer's job.

Reading a result from JSON, fingerprinting it and checking it against text are behaviour and live in
`cns_composition.inspection_result`. `problems` below reads only the row's own fields.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from cns.gate import DigestRef
from cns.rowenum import RowEnum

__all__ = ["InspectionStage", "InspectionState", "InspectionFinding", "InspectionResult"]


class InspectionStage(RowEnum):
    """Which text an inspection was about. Only FINAL_TEXT, the text that would leave, can count toward release."""

    BEFORE_CLEANING = "before_cleaning"
    FINAL_TEXT = "final_text"


class InspectionState(RowEnum):
    """Whether the inspector looked. NOT_INSPECTED is never the same fact as INSPECTED with no findings."""

    NOT_INSPECTED = "not_inspected"
    INSPECTED = "inspected"


@dataclass(frozen=True, slots=True)
class InspectionFinding:
    """One thing the inspector found. `code` is the inspector's own name for it; `detail` is for a reader."""

    code: str
    detail: str = ""


@dataclass(frozen=True, slots=True)
class InspectionResult:
    """One inspector's report on one piece of text. Findings only: it carries no verdict, signature or authority."""

    producer: str
    producer_version: str
    stage: InspectionStage
    state: InspectionState
    #: The fingerprint of the exact text inspected (`cns_composition.inspection_result.text_ref`), never the text.
    text: DigestRef
    #: Every finding, written out. An empty tuple is a statement ("looked, found nothing") only when `state` is INSPECTED.
    findings: Tuple[InspectionFinding, ...]
    schema: str = "cns-inspection/1"

    def problems(self) -> Tuple[str, ...]:
        """Everything wrong with this result, in plain words. Empty when it can be read. Reads only its own fields."""
        out: List[str] = []
        for name in ("producer", "producer_version", "schema"):
            value = getattr(self, name)
            if not isinstance(value, str):
                out.append(f"{name} is {type(value).__name__}, not text")
            elif not value.strip():
                out.append(f"{name} is empty")
        if not isinstance(self.stage, InspectionStage):
            out.append(f"stage is {type(self.stage).__name__}, not an InspectionStage")
        if not isinstance(self.state, InspectionState):
            out.append(f"state is {type(self.state).__name__}, not an InspectionState")
        if not isinstance(self.text, DigestRef):
            out.append(f"text is {type(self.text).__name__}, not a DigestRef")
        elif not self.text.value or not self.text.version:
            out.append("text names an empty fingerprint")
        if not isinstance(self.findings, tuple):
            out.append(f"findings is {type(self.findings).__name__}, not a tuple")
        else:
            for i, found in enumerate(self.findings):
                if not isinstance(found, InspectionFinding):
                    out.append(f"findings[{i}] is {type(found).__name__}, not an InspectionFinding")
                elif not isinstance(found.code, str) or not found.code.strip():
                    out.append(f"findings[{i}].code is empty")
                elif not isinstance(found.detail, str):
                    out.append(f"findings[{i}].detail is {type(found.detail).__name__}, not text")
            if self.findings and self.state is InspectionState.NOT_INSPECTED:
                out.append("state is not_inspected but findings are present: nothing was inspected to find them")
        return tuple(out)
