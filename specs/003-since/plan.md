# Plan: only recent attempts

## Story 1

- `--model` already limits the report: `floorreport/__main__.py:97-98` picks the attempts, and everything after that sees only these.
  `--since` does the same right behind it. The numbers are then worked out by `floorreport/core.py:52` — `summarize`, which doesn't change.
- A new function `recent` in `floorreport/core.py` picks the attempts. It reads times with `floorreport/core.py:13` — `_parse_timestamp`.
  A time without a time zone counts as UTC, because Python can't compare it with DATE otherwise.

## Story 2

- An empty choice is answered as it is for `--model` in `floorreport/__main__.py:99-106`: a message on stderr and exit code 2.
- A wrong date is refused in the same form, before the log is read.
