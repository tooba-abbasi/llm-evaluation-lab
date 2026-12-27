# LLM Evaluation Lab

A small, model-agnostic evaluation framework for structured LLM workflows. It focuses on making prompt changes measurable: defining expected behavior, comparing outputs on the same cases, identifying regressions and surfacing high-risk failures.

The example task is a fictional public-library helpdesk. All reference cases, prompts, predictions, latency figures and cost figures are independently created demonstration materials. No real customer messages, production prompts, employer data or proprietary code are included.

## What the lab does

- Evaluates intent classification and next-action recommendations independently and together.
- Counts missing and invalid outputs as failures rather than excluding them from the denominator.
- Reports per-intent precision, recall and F1, a confusion matrix and case-level outcomes.
- Compares baseline and candidate predictions on an identical dataset.
- Flags fixed cases, new regressions and persistent failures.
- Applies configurable regression gates, including a separate gate for critical action errors.
- Reports optional latency and cost values with measurement coverage.
- Exports both machine-readable JSON and readable Markdown reports.

The evaluator is written in Python using only the standard library. It does not make external API requests, require an API key or execute any recommended action.

## Quick start

**Requirements:** Python 3.10 or later. No third-party dependencies.

From the repository root:

```bash
python -m unittest discover -s tests -v
python -m eval_lab evaluate --cases fixtures/cases.jsonl --predictions fixtures/baseline-predictions.jsonl
python -m eval_lab compare --cases fixtures/cases.jsonl --baseline fixtures/baseline-predictions.jsonl --candidate fixtures/candidate-predictions.jsonl --label "Synthetic offline fixtures; not model outputs" --json-out reports/example-comparison.json --markdown-out reports/example-comparison.md
```

On systems where Python is installed as `python3`, use that command instead.

## Example regression report

The included fixtures contain 28 fictional cases and two **hand-authored** prediction sets. The following results were calculated by running the evaluator on those fixtures. They are not results from running an LLM or evidence that one prompt is better than another.

| Metric | Baseline fixture | Candidate fixture |
| --- | ---: | ---: |
| Exact-match accuracy | 20/28 (71.4%) | 26/28 (92.9%) |
| Critical action failures | 4 | 0 |
| Missing outputs | 1 | 0 |
| Invalid outputs | 1 | 0 |

The candidate passes the illustrative aggregate and critical-action gates but retains two standard errors, including one new regression. This is intentional: an acceptable aggregate score does not remove the need to inspect individual failures.

[Read the generated Markdown report](reports/example-comparison.md) · [View the full JSON report](reports/example-comparison.json)

## Workflow

```mermaid
flowchart LR
    A[Reference cases] --> C[Evaluator]
    B[Prediction JSONL] --> C
    C --> D[Metrics and case-level results]
    D --> E[Baseline-candidate comparison]
    E --> F{Regression gates}
    F --> G[Review report]
```

## Use the lab with an actual model

The engine evaluates predictions, not a particular model provider. To test a model or prompt:

1. Review the fictional task and two [example prompt designs](prompts/).
2. Run each prompt against the same messages in [cases.jsonl](fixtures/cases.jsonl), using a provider or local model you are authorized to use. Do not send reference labels to the model.
3. Save the model's outputs in separate JSONL files using the prediction contract below. Preserve malformed outputs as a row with only the case ID (or invalid fields), rather than silently discarding them.
4. Compare the two files with the `compare` command above. Optionally include observed latency and actual usage-derived cost.
5. Inspect failing cases and review the limitations before drawing any conclusion about model behavior.

Example prediction record:

```json
{"case_id":"L01","intent":"catalog","action":"provide_guidance"}
```

The optional `latency_ms` and `cost_usd` fields must be finite, non-negative numbers. Unavailable or invalid measurement values are excluded from operational summaries; measurement coverage is reported. The two required output fields are checked against supported labels.

Duplicate or unknown case IDs are rejected. A missing case or unsupported intent/action reduces the relevant quality metrics. See the [methodology](docs/methodology.md) for exact scoring rules and data contracts.

## Regression gate

By default, the candidate must not regress in intent accuracy, action accuracy, exact-match accuracy or output validity, and must introduce no new critical action failures. It must also have zero total critical action failures.

The optional flags `--max-drop 0.02` and `--max-critical-failures 1` can adjust the aggregate-drop and absolute critical-failure limits. A new critical failure always fails the gate. Thresholds in this demonstration are examples, not universal production recommendations.

Exit codes:

| Code | Meaning |
| --- | --- |
| 0 | Evaluation completed, or comparison passed its gates |
| 1 | Invalid input or file error |
| 2 | Comparison failed its gates |

## Repository guide

| Path | Purpose |
| --- | --- |
| [eval_lab/](eval_lab/) | Evaluation engine, report generation and CLI |
| [fixtures/](fixtures/) | Synthetic inputs and offline prediction sets |
| [prompts/](prompts/) | Original illustrative prompt variants |
| [reports/](reports/) | Reproducible example reports |
| [tests/](tests/) | Automated unit and CLI tests |
| [docs/methodology.md](docs/methodology.md) | Definitions, design decisions and limitations |

## Scope and attribution

This is an independent portfolio demonstration, developed with AI assistance. It is not a replica of any commercial system and has no connection to an employer's production implementation. The sample results demonstrate the evaluator's mechanics, not real model performance. The project evaluates structured classification and action labels, not the truthfulness or usefulness of generated natural-language answers.

Further development could include provider adapters, larger held-out datasets, confidence intervals and repeated-run stability analysis.
