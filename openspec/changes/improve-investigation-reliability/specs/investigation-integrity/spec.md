## ADDED Requirements

### Requirement: Evidence for citations

The agent SHALL distinguish returned, traceable search findings from requested URLs and SHALL flag unmatched report citations, including in a partial report presented to the user.

#### Scenario: Search yields no evidence

- **WHEN** a query contains a URL and the search returns no result for it
- **THEN** citing that URL in the report produces an unverified-citation warning unless another returned finding supplies traceable evidence for it

#### Scenario: Subagent supplies a supported finding

- **WHEN** a search subagent returns a finding tied to a successful result or retrieval
- **THEN** the ledger associates the finding with its source and available passage or snippet, and distinguishes a transfer inference from the source claim

### Requirement: Run-owned deliverables

A successful investigation SHALL produce a fresh, nonblank report and ledger in its reserved output directory.

#### Scenario: Competing runs

- **WHEN** two runs start with the same generated directory name
- **THEN** each receives a distinct directory and its own report and ledger

#### Scenario: Missing deliverable

- **WHEN** the SDK declares success and either deliverable is absent or blank
- **THEN** the CLI exits with status 1, explains the missing deliverable on stderr and leaves stdout empty

### Requirement: Finite positive spending limit

The CLI SHALL accept only finite positive spending limits.

#### Scenario: Non-finite budget

- **WHEN** a user supplies NaN, infinity or a value that overflows to infinity
- **THEN** the CLI exits with usage status 2 before initiating an investigation
