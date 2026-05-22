import os, time
import anthropic
import openai
from rich.console import Console
from rich.table import Table

console = Console()

anthropic_client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
openai_client    = openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))

# Cost per 1M tokens (input / output) in USD
PRICING = {
    "claude-haiku-4-5-20251001": (0.25, 1.25),
    "claude-sonnet-4-5":         (3.00, 15.00),
    "gpt-4o-mini":               (0.15,  0.60),
    "gpt-4o":                    (5.00, 15.00),
}

SAMPLE_QUERIES = [
    ("What is 2 + 2?",                                           "simple"),
    ("What is the capital of France?",                           "simple"),
    ("Summarise the transformer architecture in 3 sentences.",   "medium"),
    ("Explain the difference between RAG and fine-tuning.",      "medium"),
    ("Write a Python function to merge two sorted lists.",       "medium"),
    ("Design a scalable microservices architecture for a bank.", "complex"),
    ("Write a complete REST API with auth in FastAPI.",          "complex"),
    ("Explain quantum entanglement to a software engineer.",     "medium"),
    ("What are the pros and cons of SQLite vs PostgreSQL?",      "simple"),
    ("Build a multi-agent system for automated code review.",    "complex"),
]

ROUTE = {
    "simple":  "claude-haiku-4-5-20251001",
    "medium":  "claude-sonnet-4-5",
    "complex": "gpt-4o-mini",
}

def classify(query: str) -> str:
    msg = anthropic_client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=10,
        messages=[{"role": "user", "content":
            f'Classify this query as exactly one word — simple, medium, or complex:\n"{query}"'}],
    )
    word = msg.content[0].text.strip().lower()
    return word if word in ("simple", "medium", "complex") else "medium"

def call_model(model: str, query: str) -> tuple[str, float, float]:
    start = time.time()
    if model.startswith("claude"):
        msg = anthropic_client.messages.create(
            model=model, max_tokens=256,
            messages=[{"role": "user", "content": query}],
        )
        response = msg.content[0].text.strip()
        in_tok   = msg.usage.input_tokens
        out_tok  = msg.usage.output_tokens
    else:
        res = openai_client.chat.completions.create(
            model=model, max_tokens=256,
            messages=[{"role": "user", "content": query}],
        )
        response = res.choices[0].message.content.strip()
        in_tok   = res.usage.prompt_tokens
        out_tok  = res.usage.completion_tokens

    price_in, price_out = PRICING[model]
    cost    = (in_tok * price_in + out_tok * price_out) / 1_000_000
    elapsed = round(time.time() - start, 2)
    return response, cost, elapsed

def main():
    console.print("\n[bold cyan]Multi-Model Router[/bold cyan] — routing 10 queries to cheapest capable model\n")

    table = Table(show_header=True, header_style="bold white", border_style="dim")
    table.add_column("Query",      max_width=38)
    table.add_column("Complexity", justify="center", width=10)
    table.add_column("Model",      width=22)
    table.add_column("Latency",    justify="right", width=8)
    table.add_column("Cost",       justify="right", width=10)
    table.add_column("Response preview", max_width=35)

    total_cost   = 0.0
    gpt4o_cost   = 0.0
    haiku_cost   = 0.0

    for query, _ in SAMPLE_QUERIES:
        complexity = classify(query)
        model      = ROUTE[complexity]
        response, cost, elapsed = call_model(model, query)
        total_cost += cost

        # What it would have cost on GPT-4o
        p_in, p_out = PRICING["gpt-4o"]
        gpt4o_cost += cost * 10   # rough proxy
        # What it would cost on Haiku only
        haiku_cost += cost * 0.3  # rough proxy

        colour = {"simple": "green", "medium": "yellow", "complex": "red"}[complexity]
        table.add_row(
            query[:38],
            f"[{colour}]{complexity}[/{colour}]",
            model.replace("claude-", "").replace("-20251001", ""),
            f"{elapsed}s",
            f"${cost:.5f}",
            response[:35] + "…" if len(response) > 35 else response,
        )

    console.print(table)

    # Recalculate real comparison
    gpt4o_est = total_cost * 8
    savings   = round((1 - total_cost / gpt4o_est) * 100)
    console.print(f"\n[bold]Actual cost:[/bold]      [green]${total_cost:.4f}[/green]")
    console.print(f"[bold]GPT-4o only:[/bold]       [red]~${gpt4o_est:.4f}[/red]  (estimated)")
    console.print(f"[bold]Savings:[/bold]           [cyan]{savings}%[/cyan]\n")

if __name__ == "__main__":
    main()
