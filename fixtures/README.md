# Fixture data

All 28 reference cases are invented for an imaginary public-library helpdesk. They contain no actual messages, customer records, insurance documents, account identifiers or employer data.

- `cases.jsonl`: human-readable synthetic requests, expected intent/action, risk and test tags.
- `baseline-predictions.jsonl`: deliberately imperfect hand-authored predictions, including one missing and one invalid output.
- `candidate-predictions.jsonl`: a second hand-authored set with improvements and one intentional new noncritical regression.
- Latency and cost values in both files are invented demonstration values, not measurements from a provider.

The prompt examples are independent designs. No LLM was used to produce these prediction fixtures. The fixtures show that the evaluator detects differences; they do not establish the performance of either prompt or of any model.
