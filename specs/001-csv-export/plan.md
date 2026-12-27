# Plan: CSV export

The numbers are there already: `floorreport/core.py:82-87` counts the attempts and passes of each model. Nothing changes there.

- A new file, `floorreport/table.py`, turns the summary into CSV with Python's own `csv` module, which also does the quoting.
  Each line ends with a plain `\n`.
- The text report sorts the models by name in `floorreport/text.py:74`. The table uses the same order.
- The new flag stands beside `--json` in `floorreport/__main__.py:62-67`, and its output beside the other two forms in
  `floorreport/__main__.py:109-112`.
- `--csv` with `--json` is refused before the log is read, in the way a call without a log is refused in `floorreport/__main__.py:78-85`.
- `--html` still writes its page when `--csv` is used, as it does with `--json` today.
