import os, csv, json
from pathlib import Path
from datetime import datetime, timedelta
import random
import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()
client  = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

OUTPUT_DIR  = Path(__file__).parent / "seed_data"
OUTPUT_DIR.mkdir(exist_ok=True)

DATASETS = {
    "support_tickets": {
        "description": "Customer support tickets for a SaaS product",
        "count": 30,
        "fields": ["ticket_id", "created_at", "category", "priority", "subject", "body", "sentiment", "resolved"],
        "prompt": """Generate {n} realistic customer support tickets for a B2B SaaS analytics platform.
Return a JSON array. Each item must have:
- ticket_id: "TKT-{random 4-digit number}"
- created_at: ISO 8601 date in 2024, random within the year
- category: one of ["billing", "bug", "feature_request", "onboarding", "performance"]
- priority: one of ["low", "medium", "high", "critical"]
- subject: short subject line (max 80 chars)
- body: 2-3 sentence ticket body from the customer
- sentiment: one of ["positive", "neutral", "negative", "frustrated"]
- resolved: true or false

Return ONLY valid JSON array, no markdown, no commentary.""",
    },
    "product_reviews": {
        "description": "E-commerce product reviews for AI hardware",
        "count": 20,
        "fields": ["review_id", "product", "rating", "title", "review", "verified", "helpful_votes", "date"],
        "prompt": """Generate {n} realistic product reviews for AI accelerator hardware (GPU cards, TPU pods, inference cards).
Return a JSON array. Each item must have:
- review_id: "REV-{random 5-digit number}"
- product: one of ["NovaTensor X1", "InferenceCore 4090", "AI-Blade Pro", "EdgeTPU v5", "SpeedChip Ultra"]
- rating: integer 1–5
- title: short review title
- review: 3-5 sentence authentic review
- verified: true or false
- helpful_votes: integer 0–150
- date: ISO date string in 2024

Return ONLY valid JSON array, no markdown.""",
    },
    "user_personas": {
        "description": "Marketing user personas for an AI tools company",
        "count": 10,
        "fields": ["persona_id", "name", "role", "company_size", "pain_points", "goals", "tools_used", "budget_usd"],
        "prompt": """Generate {n} detailed B2B buyer personas for an AI productivity tools company.
Return a JSON array. Each item must have:
- persona_id: "P-{01 to 10 zero-padded}"
- name: realistic full name
- role: job title (e.g. "Head of Data Science", "VP Engineering")
- company_size: one of ["1-50", "51-200", "201-1000", "1000+"]
- pain_points: array of 3 specific pain points as strings
- goals: array of 3 professional goals as strings
- tools_used: array of 3-5 current tools
- budget_usd: annual software budget as integer

Return ONLY valid JSON array, no markdown.""",
    },
}


def generate_dataset(name: str, spec: dict) -> list[dict]:
    prompt = spec["prompt"].replace("{n}", str(spec["count"]))
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()
    return json.loads(raw)


def save_csv(data: list[dict], path: Path) -> None:
    if not data:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def save_json(data: list[dict], path: Path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    console.print(Panel("[bold cyan]Synthetic Data Generator[/bold cyan]\nUses Claude to generate realistic seed datasets for development and testing.", expand=False))
    console.print("\n[dim]Available datasets:[/dim]")
    for k, v in DATASETS.items():
        console.print(f"  [cyan]{k}[/cyan] — {v['description']} ({v['count']} records)")
    console.print()

    choices = list(DATASETS.keys())
    console.print("Generating all datasets...\n")

    for name, spec in DATASETS.items():
        with Progress(SpinnerColumn(), TextColumn(f"[yellow]{name}[/yellow] — generating {spec['count']} records..."), console=console) as p:
            task = p.add_task("gen", total=None)
            try:
                data = generate_dataset(name, spec)
                csv_path  = OUTPUT_DIR / f"{name}.csv"
                json_path = OUTPUT_DIR / f"{name}.json"
                save_csv(data, csv_path)
                save_json(data, json_path)
                p.stop()
                console.print(f"[green]✓[/green] {name}: {len(data)} records → {csv_path.name} + {json_path.name}")
            except Exception as e:
                p.stop()
                console.print(f"[red]✗ {name}: {e}[/red]")

    console.print(f"\n[dim]Output saved to:[/dim] {OUTPUT_DIR}\n")


if __name__ == "__main__":
    main()
