# Project 01 — Structured Output Extractor

Extract typed, validated data from any freeform text using Claude + Pydantic.
Works on invoices, articles, and feedback — swap in your own schema in 10 lines.

---

## What it does

Paste in any messy text (an invoice, a news article, a customer review) and the tool calls
Claude to extract structured fields, validates them against a Pydantic schema, and prints a
side-by-side table in your terminal. If Claude returns malformed JSON, the tool retries once
automatically with the error context appended.

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.9+ | Check with `python --version` |
| pip | any | Comes with Python |
| Anthropic API key | — | Free tier works — see step 2 |

---

## Setup

### Step 1 — Clone or download the project

If you have the full repo:
```bash
cd 01-structured-output-extractor
```

If you downloaded just this folder, navigate into it:
```bash
cd path/to/01-structured-output-extractor
```

---

### Step 2 — Get your Anthropic API key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Sign up or log in
3. Click **API Keys** in the left sidebar
4. Click **Create Key**, give it a name (e.g. `hands-on-ai`), copy the key

The key looks like: `sk-ant-api03-...`

> Keep this key secret — never commit it to git.

---

### Step 3 — Set your API key as an environment variable

**Mac / Linux (terminal session):**
```bash
export ANTHROPIC_API_KEY="sk-ant-api03-your-key-here"
```

**Mac / Linux (permanent — add to your shell profile):**
```bash
echo 'export ANTHROPIC_API_KEY="sk-ant-api03-your-key-here"' >> ~/.zshrc
source ~/.zshrc
```

**Windows (Command Prompt):**
```cmd
set ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
```

**Windows (PowerShell):**
```powershell
$env:ANTHROPIC_API_KEY="sk-ant-api03-your-key-here"
```

Verify it is set:
```bash
echo $ANTHROPIC_API_KEY   # Mac/Linux
echo %ANTHROPIC_API_KEY%  # Windows CMD
```

---

### Step 4 — Create a virtual environment (recommended)

```bash
python -m venv .venv
```

Activate it:
```bash
# Mac / Linux
source .venv/bin/activate

# Windows CMD
.venv\Scripts\activate.bat

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Your prompt will change to show `(.venv)` when active.

---

### Step 5 — Install dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `anthropic` — Claude API client
- `pydantic` — schema validation
- `rich` — terminal output formatting

---

## Run it

Three sample files are included. Pick a schema and a file:

```bash
# Extract invoice fields
python main.py --schema invoice --file samples/invoice.txt

# Extract news article metadata
python main.py --schema article --file samples/article.txt

# Extract customer feedback sentiment + topics
python main.py --schema feedback --file samples/feedback.txt
```

### Expected output

```
Extracting invoice fields from samples/invoice.txt...

┌─ Raw Input (excerpt) ──────────────────┐  ┌─ Extracted Fields ─────────────────────┐
│ INVOICE                                │  │ invoice_number   1042                  │
│                                        │  │ date             2025-01-05            │
│ Invoice #1042                          │  │ vendor_name      Acme Software         │
│ Date: January 5, 2025                  │  │ total_amount     4250.0                │
│ Due Date: January 20, 2025 ...         │  │ due_date         2025-01-20            │
└────────────────────────────────────────┘  │ currency         USD                   │
                                            └────────────────────────────────────────┘
```

---

## Use your own text file

Point `--file` at any `.txt` file on your machine:

```bash
python main.py --schema invoice --file ~/Documents/my-invoice.txt
python main.py --schema feedback --file ~/Downloads/review.txt
```

---

## Add your own schema

Open `schemas.py` and add a new Pydantic class:

```python
class JobPosting(BaseModel):
    job_title: str
    company: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    required_skills: list[str] = Field(default_factory=list)
    remote: Optional[bool] = None
```

Then register it in `main.py`:

```python
# In the SCHEMAS dict:
SCHEMAS = {
    "invoice":  Invoice,
    "article":  NewsArticle,
    "feedback": Feedback,
    "job":      JobPosting,   # ← add this line
}

# In the SCHEMA_PROMPTS dict:
SCHEMA_PROMPTS = {
    ...
    "job": "Extract job posting details from the following text.",
}
```

Run it:
```bash
python main.py --schema job --file samples/job_posting.txt
```

---

## Run the tests

No API key needed — all tests mock the Claude API.

```bash
pip install pytest   # if not already installed
python -m pytest tests/ -v
```

Expected: **30 passed**

---

## Project structure

```
01-structured-output-extractor/
├── main.py              # CLI entrypoint — arg parsing, Claude call, rich output
├── schemas.py           # Pydantic models: Invoice, NewsArticle, Feedback
├── requirements.txt     # Python dependencies
├── README.md            # This file
├── case-study.html      # Full project case study (open in browser)
├── samples/
│   ├── invoice.txt      # Sample invoice document
│   ├── article.txt      # Sample news article
│   └── feedback.txt     # Sample customer review
└── tests/
    ├── conftest.py          # Shared pytest fixtures
    ├── test_schemas.py      # Pydantic model unit tests
    ├── test_samples.py      # Sample file existence + content checks
    └── test_extraction.py   # Extraction + retry logic (mocked Claude)
```

---

## Troubleshooting

**`ANTHROPIC_API_KEY` not set error**
```
Error: ANTHROPIC_API_KEY environment variable not set.
```
→ Follow Step 3 above. Make sure you set the variable in the same terminal session you run the script in.

**`ModuleNotFoundError: No module named 'anthropic'`**
→ You are outside the virtual environment or skipped Step 5. Run `pip install -r requirements.txt`.

**`ValidationError` on retry**
→ The model returned something Claude could not self-correct. Try running again — or check that your input file is in English and contains the expected type of content.

**API rate limit error**
→ You have exceeded the free tier limit. Wait a minute and retry, or check your usage at [console.anthropic.com](https://console.anthropic.com).

---

## Cost

This project uses `claude-haiku-4-5-20251001`, the cheapest Claude model.

| Operation | Approximate cost |
|---|---|
| Single extraction | ~$0.0001–0.0003 |
| 100 extractions | ~$0.01–0.03 |

Running the test suite costs **$0.00** — all tests mock the API.
