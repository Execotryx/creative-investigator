# Proposal

## Why

The `creative-investigator` agent (change `add-creative-investigator-agent`) runs from a terminal. People working in the Claude desktop app or the Codex app should be able to start it from a conversation and get its report back there, from one package that installs in both.

## What Changes

- One plugin folder, `plugins/creative-investigator/`, with a manifest for each host: `.claude-plugin/plugin.json` for Claude and `.codex-plugin/plugin.json` for Codex.
- One skill, `investigate`, written once for both hosts. It runs the agent as a shell command in the background, waits for it, and gives the user the report as the agent wrote it.
- One marketplace file at the repository root, `.claude-plugin/marketplace.json`, which both hosts read, so either app can install the plugin from this repository.
- The skill never answers the question itself and never falls back to its own search, so the host's model cannot replace the agent's sourced report with an unsourced one.

## Capabilities

### New Capabilities

- `investigation-plugin`: starting a creative investigation from inside the Claude or Codex app and returning its report, including how the plugin installs, how it reports missing setup, and how it handles failures.

### Modified Capabilities

None.

## Impact

- New files under `plugins/creative-investigator/` (manifests, skill, `.gitignore`) and `.claude-plugin/marketplace.json`.
- Depends on the agent package at `plugins/creative-investigator/agent/` from `add-creative-investigator-agent`.
- Needs `uv` and an Anthropic API key in `CREATIVE_INVESTIGATOR_API_KEY` on the user's machine. In Codex the run needs network access, which the user may have to approve.
