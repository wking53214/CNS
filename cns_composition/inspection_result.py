"""inspection_result: reading, fingerprinting and checking an inspection result (roadmap 2.1).

`cns.inspection.InspectionResult` is the shape: who inspected which exact text, at which stage, whether it looked,
and what it found. This module is what is done with one. It makes a text's fingerprint, writes a result to its wire
form and reads one back, fingerprints a result, and says whether a result is about a given text and whether it can
count toward release. It signs nothing and decides nothing: a result is findings, whether a finding holds the text is
the customer's policy, and what may leave is Enforcer's grant. Binding a result's fingerprint into a release request
is roadmap 2.2 and belongs to the release layer.

THE TWO FINGERPRINTS

  text         `text_ref(text)`: the CNS subject digest (`cns-digest/1`, contracts/DIGEST.md) of the text as a text
               value, written `cns-digest/1:<64 hex>`. The exact text: one added space or a different Unicode
               normalisation is different text. Text with a lone surrogate or any value that is not text has no
               fingerprint and is refused.
  result       `fingerprint(result)`: the same digest of the wire form below, so any reader that can render maps,
               lists and text by DIGEST.md reproduces it with no CNS code. `contracts/inspection-vectors.json` is the
               answer key: every vector gives the wire form and its fingerprint, every refusal an input that must be
               refused.

THE WIRE FORM

An object with exactly seven fields: `producer`, `producer_version`, `stage` (`before_cleaning` or `final_text`),
`state` (`not_inspected` or `inspected`), `text` (the named form `cns-digest/1:<64 hex>`; a bare digest is refused so
one result has one wire form), `findings` (a list of objects with exactly `code` and `detail`) and `schema`
(`cns-inspection/1`). Anything missing, null, of the wrong type, unknown or out of range is refused with a
ValueError that names it. A reader never repairs, defaults or drops a field, so a rejected input can never come back
as a clean result.

WHAT IS NOT HERE

The row is findings only, so there is no verdict, signature or authority to read, write or check. `release_eligible`
is not a pass: it says a result is about this text, at the final stage, and that the inspector looked. What the
findings mean is read from the result by the policy that requires it.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any, Dict, List, Mapping, Tuple

from cns.gate import DigestRef
from cns.inspection import InspectionFinding, InspectionResult, InspectionStage, InspectionState
from cns_composition import digest_ref
from cns_composition.digest_ref import DIGEST_VERSION, matches, ref_of

__all__ = ["DIGEST_VERSION", "SCHEMA", "found_nothing", "fingerprint", "from_dict", "loads", "release_eligible",
           "text_ref", "to_dict", "validate", "verifies"]

#: The contract's name, read from the one place it is written: `InspectionResult.schema`'s default.
SCHEMA: str = next(f.default for f in dataclasses.fields(InspectionResult) if f.name == "schema")  # type: ignore[assignment]

_FIELDS = ("producer", "producer_version", "stage", "state", "text", "findings", "schema")
_FINDING_FIELDS = ("code", "detail")


def text_ref(text: str) -> DigestRef:
    """The fingerprint of exactly this text. ValueError for anything that is not text a digest can describe."""
    if not isinstance(text, str):
        raise ValueError(f"only text has a text fingerprint; got {type(text).__name__}")
    try:
        return ref_of(text)
    except (TypeError, ValueError) as err:
        raise ValueError(f"this text has no fingerprint: {err}") from err


def _wire(result: InspectionResult) -> Dict[str, Any]:
    """The wire form of a result already known to be well-formed (see `to_dict`, which checks first)."""
    return {
        "producer": result.producer,
        "producer_version": result.producer_version,
        "stage": result.stage.value,
        "state": result.state.value,
        "text": result.text.text(),
        "findings": [{"code": f.code, "detail": f.detail} for f in result.findings],
        "schema": result.schema,
    }


def validate(result: object) -> Tuple[str, ...]:
    """Everything wrong with a result, in plain words. Empty only when it can be written, fingerprinted and checked."""
    if not isinstance(result, InspectionResult):
        return (f"not an InspectionResult: {type(result).__name__}",)
    out = list(result.problems())
    if isinstance(result.text, DigestRef) and result.text.value and result.text.version:
        try:
            digest_ref.parse(result.text.text())
        except ValueError as err:
            out.append(f"text is not a readable fingerprint: {err}")
    if result.schema != SCHEMA and not any(p.startswith("schema") for p in out):
        out.append(f"schema is {result.schema!r}, not {SCHEMA!r}")
    if not out:
        try:
            ref_of(_wire(result))
        except (TypeError, ValueError) as err:
            out.append(f"this result has no fingerprint (text a digest cannot describe, such as a lone surrogate): {err}")
    return tuple(out)


def to_dict(result: InspectionResult) -> Dict[str, Any]:
    """The wire form of a result. ValueError, naming the problem, for a result that is not well-formed."""
    problems = validate(result)
    if problems:
        raise ValueError("; ".join(problems))
    return _wire(result)


def _object(data: object, names: Tuple[str, ...], where: str) -> Mapping[str, Any]:
    """`data` as an object holding exactly `names`, each present and not null, or ValueError naming what is not."""
    if not isinstance(data, Mapping):
        raise ValueError(f"{where} is {type(data).__name__}, not an object")
    unknown = sorted(repr(k) for k in data if k not in names)
    if unknown:
        raise ValueError(f"{where} has unknown field(s) {', '.join(unknown)}; it holds {', '.join(names)} and nothing else")
    for name in names:
        if name not in data or data[name] is None:
            raise ValueError(f"{where}.{name} is missing or null")
    return data


def _text(data: Mapping[str, Any], name: str) -> str:
    value = data[name]
    if not isinstance(value, str):
        raise ValueError(f"{name} is {type(value).__name__}, not text")
    return value


def _member(cls: Any, data: Mapping[str, Any], name: str) -> Any:
    value = _text(data, name)
    try:
        return cls(value)
    except ValueError:
        allowed = ", ".join(m.value for m in cls)
        raise ValueError(f"{name} is {value!r}, not one of {allowed}") from None


def from_dict(data: object) -> InspectionResult:
    """Read one result from its wire form. ValueError, naming the field, when it cannot be read exactly.

    Never repairs: a missing, null, unknown, mistyped or out-of-range field is refused, so the answer is a result
    that says what the inspector said or no result at all."""
    fields = _object(data, _FIELDS, "result")
    producer, version = _text(fields, "producer"), _text(fields, "producer_version")
    stage = _member(InspectionStage, fields, "stage")
    state = _member(InspectionState, fields, "state")
    schema = _text(fields, "schema")
    if schema != SCHEMA:
        raise ValueError(f"schema is {schema!r}, not {SCHEMA!r}: this reader does not read it")
    named = _text(fields, "text")
    ref = digest_ref.parse(named)
    if ref.text() != named:
        raise ValueError(f"text is {named!r}, not the named form {ref.text()!r}: a bare digest has no version to check")
    raw = fields["findings"]
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"findings is {type(raw).__name__}, not a list")
    found: List[InspectionFinding] = []
    for i, item in enumerate(raw):
        entry = _object(item, _FINDING_FIELDS, f"findings[{i}]")
        found.append(InspectionFinding(_text(entry, "code"), _text(entry, "detail")))
    result = InspectionResult(producer, version, stage, state, ref, tuple(found), schema)
    problems = validate(result)
    if problems:
        raise ValueError("; ".join(problems))
    return result


def _no_duplicate_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    seen: Dict[str, Any] = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"the key {key!r} appears twice in one object; two readers could see two results")
        seen[key] = value
    return seen


def loads(text: str) -> InspectionResult:
    """Read one result from JSON text. As `from_dict`, and also ValueError for an object that names a key twice,
    which JSON leaves to the reader (many keep the last), so two readers could otherwise read two results."""
    try:
        data = json.loads(text, object_pairs_hook=_no_duplicate_keys)
    except RecursionError as err:
        raise ValueError("the JSON is nested too deeply to read") from err
    return from_dict(data)


def fingerprint(result: InspectionResult) -> DigestRef:
    """The fingerprint of a result: the CNS subject digest of its wire form. ValueError for a malformed result."""
    return ref_of(to_dict(result))


def verifies(result: InspectionResult, text: object) -> bool:
    """Whether `result` is well-formed and names exactly this text. False for other text, for anything that is not
    text, for text with no fingerprint, and for a fingerprint under an encoding CNS does not implement."""
    if validate(result) or not isinstance(text, str):
        return False
    try:
        return matches(result.text, text)
    except (TypeError, ValueError):
        return False


def found_nothing(result: InspectionResult) -> bool:
    """Whether the inspector looked and reported no findings. Never true for a result that was not inspected."""
    return not validate(result) and result.state is InspectionState.INSPECTED and not result.findings


def release_eligible(result: InspectionResult, text: object) -> bool:
    """Whether `result` can count toward releasing `text`: about exactly this text, at the final stage, and the
    inspector looked. It is not a pass. The findings are the policy's to read."""
    return (verifies(result, text) and result.stage is InspectionStage.FINAL_TEXT
            and result.state is InspectionState.INSPECTED)
