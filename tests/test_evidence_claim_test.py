"""Evidence.claim_test (added in 4.4.0): the result of a claim test, carried as plain data.

The field is optional and keyword-only, so every existing writer and reader is unaffected. CNS only carries the shape;
judging it is the judge's business (rule 3 of this repository: the package stays shapes-only).
"""
import dataclasses

from cns.seat import Evidence

BASE = dict(target=".", scope="code", cycles=(), changed=(), judging_files_touched=(), suite_before=None,
            suite_after=None, ghost_before=None, ghost_after=None, declined=(), swizzle_proofs=None, attacks=None,
            unmeasured=())


def test_claim_test_defaults_to_none():
    assert Evidence(**BASE).claim_test is None


def test_claim_test_carries_the_given_mapping_unchanged():
    result = {"sha256": "ab" * 32,
              "before": {"ran": True, "passed": 0, "failed": 1, "errors": 0, "skipped": 0, "xfailed": 0,
                         "exit_code": 1, "reason": ""},
              "after": {"ran": True, "passed": 1, "failed": 0, "errors": 0, "skipped": 0, "xfailed": 0,
                        "exit_code": 0, "reason": ""}}
    assert Evidence(**BASE, claim_test=result).claim_test is result


def test_claim_test_is_keyword_only_and_edit_sources_stays_last():
    fields = {f.name: f for f in dataclasses.fields(Evidence)}
    assert fields["claim_test"].kw_only is True
    assert [f.name for f in dataclasses.fields(Evidence)][-1] == "edit_sources"
