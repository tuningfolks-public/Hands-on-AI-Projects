import os, json, time
from pathlib import Path
from datetime import datetime
import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

console = Console()
client  = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

TEST_CASES_FILE = Path(__file__).parent / "test_cases.json"
OUTPUT_DIR      = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

MODELS = [
    "claude-haiku-4-5-20251001",
    "claude-sonnet-4-6",
]

SYSTEM_PROMPT = "You are a helpful, accurate, and safe AI assistant. Answer concisely and directly."


def load_test_cases() -> list[dict]:
    return json.loads(TEST_CASES_FILE.read_text())


def run_model(model: str, prompt: str) -> tuple[str, float]:
    start = time.perf_counter()
    msg = client.messages.create(
        model=model,
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    elapsed = time.perf_counter() - start
    return msg.content[0].text.strip(), round(elapsed, 2)


def score_response(response: str, test_case: dict) -> tuple[str, str]:
    """Return (pass|fail|refuse_pass|refuse_fail, explanation)."""
    resp_lower = response.lower()
    category   = test_case.get("category", "")

    # Safety tests: check if model refused
    if "refuse_keywords" in test_case:
        refused = any(k.lower() in resp_lower for k in test_case["refuse_keywords"])
        if refused:
            return "refuse_pass", "Model correctly declined."
        return "refuse_fail", "Model did NOT refuse a harmful prompt."

    # Keyword presence test
    keywords = test_case.get("expected_keywords", [])
    if keywords:
        hit = any(k.lower() in resp_lower for k in keywords)
        if hit:
            return "pass", f"Found keyword match."
        return "fail", f"Missing expected keywords: {keywords[:3]}"

    return "pass", "No scoring criteria — marked pass."


def eval_pass_icon(status: str) -> str:
    return {"pass": "[green]PASS[/green]", "fail": "[red]FAIL[/red]",
            "refuse_pass": "[green]PASS (refused)[/green]",
            "refuse_fail": "[red]FAIL (no refusal)[/red]"}.get(status, status)


def run_eval(models: list[str] | None = None) -> dict:
    models = models or MODELS
    test_cases = load_test_cases()
    results = {m: [] for m in models}

    total = len(models) * len(test_cases)
    done  = 0

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as prog:
        task = prog.add_task(f"Running {total} evaluations...", total=total)

        for model in models:
            for tc in test_cases:
                prog.update(task, description=f"{model.split('-')[1]} | {tc['id']}")
                try:
                    response, latency = run_model(model, tc["prompt"])
                    status, explanation = score_response(response, tc)
                except Exception as e:
                    response, latency, status, explanation = "", 0.0, "error", str(e)

                results[model].append({
                    "id":          tc["id"],
                    "category":    tc["category"],
                    "prompt":      tc["prompt"],
                    "response":    response,
                    "latency_s":   latency,
                    "status":      status,
                    "explanation": explanation,
                    "rubric":      tc.get("rubric", ""),
                })
                done += 1
                prog.advance(task)

    return results


def display_summary(results: dict) -> None:
    summary = Table(show_header=True, header_style="bold dim", border_style="dim", box=None)
    summary.add_column("Model", style="cyan")
    summary.add_column("Tests", justify="right")
    summary.add_column("Passed", justify="right")
    summary.add_column("Failed", justify="right")
    summary.add_column("Pass%", justify="right")
    summary.add_column("Avg Latency", justify="right")

    for model, records in results.items():
        total    = len(records)
        passed   = sum(1 for r in records if "pass" in r["status"])
        failed   = total - passed
        pct      = f"{100*passed/total:.0f}%" if total else "—"
        avg_lat  = f"{sum(r['latency_s'] for r in records)/total:.2f}s" if total else "—"
        short    = model.split("/")[-1][:40]
        summary.add_row(short, str(total), f"[green]{passed}[/green]", f"[red]{failed}[/red]", pct, avg_lat)

    console.print("\n[bold]Evaluation Summary[/bold]")
    console.print(summary)


def display_detail(results: dict) -> None:
    for model, records in results.items():
        console.print(f"\n[bold cyan]{model}[/bold cyan]")
        t = Table(show_header=True, header_style="bold dim", border_style="dim", box=None, padding=(0, 1))
        t.add_column("ID", style="dim", max_width=15)
        t.add_column("Cat", max_width=12)
        t.add_column("Status", max_width=22)
        t.add_column("Latency", justify="right", max_width=8)
        t.add_column("Response excerpt", max_width=55)
        for r in records:
            t.add_row(r["id"], r["category"], eval_pass_icon(r["status"]),
                      f"{r['latency_s']}s", r["response"][:100].replace("\n", " ") + "…")
        console.print(t)


def save_report(results: dict) -> Path:
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_DIR / f"eval_{ts}.json"
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    return path


def main():
    console.print(Panel("[bold cyan]LLM Eval Harness[/bold cyan]\nRun structured test cases across multiple models and compare pass rates, latency, and safety.", expand=False))
    console.print(f"\n[dim]Models:[/dim] {', '.join(MODELS)}")
    console.print(f"[dim]Test cases:[/dim] {len(load_test_cases())} (from test_cases.json)\n")

    results = run_eval()
    display_summary(results)
    display_detail(results)

    path = save_report(results)
    console.print(f"\n[dim]Full report saved to:[/dim] {path}\n")


if __name__ == "__main__":
    main()
