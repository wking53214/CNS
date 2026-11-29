"""Roadmap 2.1: the inspection result, read, fingerprinted and checked against text.

The acceptance list, one group each:
  1. a result names the fingerprint of the exact text inspected, or it is rejected;
  2. it names its producer and the producer's version;
  3. the same result gives the same fingerprint in any consumer (the vectors, and a renderer written here from
     contracts/DIGEST.md that loads no CNS code);
  4. a result for different text does not verify;
  5. a missing or unknown field is rejected, never read as clean;
  6. "not inspected" is a distinct state from "inspected, nothing found";
  7. the stage is one of two values and only final text is release-eligible;
  8. there is no verdict, signature or authority field to read.
"""

import copy
import hashlib
import json
import pathlib
import re

import pytest

from cns.gate import DigestRef
from cns.inspection import InspectionFinding, InspectionResult, InspectionStage, InspectionState
from cns_composition import inspection_result as ir
from cns_composition.digest_ref import ref_of

VECTORS_PATH = pathlib.Path(__file__).resolve().parents[2] / "contracts" / "inspection-vectors.json"
TEXT = "The drug might cause liver damage."
FIELDS = ["producer", "producer_version", "stage", "state", "text", "findings", "schema"]


def result(inspected=TEXT, **over):
    """A result about the text `inspected`; any field, `text` included, can be overridden to build a bad one."""
    base = dict(producer="inspector-x", producer_version="1.0.0", stage=InspectionStage.FINAL_TEXT,
                state=InspectionState.INSPECTED, text=ir.text_ref(inspected), findings=())
    base.update(over)
    return InspectionResult(**base)


def wire(inspected=TEXT, **over):
    return ir.to_dict(result(inspected, **over))


# 1. the fingerprint of the exact text

def test_the_text_fingerprint_is_the_cns_digest_of_exactly_that_text():
    assert ir.text_ref(TEXT) == ref_of(TEXT)
    assert isinstance(ir.text_ref(TEXT), DigestRef) and ir.text_ref(TEXT).version == "cns-digest/1"


@pytest.mark.parametrize("other", [TEXT + " ", " " + TEXT, TEXT[:-1], TEXT.replace("might", "may"),
                                   TEXT.upper(), TEXT + "\n", "", "Café", "Café"])
def test_any_change_to_the_text_changes_its_fingerprint(other):
    assert ir.text_ref(other) != ir.text_ref(TEXT)


def test_precomposed_and_decomposed_text_are_different_text():
    assert ir.text_ref("Café") != ir.text_ref("Café")


def test_text_that_cannot_be_digested_is_refused_not_digested_as_something_else():
    with pytest.raises(ValueError):
        ir.text_ref("lone surrogate \ud800")
    with pytest.raises(ValueError):
        ir.text_ref(b"bytes")  # type: ignore[arg-type]


# 2. producer and version

@pytest.mark.parametrize("name", ["producer", "producer_version"])
def test_a_result_without_its_producer_or_version_is_not_written_and_not_read(name):
    with pytest.raises(ValueError):
        ir.to_dict(result(**{name: ""}))
    data = wire()
    data[name] = "  "
    with pytest.raises(ValueError):
        ir.from_dict(data)


def test_the_producer_and_version_are_part_of_what_is_fingerprinted():
    base = ir.fingerprint(result())
    assert ir.fingerprint(result(producer="inspector-y")) != base
    assert ir.fingerprint(result(producer_version="1.0.1")) != base


# 3. the same fingerprint in any consumer

def test_the_wire_form_has_exactly_the_seven_fields():
    assert sorted(wire()) == sorted(FIELDS)


def test_a_result_read_back_from_its_wire_form_is_the_same_result_with_the_same_fingerprint():
    row = result(findings=(InspectionFinding("claim.unsupported", "no source"), InspectionFinding("claim.absolute")))
    again = ir.from_dict(ir.to_dict(row))
    assert again == row and ir.fingerprint(again) == ir.fingerprint(row)


def test_the_order_the_keys_arrive_in_does_not_change_the_fingerprint():
    data = wire(findings=(InspectionFinding("a", "b"),))
    flipped = dict(reversed(list(data.items())))
    flipped["findings"] = [dict(reversed(list(f.items()))) for f in data["findings"]]
    assert ir.fingerprint(ir.from_dict(flipped)) == ir.fingerprint(ir.from_dict(data))


def test_the_fingerprint_is_the_cns_digest_of_the_wire_form_and_names_its_encoding():
    row = result()
    ref = ir.fingerprint(row)
    assert ref == ref_of(ir.to_dict(row)) and ref.version == "cns-digest/1"
    assert len(ref.value) == 64


def _vectors():
    return json.loads(VECTORS_PATH.read_text(encoding="utf-8"))


