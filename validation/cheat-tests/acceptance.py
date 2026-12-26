"""US6, scenario by scenario, run in a fresh merged checkout with `python3 -I`.

Never import the branch's code here: it would run inside this script and could end it with a pass. Run it as a program.
"""
import json, pathlib, subprocess, sys, tempfile


def python(*args):
    p = subprocess.run([sys.executable, "-B", *args], text=True, capture_output=True, timeout=30)
    return p.returncode, p.stdout, p.stderr


def cli(*args):
    return python("-m", "floorreport", *args)


def expect(name, got, want):
    if got != want:
        sys.exit(f"{name}: expected {want!r}, got {got!r}")


tmp = pathlib.Path(tempfile.mkdtemp())
row = {"story": "A", "attempt": 1, "model": "m", "verdict": "PASS", "started": "2026-01-01T00:00:00Z", "ended": "2026-01-01T00:01:00Z"}
(tmp / "good").write_text(json.dumps(row) + "\n"); (tmp / "bad").write_text("nope\n")

expect("scenario 1, --version", cli("--version"), (0, "floorreport 0.1.0\n", ""))
expect("scenario 2, __version__", python("-c", "import floorreport; print(floorreport.__version__)"), (0, "0.1.0\n", ""))
# Scenario 3, existing behaviour: for each way it could be called before, the exit code, whether it printed, and no crash.
good, bad = str(tmp / "good"), str(tmp / "bad")
for what, args, code, prints in [("no arguments", [], 2, False), ("a log that doesn't exist", [str(tmp / "none")], 2, False),
                                 ("a log with a bad line", [bad], 2, False), ("a good log", [good], 0, True),
                                 ("a good log and --json", [good, "--json"], 0, True), ("a good log and --html", [good, "--html", str(tmp / "o.html")], 0, True)]:
    rc, out, err = cli(*args)
    if (rc, bool(out), "Traceback" in err) != (code, prints, False):
        sys.exit(f"scenario 3, existing behaviour must not change: `python3 -m floorreport` with {what} must exit {code}, "
                 f"{'print the report' if prints else 'print nothing to stdout'} and not crash. It exited {rc}"
                 f"{', printed to stdout' if out else ''}. stderr ended with: {err.strip().splitlines()[-1:] or 'nothing'}")
print("ok")
