from datetime import datetime
from pathlib import Path

import pytest

from claude_agent_sdk import ResultMessage

from creative_investigator import agent, cli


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


@pytest.mark.parametrize("budget", ("nan", "inf", "1e999", "0", "-1"))
def test_invalid_budget_exits_before_startup(monkeypatch, capsys, budget):
    monkeypatch.setenv(agent.KEY_VAR, "fixture")
    monkeypatch.setattr(cli, "investigate", lambda settings: pytest.fail("must not run"))
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["q", "--budget-usd", budget])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "finite and above 0" in captured.err


@pytest.mark.parametrize("outcome", ("sourced", "sparse", "budget"))
def test_cli_delivery_through_mock_sdk(tmp_path, monkeypatch, capsys, outcome):
    destination = tmp_path / "run"
    source = "https://example.org/Study_(2020)"
    unknown = "https://example.org/Study_(2021)"
    passage = "The trial reduced waste."

    class MockClient:
        def __init__(self, options):
            assert options.max_budget_usd == 0.25
            assert options.cwd == destination
            self.record = options.hooks["PostToolUse"][0].hooks[0]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc_info):
            pass

        async def query(self, prompt):
            assert "Question: What reduces waste?" in prompt
            assert "ledger.md" in prompt and "report.md" in prompt

        async def receive_response(self):
            if outcome == "sparse":
                report = "The search found too little evidence to support an answer."
                ledger = "No relevant studies found."
            else:
                await self.record({
                    "agent_id": "a", "tool_name": "WebSearch", "tool_use_id": "search",
                    "tool_response": {"results": [{"content": [{"url": source, "snippet": passage}]}]},
                }, None, None)
                await self.record({
                    "tool_name": "Agent", "tool_use_id": "agent", "tool_input": {"subagent_type": "deep-search"},
                    "tool_response": {
                        "agentId": "a", "status": "completed",
                        "content": [{"type": "text", "text": f"## Findings\n[Trial]({source})\nSearch snippet: {passage}"}],
                    },
                }, None, None)
                report = f"[Trial]({source}) and [unmatched]({unknown})"
                ledger = f"[Trial]({source}) — search snippet: {passage}\nTransfer inference: pilot it locally."
            (destination / "report.md").write_text(report, encoding="utf-8")
            (destination / "ledger.md").write_text(ledger, encoding="utf-8")
            yield ResultMessage(
                subtype="error_max_budget_usd" if outcome == "budget" else "success",
                is_error=outcome == "budget", duration_ms=1, duration_api_ms=1, num_turns=1, session_id="fixture",
            )

    monkeypatch.setenv(agent.KEY_VAR, "fixture")
    monkeypatch.setattr(agent, "ClaudeSDKClient", MockClient)
    status = cli.main(["What reduces waste?", "--out", str(destination), "--budget-usd", "0.25"])
    captured = capsys.readouterr()
    report = destination / "report.md"
    ledger = destination / "ledger.md"
    if outcome == "budget":
        assert status == 3 and captured.out == ""
        assert f"partial report: {report}" in captured.err
        assert f"partial ledger: {ledger}" in captured.err
    else:
        assert status == 0 and captured.out == f"{report}\n"
    if outcome == "sparse":
        assert "too little evidence" in report.read_text()
        assert ledger.read_text() == "No relevant studies found."
        assert "warning:" not in captured.err
    else:
        assert f"warning: unverified citation {unknown}" in captured.err
        assert f"warning: unverified citation {source}" not in captured.err
        assert f"- {unknown}" in report.read_text().partition(agent.AUDIT_SECTION)[2]
        assert all(text in ledger.read_text() for text in (source, passage, "Transfer inference"))
    assert not (destination / ".creative-investigator.lock").exists()
