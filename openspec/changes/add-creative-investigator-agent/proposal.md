# Proposal

## Why

`creative-investigator.system-prompt.md` describes an agent that answers a question by sending search agents out on deliberately unusual probes and building its answer only from what they bring back. Nothing runs it yet. Writing it as a program also lets code enforce part of the grounding rule, which a prompt alone can only ask for.

## What Changes

- A Python command-line agent, `creative-investigator`, built on the Claude Agent SDK. It takes a question and writes a ledger and a final report to an output directory.
- The orchestrating model has no web access of its own. Every fact has to come from a `deep-search` subagent that has only web search and web fetch.
- A built-in tool returns random concepts from a bundled list, so the agent's remote associations do not come only from its own head.
- After the run, the program checks the report's links against the links the subagents returned and flags any that no subagent supplied.
- Limits on spend, subagent nesting and concurrency, set by flags.
- A second copy of the system prompt, adapted to the real tool names and the file-based ledger. The original prompt file is not changed.

## Capabilities

### New Capabilities

- `creative-investigation`: running one investigation from a question to a sourced report: the inputs it accepts, the outputs it writes, how facts must reach the report, and the limits a run stays within.

### Modified Capabilities

None.

## Impact

- New code under `plugins/creative-investigator/agent/` (Python package, tests, prompts, concept list).
- New dependency: `claude-agent-sdk`, managed with `uv`.
- Runs bill the Anthropic API account whose key is in the environment. One run makes 10–20 subagent calls.
