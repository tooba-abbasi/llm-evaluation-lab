import json
import tempfile
import unittest
from pathlib import Path

from eval_lab.core import InputError, compare, evaluate, load_jsonl


def case(case_id, intent, action, risk="standard"):
    return {"id": case_id, "text": "Synthetic input",
            "expected": {"intent": intent, "action": action},
            "risk": risk, "tags": ["synthetic"]}


def prediction(case_id, intent, action, **extra):
    return {"case_id": case_id, "intent": intent, "action": action, **extra}


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.cases = [
            case("A", "catalog", "provide_guidance"),
            case("B", "fees", "route_to_staff", "critical"),
            case("C", "other", "no_action"),
        ]
        self.perfect = [
            prediction("A", "catalog", "provide_guidance"),
            prediction("B", "fees", "route_to_staff"),
            prediction("C", "other", "no_action"),
        ]

    def test_perfect_run(self):
        m = evaluate(self.cases, self.perfect)["metrics"]
        self.assertEqual(m["exact_match_accuracy"], 1)
        self.assertEqual(m["macro_intent_f1"], 1)
        self.assertEqual(m["schema_validity"], 1)
        self.assertEqual(m["critical_failures"], 0)

    def test_missing_and_invalid_are_failures(self):
        result = evaluate(self.cases, [
            self.perfect[0], prediction("B", "unknown", "route_to_staff"),
        ])
        self.assertEqual(result["metrics"]["missing_outputs"], 1)
        self.assertEqual(result["metrics"]["invalid_outputs"], 1)
        self.assertEqual(result["metrics"]["exact_matches"], 1)
        self.assertEqual(result["metrics"]["critical_failures"], 1)
        self.assertEqual(result["confusion_matrix"]["fees"]["<invalid>"], 1)
        self.assertEqual(result["confusion_matrix"]["other"]["<missing>"], 1)

    def test_action_independent_of_valid_intent(self):
        altered = [self.perfect[0], prediction("B", "catalog", "route_to_staff"), self.perfect[2]]
        m = evaluate(self.cases, altered)["metrics"]
        self.assertEqual(m["intent_correct"], 2)
        self.assertEqual(m["action_correct"], 3)
        self.assertEqual(m["critical_failures"], 0)

    def test_per_label_precision_and_recall(self):
        altered = [self.perfect[0], prediction("B", "catalog", "route_to_staff"), self.perfect[2]]
        labels = evaluate(self.cases, altered)["per_intent"]
        self.assertEqual(labels["catalog"]["precision"], 0.5)
        self.assertEqual(labels["catalog"]["recall"], 1)
        self.assertAlmostEqual(labels["catalog"]["f1"], 2 / 3, places=5)
        self.assertEqual(labels["fees"]["recall"], 0)

    def test_duplicate_cases_are_rejected(self):
        with self.assertRaisesRegex(InputError, "duplicate id"):
            evaluate(self.cases + [self.cases[0]], self.perfect)

    def test_duplicate_predictions_are_rejected(self):
        with self.assertRaisesRegex(InputError, "duplicate case_id"):
            evaluate(self.cases, self.perfect + [self.perfect[0]])

    def test_unknown_prediction_is_rejected(self):
        with self.assertRaisesRegex(InputError, "unknown case IDs"):
            evaluate(self.cases, self.perfect + [prediction("Z", "other", "no_action")])

    def test_bad_reference_label_is_rejected(self):
        bad = [case("A", "unsupported", "no_action")]
        with self.assertRaisesRegex(InputError, "unknown expected"):
            evaluate(bad, [])

    def test_empty_dataset_is_rejected(self):
        with self.assertRaisesRegex(InputError, "empty"):
            evaluate([], [])

    def test_no_predictions_counts_all_missing(self):
        m = evaluate(self.cases, [])["metrics"]
        self.assertEqual(m["missing_outputs"], 3)
        self.assertEqual(m["schema_validity"], 0)
        self.assertEqual(m["macro_intent_f1"], 0)

    def test_operational_measurement_coverage(self):
        rows = [
            dict(self.perfect[0], latency_ms=100, cost_usd=0.001),
            dict(self.perfect[1], latency_ms=200, cost_usd=-1),
            dict(self.perfect[2], latency_ms=True, cost_usd=float("nan")),
        ]
        m = evaluate(self.cases, rows)["metrics"]
        self.assertEqual(m["latency_ms"], {"count": 2, "mean": 150, "total": 300})
        self.assertEqual(m["cost_usd"], {"count": 1, "mean": 0.001, "total": 0.001})

    def test_missing_usage_not_assumed_zero(self):
        self.assertIsNone(evaluate(self.cases, self.perfect)["metrics"]["cost_usd"]["mean"])

    def test_regression_gate_blocks_critical_error(self):
        altered = [self.perfect[0], prediction("B", "fees", "provide_guidance"), self.perfect[2]]
        result = compare(self.cases, self.perfect, altered, max_drop=1,
                         max_critical_failures=10)
        self.assertFalse(result["gate"]["passed"])
        self.assertEqual(result["case_changes"]["new_critical_failures"], ["B"])

    def test_regression_gate_respects_max_drop(self):
        altered = [prediction("A", "other", "provide_guidance"), *self.perfect[1:]]
        self.assertFalse(compare(self.cases, self.perfect, altered)["gate"]["passed"])
        self.assertTrue(compare(self.cases, self.perfect, altered, max_drop=0.34)["gate"]["passed"])

    def test_fixed_case_and_critical_budget(self):
        altered = [self.perfect[0], prediction("B", "fees", "provide_guidance"), self.perfect[2]]
        result = compare(self.cases, altered, self.perfect)
        self.assertTrue(result["gate"]["passed"])
        self.assertEqual(result["case_changes"]["fixed"], ["B"])
        self.assertFalse(compare(self.cases, altered, altered)["gate"]["passed"])

    def test_invalid_gate_configuration(self):
        for value in [-1, 2, float("nan")]:
            with self.subTest(value=value), self.assertRaises(InputError):
                compare(self.cases, self.perfect, self.perfect, max_drop=value)

    def test_load_jsonl_line_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "bad.jsonl")
            path.write_text('{"ok": true}\nnot json\n', encoding="utf-8")
            with self.assertRaisesRegex(InputError, ":2: invalid JSON"):
                load_jsonl(path)

    def test_load_jsonl_rejects_non_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "bad.jsonl")
            path.write_text(json.dumps(["not", "object"]) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(InputError, "expected a JSON object"):
                load_jsonl(path)


if __name__ == "__main__":
    unittest.main()
