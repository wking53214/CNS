"""Strict binding is what a caller gets without asking: the roster, the guard and the receipt each refuse to do without it."""

import pytest
from cns.gate import GateOutcome, GatePosition, GateResult, subject_digest

from cns_composition.decision_guard import DecisionGuard
from cns_composition.decision_receipt import ReceiptRefused, build_receipt
from cns_composition.super_gate import Judged, SuperGate
from cns_composition.tests.test_super_gate import FakeGate, Ignoring, bindings, reads

A, OM = GatePosition.ALPHA, GatePosition.OMEGA
DOOR, JUDGE, SAME = "Governance_Gateway:door", "DIT:judge", "CNS:same_subject"
DOC = ("doc-1", subject_digest({"text": "x"}))
GIVEN = {DOOR: DOC, JUDGE: DOC}


def roster(judge=None, **kwargs):
    seats = [("Governance_Gateway", FakeGate("door", A)), ("DIT", judge or FakeGate("judge", OM))]
    kwargs.setdefault("required", (DOOR, JUDGE, SAME))
    kwargs.setdefault("same_subject", {DOOR: reads, JUDGE: reads})
    return SuperGate(seats, **kwargs)


def test_a_roster_with_no_binding_readers_is_refused_and_the_refusal_names_the_seats_and_the_way_out():
    with pytest.raises(ValueError, match="DIT:judge, Governance_Gateway:door.*strict_binding=False"):
        roster()


def test_one_seat_without_a_reader_is_enough_to_refuse_the_roster():
    with pytest.raises(ValueError, match="none for: DIT:judge"):
        roster(binding_of=bindings(DOOR))


def test_a_missing_required_seat_is_the_refusal_a_caller_sees_first():
    with pytest.raises(ValueError, match="lacks required seat.*DGK:perimeter"):
        roster(required=(DOOR, JUDGE, "DGK:perimeter"))


@pytest.mark.parametrize("unset", [None, 0, "", "no"])
def test_only_false_itself_turns_it_off_so_an_unset_setting_cannot(unset):
    with pytest.raises(ValueError, match="must be True or False"):
        roster(strict_binding=unset)
    with pytest.raises(ValueError, match="must be True or False"):
        DecisionGuard(reads, require_strict_binding=unset)


def test_a_verdict_that_is_not_about_its_candidate_is_a_breach_without_the_builder_asking_for_strict_binding():
    decision = roster(Ignoring("judge", OM), binding_of=bindings(DOOR, JUDGE)).decide(GIVEN)
    assert decision.outcome is GateOutcome.TERMINAL_BREACH and not decision.allowed and decision.strict_binding


def test_a_verdict_given_for_one_item_does_not_count_for_another():
    """A gate that hands back the genuine verdict it gave for another item."""
    earlier = FakeGate("judge", OM).check(("doc-0", subject_digest({"text": "another"})))

    class Replaying(FakeGate):
        def check(self, candidate) -> GateResult:
            return earlier

    assert not roster(Replaying("judge", OM), binding_of=bindings(DOOR, JUDGE)).decide(GIVEN).allowed
    assert roster(Replaying("judge", OM), strict_binding=False).decide(GIVEN).allowed, "the opt-out takes its word"


def test_a_guard_refuses_a_decision_from_a_roster_that_opted_out_unless_it_was_built_to_accept_one():
    decision = roster(strict_binding=False).decide(GIVEN)
    assert decision.allowed and decision.issued
    guard = DecisionGuard(lambda artifact: Judged(*artifact))
    with pytest.raises(ValueError, match="requires strict binding"):
        guard.authorize(decision)
    assert not guard.authorized and guard(DOC) is False
    lenient = DecisionGuard(lambda artifact: Judged(*artifact), require_strict_binding=False)
    lenient.authorize(decision)  # the refusal above did not spend the decision
    assert lenient(DOC) is True


def test_no_receipt_is_made_for_a_roster_that_opted_out_and_the_signer_is_never_asked():
    asked = []

    def sign(data):
        asked.append(data)
        return b"\x00" * 64

    with pytest.raises(ReceiptRefused, match="strict_binding=False"):
        build_receipt(roster(strict_binding=False).decide(GIVEN, ttl=60), sign, b"\x01" * 32, receipt_life_s=30)
    assert asked == []
    strict = roster(binding_of=bindings(DOOR, JUDGE)).decide(GIVEN, ttl=60)
    assert len(build_receipt(strict, sign, b"\x01" * 32, receipt_life_s=30)) == 193
