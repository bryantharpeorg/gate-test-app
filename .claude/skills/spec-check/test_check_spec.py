"""python3 -m unittest test_check_spec.py   (each test makes its own small repository)"""
import http.server, json, os, pathlib, subprocess, sys, tempfile, threading, unittest
TOOL = pathlib.Path(__file__).with_name("check_spec.py")
SPEC = """# Loans
A loan lasts 14 days, set by `LOAN_DAYS` in `src/loans.py:1`.

- [ ] Renewing MUST add 7 days and MUST NOT go past 28 days in total.
- [ ] The reader always gets an email after a renewal.
"""

class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.dir = pathlib.Path(self.tmp.name)
        self.git("init", "-qb", "main"); self.write("src/loans.py", "LOAN_DAYS = 14\n\ndef renew(loan): ...\n"); self.commit()
        self.git("switch", "-qc", "spec"); self.write("spec.md", SPEC); self.commit()

    def git(self, *a): subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *a], cwd=self.dir, check=True, capture_output=True)
    def write(self, name, text): (self.dir / name).parent.mkdir(exist_ok=True); (self.dir / name).write_text(text)
    def commit(self): self.git("add", "-A"); self.git("commit", "-qm", "change")
    def run_tool(self, step, review=None, spec="spec.md"):
        p = subprocess.run([sys.executable, str(TOOL), step, spec, "--base", "main"], cwd=self.dir, capture_output=True, text=True, input=json.dumps(review))
        return p.returncode, json.loads(p.stdout)
    def lost(self, spec="spec.md"): return [v for k, v in self.run_tool("facts", spec=spec)[1]["answer_each"].items() if k[0] == "D"]

class Check(Repo):
    def test_sound_spec(self):
        code, out = self.run_tool("facts"); self.assertEqual((code, out["script_refuses"], list(out["answer_each"])), (0, [], ["S1"]))
        self.assertEqual(self.run_tool("verdict", {"answers": [{"id": "S1", "verdict": "true", "code": "src/loans.py:1"}], "findings": []})[0], 0)
    def test_dead_citations(self):
        for bad in ("src/loans.py:40", "src/gone.py:1", "loans.py:2"):
            self.write("spec.md", SPEC.replace("src/loans.py:1", bad)); self.commit(); self.assertEqual(self.run_tool("facts")[0], 1, bad)
    def test_softened_and_dropped(self):
        self.write("spec.md", SPEC.replace("MUST NOT go", "should not go").replace("- [ ] The reader always gets an email after a renewal.\n", "")); self.commit()
        self.assertEqual([(i["said"][:8], i["now"][:8]) for i in self.lost()], [("Renewing", "Renewing"), ("The read", "(nothing")])
    def test_loss_found_after_a_rename_and_a_later_commit(self):
        self.write("spec.md", SPEC.replace(" and MUST NOT go past 28 days in total", "")); self.git("mv", "spec.md", "renewals.md"); self.commit()
        self.write("renewals.md", (self.dir / "renewals.md").read_text() + "\nMore text comes later here.\n"); self.commit()
        self.assertEqual(len(self.lost("renewals.md")), 1)
    def test_moving_rewrapping_and_ticking_is_no_loss(self):
        a, b = SPEC.splitlines()[3:]; self.write("spec.md", "# Loans\n1. " + b[6:].replace("email after", "email\n   after") + "\n2. " + a[6:] + "\n\n" + SPEC.splitlines()[1] + "\n"); self.commit()
        self.assertEqual(self.lost(), [])
    def test_open_question(self):
        self.write("spec.md", SPEC + "\nThe fee for a late book is TBD.\n"); self.commit(); self.assertEqual(self.run_tool("facts")[0], 3)
    def test_verdict_believes_only_what_it_finds(self):
        def review(**f): return {"answers": [{"id": "S1", "verdict": "false"}], "findings": [{"id": "S1", "kind": "false_claim", "blocks": True, "what": "w", "repair": "r", "spec_quotes": ["A loan lasts 14 days"], "code": "src/loans.py:1", "code_quote": "LOAN_DAYS = 14", **f}]}
        self.assertEqual(self.run_tool("verdict", review())[0], 1)
        self.assertEqual(self.run_tool("verdict", review(blocks=False))[0], 0)
        self.assertEqual(self.run_tool("verdict", review(code_quote="LOAN_DAYS = 21"))[0], 2)
        self.assertEqual(self.run_tool("verdict", review(spec_quotes=["A loan lasts 21 days"]))[0], 2)
        self.assertEqual(self.run_tool("verdict", {"answers": [], "findings": []})[0], 2)
        self.assertEqual(self.run_tool("verdict", review(kind="undecided"))[0], 2)     # blocks, but doesn't say what today's code does
        self.assertEqual(self.run_tool("verdict", review(kind="undecided", today="it always adds 14 days"))[0], 3)
    def test_a_malformed_review_is_unusable_and_not_a_refusal(self):
        for bad in (None, [], {"type": "error"}, {"answers": [{"id": "S1"}], "findings": []}, {"answers": [{"id": "S1", "verdict": "yes", "code": "src/loans.py:1"}], "findings": []},
                    {"answers": [], "findings": [{"kind": "conflict", "blocks": "yes", "what": "w", "repair": "r", "spec_quotes": []}]}):
            code, out = self.run_tool("verdict", bad); self.assertEqual((code, out["result"]), (2, "review_unusable"), bad); self.assertTrue(out["review_problems"])

