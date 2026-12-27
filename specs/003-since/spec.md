# Only recent attempts

A log grows for months. The report should also be able to show recent work only.

### User Story 1 - Report since a date (Priority: P1)

With `--since DATE`, the command reports on recent attempts and leaves out older ones.

**Acceptance Scenarios**:

1. **Given** a log with one attempt at noon on 24 December 2026 and one at noon on 26 December 2026, each a minute long,
   **When** the command runs with `--since 2026-12-25`,
   **Then** the report says `Attempts: 1`, asserted by a committed test.
2. **Given** the same log, **When** the command runs with `--since 2026-12-26`,
   **Then** the report says `Attempts: 1`, because the day itself counts, asserted by a committed test.

### User Story 2 - Get a clear answer to a wrong date (Priority: P2)

A date that can't be used gives a message, not an empty report.

**Acceptance Scenarios**:

1. **Given** any log, **When** the command runs with `--since yesterday`,
   **Then** it exits with 2, names `yesterday` on stderr and prints nothing on stdout, asserted by a committed test.
2. **Given** a log without any attempt since 1 January 2027, **When** the command runs with `--since 2027-01-01`,
   **Then** it exits with 2, names `2027-01-01` on stderr and prints nothing on stdout, asserted by a committed test.

## Requirements

- **FR-001**: `--since DATE` MUST limit every form of the report to recent attempts, also together with `--model`.
- **FR-002**: One moment of each attempt MUST decide whether it is recent.
  [NEEDS CLARIFICATION: An attempt ran past midnight into the 25th. Does `--since 2026-12-25` show it (its end counts) or not (its start)?]
- **FR-003**: DATE MUST be a day written like `2026-12-25`. It begins at 00:00 UTC.
- **FR-004**: A DATE that isn't a day written like `2026-12-25` MUST be refused with exit code 2.
- **FR-005**: If no attempt is recent, the command MUST exit with 2 and write no report.

## Success Criteria

- **SC-001**: Nobody has to cut a log file to see how the last week went.

## Work Graph

```yaml
US1:
  depends_on: []
  implements: [FR-001, FR-002, FR-003]
US2:
  depends_on: []
  depends_on_merged: [US1]
  implements: [FR-004, FR-005]
```
