import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from claude_agent_sdk import ResultMessage

from creative_investigator.agent import (
    AUDIT_SECTION,
    CONCEPTS_TOOL,
    CitationEvidence,
    WEB_TOOLS,
    Settings,
    build_options,
    find_urls,
    finish,
    mark_unverified,
    reserve_output_dir,
)


def settings(tmp_path: Path) -> Settings:
    return Settings(question="q", out_dir=tmp_path)


def result(subtype: str = "success", is_error: bool = False) -> ResultMessage:
    return ResultMessage(
        subtype=subtype, duration_ms=1, duration_api_ms=1, is_error=is_error, num_turns=1, session_id="s", total_cost_usd=0.5
    )


def test_web_tools_are_refused_to_the_orchestrator_only(tmp_path):
    options = build_options(settings(tmp_path), CitationEvidence())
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
    assert build_options(settings(tmp_path), CitationEvidence()).env["ANTHROPIC_API_KEY"] == "sk-test"
    monkeypatch.delenv("CREATIVE_INVESTIGATOR_API_KEY")
    assert "ANTHROPIC_API_KEY" not in build_options(settings(tmp_path), CitationEvidence()).env


def test_search_subagent_has_only_web_tools(tmp_path):
    agent = build_options(settings(tmp_path), CitationEvidence()).agents["deep-search"]
    assert agent.tools == WEB_TOOLS
    assert agent.model == "claude-sonnet-5-5"


def test_limits_and_isolation(tmp_path):
    options = build_options(settings(tmp_path), CitationEvidence())
    assert options.max_budget_usd == 10.0
    assert options.env["CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"] == "6"
    assert options.env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] == "1"
    assert "Agent(fork)" in options.disallowed_tools
    assert options.setting_sources == []
    assert isinstance(options.system_prompt, str)
    assert options.cwd == tmp_path


def test_evidence_is_joined_to_completed_findings_by_subagent(tmp_path):
    evidence = CitationEvidence()
    hook = build_options(settings(tmp_path), evidence).hooks["PostToolUse"][0].hooks[0]
    found = "https://example.org/Film_(2020)"
    omitted = "https://example.org/omitted"
    no_result = "https://example.org/only-in-query"
    requested = "https://example.org/redirect"
    fetched = "https://example.org/final"
    fallback = "https://example.org/requested"
    failed = "https://example.org/failed"
    only_in_inference = "https://example.org/inference"

    def emit(name, call_id, tool_input, response, agent_id=None):
        asyncio.run(hook({
            "tool_name": name, "tool_use_id": call_id, "agent_id": agent_id,
            "tool_input": tool_input, "tool_response": response,
        }, None, None))

    def handoff(agent_id, findings, inference="", status="completed"):
        emit("Agent", f"agent-{agent_id}", {"subagent_type": "deep-search"}, {
            "agentId": agent_id, "status": status,
            "content": [{
                "type": "text",
                "text": f"## Findings\n{findings}\n## Inference\n{inference}\n## Not found\n{omitted}",
            }],
        })

    emit("WebSearch", "query", {"query": no_result}, {"results": []}, "a")
    emit("WebSearch", "search", {}, {"results": [
        {"tool_use_id": "server", "content": [
            {"url": found, "snippet": "Original passage"},
            {"url": omitted},
            {"url": only_in_inference},
        ]},
        f"No useful source at {no_result}",
    ]}, "a")
    emit("WebFetch", "fetch", {"url": requested},
         {"url": fetched, "code": 200, "bytes": 12, "result": "Fetched text"}, "b")
    emit("WebFetch", "fallback", {"url": fallback},
         {"code": 200, "bytes": 12, "result": "Fetched text"}, "a")
    emit("WebFetch", "failed", {"url": failed},
         {"code": 404, "bytes": 12, "result": "Not found"}, "b")
    emit("WebFetch", "redirect", {"url": requested},
         {"code": 302, "bytes": 12, "result": "Redirect"}, "b")
    handoff("b", f"{found} {fetched} {failed} {requested}")
    assert evidence.returned_urls() == {fetched}
    handoff("a", f"[Source]({found}) — search snippet: Original passage. {fallback} {no_result}", only_in_inference)
    assert evidence.returned_urls() == {found, fetched, fallback}
    handoff("a", found, status="async_launched")
    assert evidence.returned_urls() == {found, fetched, fallback}