class Review(Repo):
    """review.py against a small server that plays the model: it gives the scripted replies one by one and keeps what it was asked."""
    def play(self, *replies, status=200):
        asked = []
        class Model(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                asked.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); body = json.dumps({"choices": [{"message": replies[len(asked) - 1]}]} if status == 200 else {}).encode()
                self.send_response(status); self.end_headers(); self.wfile.write(body)
            def log_message(self, *a): pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Model); threading.Thread(target=server.serve_forever, daemon=True).start(); self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        env = {**os.environ, "OPENAI_API_KEY": "k", "MODEL": "m", "OPENAI_BASE_URL": f"http://127.0.0.1:{server.server_port}/v1"}
        p = subprocess.run([sys.executable, str(TOOL.with_name("review.py")), "spec.md", "--base", "main"], cwd=self.dir, capture_output=True, text=True, env=env)
        return p.returncode, asked
    def call(self, name, **a): return {"role": "assistant", "tool_calls": [{"id": "1", "type": "function", "function": {"name": name, "arguments": json.dumps(a)}}]}
    GOOD = {"answers": [{"id": "S1", "verdict": "true", "code": "src/loans.py:1"}], "findings": []}
    def test_reads_then_accepts(self):
        code, asked = self.play(self.call("read_file", path="loans.py"), self.call("search", pattern="def +renew"), self.call("list_files", pattern="*.py"), self.call("submit_review", **self.GOOD))
        self.assertEqual((code, [m["content"] for m in asked[-1]["messages"] if m["role"] == "tool"]), (0, ["src/loans.py, lines 1-3 of 3\n1\tLOAN_DAYS = 14\n2\t\n3\tdef renew(loan): ...", "src/loans.py:3:def renew(loan): ...", "src/loans.py"]))
    def test_reads_nothing_outside_the_commit(self):
        (self.dir / "secret.txt").write_text("key"); code, asked = self.play(*[self.call("read_file", path=p) for p in ("secret.txt", "/etc/passwd", "../x", "--help")], self.call("search", pattern="-O"), self.call("submit_review", **self.GOOD))
        self.assertEqual({m["content"] for m in asked[-1]["messages"] if m["role"] == "tool"}, {"no such file", "nothing found"})
    def test_one_correction_then_decides(self):
        code, asked = self.play(self.call("submit_review", answers=[], findings=[]), self.call("submit_review", **self.GOOD)); self.assertEqual(code, 0); self.assertIn("S1 has no answer", asked[1]["messages"][-1]["content"])
        self.assertEqual(self.play(*[self.call("submit_review", answers=[], findings=[])] * 2)[0], 2)
    def test_review_as_text(self): self.assertEqual(self.play({"role": "assistant", "content": "Here:\n```json\n" + json.dumps(self.GOOD) + "\n```"})[0], 0)
    def test_a_refused_key_is_no_verdict(self): self.assertEqual(self.play(status=401)[0], 2)

if __name__ == "__main__": unittest.main()
