# Spec Delta

## Purpose

Lets a user of the Claude desktop app or the Codex app start a creative investigation from a conversation and receive the agent's sourced report there.

## ADDED Requirements

### Requirement: Installs in both hosts from one folder
The plugin SHALL install from this repository in Claude and in Codex, using one plugin folder that holds the skill and the agent, and SHALL be listed in the repository's marketplace file, which both hosts read.

#### Scenario: Claude validation
- **WHEN** `claude plugin validate` runs on the plugin folder with `--strict`
- **THEN** it reports that validation passed

#### Scenario: Codex marketplace
- **WHEN** the repository is added as a Codex marketplace
- **THEN** the plugin appears in that marketplace and, once installed, its `investigate` skill is available

#### Scenario: Agent ships with the plugin
- **WHEN** a host copies the plugin folder into its cache
- **THEN** the agent package is inside the copied folder, at the same place relative to the skill

### Requirement: Skill triggers on investigation requests
The `investigate` skill SHALL be described so the host offers it when a user asks for a creative, non-obvious or cross-domain investigation of a question, and SHALL be callable by name.

#### Scenario: Explicit call
- **WHEN** the user calls the skill by name with a question
- **THEN** the skill starts an investigation of that question

### Requirement: Missing setup is reported
When `uv` is not installed or no Anthropic credential is set, the skill SHALL tell the user what is missing and how to set it up, with no investigation run and nothing billed. It SHALL NOT ask for the key's value in the conversation.

#### Scenario: Key not set
- **WHEN** no Anthropic credential is set in the environment the host's commands run in
- **THEN** the skill tells the user to set `CREATIVE_INVESTIGATOR_API_KEY` in that environment and does not suggest `ANTHROPIC_API_KEY` in a shell profile, no model call is made by the agent, and the user is not asked to paste the key

### Requirement: Runs the agent without blocking on a short timeout
The skill SHALL start the agent as a background or long-running command, and SHALL wait for it to finish before reading the report.

#### Scenario: Long run
- **WHEN** a run takes longer than the host's default command timeout
- **THEN** the run still completes and the skill reads the report after the command exits

#### Scenario: Codex sandbox blocks the network
- **WHEN** the command fails because the host's sandbox blocks network access
- **THEN** the skill asks the user to approve network access for the command, rather than retrying in the sandbox or answering without the agent

### Requirement: Report returned as written
The skill SHALL give the user the agent's report without adding facts of its own, including any `Unverified citations` section, and SHALL tell the user where the report and ledger files are.

#### Scenario: Successful run
- **WHEN** the agent exits with status 0
- **THEN** the user sees the report's content and the paths of `report.md` and `ledger.md`

### Requirement: No substitute answer on failure
When the run fails, the skill SHALL report the failure and the agent's error output, and SHALL NOT answer the question from the host model's own knowledge or its own search.

#### Scenario: Run fails
- **WHEN** the agent exits with a non-zero status
- **THEN** the user sees that the investigation failed and why, and no answer to the question is given
