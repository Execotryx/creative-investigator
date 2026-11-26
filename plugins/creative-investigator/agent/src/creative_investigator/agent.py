"""One investigation: options, the run loop, and the citation check."""

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
    ResultMessage,
    ToolUseBlock,
)

from .concepts import concepts_server

PROMPTS = Path(__file__).parent / "prompts"
WEB_TOOLS = ["WebSearch", "WebFetch"]
CONCEPTS_TOOL = "mcp__concepts__random_concepts"
ORCHESTRATOR_TOOLS = ["Agent", "Read", "Write"]
# The agent's own key, so a shell-profile ANTHROPIC_API_KEY doesn't also switch Claude Code itself to API billing.
KEY_VAR = "CREATIVE_INVESTIGATOR_API_KEY"
URL_RE = re.compile(r"https?://[^\s<>\"'`)\]}|\\]+")


@dataclass
class Settings:
    question: str
    out_dir: Path
    rounds: int = 3
    mode: str = "balanced"
    budget_usd: float = 10.0
    model: str = "claude-opus-5-5"
    search_model: str = "claude-sonnet-5-5"
    seed: int | None = None


def log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def find_urls(text: str) -> set[str]:
    """URLs in text, without trailing punctuation or slash, so the same link compares equal."""
    return {url.rstrip(".,;:!?*_").rstrip("/") for url in URL_RE.findall(text)}


def build_options(settings: Settings, sourced: set[str]) -> ClaudeAgentOptions:
    """Options for one run. URLs that web tools return, in any subagent, are added to `sourced`."""

    async def block_main_thread(hook_input: dict[str, Any], _tool_use_id: str | None, _context: Any) -> dict:
        # Web tools must stay in the session for subagents to get them, so the orchestrator is refused here instead.
        if hook_input.get("agent_id"):
            return {}
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": "You have no web access. Send a deep-search agent instead.",
            }
        }

    async def record_urls(hook_input: dict[str, Any], _tool_use_id: str | None, _context: Any) -> dict:
        sourced.update(find_urls(json.dumps([hook_input.get("tool_input"), hook_input.get("tool_response")], default=str)))
        return {}

    env = {
        "CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS": "1",
        "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "6",
        # Without this, probes run in the background and the turn can end before any of them report.
        "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
    }
    if os.environ.get(KEY_VAR):
        env["ANTHROPIC_API_KEY"] = os.environ[KEY_VAR]

    web = "|".join(WEB_TOOLS)
    return ClaudeAgentOptions(
        system_prompt=(PROMPTS / "orchestrator.md").read_text(),
        model=settings.model,
        tools=[*ORCHESTRATOR_TOOLS, *WEB_TOOLS],
        allowed_tools=[*ORCHESTRATOR_TOOLS, CONCEPTS_TOOL, *WEB_TOOLS],
        disallowed_tools=["Agent(fork)"],
        permission_mode="dontAsk",
        agents={
            "deep-search": AgentDefinition(
                description="Searches the web deeply for one specific thing and reports findings with source URLs.",
                prompt=(PROMPTS / "deep-search.md").read_text(),
                tools=WEB_TOOLS,
                model=settings.search_model,
            )
        },
        mcp_servers={"concepts": concepts_server(settings.seed)},
        hooks={
            "PreToolUse": [HookMatcher(matcher=web, hooks=[block_main_thread])],
            "PostToolUse": [HookMatcher(matcher=web, hooks=[record_urls])],
        },
        setting_sources=[],
        cwd=settings.out_dir,
        max_budget_usd=settings.budget_usd,
        env=env,
    )


def user_turn(settings: Settings) -> str:
    return (
        f"Question: {settings.question}\n"
        f"Rounds: {settings.rounds}\n"
        f"Mode: {settings.mode}\n"
        "Keep ledger.md and write report.md in the current directory."
    )


def mark_unverified(report: Path, sourced: set[str]) -> list[str]:
    """Append an 'Unverified citations' section for report URLs no web tool returned; return them."""
    unverified = sorted(find_urls(report.read_text()) - sourced)
    if unverified:
        with report.open("a") as f:
            f.write("\n\n## Unverified citations\n\nNo search subagent returned these URLs during the run:\n\n")
            f.writelines(f"- {url}\n" for url in unverified)
    return unverified


def finish(result: ResultMessage | None, out_dir: Path, sourced: set[str]) -> int:
    """Turn the run's result into files, messages and an exit status."""
    if result is None:
        log("error: the run ended without a result")
        return 1
    log(f"cost: ${result.total_cost_usd or 0:.2f}")
    if result.subtype == "error_max_budget_usd":
        log("error: the spend limit was reached; partial files are in " + str(out_dir))
        return 3
    report = out_dir / "report.md"
    if result.is_error or result.subtype != "success":
        log(f"error: the run failed ({result.subtype}): {'; '.join(result.errors or []) or result.result or ''}")
        return 1
    if not report.is_file():
        log("error: the run finished without writing report.md")
        return 1
    for url in mark_unverified(report, sourced):
        log(f"warning: unverified citation {url}")
    print(report.resolve())
    return 0


async def investigate(settings: Settings) -> int:
    settings.out_dir.mkdir(parents=True, exist_ok=True)
    sourced: set[str] = set()
    result = None
    async with ClaudeSDKClient(build_options(settings, sourced)) as client:
        await client.query(user_turn(settings))
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage) and message.parent_tool_use_id is None:
                for block in message.content:
                    if isinstance(block, ToolUseBlock):
                        log(f"> {block.name} {block.input.get('description') or block.input.get('file_path') or ''}")
            elif isinstance(message, ResultMessage):
                result = message
    return finish(result, settings.out_dir, sourced)
