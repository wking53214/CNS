"""held_records: a new record must not quietly contradict, or repeat, one already held.

Every seat of a roster judges one document on its own, so two documents that cannot both be right, the same invoice
number at two amounts, each pass. This gate compares a new record's statement with the statements of the records already
held and asks for a person when they clash. It reads nothing itself: the caller gives the function that reads a
statement from a candidate and the function that lists what is held.
"""

import pytest
from cns.gate import GateOutcome, GatePosition

from cns_composition.held_records import ConsistentWithHeld, Statement, statement_digest


def said(name="doc-2", text="t2", references=("INV-1",), values=("USD 4120.00",), unread=False):
    return Statement(name=name, text_digest=text, references=references, values=values, unread=unread)


HELD = said("doc-1", "t1", values=("USD 412.00",))


def gate(held=(HELD,), released=None):
    return ConsistentWithHeld(lambda candidate: candidate, lambda: held, released=released)


def test_it_stands_at_alpha_under_a_stable_name():
    assert gate().name == "consistent_with_held" and gate().position is GatePosition.ALPHA


def test_the_same_reference_at_other_values_is_held_for_a_person():
    result = gate().check(said())
    assert result.outcome is GateOutcome.RETRY and result.waits
    assert "INV-1" in result.reason and "doc-1" in result.reason


def test_the_same_reference_at_the_same_values_passes():
    assert gate().check(said(values=("USD 412.00",))).outcome is GateOutcome.PASS


def test_another_reference_passes_whatever_it_says():
    assert gate().check(said(references=("INV-2",))).outcome is GateOutcome.PASS


def test_a_record_that_states_no_reference_cannot_clash_on_values():
    assert gate().check(said(references=())).outcome is GateOutcome.PASS


@pytest.mark.parametrize("new,held", [
    (said(values=()), HELD),                                                 # held states money, the new one none
    (said(values=("USD 412.00",), unread=True), HELD),                       # money the reader could not read
    (said(values=("USD 412.00",)), said("doc-1", "t1", values=("USD 412.00",), unread=True)),
    (said(values=(), unread=True), said("doc-1", "t1", values=(), unread=True)),
])
def test_under_a_shared_reference_what_cannot_be_compared_is_held(new, held):
    result = gate(held=(held,)).check(new)
    assert result.outcome is GateOutcome.RETRY and result.waits
    assert ("could not be read" if new.unread or held.unread else "other values") in result.reason


def test_two_records_that_state_no_money_at_all_have_nothing_to_disagree_about():
    held = said("doc-1", "t1", values=())
    assert gate(held=(held,)).check(said(values=())).outcome is GateOutcome.PASS


def test_unread_money_without_a_shared_reference_holds_nothing():
    assert gate().check(said(references=("INV-2",), unread=True)).outcome is GateOutcome.PASS


def test_the_same_text_under_another_name_is_held_as_a_copy():
    result = gate().check(said("doc-3", "t1", references=(), values=()))
    assert result.outcome is GateOutcome.RETRY and result.waits and "same text" in result.reason and "doc-1" in result.reason


def test_nothing_held_passes():
    assert gate(held=()).check(said()).outcome is GateOutcome.PASS


def test_a_clash_passes_only_when_the_release_check_answers_exactly_true():
    seen = []

    def person(statement, clashes):
        seen.append((statement.name, tuple(c.name for c in clashes)))
        return True
    result = gate(released=person).check(said())
    assert result.outcome is GateOutcome.PASS and "released" in result.reason and seen == [("doc-2", ("doc-1",))]


@pytest.mark.parametrize("answer", [False, 1, "yes", None])
def test_any_other_answer_from_the_release_check_stays_held(answer):
    assert gate(released=lambda s, c: answer).check(said()).outcome is GateOutcome.RETRY


def test_a_release_check_that_raises_stays_held():
    def boom(statement, clashes):
        raise RuntimeError("cannot ask")
    assert gate(released=boom).check(said()).outcome is GateOutcome.RETRY


def test_a_reader_or_a_list_that_fails_is_a_breach_and_never_a_pass():
    def boom(*_):
        raise RuntimeError("cannot read")
    for broken in (ConsistentWithHeld(boom, lambda: ()), ConsistentWithHeld(lambda c: c, boom),
                   ConsistentWithHeld(lambda c: "not a statement", lambda: ()),
                   ConsistentWithHeld(lambda c: c, lambda: ["not a statement"])):
        assert broken.check(said()).outcome is GateOutcome.TERMINAL_BREACH


def test_every_verdict_is_bound_to_the_statement_it_judged():
    for candidate in (said(), said(values=("USD 412.00",))):
        result = gate().check(candidate)
        assert result.binds("consistent_with_held", statement_digest(candidate))
    assert statement_digest(said()) != statement_digest(said(values=("USD 412.00",)))
    assert statement_digest(said()) != statement_digest(said(unread=True))


def test_the_two_readers_must_be_functions():
    with pytest.raises(ValueError):
        ConsistentWithHeld("reader", lambda: ())
    with pytest.raises(ValueError):
        ConsistentWithHeld(lambda c: c, ())
    with pytest.raises(ValueError):
        ConsistentWithHeld(lambda c: c, lambda: (), released="person")
