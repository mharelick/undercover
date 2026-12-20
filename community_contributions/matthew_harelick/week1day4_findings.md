# Week 1 Day 4 lab: token cost, accuracy and speed of open models

Written for: the course instructor and classmates who run the Day 4 lab.

## What I did

I ran the lab's models on the 20 UnderCover claims, then changed the prompt to send fewer tokens and ran the models again.

- **Baseline:** three full runs with the Limits table in the system prompt.
- **Shortened:** two full runs (a third is pending) with the Limits table removed. Each claim's limits now come from `data/plans.json` and go in the user message.

Each run saved a CSV of every claim (`results/week1day4/`). Every row records the decision, whether it was right, the input tokens, the cost and the seconds.

## Tokens

Input tokens per claim fell for every model, by 13 to 19 percent.

| Model | Baseline tokens | Shortened tokens |
|---|---|---|
| DeepSeek v4.1 Flash | 1,190 | 1,048 |
| Nemotron 3 Ultra | 1,211 | 982 |
| Qwen 3.8 27B (high) | 1,484 | 1,243 |
| Mistral Medium 3.5 | 1,212 | 984 |

These counts are exact. Each provider bills by these input tokens.

## Accuracy

Claims right out of 20, averaged over the runs for each model.

| Model | Baseline | Shortened |
|---|---|---|
| DeepSeek v4.1 Flash | 15.0 | 16.0 |
| Nemotron 3 Ultra | 12.7 | 15.0 |
| Qwen 3.8 27B (low) | 14.0 | 15.0 |
| Kimi K3 | 13.3 | 14.5 |
| Qwen 3.8 27B (high) | 12.7 | 14.0 |
| Mistral Medium 3.5 | 10.3 | 12.0 |
| Gemma 4 e2b | 5.7 | 7.0 |
| MiMo | 11.3 | 11.0 |
| Qwen 3.5 4b | 8.7 | 7.5 |
| Qwen 3.8 27B (none) | 12.7 | 10.0 |
| GLM 5.3 Flash | 12.7 | 10.5 |

Six models held or improved. Three dropped: Qwen 3.8 (none), GLM and Qwen 3.5 4b. With 20 claims, a change of one or two claims can be noise, so the drops need the third run before we act on them. Gemma 4 e4b is left out: it failed on 5 of 20 claims in the first shortened run and was stopped in the second.

## Cost and speed

Total cost across the billed models fell from about $0.45 per run to about $0.36 to $0.37. Cost per model moved between runs with the same prompt, so the total is a rough figure. The token count is the solid evidence.

Seconds per claim, on the shortened runs:

- DeepSeek v4.1 Flash: about 48 seconds, about $0.013 per run.
- Qwen 3.8 27B (low): about 0.7 seconds, about $0.05 per run.

## Best model

No single model is best on all three.

- **Accuracy and cost:** DeepSeek v4.1 Flash. It had the highest accuracy (16 of 20) and the lowest cost of the strong models. Its weakness is speed.
- **Speed:** Qwen 3.8 27B (low). It is the fastest by a wide margin and within one claim of DeepSeek, at about four times DeepSeek's cost.

## Failures

We updated `docs/SPEC.md` so that failure states are part of the experiment. A claim that fails (for example a timeout, or a reply that doesn't match the schema) is recorded with the status `fail` and a reason in the rationale. It counts as not right, and it is never recorded as `refer`, which means the model read the claim and a person should look at it. The spec change is on the `week1day4-lab` branch, not in this contribution. Local Ollama calls have a 120-second limit. Gemma 4 e4b and MiMo produced the most failures.

## Notebook changes

- Take the Limits table out of the prompt. The table was in the policy wording, so every prompt carried it. The same numbers are derivable from `data/plans.json` (per-plan limits, the deductible rule and the electronics add-on), so the notebook now looks them up. Each claim's limits are built by `make_limits` and sent only in its own user message. The table is no longer sent with every prompt.
- Record a `fail` row for each failed claim, so one bad claim does not stop the run.
- Save each run as `<timestamp>-shortened-summary.csv` and `<timestamp>-shortened-every-claim.csv`.

The notebook itself is not in this folder. It lives on the `week1day4-lab` branch, and its diff against `main` is too large for this contribution (9 files, about 7,700 lines against a limit of 5 files and 2,000 lines).
