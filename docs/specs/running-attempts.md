# Show running attempts in the report

## Why

The factory is about to write the line of an attempt when the attempt starts, not when it ends.
Until the attempt is over, `ended` and `verdict` are `null` in that line; then the factory replaces
the line with the finished one. People look at the report in the middle of a shift and want to see,
in the terminal and on the page, that work is still going on. The nightly job also needs a way to
tell a quiet floor from a busy one without reading the report.

## Today

- A line must have the six keys of `REQUIRED_KEYS` (`floorreport/core.py:9`). Only the presence of
  a key is checked, not its value (`floorreport/core.py:43`), so a line with `"ended": null` loads.
- `summarize` then parses `ended` of every attempt (`floorreport/core.py:74`) and raises a
  `ValueError` on `null`. `main` catches it the way it does for a bad line
  (`floorreport/__main__.py:88`), so the user gets a message on stderr and exit code 2.
- `main` drops the attempts of all other models after it has made the summary
  (`floorreport/__main__.py:98`), so even with `--model NAME` a running line of another model gets
  in the way.
- The text report is six fixed lines (`floorreport/text.py:39`) and then one line per model, sorted
  by name (`floorreport/text.py:47`).
- `--json` prints the dict from `summarize` as it is (`floorreport/__main__.py:110`). The page gets
  that dict and the list of attempts (`floorreport/__main__.py:116`); a `null` in an attempt becomes
  an empty cell (`floorreport/page.py:21`).
- `main` itself returns 0 or 2, nothing else (`floorreport/__main__.py:72`).

## Requirements

- An attempt is *running* when its `ended` is `null`. `load_attempts` accepts such a line only if
  its `verdict` is `null` too. Otherwise it raises `ValueError` with the message
  `line N: ended is null but verdict is not`, which `main` handles like any other bad line.
- `summarize` returns one more key, `running`, placed last: the number of running attempts, an
  `int`, 0 for an empty list.
- Apart from `seconds`, the summary treats a running attempt like a finished one that did not pass:
  it counts in `stories` and `attempts`, in both rates, and in the `attempts` of its model.
- `seconds` takes in a running attempt with the time that is known for it.
- `render_text` puts `Running: N` on a line of its own between the `Time:` line and the model lines.
  The line is always there, as `Running: 0` on a quiet floor, so that the report has the same shape
  every time.
- `render_page` shows `<p>Running: N</p>` right after the `Total seconds` paragraph
  (`floorreport/page.py:91`) when `running` is above 0, and no such paragraph when it is 0. In the
  attempts table the Ended cell of a running attempt holds the word `running`; its Verdict cell and
  its `data-verdict` attribute stay empty.
- `--json` prints `running` with the other keys, also when it is 0.
- A new option `--fail-running` makes `main` return 3 when `running` is above 0. The report is
  printed and the page written first, the same as without the option. Without the option, running
  attempts do not change the exit code.
- With `--model NAME`, `running` and `--fail-running` are about the attempts of that model alone.
- `README.md` and the docstrings in `floorreport/__main__.py` describe the option, the meaning of
  `null` in `ended`, and the new exit code (today's list is at `README.md:52`).

## Edge cases

- A line without the key `ended` is still a bad line (`tests/test_core.py:93`). Only an explicit
  `null` means running.
- A line with an `ended` time and a `null` verdict loads today and counts as not passed. That stays.
- A second attempt that is still running leaves the rework rate where it was; it gets its weight
  there once it has ended.
- A story whose only attempt is running lowers the first-pass rate until that attempt passes. This
  is accepted: the rate is a share of all stories (`floorreport/core.py:60`).
- `--model NAME` for a model that has only running attempts gives a normal report. The "no attempts
  by model" exit is for an empty selection only (`floorreport/__main__.py:99`).
- A missing log, a bad line or an unknown model still exits 2 with `--fail-running`, and `--version`
  still exits 0 before the log is read (`floorreport/__main__.py:75`).
- If the running line and the finished line of one attempt are both in the log, both count. The
  tool does not merge lines today either (`floorreport/core.py:89`).
- An `ended` that is neither `null` nor a timestamp is out of scope and fails the way it does today.

## Notes

- `tests/test_main.py:91` compares the whole JSON object, so its expected dict gains `"running": 0`.
  It is the only existing test that has to change.
- `tests/test_text.py:36` and `tests/test_page.py:106` build summaries without `running`. Both
  renderers therefore read the key with a default of 0.
- The version stays 0.2.0, which `tests/test_release.py:14` pins. The release is a separate change.
- New tests cover loading, every key of the summary, the three outputs, and `--fail-running` with
  and without a running attempt.
