"""strict spine verification with the verifier's own decision rules (gap C1, a Decision citing a closed lock).

A Decision records the union of the locks its rule cited, not which the rule required open and which closed, and a
forger recomputes beta's keyless fingerprints. So nothing inside the four contents can say that a cited lock was in the
wrong state. The verifier's own copy of the rules can: `decision_rule` hands the strict check the rule a Decision names,
and the check holds the Decision to it and holds each lock's state, as zeta's content records it, to the side the rule
requires. Off by default; `require_decision_rule=True` makes a missing rule source a named problem.
"""

import copy

import pytest

from cns_composition.spine_trace import strict_problems, strict_root
from cns_composition.tests.test_spine_trace_strict import build, receipt_for, relink

RULES = {
    "escalate": {"decision": "ESCALATE", "open_locks": ["sepsis_lock"], "closed_locks": []},
    "clear": {"decision": "CLEAR", "open_locks": [], "closed_locks": ["sepsis_lock", "abnormal_vitals_lock"]},
    "watch": {"decision": "WATCH", "open_locks": ["sepsis_lock"], "closed_locks": ["abnormal_vitals_lock"]},
}
NO_SOURCE = "no decision_rule was supplied, and require_decision_rule is set"


def rule_of(decision_id):
    return RULES[decision_id]


def decided(**fields):
    """A consistent run whose Decision (and delta's copy of it) has these fields, with the lineage recomputed."""
    parts = build()
    for target in (parts["beta"], parts["delta"]["decision"]):
        target.update(copy.deepcopy(fields))
    return relink(parts) or parts


def found(parts, **kwargs):
    return strict_problems(parts["alpha"], parts["zeta"], parts["beta"], parts["delta"], chain=receipt_for(parts),
                           **kwargs)


def root_of(parts, **kwargs):
    return strict_root(parts["alpha"], parts["zeta"], parts["beta"], parts["delta"], chain=receipt_for(parts), **kwargs)


def test_a_decision_that_fits_its_rule_passes():
    assert found(build(), decision_rule=rule_of) == []


def test_the_rule_check_is_off_by_default():
    assert found(decided(decision="CLEAR", decision_id="clear")) == []


def test_a_cited_lock_that_is_closed_is_refused_when_the_rule_requires_it_open():
    parts = build()
    parts["zeta"]["sepsis_lock"]["open"] = False
    relink(parts)
    assert found(parts) == []
    assert found(parts, decision_rule=rule_of) == [
        "rule 'escalate' requires lock sepsis_lock open, and zeta's content does not record it open"]


def test_a_lock_the_rule_requires_closed_must_be_recorded_closed():
    parts = decided(decision="CLEAR", decision_id="clear",
                    triggered_by_locks=["abnormal_vitals_lock", "sepsis_lock"])
    assert found(parts, decision_rule=rule_of) == [
        "rule 'clear' requires lock sepsis_lock closed, and zeta's content does not record it closed"]


def test_a_verdict_that_is_not_the_rules_verdict_is_refused():
    assert found(decided(decision="CLEAR"), decision_rule=rule_of) == [
        "beta's Decision says 'CLEAR' but rule 'escalate' says 'ESCALATE'"]


@pytest.mark.parametrize("cited", [[], ["abnormal_vitals_lock"], ["abnormal_vitals_lock", "sepsis_lock"],
                                   ["sepsis_lock", "sepsis_lock"]])
def test_the_cited_locks_must_be_exactly_the_rules_locks(cited):
    out = found(decided(triggered_by_locks=cited, newly_triggered_locks=[]), decision_rule=rule_of)
    assert any(p.startswith("beta's Decision cites locks") and "rule 'escalate' requires" in p for p in out), out


def test_a_required_lock_that_zeta_never_evaluated_is_named():
    parts = build()
    del parts["zeta"]["sepsis_lock"]
    parts["beta"]["lock_result_digests"].pop("sepsis_lock")
    relink(parts)
    assert any("requires lock sepsis_lock open" in p for p in found(parts, decision_rule=rule_of))


def test_an_unknown_rule_is_a_named_problem():
    assert found(decided(decision_id="invented"), decision_rule=rule_of) == [
        "no decision rule could be read for 'invented' from the supplied decision_rule"]


@pytest.mark.parametrize("answer", [
    None, [], "escalate",
    {"decision": "ESCALATE", "open_locks": ["sepsis_lock"]},
    {"decision": "ESCALATE", "open_locks": ["sepsis_lock"], "closed_locks": [], "extra": 1},
    {"decision": 1, "open_locks": ["sepsis_lock"], "closed_locks": []},
    {"decision": "ESCALATE", "open_locks": "sepsis_lock", "closed_locks": []},
    {"decision": "ESCALATE", "open_locks": ["sepsis_lock"], "closed_locks": [1]},
    {"decision": "ESCALATE", "open_locks": ["sepsis_lock"], "closed_locks": ["sepsis_lock"]},
])
def test_an_answer_that_is_not_a_rule_is_a_named_problem(answer):
    assert found(build(), decision_rule=lambda _id: answer) == [
        "no decision rule could be read for 'escalate' from the supplied decision_rule"]


@pytest.mark.parametrize("hook", [42, lambda: None])
def test_a_rule_source_that_cannot_be_called_is_a_named_problem(hook):
    assert found(build(), decision_rule=hook) == [
        "no decision rule could be read for 'escalate' from the supplied decision_rule"]


def test_the_rule_source_is_asked_once_and_cannot_edit_what_is_judged():
    asked = []

    def counting(decision_id):
        asked.append(decision_id)
        return rule_of(decision_id)

    parts = build()
    before = copy.deepcopy(parts)
    root_of(parts, decision_rule=counting)
    assert asked == ["escalate"]
    assert parts == before


def test_a_required_rule_source_that_is_missing_is_a_named_problem():
    assert found(build(), require_decision_rule=True) == [NO_SOURCE + ": the cited locks were not held to a rule"]
    assert found(build(), require_decision_rule=True, decision_rule=rule_of) == []


@pytest.mark.parametrize("value", [1, "yes", None])
def test_require_decision_rule_takes_only_a_bool(value):
    with pytest.raises(TypeError):
        found(build(), require_decision_rule=value)
    with pytest.raises(TypeError):
        root_of(build(), require_decision_rule=value)


def test_a_root_records_that_a_rule_was_supplied_and_is_otherwise_unchanged():
    plain = root_of(build())
    ruled = root_of(build(), decision_rule=rule_of)
    assert plain != ruled
    assert root_of(build(), decision_rule=rule_of) == ruled
    assert root_of(build(), require_decision_rule=False) == plain


def test_no_root_is_issued_for_a_decision_that_breaks_its_rule():
    with pytest.raises(ValueError, match="requires lock sepsis_lock closed"):
        root_of(decided(decision="CLEAR", decision_id="clear",
                        triggered_by_locks=["abnormal_vitals_lock", "sepsis_lock"]), decision_rule=rule_of)


def test_limit_the_check_does_not_re_run_rule_priority():
    """A Decision that names another rule whose requirements the lock states also meet is accepted: the check holds a
    Decision to the rule it names, it does not choose the rule. Recorded so the limit is a fact, not a surprise."""
    parts = decided(decision="WATCH", decision_id="watch",
                    triggered_by_locks=["abnormal_vitals_lock", "sepsis_lock"])
    assert found(parts, decision_rule=rule_of) == []
