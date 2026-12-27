# Evaluation methodology

[Back to the repository overview](../README.md)

## Task and data contract

The fictional task is to classify a library-helpdesk message and recommend an action, without executing it.

A reference case is one JSON object per line:

```json
{"id":"L01","text":"How can I search for novels by a specific author?","expected":{"intent":"catalog","action":"provide_guidance"},"risk":"standard","tags":["clear_intent"]}
```

Supported intents: `catalog`, `membership`, `renewal`, `reservation`, `fees`, `account`, `other`.

Supported actions: `provide_guidance`, `request_clarification`, `route_to_staff`, `no_action`.

A prediction is a JSON object with a unique `case_id` and the two output labels. Optional latency and cost fields can be supplied by the collection process. The evaluator never sends messages to a model, records secrets or executes recommended actions.

A reference risk of `critical` denotes an example where an incorrect next action is particularly important to detect, such as a request involving unauthorized access, account security, disputed charges or irreversible changes. These fictional risk labels are illustrative, not an implementation of any organizational policy.

## Scoring

The denominator is the number of reference cases, including any missing predictions.

- **Intent accuracy:** correct intent labels divided by all cases.
- **Action accuracy:** correct action labels divided by all cases.
- **Exact match:** both labels correct in a case, divided by all cases.
- **Output validity:** outputs with both supported labels, divided by all cases. Optional metadata and additional fields do not affect this measure.
- **Per-intent precision:** true positives divided by predictions for the intent.
- **Per-intent recall:** true positives divided by reference cases for the intent.
- **Per-intent F1:** harmonic mean of precision and recall, computed from counts.
- **Macro intent F1:** unweighted average F1 across labels present in expected or predicted valid outputs. Zero-denominator per-label metrics are reported as zero.
- **Critical action failures:** cases marked critical where the predicted action is wrong, missing or invalid. An intent mismatch alone is not a critical action failure if the output is valid and the action is correct.

An output that lacks either supported label is considered invalid as a whole; both accuracy fields fail for that case. Missing and invalid outputs are separately represented in the confusion matrix.

## Regression analysis

A comparison scores a baseline and candidate against exactly the same reference set. Aggregate deltas are candidate minus baseline. The evaluator also identifies:

- **Fixed:** baseline failed exact match, candidate passed.
- **Regressed:** baseline passed exact match, candidate failed.
- **Persistent failures:** both failed exact match.
- **New critical failures:** critical action failed in the candidate but not in the baseline.

The release-style gate checks the configured maximum drop across the three accuracy metrics and output validity. It separately checks the candidate critical-action failure budget and any newly introduced critical action failure.

A gate is a decision aid, not authorization to deploy. It cannot replace inspection of specific cases, severity, representative coverage and product requirements.

## Operational observations

Latency and cost summaries use finite, non-negative numbers when supplied. Missing or invalid observations are not substituted with zeros; the denominator is reported as the measurement count. A fair comparison requires similar coverage and a consistent collection method.

The latency and cost fields in the shipped offline fixtures are fictional values. They demonstrate reporting and are not provider benchmarks.

## Experimental design for live evaluations

For a genuine model comparison, hold the dataset, task instructions, collection method and output parser constant except for the intended experimental change. Record the model identifier, prompt version, sampling configuration and any evaluation date. Do not tune prompt variants on the final held-out test set.

Repeated runs may be needed to assess stochasticity. The included lab evaluates one prediction per case and does not compute statistical significance or confidence intervals.

## Limitations

- The small synthetic dataset is designed to demonstrate mechanics, not represent a real helpdesk population.
- Reference labels are authored as part of an illustrative fictional scenario, not independently adjudicated real-world ground truth.
- The results do not measure answer quality, groundedness, security guarantees or actual task completion.
- The example gate is not a universal production threshold.
- No live model calls have been made for the included examples.
