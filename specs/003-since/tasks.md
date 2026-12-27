# Tasks: only recent attempts

## Phase 1: User Story 1

- [ ] T001 [US1] Pick the recent attempts (US1-S1, US1-S2, FR-002, FR-003) in `floorreport/core.py`
- [ ] T002 [US1] Add `--since` and use it for every form of the report (US1-S1, FR-001) in `floorreport/__main__.py`
- [ ] T003 [US1] Assert which attempts are picked (US1-S1, US1-S2, FR-002) in `tests/test_core.py`
- [ ] T004 [US1] Assert the report, alone and with `--model` (US1-S1, US1-S2, FR-001) in `tests/test_main.py`
- [ ] T005 [US1] Describe `--since` (FR-001, FR-003) in `README.md`

## Phase 2: User Story 2

- [ ] T006 [US2] Refuse a wrong date and an empty choice (US2-S1, US2-S2, FR-004, FR-005) in `floorreport/__main__.py`
- [ ] T007 [US2] Assert both messages and exit codes (US2-S1, US2-S2) in `tests/test_main.py`
- [ ] T008 [US2] Describe the messages (FR-004, FR-005) in `README.md`