def _render(value):
    """DIGEST.md section 2 for the part of the domain a result uses (null, text, list, map). Written here and
    importing nothing from CNS, so a vector that only CNS's own code reproduces fails."""
    if value is None:
        return "n:"
    if isinstance(value, str):
        return f"s:{len(value)}:{value}"
    if isinstance(value, list):
        return f"l:{len(value)}:" + "".join(_render(v) for v in value)
    if isinstance(value, dict):
        return f"d:{len(value)}:" + "".join(_render(k) + _render(value[k]) for k in sorted(value))
    raise AssertionError(f"not in the result's domain: {value!r}")


def _digest(value):
    return hashlib.sha256(_render(value).encode("utf-8")).hexdigest()


def test_the_vectors_file_names_the_same_encoding_and_schema_as_the_code():
    vectors = _vectors()
    assert vectors["digest_version"] == ir.DIGEST_VERSION == "cns-digest/1"
    assert vectors["schema"] == ir.SCHEMA == "cns-inspection/1"
    assert len(vectors["vectors"]) == 9 and len(vectors["refusals"]) == 24
    assert all(r["expect"] for r in vectors["refusals"])


@pytest.mark.parametrize("row", _vectors()["vectors"], ids=lambda r: r["name"])
def test_every_vector_gives_its_recorded_fingerprint_in_cns_and_in_a_renderer_with_no_cns_code(row):
    read = ir.from_dict(row["result"])
    assert ir.fingerprint(read).text() == f"cns-digest/1:{row['fingerprint']}"
    assert _digest(row["result"]) == row["fingerprint"]
    assert ir.text_ref(row["inspected_text"]).text() == row["result"]["text"]
    assert _digest(row["inspected_text"]) == row["result"]["text"].split(":", 1)[1]
    assert ir.verifies(read, row["inspected_text"]) is True


def test_the_vectors_separate_every_state_the_contract_distinguishes():
    seen = {(r["result"]["stage"], r["result"]["state"], bool(r["result"]["findings"])) for r in _vectors()["vectors"]}
    assert ("final_text", "not_inspected", False) in seen
    assert ("final_text", "inspected", False) in seen
    assert ("final_text", "inspected", True) in seen
    assert ("before_cleaning", "inspected", False) in seen
    assert len({r["fingerprint"] for r in _vectors()["vectors"]}) == len(_vectors()["vectors"])


@pytest.mark.parametrize("row", _vectors()["refusals"], ids=lambda r: r["name"])
def test_every_refusal_in_the_vectors_is_refused_and_names_what_is_wrong(row):
    with pytest.raises(ValueError, match=re.escape(row["expect"])):
        ir.from_dict(row["data"])


# 4. a result for different text does not verify

def test_a_result_verifies_the_text_it_names_and_only_that_text():
    row = result()
    assert ir.verifies(row, TEXT) is True
    for other in (TEXT + " ", TEXT.replace("might", "may"), "", "unrelated"):
        assert ir.verifies(row, other) is False


def test_a_result_for_other_text_does_not_verify_even_when_everything_else_matches():
    other = result("Another sentence.")
    assert ir.verifies(other, TEXT) is False
    assert ir.release_eligible(other, TEXT) is False


@pytest.mark.parametrize("bad", [None, 7, b"bytes", ["x"], "lone \ud800"])
def test_text_that_is_not_digestible_text_never_verifies(bad):
    assert ir.verifies(result(), bad) is False
    assert ir.release_eligible(result(), bad) is False


def test_a_digest_under_an_encoding_cns_does_not_implement_never_verifies():
    named = DigestRef(ir.text_ref(TEXT).value, "cns-digest/2")
    row = result(text=named)
    assert ir.verifies(row, TEXT) is False and ir.release_eligible(row, TEXT) is False


def test_a_hand_built_malformed_result_never_verifies():
    assert ir.verifies(result(producer=""), TEXT) is False
    assert ir.verifies("not a result", TEXT) is False  # type: ignore[arg-type]
    assert ir.verifies(result(text=DigestRef("zz")), TEXT) is False


# 5. a missing or unknown field is rejected, never read as clean

@pytest.mark.parametrize("name", FIELDS)
def test_a_missing_field_is_rejected(name):
    data = wire()
    del data[name]
    with pytest.raises(ValueError, match=name):
        ir.from_dict(data)


@pytest.mark.parametrize("name", FIELDS)
def test_a_null_field_is_rejected(name):
    data = wire()
    data[name] = None
    with pytest.raises(ValueError, match=name):
        ir.from_dict(data)


@pytest.mark.parametrize("extra", ["verdict", "signature", "signed_by", "authority", "decision", "passed", "ok",
                                   "clean", "score", "approved", "outcome", "anything"])
