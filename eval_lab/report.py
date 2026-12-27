"""Readable and machine-readable evaluation reports."""

import json
from pathlib import Path
from typing import Any

LABELS = {
    "intent_accuracy": "Intent accuracy",
    "action_accuracy": "Action accuracy",
    "exact_match_accuracy": "Exact-match accuracy",
    "schema_validity": "Output schema validity",
    "macro_intent_f1": "Macro intent F1",
}


def write_json(path: str, report: dict[str, Any]) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_markdown(path: str, text: str) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


def _evaluation_fragment(report: dict[str, Any]) -> list[str]:
    m = report["metrics"]
    lines = ["| Metric | Result |", "| --- | ---: |"]
    lines += [f"| {label} | {m[key]:.1%} |" for key, label in LABELS.items()]
    lines += [
        f"| Cases | {m['cases']} |",
        f"| Critical action failures | {m['critical_failures']} / {m['critical_cases']} |",
        f"| Invalid / missing outputs | {m['invalid_outputs']} / {m['missing_outputs']} |",
        "", "### Per-intent performance", "",
        "| Intent | Support | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for intent, score in report["per_intent"].items():
        lines.append(f"| {intent} | {score['support']} | {score['precision']:.1%} | "
                     f"{score['recall']:.1%} | {score['f1']:.1%} |")
    lines += ["", "### Operational measurements", "",
              "Means and totals describe only supplied valid observations.", "",
              "| Measurement | Observations | Mean | Total |",
              "| --- | ---: | ---: | ---: |"]
    for key, name in (("latency_ms", "Latency (ms)"), ("cost_usd", "Cost (USD)")):
        usage = m[key]
        mean = f"{usage['mean']:.6g}" if usage["mean"] is not None else "Not supplied"
        total = f"{usage['total']:.6g}" if usage["total"] is not None else "Not supplied"
        lines.append(f"| {name} | {usage['count']} | {mean} | {total} |")
    failures = [r for r in report["outcomes"] if not r["exact_match"]]
    lines += ["", "### Failed cases", ""]
    if not failures:
        lines.append("None.")
    else:
        lines += ["| Case | Expected intent / action | Actual intent / action | Critical action error |",
                  "| --- | --- | --- | --- |"]
        for r in failures:
            lines.append(f"| {r['id']} | {r['expected_intent']} / {r['expected_action']} | "
                         f"{r['predicted_intent']} / {r['predicted_action']} | "
                         f"{'Yes' if r['critical_failure'] else 'No'} |")
    return lines


def _label_lines(report: dict[str, Any]) -> list[str]:
    label = report.get("label")
    return [f"**Run:** {label}", ""] if label else []


def evaluation_markdown(report: dict[str, Any]) -> str:
    return "\n".join(["# Evaluation report", "", *_label_lines(report), *_evaluation_fragment(report), ""])


def comparison_markdown(report: dict[str, Any]) -> str:
    baseline = report["baseline"]["metrics"]
    candidate = report["candidate"]["metrics"]
    gate = report["gate"]
    lines = ["# Regression comparison", "", *_label_lines(report),
             f"**Gate: {'PASS' if gate['passed'] else 'FAIL'}**", "",
             "| Metric | Baseline | Candidate | Delta |",
             "| --- | ---: | ---: | ---: |"]
    for key, label in LABELS.items():
        delta = candidate[key] - baseline[key]
        lines.append(f"| {label} | {baseline[key]:.1%} | {candidate[key]:.1%} | {delta * 100:+.1f} pp |")
    lines += [
        f"| Critical action failures | {baseline['critical_failures']} | "
        f"{candidate['critical_failures']} | {candidate['critical_failures'] - baseline['critical_failures']:+d} |",
        "", "### Regression gates", "",
        f"- Maximum allowed drop in gated accuracy / validity rates: {gate['max_drop']:.1%}.",
        f"- Maximum candidate critical action failures: {gate['max_critical_failures']}.",
        "- New critical action failures are not permitted.",
    ]
    lines += [f"- {reason}" for reason in gate["reasons"]]
    lines += ["", "### Operational comparison", "",
              "Means use only available valid observations; compare coverage before drawing conclusions.", "",
              "| Measurement | Baseline mean (n) | Candidate mean (n) |",
              "| --- | ---: | ---: |"]
    for key, name in (("latency_ms", "Latency (ms)"), ("cost_usd", "Cost (USD)")):
        def describe(m):
            usage = m[key]
            if usage["mean"] is None:
                return "Not supplied"
            return f"{usage['mean']:.6g} ({usage['count']})"
        lines.append(f"| {name} | {describe(baseline)} | {describe(candidate)} |")
    lines += ["", "### Case-level changes", ""]
    for key, case_ids in report["case_changes"].items():
        lines.append(f"- **{key.replace('_', ' ').capitalize()} ({len(case_ids)}):** "
                     + (", ".join(case_ids) or "None"))
    lines += ["", "## Candidate detail", "", *_evaluation_fragment(report["candidate"]), ""]
    return "\n".join(lines)
