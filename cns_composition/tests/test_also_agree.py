"""also_agree: a roster can require named seats to agree on something besides which document they judged.

`same_subject` holds every seat to one document. Two seats can read the same document and still be about different
things: a gateway door can name a kernel root other than the one the kernel judged. `also_agree` names a second
comparison and, for each seat in it, a reader of what that seat's candidate says. The super gate adds `CNS:<name>` as an
ALPHA seat built from the same candidates the seats judge, so it cannot be handed something else.
"""

import pytest
from cns.gate import GateOutcome, GatePosition

from cns_composition.super_gate import Judged, SuperGate
from cns_composition.tests.test_super_gate import FakeGate, reads

A, OM = GatePosition.ALPHA, GatePosition.OMEGA
DOOR, JUDGE, ROOT = "Governance_Gateway:door", "DIT:judge", "CNS:same_root"
GIVEN = {DOOR: {"doc": "doc-1", "root": "r1"}, JUDGE: {"doc": "doc-1", "root": "r1"}}


def document(candidate):
    return Judged(candidate["doc"], "abc")


def linked(candidate):
    return Judged("root", candidate["root"])


AXIS = {"same_root": {DOOR: linked, JUDGE: linked}}


def seats():
    return [("Governance_Gateway", FakeGate("door", A)), ("DIT", FakeGate("judge", OM))]


def roster(also_agree=AXIS, required=(DOOR, JUDGE, ROOT), **kwargs):
    kwargs.setdefault("strict_binding", False)  # these seats are about agreement, not binding
    return SuperGate(seats(), required=required, same_subject={DOOR: document, JUDGE: document},
                     also_agree=also_agree, **kwargs)


def test_seats_that_agree_are_allowed_and_the_comparison_is_a_seat_of_the_roster():
    decided = roster().decide({k: dict(v) for k, v in GIVEN.items()})
    assert decided.allowed and decided.seats == ("CNS:same_subject", ROOT, DOOR, JUDGE)
    assert decided.subject == Judged("doc-1", "abc")


def test_seats_that_read_one_document_but_disagree_on_the_axis_are_refused_by_that_seat_alone():
    given = {DOOR: {"doc": "doc-1", "root": "another"}, JUDGE: {"doc": "doc-1", "root": "r1"}}
    decided = roster().decide(given)
    assert not decided.allowed and [r.gate for r in decided.run.blocking()] == ["same_root"]


def test_a_reader_that_cannot_read_is_a_breach_and_never_a_skipped_comparison():
    decided = roster().decide({DOOR: {"doc": "doc-1"}, JUDGE: {"doc": "doc-1", "root": "r1"}})
    assert not decided.allowed and decided.outcome is GateOutcome.TERMINAL_BREACH
    assert [r.gate for r in decided.run.blocking()] == ["same_root"]


def test_a_candidate_that_changes_while_the_gates_run_is_refused():
    class Editing(FakeGate):
        def check(self, candidate):
            result = super().check(dict(candidate))
            candidate["root"] = "moved"
            return result

    gate = SuperGate([("Governance_Gateway", FakeGate("door", A)), ("DIT", Editing("judge", OM))],
                     required=(DOOR, JUDGE, ROOT), same_subject={DOOR: document, JUDGE: document}, also_agree=AXIS,
                     strict_binding=False)
    shared = {"doc": "doc-1", "root": "r1"}
    decided = gate.decide({DOOR: shared, JUDGE: shared})
    assert not decided.allowed and [r.gate for r in decided.run.blocking()] == ["CNS:unchanged"]


def test_a_roster_built_without_the_required_comparison_is_refused():
    with pytest.raises(ValueError, match=ROOT):
        roster(also_agree=None)


@pytest.mark.parametrize("also_agree,why", [
    ({"same_root": {DOOR: linked}}, "at least two"),
    ({"same_root": {DOOR: linked, "Nowhere:gate": linked}}, "not on the roster"),
    ({"same_root": {DOOR: linked, JUDGE: "linked"}}, "function"),
    ({"same_subject": {DOOR: linked, JUDGE: linked}}, "name"),
    ({"unchanged": {DOOR: linked, JUDGE: linked}}, "name"),
    ({"a:b": {DOOR: linked, JUDGE: linked}}, "name"),
    ({"": {DOOR: linked, JUDGE: linked}}, "name"),
])
def test_a_comparison_that_is_not_well_formed_is_refused(also_agree, why):
    with pytest.raises(ValueError, match=why):
        roster(also_agree=also_agree, required=(DOOR, JUDGE))


def test_the_comparison_seat_cannot_be_seated_or_fed_by_hand():
    with pytest.raises(ValueError, match="added by the super gate"):
        SuperGate(seats() + [("CNS", FakeGate("same_root", A))], required=(DOOR,), also_agree=AXIS, strict_binding=False)
    with pytest.raises(ValueError, match="built by the super gate"):
        roster().decide({**GIVEN, ROOT: "mine"})


def test_the_added_seat_needs_no_binding_reader_or_gate_type_of_its_own():
    bindings = {DOOR: lambda c: ("door", "x"), JUDGE: lambda c: ("judge", "x")}
    kinds = {DOOR: lambda g: True, JUDGE: lambda g: True}
    built = roster(binding_of=bindings, strict_binding=True, gate_types=kinds)
    assert ROOT in built.seats


def test_without_also_agree_the_roster_is_what_it_was():
    plain = SuperGate(seats(), required=(DOOR, JUDGE), same_subject={DOOR: reads, JUDGE: reads}, strict_binding=False)
    assert plain.seats == ("CNS:same_subject", DOOR, JUDGE)
