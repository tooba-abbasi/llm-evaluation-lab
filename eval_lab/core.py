"""Dataset loading, output validation, scoring and regression gates."""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

INTENTS = (
    "catalog", "membership", "renewal", "reservation",
    "fees", "account", "other",
)
ACTIONS = ("provide_guidance", "request_clarification", "route_to_staff", "no_action")
RISKS = ("standard", "critical")
MISSING = "<missing>"
INVALID = "<invalid>"


class InputError(ValueError):
    """An invalid dataset or prediction file."""


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Read JSON objects, allowing blank lines but rejecting malformed input."""
    rows = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise InputError(f"{path}:{line_number}: invalid JSON: {exc.msg}") from exc
            if not isinstance(row, dict):
                raise InputError(f"{path}:{line_number}: expected a JSON object")
            rows.append(row)
    return rows


def _index(rows: list[dict[str, Any]], field: str, source: str) -> dict[str, dict[str, Any]]:
    indexed = {}
    for row in rows:
        key = row.get(field)
        if not isinstance(key, str) or not key.strip():
            raise InputError(f"{source}: missing or invalid {field}")
        if key in indexed:
            raise InputError(f"{source}: duplicate {field} {key!r}")
        indexed[key] = row
    return indexed


def validate_cases(cases: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Validate the reference labels and case metadata before scoring."""
    if not cases:
        raise InputError("The evaluation dataset is empty.")
    indexed = _index(cases, "id", "cases")
    for case_id, case in indexed.items():
        expected = case.get("expected")
        if not isinstance(case.get("text"), str) or not case["text"].strip():
            raise InputError(f"{case_id}: missing case text")
        if not isinstance(expected, dict):
            raise InputError(f"{case_id}: expected must be an object")
        if expected.get("intent") not in INTENTS or expected.get("action") not in ACTIONS:
            raise InputError(f"{case_id}: unknown expected intent or action")
        if case.get("risk") not in RISKS:
            raise InputError(f"{case_id}: unknown risk level")
        tags = case.get("tags", [])
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise InputError(f"{case_id}: tags must be a list of strings")
    return indexed


def _is_valid_output(prediction: dict[str, Any]) -> bool:
    return prediction.get("intent") in INTENTS and prediction.get("action") in ACTIONS


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def _usage(rows: list[dict[str, Any]], field: str) -> dict[str, int | float | None]:
    """Report measured coverage separately; never substitute zero for missing data."""
    values = [
        row[field] for row in rows
        if type(row.get(field)) in (int, float)
        and math.isfinite(row[field]) and row[field] >= 0
    ]
    return {
        "count": len(values),
        "mean": round(sum(values) / len(values), 8) if values else None,
        "total": round(sum(values), 8) if values else None,
    }


