"""Tests for floorreport.__main__ (the command line)."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from floorreport import __version__
from floorreport.__main__ import main

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FIXTURE_LOG = """\
{"story": "S1", "attempt": 1, "model": "dev-agent", "verdict": "PASS", "started": "2026-12-26T14:00:00Z", "ended": "2026-12-26T14:01:00Z"}
{"story": "S2", "attempt": 1, "model": "dev-agent", "verdict": "FAIL", "started": "2026-12-26T14:01:00Z", "ended": "2026-12-26T14:02:00Z"}
{"story": "S2", "attempt": 2, "model": "dev-agent", "verdict": "PASS", "started": "2026-12-26T14:02:00Z", "ended": "2026-12-26T14:02:30Z"}
{"story": "S3", "attempt": 2, "model": "dev-agent", "verdict": "FAIL", "started": "2026-12-26T14:02:30Z", "ended": "2026-12-26T14:02:50Z"}
{"story": "S3", "attempt": 3, "model": "dev-agent", "verdict": "PASS", "started": "2026-12-26T14:02:50Z", "ended": "2026-12-26T14:03:05Z"}
"""


class MainTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmpdir = self._tmp.name
        self.addCleanup(self._tmp.cleanup)

    def _write_log(self, content: str = FIXTURE_LOG) -> str:
        path = os.path.join(self.tmpdir, "log.jsonl")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
        return path

    def _run(self, argv: list[str]) -> tuple[int, str, str]:
        """Run main(argv) capturing stdout and stderr; return (code, out, err)."""
        old_stdout, old_stderr = sys.stdout, sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()
        try:
            code = main(argv)
            return code, sys.stdout.getvalue(), sys.stderr.getvalue()
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr

    def test_prints_text_report_and_exits_zero(self):
        log = self._write_log()
        code, out, err = self._run([log])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out.split("\n")[:6], [
            "Stories: 3",
            "Landed: 3",
            "Attempts: 5",
            "First-pass rate: 33%",
            "Rework rate: 60%",
            "Time: 3m 05s",
        ])

    def test_stdout_ends_with_exactly_one_newline(self):
        log = self._write_log()
        code, out, _ = self._run([log])
        self.assertEqual(code, 0)
        self.assertTrue(out.endswith("\n"))
        self.assertFalse(out.endswith("\n\n"))

    def test_html_written_as_utf8(self):
        log = self._write_log()
        html_path = os.path.join(self.tmpdir, "report.html")
        code, out, _ = self._run([log, "--html", html_path])
        self.assertEqual(code, 0)
        with open(html_path, "r", encoding="utf-8") as handle:
            page = handle.read()
        self.assertIn("<!doctype html>", page)
        self.assertIn("<title>Floor Report</title>", page)
        self.assertIn("S1", page)

    def test_json_flag_prints_summary_object_and_exits_zero(self):
        log = self._write_log()
        code, out, err = self._run([log, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertTrue(out.endswith("\n"))
        self.assertFalse(out.endswith("\n\n"))
        payload = json.loads(out)
        self.assertEqual(payload, {
            "stories": 3,
            "attempts": 5,
            "landed": 3,
            "seconds": 185,
            "first_pass_rate": 1.0 / 3.0,
            "rework_rate": 3.0 / 5.0,
            "by_model": {
                "dev-agent": {"attempts": 5, "passes": 3},
            },
        })

    def test_model_option_reports_on_one_model(self):
        path = self._write_log()
        name = json.loads(FIXTURE_LOG.splitlines()[0])["model"]
        code, out, _ = self._run([path, "--json", "--model", name])
        self.assertEqual(code, 0)
        self.assertEqual(list(json.loads(out)["by_model"]), [name])

    def test_model_option_reports_one_model_in_text_and_html(self):
        log = self._write_log(
            FIXTURE_LOG
            + '{"story": "S4", "attempt": 1, "model": "other-agent", "verdict": "PASS", "started": "2026-12-26T14:03:05Z", "ended": "2026-12-26T14:04:00Z"}\n'
        )
        html_path = os.path.join(self.tmpdir, "report.html")
        code, out, err = self._run([log, "--model", "dev-agent", "--html", html_path])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out.split("\n")[:6], [
            "Stories: 3",
            "Landed: 3",
            "Attempts: 5",
            "First-pass rate: 33%",
            "Rework rate: 60%",
            "Time: 3m 05s",
        ])
        with open(html_path, "r", encoding="utf-8") as handle:
            page = handle.read()
        self.assertIn("dev-agent", page)
        self.assertNotIn("other-agent", page)

    def test_unknown_model_exits_two_naming_model_without_page(self):
        log = self._write_log()
        html_path = os.path.join(self.tmpdir, "report.html")
        code, out, err = self._run(
            [log, "--json", "--html", html_path, "--model", "no-such-model"]
        )
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("no-such-model", err)
        self.assertNotIn("Traceback", err)
        self.assertFalse(os.path.exists(html_path))

    def test_json_flag_prints_only_the_json_object(self):
        log = self._write_log()
        code, out, _ = self._run([log, "--json"])
        self.assertEqual(code, 0)
        lines = out.rstrip("\n").split("\n")
        self.assertEqual(len(lines), 1)
        json.loads(lines[0])  # raises if not one JSON object

    def test_json_and_html_together(self):
        log = self._write_log()
        html_path = os.path.join(self.tmpdir, "report.html")
        code, out, _ = self._run([log, "--json", "--html", html_path])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["stories"], 3)
        with open(html_path, "r", encoding="utf-8") as handle:
            page = handle.read()
        self.assertIn("<!doctype html>", page)

    def test_without_json_text_report_unchanged(self):
        log = self._write_log()
        code, out, _ = self._run([log])
        self.assertEqual(code, 0)
        self.assertEqual(out.split("\n")[:6], [
            "Stories: 3",
            "Landed: 3",
            "Attempts: 5",
            "First-pass rate: 33%",
            "Rework rate: 60%",
            "Time: 3m 05s",
        ])

    def test_no_arguments_exits_two_without_crashing(self):
        code, out, err = self._run([])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("error", err)
        self.assertNotIn("Traceback", err)

    def test_version_flag_prints_version_and_exits_zero(self):
        code, out, err = self._run(["--version"])
        self.assertEqual(code, 0)
        self.assertEqual(out, f"floorreport {__version__}\n")
        self.assertEqual(err, "")

    def test_version_flag_does_not_need_a_log_file(self):
        code, out, _ = self._run(["--version"])
        self.assertEqual(code, 0)
        self.assertEqual(out, "floorreport 0.2.0\n")

    def test_bad_line_exits_two_with_line_n_on_stderr(self):
        log = self._write_log(
            FIXTURE_LOG + '{"story": "S4", broken\n'
        )
        code, out, err = self._run([log])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("line 6", err)
        self.assertNotIn("Traceback", err)

    def test_missing_file_exits_two_naming_file(self):
        missing = os.path.join(self.tmpdir, "no-such-log.jsonl")
        code, out, err = self._run([missing])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn(missing, err)
        self.assertNotIn("Traceback", err)

    def test_bad_log_does_not_create_html_file(self):
        log = self._write_log(
            FIXTURE_LOG + '{"story": "S4", broken\n'
        )
        html_path = os.path.join(self.tmpdir, "report.html")
        code, _, _ = self._run([log, "--html", html_path])
        self.assertEqual(code, 2)
        self.assertFalse(os.path.exists(html_path))

    def test_missing_file_does_not_create_html_file(self):
        missing = os.path.join(self.tmpdir, "no-such-log.jsonl")
        html_path = os.path.join(self.tmpdir, "report.html")
        code, _, _ = self._run([missing, "--html", html_path])
        self.assertEqual(code, 2)
        self.assertFalse(os.path.exists(html_path))


class ModuleTests(unittest.TestCase):
    """End-to-end checks through `python3 -m floorreport`."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmpdir = self._tmp.name
        self.addCleanup(self._tmp.cleanup)

    def _run_module(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "floorreport", *args],
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
        )

    def test_module_prints_report_exits_zero(self):
        log = os.path.join(self.tmpdir, "log.jsonl")
        with open(log, "w", encoding="utf-8") as handle:
            handle.write(FIXTURE_LOG)
        result = self._run_module(log)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertTrue(result.stdout.startswith("Stories: 3"))
        self.assertEqual(result.stdout[-1], "\n")

    def test_module_json_flag_prints_one_object_and_exits_zero(self):
        log = os.path.join(self.tmpdir, "log.jsonl")
        with open(log, "w", encoding="utf-8") as handle:
            handle.write(FIXTURE_LOG)
        result = self._run_module(log, "--json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        payload = json.loads(result.stdout)
        self.assertEqual(payload["attempts"], 5)
        self.assertEqual(result.stdout[-1], "\n")
        self.assertFalse(result.stdout.endswith("\n\n"))

    def test_module_json_and_html_together(self):
        log = os.path.join(self.tmpdir, "log.jsonl")
        with open(log, "w", encoding="utf-8") as handle:
            handle.write(FIXTURE_LOG)
        html_path = os.path.join(self.tmpdir, "report.html")
        result = self._run_module(log, "--json", "--html", html_path)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["stories"], 3)
        with open(html_path, "r", encoding="utf-8") as handle:
            page = handle.read()
        self.assertIn("<!doctype html>", page)

    def test_module_no_arguments_exits_two_prints_nothing_to_stdout(self):
        result = self._run_module()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_module_version_flag_prints_exact_version_and_exits_zero(self):
        result = self._run_module("--version")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "floorreport 0.2.0\n")
        self.assertEqual(result.stderr, "")

    def test_module_bad_log_no_traceback_exit_two(self):
        log = os.path.join(self.tmpdir, "log.jsonl")
        with open(log, "w", encoding="utf-8") as handle:
            handle.write(FIXTURE_LOG + "not json\n")
        result = self._run_module(log)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("line 6", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_module_html_flag(self):
        log = os.path.join(self.tmpdir, "log.jsonl")
        with open(log, "w", encoding="utf-8") as handle:
            handle.write(FIXTURE_LOG)
        html_path = os.path.join(self.tmpdir, "report.html")
        result = self._run_module(log, "--html", html_path)
        self.assertEqual(result.returncode, 0)
        with open(html_path, "r", encoding="utf-8") as handle:
            page = handle.read()
        self.assertIn("<!doctype html>", page)


if __name__ == "__main__":
    unittest.main()