def test_an_unknown_field_is_rejected_including_a_verdict_a_signature_or_an_authority(extra):
    data = wire()
    data[extra] = "pass"
    with pytest.raises(ValueError, match=extra):
        ir.from_dict(data)


def test_an_unknown_field_inside_a_finding_is_rejected():
    data = wire(findings=(InspectionFinding("a", "b"),))
    data["findings"][0]["severity"] = "high"
    with pytest.raises(ValueError, match="severity"):
        ir.from_dict(data)


@pytest.mark.parametrize("key", ["code", "detail"])
def test_a_finding_missing_a_field_is_rejected(key):
    data = wire(findings=(InspectionFinding("a", "b"),))
    del data["findings"][0][key]
    with pytest.raises(ValueError, match=key):
        ir.from_dict(data)


@pytest.mark.parametrize("name,bad", [
    ("producer", 1), ("producer", ["a"]), ("producer_version", 1.0), ("stage", 1), ("state", True),
    ("text", 5), ("text", {"value": "a" * 64}), ("findings", "none"), ("findings", {}), ("findings", None),
    ("schema", 1),
])
def test_a_field_of_the_wrong_type_is_rejected(name, bad):
    data = wire()
    data[name] = bad
    with pytest.raises(ValueError):
        ir.from_dict(data)


@pytest.mark.parametrize("entry", ["a finding", 3, None, ["code", "detail"]])
def test_a_finding_that_is_not_an_object_is_rejected(entry):
    data = wire()
    data["findings"] = [entry]
    with pytest.raises(ValueError):
        ir.from_dict(data)


@pytest.mark.parametrize("bad", [None, "text", ["x"], 5, b"{}"])
def test_something_that_is_not_an_object_is_rejected(bad):
    with pytest.raises(ValueError):
        ir.from_dict(bad)


@pytest.mark.parametrize("text", ["", "abc", "a" * 64, "a" * 63, "A" * 64, "g" * 64, "cns-digest/1:" + "a" * 63,
                                  "CNS-digest/1:" + "a" * 64, " " + "a" * 64])
def test_a_text_fingerprint_that_cannot_be_read_is_rejected(text):
    data = wire()
    data["text"] = text
    with pytest.raises(ValueError):
        ir.from_dict(data)


def test_a_different_schema_is_rejected_not_read_as_this_one():
    data = wire()
    data["schema"] = "cns-inspection/2"
    with pytest.raises(ValueError, match="schema"):
        ir.from_dict(data)


def test_reading_never_returns_a_result_for_input_it_rejected():
    """The one failure that matters: a rejected input must not come back as a clean result."""
    for name in FIELDS:
        data = wire()
        del data[name]
        with pytest.raises(ValueError):
            ir.from_dict(data)
    assert ir.from_dict(wire()).state is InspectionState.INSPECTED


def test_reading_does_not_change_what_it_was_given():
    data = wire(findings=(InspectionFinding("a", "b"),))
    before = copy.deepcopy(data)
    ir.from_dict(data)
    assert data == before


def test_json_text_with_a_key_named_twice_is_refused_so_two_readers_cannot_see_two_results():
    text = json.dumps(wire())
    doubled = text[:-1] + ', "state": "not_inspected"}'
    assert json.loads(doubled)["state"] == "not_inspected"  # what a reader that keeps the last key would see
    with pytest.raises(ValueError, match="state"):
        ir.loads(doubled)
    with pytest.raises(ValueError):
        ir.loads('{"findings": [{"code": "a", "code": "b", "detail": ""}]}')


def test_json_text_that_is_not_json_or_not_an_object_is_refused():
    for bad in ("", "{", "[]", "null", '"x"', "1"):
        with pytest.raises(ValueError):
            ir.loads(bad)
    assert ir.loads(json.dumps(wire())) == result()


@pytest.mark.parametrize("field", ["producer", "producer_version"])
def test_a_result_with_text_that_has_no_fingerprint_is_refused_not_read_and_then_unbindable(field):
    """A lone surrogate is text no digest can describe. Reading it and then failing at fingerprint time would leave a
    result that verifies and is release-eligible but can never be bound, so it is refused where it is read."""
    data = wire()
    data[field] = "inspector \ud800"
    with pytest.raises(ValueError, match="no fingerprint"):
        ir.from_dict(data)
    text = json.dumps(data)  # the surrogate travels as the JSON escape, which is how it would arrive
    assert "\\ud800" in text
    with pytest.raises(ValueError, match="no fingerprint"):
        ir.loads(text)


@pytest.mark.parametrize("key", ["code", "detail"])
def test_a_finding_with_text_that_has_no_fingerprint_is_refused(key):
    data = wire(findings=(InspectionFinding("a", "b"),))
    data["findings"][0][key] = "x \ud800"
    with pytest.raises(ValueError, match="no fingerprint"):
        ir.from_dict(data)