def test_find_urls_preserves_path_components_and_balanced_parentheses():
    text = "[a](https://a.org/Film_(2020)) [b](https://a.org/Film_(2021)) https://b.org/y. <https://c.org/>"
    assert find_urls(text) == {"https://a.org/Film_(2020)", "https://a.org/Film_(2021)", "https://b.org/y", "https://c.org/"}


def test_citation_audit_updates_the_warning_only_once(tmp_path):
    report = tmp_path / "report.md"
    url = "https://made.up/z"
    body = f"Found at https://a.org/x and {url}."
    report.write_text(body)
    for _ in range(2):
        assert mark_unverified(report, {"https://a.org/x"}) == [url]
        assert report.read_text() == f"{body}{AUDIT_SECTION}- {url}\n"
    assert mark_unverified(report, {"https://a.org/x", url}) == []
    assert report.read_text() == body


def test_fully_sourced_report_is_unchanged(tmp_path):
    report = tmp_path / "report.md"
    report.write_text("Found at https://a.org/x")
    assert mark_unverified(report, {"https://a.org/x"}) == []
    assert report.read_text() == "Found at https://a.org/x"


def test_success_prints_only_the_report_path(tmp_path, capsys):
    (tmp_path / "report.md").write_text("answer")
    (tmp_path / "ledger.md").write_text("findings")
    assert finish(result(), tmp_path, set()) == 0
    assert capsys.readouterr().out == f"{(tmp_path / 'report.md').resolve()}\n"


@pytest.mark.parametrize("name", ("report.md", "ledger.md"))
@pytest.mark.parametrize("contents", (None, " \n"))
def test_success_requires_both_files_with_content(tmp_path, capsys, name, contents):
    other = "report.md" if name == "ledger.md" else "ledger.md"
    (tmp_path / other).write_text("findings")
    if contents is not None:
        (tmp_path / name).write_text(contents)
    assert finish(result(), tmp_path, set()) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and name in captured.err


def test_spend_limit(tmp_path, capsys):
    assert finish(result("error_max_budget_usd", True), tmp_path, set()) == 3
    captured = capsys.readouterr()
    assert captured.out == "" and "spend limit" in captured.err


def test_error_result_and_missing_result(tmp_path, capsys):
    assert finish(result("error_during_execution", True), tmp_path, set()) == 1
    assert finish(None, tmp_path, set()) == 1
    assert capsys.readouterr().out == ""


def test_budget_stop_audits_partial_results(tmp_path, capsys):
    report = tmp_path / "report.md"
    report.write_text("Partial https://unknown.example/result")
    ledger = tmp_path / "ledger.md"
    ledger.write_text("Search unfinished")
    assert finish(result("error_max_budget_usd", True), tmp_path, set()) == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert f"partial report: {report}" in captured.err
    assert f"partial ledger: {ledger}" in captured.err
    assert "warning: unverified citation https://unknown.example/result" in captured.err
    assert AUDIT_SECTION in report.read_text()


def test_simultaneous_default_runs_reserve_distinct_paths(tmp_path):
    start = Barrier(2)

    def run():
        start.wait(timeout=5)
        with reserve_output_dir(Settings("same question", tmp_path / "same-second", unique_out_dir=True)) as path:
            start.wait(timeout=5)
            return path

    with ThreadPoolExecutor(2) as executor:
        assert len(set(executor.map(lambda _: run(), range(2)))) == 2


def test_interruption_releases_explicit_directory_and_preserves_files(tmp_path):
    destination = settings(tmp_path)
    notes = tmp_path / "notes.md"
    notes.write_text("unrelated")
    with pytest.raises(KeyboardInterrupt):
        with reserve_output_dir(destination) as path:
            with pytest.raises(ValueError, match="reserved"):
                with reserve_output_dir(destination):
                    pytest.fail("concurrent run entered the reserved directory")
            (path / "report.md").write_text("partial")
            raise KeyboardInterrupt
    assert notes.read_text() == "unrelated"
    assert (tmp_path / "report.md").read_text() == "partial"
    with pytest.raises(ValueError, match="already exists"):
        with reserve_output_dir(destination):
            pytest.fail("existing report was overwritten")
    assert not (tmp_path / ".creative-investigator.lock").exists()
