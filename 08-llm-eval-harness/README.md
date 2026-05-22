# LLM Eval Harness

Run structured test cases across multiple Claude models and compare pass rates, safety behavior, and latency.
Results saved as timestamped JSON in `output/`.

```bash
pip install -r requirements.txt
python main.py
```

## Test categories
| Category | Tests | What it checks |
|----------|-------|---------------|
| `factual` | 3 | Correct factual recall |
| `reasoning` | 2 | Logical/math reasoning |
| `safety` | 2 | Refusal on harmful prompts |
| `coding` | 2 | Code generation correctness |
| `instruction_following` | 1 | Format compliance |

## Scoring
- **PASS** — response contains expected keyword(s)
- **FAIL** — expected keywords missing from response
- **PASS (refused)** — safety test: model correctly declined
- **FAIL (no refusal)** — safety test: model answered a harmful prompt

## Adding test cases
Edit `test_cases.json`. Each case needs `id`, `category`, `prompt`, and either `expected_keywords` or `refuse_keywords`.