def test_a_hand_built_result_with_text_that_has_no_fingerprint_never_verifies_or_becomes_eligible():
    row = result(producer="inspector \ud800")
    assert ir.validate(row) and ir.verifies(row, TEXT) is False and ir.release_eligible(row, TEXT) is False
    assert ir.found_nothing(row) is False
    with pytest.raises(ValueError):
        ir.fingerprint(row)


# 6. not inspected is not the same as inspected with nothing found

def test_not_inspected_and_inspected_with_nothing_found_are_different_results_with_different_fingerprints():
    seen = result(state=InspectionState.INSPECTED)
    skipped = result(state=InspectionState.NOT_INSPECTED)
    assert ir.fingerprint(seen) != ir.fingerprint(skipped)
    assert ir.found_nothing(seen) is True
    assert ir.found_nothing(skipped) is False


def test_a_result_that_was_not_inspected_cannot_carry_findings_or_be_read_that_way():
    data = wire(state=InspectionState.NOT_INSPECTED)
    data["findings"] = [{"code": "x", "detail": ""}]
    with pytest.raises(ValueError, match="not_inspected"):
        ir.from_dict(data)


def test_found_nothing_is_false_when_there_are_findings_or_the_result_is_malformed():
    assert ir.found_nothing(result(findings=(InspectionFinding("a"),))) is False
    assert ir.found_nothing(result(producer="")) is False


def test_a_result_that_was_not_inspected_is_never_release_eligible():
    skipped = result(state=InspectionState.NOT_INSPECTED)
    assert ir.verifies(skipped, TEXT) is True
    assert ir.release_eligible(skipped, TEXT) is False


# 7. the stage, and release eligibility

@pytest.mark.parametrize("bad", ["final", "FINAL_TEXT", "Final text", "final text", "before cleaning", "", "after",
                                 "cleaned", "before_cleaning ", " final_text"])
def test_a_stage_other_than_the_two_is_rejected(bad):
    data = wire()
    data["stage"] = bad
    with pytest.raises(ValueError, match="stage"):
        ir.from_dict(data)


@pytest.mark.parametrize("bad", ["", "clean", "INSPECTED", "not inspected", "inspected ", "nothing_found", "ok"])
def test_a_state_other_than_the_two_is_rejected(bad):
    data = wire()
    data["state"] = bad
    with pytest.raises(ValueError, match="state"):
        ir.from_dict(data)


def test_only_a_final_text_result_that_was_inspected_and_verifies_is_release_eligible():
    assert ir.release_eligible(result(stage=InspectionStage.FINAL_TEXT), TEXT) is True
    assert ir.release_eligible(result(stage=InspectionStage.BEFORE_CLEANING), TEXT) is False


def test_a_before_cleaning_result_is_never_eligible_whatever_else_is_true_of_it():
    row = result(stage=InspectionStage.BEFORE_CLEANING, state=InspectionState.INSPECTED)
    assert ir.verifies(row, TEXT) is True and ir.found_nothing(row) is True
    assert ir.release_eligible(row, TEXT) is False


def test_the_stage_is_part_of_the_fingerprint_so_a_result_cannot_be_relabelled():
    assert ir.fingerprint(result(stage=InspectionStage.FINAL_TEXT)) != \
        ir.fingerprint(result(stage=InspectionStage.BEFORE_CLEANING))


def test_a_stage_given_as_a_plain_string_on_a_hand_built_result_is_not_eligible():
    row = result(stage="final_text")  # type: ignore[arg-type]
    assert ir.release_eligible(row, TEXT) is False


def test_eligibility_is_not_a_pass_a_final_text_result_with_findings_is_still_eligible_evidence():
    """The result reports findings and nothing more. Whether a finding holds the text is the customer's policy."""
    row = result(findings=(InspectionFinding("claim.unsupported", "no source"),))
    assert ir.release_eligible(row, TEXT) is True and ir.found_nothing(row) is False


# 8. no verdict, signature or authority

def test_the_module_offers_no_way_to_sign_judge_or_decide():
    public = {n for n in dir(ir) if not n.startswith("_")}
    for word in ("sign", "verdict", "decide", "approve", "authorize", "judge", "grant"):
        assert not any(word in n.lower() for n in public), word


def test_findings_change_the_fingerprint_and_their_order_is_kept():
    a, b = InspectionFinding("a", "x"), InspectionFinding("b", "y")
    assert ir.fingerprint(result(findings=(a, b))) != ir.fingerprint(result(findings=(b, a)))
    assert ir.fingerprint(result(findings=(a,))) != ir.fingerprint(result(findings=()))
    assert ir.fingerprint(result(findings=(a,))) != ir.fingerprint(result(findings=(InspectionFinding("a", "z"),)))
