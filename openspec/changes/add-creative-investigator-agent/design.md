# Design

## Context

See proposal.md for why. The method itself is in `creative-investigator.system-prompt.md`, which stays unchanged. The agent ships inside the plugin folder (`plugins/creative-investigator/agent/`), because both hosts copy only the plugin folder into their caches; the plugin change depends on that location.

## Goals / Non-Goals

**Goals:**
- One command that runs the prompt's method end to end and leaves files a host can read.
- The grounding rule enforced by tool access and checked after the run, not only asked for in the prompt.

**Non-Goals:**
- Resuming or continuing an earlier investigation.
- Scoring novelty with embeddings, as Lluminate does. The prompt's three separate ratings stay with the model.
- Sources other than the open web, such as paper search connectors. A later change can add them as more subagent tools.

## Decisions

**Claude Agent SDK, Python, run with `uv`.** The SDK supplies the agent loop, subagents, web tools and spend limits. Python needs no build step, so the plugin can carry the source, and `uv run --project` installs dependencies on first use. TypeScript would need a bundle or an install step inside the host's plugin cache.

**Grounding by tool access.** The orchestrator can use `Agent`, `Read`, `Write` and the concepts tool. `deep-search` gets `WebSearch` and `WebFetch` only. A subagent can only receive tools the session has, so the web tools stay in the session's `tools` list, and a `PreToolUse` hook refuses them when the call comes from the main thread (no `agent_id`). The first live run showed the other way round fails: with the web tools left out of the session, `deep-search` resolved to zero tools. The orchestrator can still write facts from memory, so the URL check after the run catches the most checkable form of that: a citation no subagent supplied. Unsourced claims without a URL are left to the prompt. The alternative, a second model that judges each sentence against the transcript, costs a full extra pass per run.

**Probes as subagents, not a custom search tool.** A subagent can run several searches and read pages before it reports, which is the "deep search" the user asked for, and only its final report enters the orchestrator's context. A custom tool that wraps a single search call would push raw results into that context.

**Random concepts as an in-process tool.** `@tool` with `create_sdk_mcp_server` reads a bundled `concepts.txt` of a few hundred entries. It needs no network and is reproducible with `--seed`. The prompt also lets the agent ask `deep-search` which fields share a mechanism. Together these replace the model's own, near and repetitive, guesses (Mehrotra et al.'s "associative rut").

**Prompt variant as a package file.** `prompts/orchestrator.md` is the original prompt with six changes: real tool names (`deep-search`, `random_concepts`), a whole round sent in one message and awaited, the ledger and report as files, no search tool of its own, a note that cited URLs are checked, and rounds and mode read from the user turn. `prompts/deep-search.md` is new. The user turn carries the question, round count and mode, so the system prompt stays the same across runs.

**Limits.** `max_budget_usd` from `--budget-usd`; `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS=6`, since a round has four to six probes; `Agent(fork)` denied and built-in agents turned off, so every delegation goes to `deep-search`. Subagents cannot nest because `deep-search` has no `Agent` tool. `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` makes the orchestrator wait for each probe: in the second live run, probes ran in the background and the turn ended with the ledger at "results pending" and no report.

**Recording sourced URLs.** A `PostToolUse` hook on `WebSearch` and `WebFetch` collects every URL in their inputs and results. Tool hooks fire inside subagents too, so this records what the web actually returned, independent of how subagent reports travel back through the message stream.

**Isolation.** No filesystem setting sources and a plain-string system prompt, so neither the user's `CLAUDE.md` and skills nor Claude Code's default prompt reach the run. `cwd` is the output directory, so `Read` and `Write` stay inside it.

**Own key variable.** The agent reads `CREATIVE_INVESTIGATOR_API_KEY` and adds it to the SDK's `env` as `ANTHROPIC_API_KEY`, so it reaches only the bundled CLI the SDK starts. A shell-profile `ANTHROPIC_API_KEY` would also reach Claude Code and switch it from the user's subscription to API billing. `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` are still accepted when already set.

**Permissions.** The run is headless, so tools it uses are pre-approved through `allowed_tools`, and the permission mode leaves no prompts waiting on a person.

## Risks / Trade-offs

- [The orchestrator answers from memory without citing anything] → The prompt forbids it, the URL check catches cited cases, and the report must separate sourced findings from labelled inference. Uncited claims can still slip through.
- [Waiting for each probe makes rounds slower than background runs would] → Accepted; probes in one message still run in parallel, and correctness needs every report before synthesis.
- [Runs take many minutes and the host command may time out] → The investigator writes files as it goes and prints only the report path at the end. The plugin's skill runs it in the background.
- [Cost] → 10 USD default limit and the depth and concurrency caps.