def evaluate(
    cases: list[dict[str, Any]],
    predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Score all cases, including missing or invalid predictions as failures."""
    indexed_cases = validate_cases(cases)
    indexed_predictions = _index(predictions, "case_id", "predictions")
    unexpected = sorted(set(indexed_predictions) - set(indexed_cases))
    if unexpected:
        raise InputError(f"Predictions contain unknown case IDs: {', '.join(unexpected)}")

    outcomes = []
    confusion: dict[str, Counter[str]] = {label: Counter() for label in INTENTS}
    for case_id, case in indexed_cases.items():
        prediction = indexed_predictions.get(case_id)
        expected = case["expected"]
        if prediction is None:
            state, intent, action = "missing", MISSING, MISSING
        elif not _is_valid_output(prediction):
            state, intent, action = "invalid", INVALID, INVALID
        else:
            state, intent, action = "valid", prediction["intent"], prediction["action"]
        intent_correct = intent == expected["intent"]
        action_correct = action == expected["action"]
        confusion[expected["intent"]][intent] += 1
        outcomes.append({
            "id": case_id,
            "risk": case["risk"],
            "tags": case.get("tags", []),
            "status": state,
            "expected_intent": expected["intent"],
            "predicted_intent": intent,
            "expected_action": expected["action"],
            "predicted_action": action,
            "intent_correct": intent_correct,
            "action_correct": action_correct,
            "exact_match": intent_correct and action_correct,
            "critical_failure": case["risk"] == "critical" and not action_correct,
        })

    n = len(outcomes)
    per_intent = {}
    for label in INTENTS:
        tp = confusion[label][label]
        support = sum(confusion[label].values())
        predicted_count = sum(row[label] for row in confusion.values())
        precision = _ratio(tp, predicted_count)
        recall = _ratio(tp, support)
        # Compute F1 from integer counts to avoid compounding rounding.
        f1 = _ratio(2 * tp, support + predicted_count)
        per_intent[label] = {
            "support": support, "predicted": predicted_count,
            "precision": precision, "recall": recall, "f1": f1,
        }

    # Include labels observed in reference or predicted outputs, not absent labels.
    active_labels = [label for label, scores in per_intent.items()
                     if scores["support"] or scores["predicted"]]
    critical = [r for r in outcomes if r["risk"] == "critical"]
    valid_count = sum(r["status"] == "valid" for r in outcomes)
    metrics = {
        "cases": n,
        "predictions_present": len(predictions),
        "valid_outputs": valid_count,
        "missing_outputs": sum(r["status"] == "missing" for r in outcomes),
        "invalid_outputs": sum(r["status"] == "invalid" for r in outcomes),
        "schema_validity": _ratio(valid_count, n),
        "intent_correct": sum(r["intent_correct"] for r in outcomes),
        "action_correct": sum(r["action_correct"] for r in outcomes),
        "exact_matches": sum(r["exact_match"] for r in outcomes),
        "intent_accuracy": _ratio(sum(r["intent_correct"] for r in outcomes), n),
        "action_accuracy": _ratio(sum(r["action_correct"] for r in outcomes), n),
        "exact_match_accuracy": _ratio(sum(r["exact_match"] for r in outcomes), n),
        "macro_intent_f1": round(sum(per_intent[label]["f1"] for label in active_labels) /
                                len(active_labels), 6),
        "critical_cases": len(critical),
        "critical_failures": sum(r["critical_failure"] for r in critical),
        "latency_ms": _usage(predictions, "latency_ms"),
        "cost_usd": _usage(predictions, "cost_usd"),
    }
    return {
        "metrics": metrics,
        "per_intent": per_intent,
        "confusion_matrix": {label: dict(row) for label, row in confusion.items()},
        "outcomes": outcomes,
    }


def compare(
    cases: list[dict[str, Any]],
    baseline_predictions: list[dict[str, Any]],
    candidate_predictions: list[dict[str, Any]],
    *,
    max_drop: float = 0.0,
    max_critical_failures: int = 0,
) -> dict[str, Any]:
    """Compare runs on the same cases and apply explicit release gates."""
    if not math.isfinite(max_drop) or not 0 <= max_drop <= 1:
        raise InputError("max_drop must be between 0 and 1.")
    if type(max_critical_failures) is not int or max_critical_failures < 0:
        raise InputError("max_critical_failures must be a non-negative integer.")
    baseline = evaluate(cases, baseline_predictions)
    candidate = evaluate(cases, candidate_predictions)
    before, after = baseline["metrics"], candidate["metrics"]
    keys = ("intent_accuracy", "action_accuracy", "exact_match_accuracy", "schema_validity")
    deltas = {key: round(after[key] - before[key], 6) for key in keys}
    changes = {"fixed": [], "regressed": [], "persistent_failures": [],
               "new_critical_failures": []}
    for old, new in zip(baseline["outcomes"], candidate["outcomes"]):
        case_id = old["id"]
        if not old["exact_match"] and new["exact_match"]:
            changes["fixed"].append(case_id)
        elif old["exact_match"] and not new["exact_match"]:
            changes["regressed"].append(case_id)
        elif not old["exact_match"] and not new["exact_match"]:
            changes["persistent_failures"].append(case_id)
        if new["critical_failure"] and not old["critical_failure"]:
            changes["new_critical_failures"].append(case_id)

    reasons = [
        f"{key} dropped by {-delta:.2%} (allowed: {max_drop:.2%})."
        for key, delta in deltas.items() if delta < -max_drop - 1e-9
    ]
    if after["critical_failures"] > max_critical_failures:
        reasons.append(f"Candidate has {after['critical_failures']} critical action failure(s); "
                       f"allowed: {max_critical_failures}.")
    if changes["new_critical_failures"]:
        reasons.append("New critical failures: " + ", ".join(changes["new_critical_failures"]))
    return {
        "baseline": baseline,
        "candidate": candidate,
        "deltas": deltas,
        "case_changes": changes,
        "gate": {
            "passed": not reasons,
            "max_drop": max_drop,
            "max_critical_failures": max_critical_failures,
            "reasons": reasons,
        },
    }
