"""One investigation: options, the run loop, and the citation check."""

import os
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import count
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Iterator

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
from .evidence import CitationEvidence, find_urls

PROMPTS = Path(__file__).parent / "prompts"
WEB_TOOLS = ["WebSearch", "WebFetch"]
CONCEPTS_TOOL = "mcp__concepts__random_concepts"
ORCHESTRATOR_TOOLS = ["Agent", "Read", "Write"]
# The agent's own key, so a shell-profile ANTHROPIC_API_KEY doesn't also switch Claude Code itself to API billing.
KEY_VAR = "CREATIVE_INVESTIGATOR_API_KEY"
DELIVERABLES = ("report.md", "ledger.md")
AUDIT_SECTION = (
    "\n\n## Unverified citations\n\n"
    "No search subagent returned these URLs with traceable web evidence during the run:\n\n"
)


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
    unique_out_dir: bool = False


def log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


@contextmanager
def reserve_output_dir(settings: Settings) -> Iterator[Path]:
    base = settings.out_dir
    base.parent.mkdir(parents=True, exist_ok=True)
    suffixes = count() if settings.unique_out_dir else (0,)
    for suffix in suffixes:
        path = base if suffix == 0 else base.with_name(f"{base.name}-{suffix}")
        try:
            path.mkdir(exist_ok=not settings.unique_out_dir)
        except FileExistsError:
            if settings.unique_out_dir:
                continue
            raise
        path = path.resolve()
        lock = path / ".creative-investigator.lock"
        try:
            lock.touch(exist_ok=False)
        except FileExistsError as exc:
            if settings.unique_out_dir:
                continue
            raise ValueError(f"output directory is reserved: {path}. Choose another --out directory.") from exc
        try:
            outputs = (path / filename for filename in DELIVERABLES)
            existing = next((file for file in outputs if file.exists() or file.is_symlink()), None)
            if existing is not None:
                if settings.unique_out_dir:
                    continue
                raise ValueError(f"output already exists: {existing}. Choose another --out directory.")
            yield path
            return
        finally:
            lock.unlink(missing_ok=True)


def build_options(settings: Settings, evidence: CitationEvidence) -> ClaudeAgentOptions:
    """Options for one run, including citation evidence hooks."""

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
            "PostToolUse": [HookMatcher(matcher=f"{web}|Agent|Task", hooks=[evidence.record])],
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
    """Write the citation warning once, using only the body as audit input."""
    original = report.read_text(encoding="utf-8")
    body = original.partition(AUDIT_SECTION)[0]
    unverified = sorted(find_urls(body) - sourced)
    audited = body
    if unverified:
        audited += AUDIT_SECTION + "".join(f"- {url}\n" for url in unverified)
    if audited != original:
        temporary = None
        try:
            with NamedTemporaryFile(dir=report.parent, mode="w", encoding="utf-8", delete=False) as file:
                temporary = Path(file.name)
                file.write(audited)
            temporary.replace(report)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return unverified


def has_content(path: Path) -> bool:
    return path.is_file() and not path.is_symlink() and bool(path.read_text(encoding="utf-8").strip())


def audit_report(report: Path, sourced: set[str]) -> None:
    for url in mark_unverified(report, sourced):
        log(f"warning: unverified citation {url}")


def finish(result: ResultMessage | None, out_dir: Path, sourced: set[str]) -> int:
    """Turn the run's result into files, messages and an exit status."""
    if result is None:
        log("error: the run ended without a result")
        return 1
    log(f"cost: ${result.total_cost_usd or 0:.2f}")
    report, ledger = (out_dir / filename for filename in DELIVERABLES)
    if result.subtype == "error_max_budget_usd":
        log(f"error: the spend limit was reached. Output directory: {out_dir}")
        try:
            if has_content(report):
                audit_report(report, sourced)
                log(f"partial report: {report.resolve()}")
            if has_content(ledger):
                log(f"partial ledger: {ledger.resolve()}")
        except (OSError, UnicodeError) as error:
            log(f"error: could not prepare partial files: {error}")
        return 3
    if result.is_error or result.subtype != "success":
        log(f"error: the run failed ({result.subtype}): {'; '.join(result.errors or []) or result.result or ''}")
        return 1
    for path in (report, ledger):
        if not has_content(path):
            log(f"error: the run finished without a nonblank {path.name}")
            return 1
    audit_report(report, sourced)
    print(report.resolve())
    return 0


async def investigate(settings: Settings) -> int:
    with reserve_output_dir(settings) as out_dir:
        evidence = CitationEvidence()
        result = None
        options = build_options(settings, evidence)
        options.cwd = out_dir
        async with ClaudeSDKClient(options) as client:
            await client.query(user_turn(settings))
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage) and message.parent_tool_use_id is None:
                    for block in message.content:
                        if isinstance(block, ToolUseBlock):
                            log(f"> {block.name} {block.input.get('description') or block.input.get('file_path') or ''}")
                elif isinstance(message, ResultMessage):
                    result = message
        return finish(result, out_dir, evidence.returned_urls())
