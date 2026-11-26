"""One real, billed run. Opt in with CI_LIVE=1 and CREATIVE_INVESTIGATOR_API_KEY in the environment."""

import os
import subprocess

import pytest

pytestmark = pytest.mark.skipif(os.environ.get("CI_LIVE") != "1", reason="set CI_LIVE=1 to run a billed investigation")


def test_one_round_investigation(tmp_path):
    out = tmp_path / "run"
    run = subprocess.run(
        ["creative-investigator", "How can a city cut food waste?", "--rounds", "1", "--budget-usd", "2", "--seed", "1", "--out", str(out)],
        capture_output=True,
        text=True,
        timeout=1800,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip() == str((out / "report.md").resolve())
    assert (out / "ledger.md").is_file()
    assert "> Agent" in run.stderr
    assert "> mcp__concepts__random_concepts" in run.stderr
