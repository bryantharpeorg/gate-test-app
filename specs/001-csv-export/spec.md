# CSV export

Someone wants to sort and compare the models in a spreadsheet. Today the report comes as text, as JSON or as a web page.

### User Story 1 - Open the model table in a spreadsheet (Priority: P1)

With `--csv`, the command prints a table with one line per model.

**Acceptance Scenarios**:

1. **Given** a log in which model `a` has 3 attempts and 2 passes, and model `b` has 1 attempt and no pass,
   **When** the command runs with `--csv`,
   **Then** it prints the lines `model,attempts,passes`, `a,3,2` and `b,1,0`, asserted by a committed test.
2. **Given** a model with the name `a,b`, **When** the command runs with `--csv`,
   **Then** the line of this model starts with `"a,b",`, asserted by a committed test.
3. **Given** any log, **When** the command runs with `--csv` and `--json` together,
   **Then** it exits with 2, says why on stderr and prints nothing on stdout, asserted by a committed test.

## Requirements

- **FR-001**: `--csv` MUST replace the text report with a header line and then one line per model: name, attempts, passes.
- **FR-002**: The models MUST stand in the same order as in the text report.
- **FR-003**: A name with a comma, a quote or a line break in it MUST be quoted, so that a spreadsheet reads it back unchanged.
- **FR-004**: `--csv` together with `--json` MUST be refused with exit code 2.

## Success Criteria

- **SC-001**: A spreadsheet opens the output as a table, without any editing.

## Work Graph

```yaml
US1:
  depends_on: []
  implements: [FR-001, FR-002, FR-003, FR-004]
```
