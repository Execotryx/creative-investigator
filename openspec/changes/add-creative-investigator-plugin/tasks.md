# Tasks

## 1. Manifests

- [x] 1.1 Add `plugins/creative-investigator/.claude-plugin/plugin.json` (name, version, description, author) and verify `claude plugin validate ./plugins/creative-investigator --strict` passes
- [x] 1.2 Add `plugins/creative-investigator/.codex-plugin/plugin.json` with the same metadata, `"skills": "./skills"` and `interface` display fields, matching the shape of the Codex plugins installed on this machine

## 2. Skill

- [x] 2.1 Write `skills/investigate/SKILL.md` covering trigger description, command, background run, exit-status handling, report hand-back and failure handling, and verify the name matches its folder, the description is under 1024 characters, and the text uses no host-specific variable

## 3. Marketplace

- [x] 3.1 Add `.claude-plugin/marketplace.json` at the repo root pointing at `./plugins/creative-investigator`, and verify `claude plugin validate . --strict` passes and `codex plugin marketplace add` lists the plugin
- [x] 3.2 Add a `.gitignore` in the plugin folder for `.venv/`, caches and `.DS_Store`, and turn off pytest's cache folder; verify a Codex install from a clean folder is under 1 MB

## 4. Host checks

- [x] 4.1 Claude: load with `--plugin-dir` and a no-run probe; verify it resolves the agent path and builds the expected command
- [x] 4.2 Codex: install from the marketplace and run the same no-run probe in a read-only sandbox; verify it loads the skill from the plugin cache and resolves the cached agent path
- [x] 4.3 Failure path: run the skill in Claude with no Anthropic credential; verify it reports the setup steps, does not ask for the key, and gives no answer
- [ ] 4.4 Full billed run through the skill in each app (desktop UI), verifying the report reaches the conversation and noting whether Codex needed network approval

## 5. Docs

- [x] 5.1 Add install and use instructions for both apps to `AGENTS.md`, including the local-install `.venv` note, and record which host checks remain unverified
