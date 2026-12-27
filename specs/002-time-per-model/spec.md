# Time per model

The report shows how long all attempts took together. It doesn't show which model used that time.

### User Story 1 - See each model's time in the text report (Priority: P1)

The line of each model also says how long that model worked.

**Acceptance Scenarios**:

1. **Given** a log in which model `a` has 4 attempts and 2 passes and worked for 185 seconds,
   **When** the text report is printed,
   **Then** the line of this model ends with `a: 4 attempts, 2 passes, 3m 05s`, asserted by a committed test.
2. **Given** a log with two models, **When** it is summarized,
   **Then** the seconds of the two models add up to the total seconds, asserted by a committed test.

### User Story 2 - See it in the HTML report too (Priority: P2)

The table of models gets one more column.

**Acceptance Scenarios**:

1. **Given** a log in which model `a` worked for 185 seconds, **When** the HTML report is written,
   **Then** the table of models has a column `Seconds`, with `185` in the row of model `a`, asserted by a committed test.

## Requirements

- **FR-001**: The summary MUST give the `seconds` of each model: the time from start to end, added up over its attempts.
- **FR-002**: The line of each model in the text report MUST end with this time, written like the total in the line `Time:`.
- **FR-003**: The seconds of all models MUST add up to the total seconds of the report.
- **FR-004**: The HTML report MUST show the seconds of each model in the table of models.

## Success Criteria

- **SC-001**: One look at the report tells which model used the most time.

## Work Graph

```yaml
US1:
  depends_on: []
  implements: [FR-001, FR-002, FR-003]
US2:
  depends_on: []
  depends_on_merged: [US1]
  implements: [FR-004]
```
