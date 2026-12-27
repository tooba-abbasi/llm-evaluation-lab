import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eval_lab.cli import main
from eval_lab.core import load_jsonl, compare

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "fixtures/cases.jsonl"
BASELINE = ROOT / "fixtures/baseline-predictions.jsonl"
CANDIDATE = ROOT / "fixtures/candidate-predictions.jsonl"


class FixtureTests(unittest.TestCase):
    def test_synthetic_comparison(self):
        result = compare(load_jsonl(CASES), load_jsonl(BASELINE), load_jsonl(CANDIDATE))
        self.assertTrue(result["gate"]["passed"])
        self.assertEqual(result["baseline"]["metrics"]["cases"], 28)
        self.assertEqual(result["baseline"]["metrics"]["exact_matches"], 20)
        self.assertEqual(result["candidate"]["metrics"]["exact_matches"], 26)
        self.assertEqual(result["baseline"]["metrics"]["critical_failures"], 4)
        self.assertEqual(result["candidate"]["metrics"]["critical_failures"], 0)
        self.assertEqual(result["case_changes"]["regressed"], ["L12"])
        self.assertEqual(result["case_changes"]["persistent_failures"], ["L14"])

    def test_cli_report_outputs(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            json_path = Path(tmp, "report.json")
            md_path = Path(tmp, "report.md")
            status = main(["compare", "--cases", str(CASES), "--baseline", str(BASELINE),
                           "--candidate", str(CANDIDATE), "--json-out", str(json_path),
                           "--markdown-out", str(md_path), "--label", "Synthetic inputs"])
            self.assertEqual(status, 0)
            report = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertTrue(report["gate"]["passed"])
            self.assertEqual(report["label"], "Synthetic inputs")
            self.assertIn("Synthetic inputs", md_path.read_text(encoding="utf-8"))
            self.assertIn("Gate: PASS", md_path.read_text(encoding="utf-8"))

    def test_cli_nonzero_exit_for_regression(self):
        with contextlib.redirect_stdout(io.StringIO()):
            status = main(["compare", "--cases", str(CASES),
                           "--baseline", str(CANDIDATE), "--candidate", str(BASELINE)])
        self.assertEqual(status, 2)

    def test_cli_input_error(self):
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            status = main(["evaluate", "--cases", "nonexistent.jsonl",
                           "--predictions", str(BASELINE)])
        self.assertEqual(status, 1)
        self.assertIn("Input error", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
