from datetime import datetime
from pathlib import Path

import pytest

from creative_investigator import cli


def test_defaults():
    s = cli.parse_args(["Why do bridges sing?"])
    assert (s.rounds, s.mode, s.budget_usd, s.model, s.search_model) == (
        3, "balanced", 10.0, "claude-opus-5-5", "claude-sonnet-5-5"
    )
    assert s.out_dir.parent == Path("investigations")
    assert s.out_dir.name.startswith("why-do-bridges-sing-")


def test_default_out_dir_name():
    assert cli.default_out_dir("Hello, World?!", datetime(2026, 1, 2, 3, 4, 5)) == Path(
        "investigations/hello-world-20260102-030405"
    )


@pytest.mark.parametrize(
    "args",
    [["q", "--mode", "wild"], ["q", "--rounds", "0"], ["q", "--rounds", "two"], ["q", "--budget-usd", "-1"], ["q", "--budget-usd", "x"]],
)
def test_invalid_values_exit_with_usage(args, capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.parse_args(args)
    assert exit_info.value.code != 0
    assert "usage:" in capsys.readouterr().err


def test_missing_credential_stops_before_any_call(monkeypatch, capsys):
    for name in cli.CREDENTIAL_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(cli, "investigate", lambda settings: pytest.fail("must not run"))
    assert cli.main(["q"]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "CREATIVE_INVESTIGATOR_API_KEY" in captured.err
