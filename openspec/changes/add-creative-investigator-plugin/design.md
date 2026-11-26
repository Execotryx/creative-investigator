# Design

## Context

See proposal.md for why. Claude reads `.claude-plugin/plugin.json`; Codex reads `.codex-plugin/plugin.json`. Both find skills as `skills/<name>/SKILL.md`. Both read a Claude-format `.claude-plugin/marketplace.json`: another plugin on this machine (`tokeneconomizer`) is installed in Codex from exactly that layout. Codex copies the plugin folder into `~/.codex/plugins/cache/` and runs it from there; Claude loads a local-path plugin in place. Anything the skill needs therefore lives inside the plugin folder.

## Goals / Non-Goals

**Goals:**
- One folder and one `SKILL.md` that work unchanged in both hosts.

**Non-Goals:**
- Publishing to Anthropic's or OpenAI's public directories (no README, icon or listing fields).
- Hooks, commands or agents in the plugin. A single skill is enough.
- A bundled MCP server. The user chose a shell command; an MCP wrapper can be added later.

## Decisions

**Shell command, not MCP server.** Both hosts can run a command from a skill. An MCP server would need start, status and result tools, a polling protocol, and a server config in each host's format. The cost of the command approach is the Codex sandbox, which may block network access; the skill asks for approval in that case.

**One marketplace file.** Codex reads `.claude-plugin/marketplace.json`, so a second, Codex-native `.agents/plugins/marketplace.json` would duplicate it. Confirmed by `codex plugin marketplace add` on this repository listing and installing the plugin.

**`.codex-plugin/plugin.json` rather than a portable root `plugin.json`.** It is the layout every Codex plugin installed on this machine uses. It sets `"skills": "./skills"` and the `interface` display fields.

**Skill locates the agent from its own directory.** The agent is at `../../agent` relative to the skill's folder. Claude substitutes `${CLAUDE_PLUGIN_ROOT}` in skill text but Codex has no such variable, so the skill uses its own base directory, which both hosts give the model, and stays host-neutral. Both hosts resolved it correctly in no-run probes.

**`uv run --project`.** `uv` creates and caches the environment on first use, so the skill needs no install step. The plugin has no `bin/` directory, which claude.ai refuses to install.

**Setup errors come from the agent.** The skill does not run its own checks for `uv` or the key. The agent already stops with exit 2 and a message before any model call when the key is missing, and a missing `uv` shows as status 127. The skill maps each status to what to tell the user.

**Output under the user's workspace.** The agent's default output folder is `./investigations/` relative to the working directory, so the files stay where the user is working instead of in the host's plugin cache, which updates replace.

**Skill text overrides host habits.** Both hosts tell their model to handle small tasks itself and to keep going when a tool fails. The skill says plainly that the host model never answers the question and never searches on the agent's behalf.

**Name.** `creative-investigator`, with no "claude" in it, which Claude's validator flags.

## Risks / Trade-offs

- [Codex copies a local plugin folder whole, ignoring `.gitignore`, so a development `.venv` (about 340 MB) ends up in its cache] → Delete `agent/.venv` before installing from a local path; pytest writes no cache folder. Git-based installs contain only committed files, and `.gitignore` keeps the environment out of commits.
- [The host's command timeout ends a long run] → The skill starts the run in the background, or with the longest timeout the host allows.
- [The host model summarizes or rewrites the report] → The skill says to give it as written. The files stay on disk as the record.
- [The API key is set in a shell profile but not in the app's environment] → The agent's exit-2 message says to set it where the app runs commands.
- [An `ANTHROPIC_API_KEY` in the shell profile would also switch Claude Code itself to API billing] → The agent reads its own `CREATIVE_INVESTIGATOR_API_KEY` and passes it to the SDK as `ANTHROPIC_API_KEY` for the run only; the skill never suggests the shell-profile `ANTHROPIC_API_KEY`. Codex keeps variables with `KEY` in the name by default, so it reaches the command.
