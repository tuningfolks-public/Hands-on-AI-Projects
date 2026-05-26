# Project 16 — Multi-Agent Debate

Two AI agents argue opposing sides of a real business decision. A third agent reads the full transcript and delivers a reasoned verdict. Runs entirely local — no API keys, no cloud costs.

---

## What it does

- **Proponent agent** argues FOR the decision
- **Opponent agent** argues AGAINST, rebutting each round
- **Judge agent** reads the full transcript and returns a structured verdict with confidence score, strongest arguments from each side, and the key uncertainty that would change the outcome
- Ships with 3 real business cases: AI support replacement, build-vs-buy LLM, shipping a black-box AI feature

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.9+ | `python --version` |
| Ollama | any | Already installed — runs models locally |
| mistral model | latest | See Step 1 |

---

## Setup

### Step 1 — Pull the Mistral model (if not already done)

```bash
ollama pull mistral
```

Verify it's available:
```bash
ollama list
# Should show: mistral:latest
```

### Step 2 — Start Ollama (if not running)

```bash
ollama serve
```

Leave this running in a separate terminal, or it starts automatically on Mac.

### Step 3 — Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate      # Mac/Linux
.venv\Scripts\activate.bat     # Windows CMD
```

### Step 4 — Install dependencies

```bash
pip install -r requirements.txt
```

---

## Run a debate

Three sample topics are included in `topics/`:

```bash
# Should we replace our support team with AI?
python main.py --file topics/replace_support_team.txt --rounds 3

# Should we build our own LLM or keep using APIs?
python main.py --file topics/build_vs_buy_llm.txt --rounds 3

# Should we ship an AI feature we can't explain?
python main.py --file topics/ship_black_box.txt --rounds 2
```

Run on any custom question:
```bash
python main.py --topic "Should we acquire this startup or build the feature ourselves?" --rounds 3
```

Use a different Ollama model:
```bash
python main.py --file topics/build_vs_buy_llm.txt --model llama3.1
```

### Options

| Flag | Default | Description |
|---|---|---|
| `--topic` | — | Debate question as a string |
| `--file` | — | Path to a `.txt` topic file |
| `--rounds` | 3 | Number of debate rounds (max 5) |
| `--model` | mistral | Any model installed in Ollama |
| `--pro` | topic text | Label for the FOR position |
| `--con` | topic text | Label for the AGAINST position |

---

## Expected output

```
╭─────────────────────────────────────────────────────╮
│  Multi-Agent Debate                                 │
│  Should we replace our support team with AI?        │
│  Rounds: 3  |  Model: mistral  |  FOR vs AGAINST    │
╰─────────────────────────────────────────────────────╯

──────────────── Round 1 ────────────────

┌─ FOR ──────────────────────────────────────────────┐
│  At $65k/year vs $660k for 12 agents, the ROI is   │
│  immediate. The 65% automation rate means agents   │
│  focus only on high-value escalations...           │
└────────────────────────────────────────────────────┘

┌─ AGAINST ──────────────────────────────────────────┐
│  The 35% the AI fails on are your most at-risk     │
│  customers — already frustrated, now hitting a     │
│  bot wall. Churn at 4.2% only needs to grow...     │
└────────────────────────────────────────────────────┘

... rounds 2 and 3 ...

══ JUDGE'S VERDICT ══════════════════════════════════

  Decision:    AGAINST  (confidence: 74%)

  Reasoning:   The Opponent consistently tied arguments
               to concrete churn risk on the exact
               customers the business can least afford
               to lose.

  Strongest FOR:      $595k annual savings with a clear
                      escalation path for complex cases.
  Strongest AGAINST:  35% failure rate is concentrated
                      on high-value, high-churn-risk customers.

  Key uncertainty:    Actual churn delta from AI failures
                      vs. human handling is unknown.

Full debate saved to: debate_should_we_replace_our_support_team_20260526.md
```

---

## Add your own topic

Create a `.txt` file with:
1. The decision question as the first line
2. A `Context:` block with relevant numbers, constraints, and stakeholders

```
Should we migrate our database from PostgreSQL to MongoDB?

Context:
- Current: PostgreSQL, 3 years old, 180GB, 12 tables with complex joins
- Pain point: reporting queries taking 8+ seconds, affecting dashboard UX
- Team: 4 backend engineers, none with MongoDB production experience
- Timeline: 6-month migration estimate from the team
```

Then run:
```bash
python main.py --file my_topic.txt --rounds 3
```

---

## Run the tests

All 31 tests mock Ollama — no model needs to be running:

```bash
python -m pytest tests/ -v
```

---

## Project structure

```
16-multi-agent-debate/
├── main.py          # CLI entrypoint — rich output, saves debate to output/
├── agents.py        # ProponentAgent, OpponentAgent, JudgeAgent (Ollama-backed)
├── debate.py        # DebateRound, DebateSession, transcript builder
├── requirements.txt
├── README.md
├── topics/
│   ├── replace_support_team.txt   # AI vs human support agents
│   ├── build_vs_buy_llm.txt       # Build own LLM vs API
│   └── ship_black_box.txt         # Ship unexplainable AI feature
├── output/          # Saved debate transcripts (Markdown)
└── tests/
    ├── test_agents.py   # Agent role adherence, JSON retry, fence stripping
    ├── test_debate.py   # Round sequencing, transcript accumulation, callbacks
    └── test_topics.py   # Topic file existence and content checks
```

---

## Troubleshooting

**`ollama.ResponseError: model not found`**
→ Run `ollama pull mistral` and wait for the download to complete (~4GB).

**`Connection refused` error**
→ Ollama isn't running. Start it with `ollama serve` in a separate terminal.

**Slow responses**
→ Mistral 7B needs ~8GB RAM. Close other apps. Responses take 5–15s per turn on CPU-only.

**Judge returns invalid JSON**
→ The tool retries once automatically with the error context appended. If it fails twice, try `--rounds 2` to reduce transcript length.

---

## Cost

**$0.00** — runs entirely on your machine via Ollama. No API keys. No cloud billing.
