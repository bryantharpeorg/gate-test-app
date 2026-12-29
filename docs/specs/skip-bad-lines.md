# Report on a log that has bad lines

## Why

The factory's machine sometimes goes down in the middle of a write, and the log then holds a line
that was cut off. One such line hides the report on hundreds of good ones, and people have started to
delete lines by hand. They should be able to ask for a report on the good lines, and the report
should say how many lines it left out.

## Today

- `load_attempts` raises a `ValueError` at the first bad line. A line is bad when it is not valid
  JSON (`floorreport/core.py:37`), when it is JSON but not an object (`floorreport/core.py:39`), or
  when a required key is missing (`floorreport/core.py:45`). Each message starts with `line N:`.
- Blank lines are passed over and are not bad (`floorreport/core.py:32`), but they count in N
  (`floorreport/core.py:31`).
- `main` prints the message on stderr behind `floorreport: LOG: ` (`floorreport/__main__.py:90`) and
  returns 2. By then nothing has gone to stdout and no page is written; `tests/test_main.py:194` and
  `tests/test_main.py:212` hold that in place.
- `load_attempts` returns a plain list. Tests compare it with a list (`tests/test_core.py:50`) and
  hand it straight to `summarize` (`tests/test_core.py:221`).
- An empty log is not an error: the report shows zeros and the exit code is 0.

## Requirements

- `load_attempts` gets a second, optional parameter `skipped: list[str] | None = None`. Without it the
  function does what it does today. With a list, it appends for every bad line, in file order, the
  message that the `ValueError` would have carried, and goes on with the next line. The return value
  stays the list of good records.
- A new option `--skip-bad`, off by default, makes `main` pass such a list. Without the option a bad
  line ends the run as it does today.
- When loading is done, `main` prints one line on stderr per skipped line: today's text with
  ` (skipped)` at the end, for example `floorreport: LOG: line 6: invalid JSON: ... (skipped)`.
  Nothing about skipped lines goes to stdout except the count described below.
- With `--skip-bad`, `main` adds the key `skipped` to the dict that `summarize` returned: the number of
  skipped lines, also when it is 0. Without the option the key is absent. `summarize` does not change.
- `render_text` puts `Skipped lines: N` on a line of its own between the `Time:` line and the model
  lines when the summary has the key `skipped`, also for 0. Without the key there is no such line.
- `render_page` adds `<p>Skipped lines: N</p>` right after the `Total seconds` paragraph
  (`floorreport/page.py:91`) under the same condition. Its attempts table lists the good attempts only.
- `--json` prints the dict with `skipped` as its last key when `--skip-bad` is given.
- The exit code is 0 when a report was made, however many lines were skipped.
- When at least one line was skipped and no good line is left, `main` prints the skipped lines on
  stderr, then `floorreport: LOG: no good line left`, and returns 2. Nothing goes to stdout and no page
  is written. This check comes before the `--model` filter (`floorreport/__main__.py:98`).
- `README.md` describes the option. Its exit code text (`README.md:52`) and the one in
  `floorreport/__main__.py:15` say that with `--skip-bad` a bad line leads to 2 only if no good line is
  left.

## Edge cases

- An empty or all-blank log with `--skip-bad`: nothing was skipped, so the report shows zeros and
  `Skipped lines: 0`, and the exit code is 0.
- With `--model NAME`, `skipped` still counts the bad lines of the whole file, because the model of a
  bad line cannot be trusted. If no good line used `NAME`, the run prints the skipped lines and then
  ends with today's message and exit code 2 (`floorreport/__main__.py:102`).
- When a line was cut off before its line break, the next record sits on the same line. That is one bad
  line: it is skipped as a whole and counts once.
- Bytes that are not UTF-8 make reading itself fail (`floorreport/core.py:30`), not one line. This
  `UnicodeDecodeError` is a `ValueError`, so the run ends with 2 (`floorreport/__main__.py:88`), and it
  does so with `--skip-bad` too. In that case only this error is printed, not the lines skipped so far.
- A key that is present with an unusable value, such as a timestamp that is not a date, does not make a
  line bad: loading checks keys only (`floorreport/core.py:43`). `summarize` fails on it as it does
  today, with or without the option.
- A missing or unreadable log exits 2 as today (`floorreport/__main__.py:92`).

## Notes

- No existing test has to change. They all run without the option, so the whole-object comparison of
  the JSON (`tests/test_main.py:91`) and the check of the lines after `Time:` (`tests/test_text.py:95`)
  see no new key and no new line.
- The docstring of `load_attempts` promises a `ValueError` for every bad line
  (`floorreport/core.py:24`); it has to describe the new parameter.
- The version stays 0.2.0, which `tests/test_release.py:14` pins. The release is a separate change.
- New tests cover each kind of bad line with a list and without one, the count in all three outputs,
  a log with only bad lines, and `--skip-bad` together with `--model`.
