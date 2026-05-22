# Synthetic Data Generator

Generate realistic CSV + JSON seed datasets using Claude — no manual data entry, no privacy concerns.
Supports multiple dataset types out of the box: support tickets, product reviews, user personas.

```bash
pip install -r requirements.txt
python main.py
```

Output saved to `seed_data/` as both `.csv` and `.json`.

## Datasets included
| Dataset | Records | Description |
|---------|---------|-------------|
| `support_tickets` | 30 | B2B SaaS customer support tickets |
| `product_reviews` | 20 | AI hardware product reviews |
| `user_personas` | 10 | B2B buyer personas for AI tools company |

## Adding a new dataset
Add an entry to the `DATASETS` dict in `main.py` with `description`, `count`, and `prompt`.
The prompt must instruct Claude to return a valid JSON array with no markdown fences.
