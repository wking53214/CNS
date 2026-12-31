"""Temporary probe: fails on purpose to prove the branch rule blocks a merge. Never merge this file."""


def test_ruleset_probe_fails_on_purpose() -> None:
    assert False, "deliberate failure: proving the Tests required rule blocks this merge"
