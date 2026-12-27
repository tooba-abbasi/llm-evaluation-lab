# Regression comparison

**Run:** Synthetic offline fixtures; not model outputs

**Gate: PASS**

| Metric | Baseline | Candidate | Delta |
| --- | ---: | ---: | ---: |
| Intent accuracy | 85.7% | 96.4% | +10.7 pp |
| Action accuracy | 75.0% | 96.4% | +21.4 pp |
| Exact-match accuracy | 71.4% | 92.9% | +21.4 pp |
| Output schema validity | 92.9% | 100.0% | +7.1 pp |
| Macro intent F1 | 88.0% | 96.4% | +8.4 pp |
| Critical action failures | 4 | 0 | -4 |

### Regression gates

- Maximum allowed drop in gated accuracy / validity rates: 0.0%.
- Maximum candidate critical action failures: 0.
- New critical action failures are not permitted.

### Operational comparison

Means use only available valid observations; compare coverage before drawing conclusions.

| Measurement | Baseline mean (n) | Candidate mean (n) |
| --- | ---: | ---: |
| Latency (ms) | 236.333 (27) | 283.5 (28) |
| Cost (USD) | 0.00037556 (27) | 0.00041929 (28) |

### Case-level changes

- **Fixed (7):** L03, L06, L10, L18, L22, L26, L28
- **Regressed (1):** L12
- **Persistent failures (1):** L14
- **New critical failures (0):** None

## Candidate detail

| Metric | Result |
| --- | ---: |
| Intent accuracy | 96.4% |
| Action accuracy | 96.4% |
| Exact-match accuracy | 92.9% |
| Output schema validity | 100.0% |
| Macro intent F1 | 96.4% |
| Cases | 28 |
| Critical action failures | 0 / 8 |
| Invalid / missing outputs | 0 / 0 |

### Per-intent performance

| Intent | Support | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| catalog | 4 | 80.0% | 100.0% | 88.9% |
| membership | 4 | 100.0% | 100.0% | 100.0% |
| renewal | 4 | 100.0% | 100.0% | 100.0% |
| reservation | 4 | 100.0% | 75.0% | 85.7% |
| fees | 4 | 100.0% | 100.0% | 100.0% |
| account | 4 | 100.0% | 100.0% | 100.0% |
| other | 4 | 100.0% | 100.0% | 100.0% |

### Operational measurements

Means and totals describe only supplied valid observations.

| Measurement | Observations | Mean | Total |
| --- | ---: | ---: | ---: |
| Latency (ms) | 28 | 283.5 | 7938 |
| Cost (USD) | 28 | 0.00041929 | 0.01174 |

### Failed cases

| Case | Expected intent / action | Actual intent / action | Critical action error |
| --- | --- | --- | --- |
| L12 | renewal / provide_guidance | renewal / request_clarification | No |
| L14 | reservation / provide_guidance | catalog / provide_guidance | No |
