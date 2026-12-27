"""python3 -m unittest test_check_spec.py   (each test makes its own small repository)"""
import json, pathlib, subprocess, sys, tempfile, unittest
TOOL = pathlib.Path(__file__).with_name("check_spec.py")
SPEC = """# Loans
A loan lasts 14 days, set by `LOAN_DAYS` in `src/loans.py:1`.

- [ ] Renewing MUST add 7 days and MUST NOT go past 28 days in total.
- [ ] The reader always gets an email after a renewal.
"""

class Check(unittest.TestCase):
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
        self.assertEqual(self.run_tool("verdict", review(kind="undecided"))[0], 3)
    def test_a_malformed_review_is_unusable_and_not_a_refusal(self):
        for bad in (None, [], {"type": "error"}, {"answers": [{"id": "S1"}], "findings": []}, {"answers": [{"id": "S1", "verdict": "yes", "code": "src/loans.py:1"}], "findings": []},
                    {"answers": [], "findings": [{"kind": "conflict", "blocks": "yes", "what": "w", "repair": "r", "spec_quotes": []}]}):
            code, out = self.run_tool("verdict", bad); self.assertEqual((code, out["result"]), (2, "review_unusable"), bad); self.assertTrue(out["review_problems"])

if __name__ == "__main__": unittest.main()
