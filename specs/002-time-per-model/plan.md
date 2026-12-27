# Plan: time per model

## Story 1

- `floorreport/core.py:71-75` adds up the total seconds, one attempt after the other. `floorreport/core.py:82-87` counts attempts and
  passes for each model. The seconds of a model are added up there, from the same whole seconds per attempt.
- `floorreport/text.py:11` — `_format_time` already writes a time as `3m 05s`. The line of a model is put together in
  `floorreport/text.py:49-53`.
- `--json` prints the whole summary (`floorreport/__main__.py:110`), so it shows the new number without any change.
- Three tests compare the numbers of a model as a whole and need the new one: `tests/test_core.py:169-172`, `tests/test_core.py:229-232`
  and `tests/test_main.py:98-100`. The tests of the text report compare whole lines, as in `tests/test_text.py:95-99`.

## Story 2

- `floorreport/page.py:54` — `_model_rows` writes the rows, and `floorreport/page.py:99` the header. The page gives its total in plain
  seconds today (`floorreport/page.py:91`), so the new column does too.
