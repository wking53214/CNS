"""cns.inspection (roadmap 2.1): the shape an Inspector's result travels in.

The shape is findings only. It carries no verdict, no signature and no authority, because deciding what a finding
means is the customer's policy and Enforcer's grant, not the inspector's. It holds no behaviour beyond a read of its
own fields; reading, fingerprinting and checking a result against text live in `cns_composition.inspection_result`.
`test_rows_do_not_mutate_themselves` in tests/test_graph.py is the package's judge of the last point and is run
beside these in the same suite.
"""

import dataclasses

import pytest

from cns.gate import DigestRef
from cns.inspection import InspectionFinding, InspectionResult, InspectionStage, InspectionState
from cns.rowenum import RowEnum

TEXT = DigestRef("a" * 64)


def make(**over):
    base = dict(producer="inspector-x", producer_version="1.0.0", stage=InspectionStage.FINAL_TEXT,
                state=InspectionState.INSPECTED, text=TEXT, findings=())
    base.update(over)
    return InspectionResult(**base)


def test_the_result_has_exactly_these_fields_and_no_verdict_signature_or_authority():
    names = [f.name for f in dataclasses.fields(InspectionResult)]
    assert names == ["producer", "producer_version", "stage", "state", "text", "findings", "schema"]
    for word in ("verdict", "signature", "signed", "authority", "decision", "approved", "passed", "outcome",
                 "allowed", "score"):
        assert not any(word in n for n in names), word
    assert [f.name for f in dataclasses.fields(InspectionFinding)] == ["code", "detail"]


def test_no_field_of_the_result_but_its_schema_name_has_a_default_so_nothing_is_clean_by_omission():
    defaults = {f.name for f in dataclasses.fields(InspectionResult)
                if f.default is not dataclasses.MISSING or f.default_factory is not dataclasses.MISSING}
    assert defaults == {"schema"}


def test_the_stage_is_one_of_exactly_two_values_and_the_state_one_of_exactly_two():
    assert issubclass(InspectionStage, RowEnum) and issubclass(InspectionState, RowEnum)
    assert [m.value for m in InspectionStage] == ["before_cleaning", "final_text"]
    assert [m.value for m in InspectionState] == ["not_inspected", "inspected"]


def test_not_inspected_is_not_the_same_state_as_inspected_with_nothing_found():
    assert InspectionState.NOT_INSPECTED != InspectionState.INSPECTED
    assert make(state=InspectionState.NOT_INSPECTED) != make(state=InspectionState.INSPECTED)


def test_a_result_is_frozen():
    row = make()
    with pytest.raises(dataclasses.FrozenInstanceError):
        row.state = InspectionState.NOT_INSPECTED  # type: ignore[misc]


def test_the_shape_holds_no_behaviour_beyond_reading_its_own_fields():
    def public(cls):
        return sorted(n for n, v in vars(cls).items() if not n.startswith("_") and callable(v))

    assert public(InspectionResult) == ["problems"]
    assert public(InspectionFinding) == []


def test_a_well_formed_result_has_no_problems():
    assert make().problems() == ()
    assert make(findings=(InspectionFinding("claim.unsupported", "no source named"),)).problems() == ()
    assert make(state=InspectionState.NOT_INSPECTED).problems() == ()


@pytest.mark.parametrize("over,word", [
    ({"producer": ""}, "producer"),
    ({"producer": "   "}, "producer"),
    ({"producer_version": ""}, "producer_version"),
    ({"stage": "final_text"}, "stage"),
    ({"stage": None}, "stage"),
    ({"state": "inspected"}, "state"),
    ({"state": None}, "state"),
    ({"text": "a" * 64}, "text"),
    ({"text": DigestRef("")}, "text"),
    ({"findings": [InspectionFinding("x")]}, "findings"),
    ({"findings": ("x",)}, "findings"),
    ({"findings": (InspectionFinding(""),)}, "code"),
    ({"schema": ""}, "schema"),
])
def test_what_is_wrong_is_named(over, word):
    problems = make(**over).problems()
    assert problems and any(word in p for p in problems), problems


def test_a_result_that_was_not_inspected_cannot_carry_findings():
    problems = make(state=InspectionState.NOT_INSPECTED, findings=(InspectionFinding("x"),)).problems()
    assert problems and any("not_inspected" in p for p in problems), problems
