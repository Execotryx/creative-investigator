import asyncio
from pathlib import Path

from claude_agent_sdk import ResultMessage

from creative_investigator.agent import (
    CONCEPTS_TOOL,
    WEB_TOOLS,
    Settings,
    build_options,
    find_urls,
    finish,
    mark_unverified,
)


def settings(tmp_path: Path) -> Settings:
    return Settings(question="q", out_dir=tmp_path)


def result(subtype: str = "success", is_error: bool = False) -> ResultMessage:
    return ResultMessage(
        subtype=subtype, duration_ms=1, duration_api_ms=1, is_error=is_error, num_turns=1, session_id="s", total_cost_usd=0.5
    )


def test_web_tools_are_refused_to_the_orchestrator_only(tmp_path):
    options = build_options(settings(tmp_path), set())
    assert set(WEB_TOOLS) <= set(options.tools)  # subagents only get tools the session has
    assert "Agent" in options.tools and CONCEPTS_TOOL in options.allowed_tools
    guard = options.hooks["PreToolUse"][0]
    assert guard.matcher == "WebSearch|WebFetch"
    main = asyncio.run(guard.hooks[0]({"tool_name": "WebSearch"}, None, None))
    sub = asyncio.run(guard.hooks[0]({"tool_name": "WebSearch", "agent_id": "a1"}, None, None))
    assert main["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert sub == {}


def test_own_key_reaches_the_sdk_only_as_anthropic_api_key(tmp_path, monkeypatch):
    monkeypatch.setenv("CREATIVE_INVESTIGATOR_API_KEY", "sk-test")
    assert build_options(settings(tmp_path), set()).env["ANTHROPIC_API_KEY"] == "sk-test"
    monkeypatch.delenv("CREATIVE_INVESTIGATOR_API_KEY")
    assert "ANTHROPIC_API_KEY" not in build_options(settings(tmp_path), set()).env


def test_search_subagent_has_only_web_tools(tmp_path):
    agent = build_options(settings(tmp_path), set()).agents["deep-search"]
    assert agent.tools == WEB_TOOLS
    assert agent.model == "claude-sonnet-5-5"


def test_limits_and_isolation(tmp_path):
    options = build_options(settings(tmp_path), set())
    assert options.max_budget_usd == 10.0
    assert options.env["CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"] == "6"
    assert options.env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] == "1"
    assert "Agent(fork)" in options.disallowed_tools
    assert options.setting_sources == []
    assert isinstance(options.system_prompt, str)
    assert options.cwd == tmp_path


def test_hook_records_urls_from_web_tools(tmp_path):
    sourced: set[str] = set()
    hook = build_options(settings(tmp_path), sourced).hooks["PostToolUse"][0].hooks[0]
    asyncio.run(hook({"tool_input": {"query": "no links"}, "tool_response": None}, None, None))
    asyncio.run(hook({"tool_input": {"url": "https://a.org/x"}, "tool_response": {"text": "see https://b.org/y."}}, None, None))
    assert sourced == {"https://a.org/x", "https://b.org/y"}


def test_find_urls_strips_trailing_punctuation_and_slash():
    text = "[a](https://a.org/x/) and https://b.org/y. and <https://c.org>"
    assert find_urls(text) == {"https://a.org/x", "https://b.org/y", "https://c.org"}


def test_unsourced_url_is_listed(tmp_path):
    report = tmp_path / "report.md"
    report.write_text("Found at https://a.org/x and https://made.up/z.")
    assert mark_unverified(report, {"https://a.org/x"}) == ["https://made.up/z"]
    assert report.read_text().endswith("## Unverified citations\n\nNo search subagent returned these URLs during the run:\n\n- https://made.up/z\n")


def test_fully_sourced_report_is_unchanged(tmp_path):
    report = tmp_path / "report.md"
    report.write_text("Found at https://a.org/x")
    assert mark_unverified(report, {"https://a.org/x"}) == []
    assert report.read_text() == "Found at https://a.org/x"


def test_success_prints_only_the_report_path(tmp_path, capsys):
    (tmp_path / "report.md").write_text("answer")
    assert finish(result(), tmp_path, set()) == 0
    assert capsys.readouterr().out == f"{(tmp_path / 'report.md').resolve()}\n"


def test_success_without_report_fails(tmp_path, capsys):
    assert finish(result(), tmp_path, set()) == 1
    assert capsys.readouterr().out == ""


def test_spend_limit(tmp_path, capsys):
    assert finish(result("error_max_budget_usd", True), tmp_path, set()) == 3
    captured = capsys.readouterr()
    assert captured.out == "" and "spend limit" in captured.err


def test_error_result_and_missing_result(tmp_path, capsys):
    assert finish(result("error_during_execution", True), tmp_path, set()) == 1
    assert finish(None, tmp_path, set()) == 1
    assert capsys.readouterr().out == ""
