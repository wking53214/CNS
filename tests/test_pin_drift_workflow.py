"""The pin-drift workflow reads every public repository on every release, and cannot hide a failure.

The workflow can only run on GitHub. What can be held here: when it runs, that it can only read, that it takes its
repository list from the account and not from a list of its own, that each check is its own step with nothing that
masks a failure, and that the module it calls is a command that exists.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / ".github" / "workflows" / "pin-drift.yml").read_text(encoding="utf-8")
BODY = "\n".join(line for line in TEXT.splitlines() if not line.lstrip().startswith("#"))


def test_it_runs_when_a_release_is_recorded_on_a_tag_weekly_and_by_hand():
    on = BODY.split("\njobs:", 1)[0]
    assert "contracts/cns-releases.json" in on and "contracts/warden-stack.json" in on
    assert re.search(r'tags:\s*\n\s*- "v\*"', on)
    assert re.search(r'cron: "\d+ \d+ \* \* 1"', on) and "workflow_dispatch:" in on


def test_it_can_only_read_and_keeps_no_credential():
    assert BODY.count("contents: read") == 2 and "write" not in BODY
    assert "persist-credentials: false" in BODY


def test_the_repository_list_comes_from_the_account_not_from_a_list_here():
    assert 'pin_fleet --owner "$OWNER"' in BODY and "OWNER: ${{ github.repository_owner }}" in BODY
    assert not re.search(r"(?i)wking53214", BODY)


def test_no_expression_is_spliced_into_a_shell_and_no_failure_is_masked():
    for run in re.findall(r"run: (.*)", BODY):
        assert "${{" not in run
    assert "continue-on-error" not in BODY and "|| true" not in BODY and "set +e" not in BODY
    assert "pin_sites --stack ../fleet --check" in BODY
    # the worklist is copied to the run page even when the check fails, and that step cannot itself be what fails the run
    assert re.search(r"if: always\(\)\s*\n\s*run: \|", BODY)


def test_the_check_runs_after_the_clone_and_in_this_checkouts_code():
    assert BODY.index("pin_fleet") < BODY.index("pin_sites --stack")
    assert BODY.count("working-directory: hub") == 2


def test_the_commands_it_calls_exist():
    for name in ("pin_fleet", "pin_sites"):
        assert (ROOT / "cns_composition" / f"{name}.py").is_file()
