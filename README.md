# floorreport

Reads a software factory's attempt log (JSON Lines) and reports how the factory is doing.
Python 3.11+, standard library only. Run tests with `python3 -m unittest discover -s tests -t .`

## Usage

```sh
python3 -m floorreport LOG [--html OUT] [--json] [--model NAME]
python3 -m floorreport --version
```

`LOG` is a path to an attempt log file in JSON Lines format, one JSON object
per line with the keys `story`, `attempt`, `model`, `verdict`, `started`, and
`ended` (UTC timestamps like `2026-12-26T14:00:00Z`), plus an optional
`reason`.

The command prints a plain text report to stdout:

```
Stories: 3
Landed: 3
Attempts: 5
First-pass rate: 33%
Rework rate: 60%
Time: 3m 05s
  dev-agent: 5 attempts, 3 passes
```

With `--html OUT`, it also writes a self-contained HTML report page to
`OUT`, encoded as UTF-8. With `--json`, it prints the summary dict as one
JSON object followed by a newline (instead of the text report); `--json`
can be combined with `--html OUT`.

Example:

```sh
python3 -m floorreport attempts.jsonl
python3 -m floorreport attempts.jsonl --html report.html
python3 -m floorreport attempts.jsonl --json
python3 -m floorreport attempts.jsonl --json --html report.html
python3 -m floorreport attempts.jsonl --model dev-agent
```

With `--model NAME`, it reports only on the attempts made by that model.
If no attempt in the log used `NAME`, it prints nothing to stdout, exits `2`,
and names the model on stderr (no page is written).

`--version` prints `floorreport 0.2.0` to stdout and exits `0`,
without needing a log file.

Exit codes: `0` on success; `2` when the log file is missing or contains a
bad line (a message is printed to stderr and no report is written).
Run with `--version` to print the version.
