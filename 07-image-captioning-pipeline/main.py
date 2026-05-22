import os, json, base64
from pathlib import Path
import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()
client  = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

IMAGES_DIR  = Path(__file__).parent / "images"
OUTPUT_FILE = Path(__file__).parent / "captions.json"

SUPPORTED = {".jpg", ".jpeg", ".png", ".gif", ".webp"}

CAPTION_STYLES = {
    "descriptive": "Write a detailed, objective description of this image in 2-3 sentences. Focus on what is visible: subjects, setting, colors, composition.",
    "social":      "Write a catchy social media caption for this image. Include 3 relevant hashtags at the end. Keep it under 150 characters before hashtags.",
    "alt_text":    "Write concise alt text for this image suitable for a web page. Be descriptive but brief (max 125 characters). Focus on essential content, not decorative details.",
    "metadata":    """Analyze this image and return a JSON object with these fields:
{
  "description": "one sentence description",
  "objects": ["list", "of", "main", "objects"],
  "scene_type": "indoor|outdoor|abstract|document|product|portrait",
  "mood": "one word mood",
  "suggested_tags": ["3", "to", "5", "tags"]
}
Return ONLY valid JSON.""",
}


def encode_image(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    media_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                 ".gif": "image/gif", ".webp": "image/webp"}
    media_type = media_map.get(suffix, "image/jpeg")
    data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
    return data, media_type


def caption_image(path: Path, style: str) -> str:
    prompt = CAPTION_STYLES[style]
    data, media_type = encode_image(path)
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": data}},
                    {"type": "text",  "text": prompt},
                ],
            }
        ],
    )
    return msg.content[0].text.strip()


def process_images(style: str = "descriptive") -> list[dict]:
    images = [p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in SUPPORTED]
    if not images:
        console.print(f"[yellow]No images found in {IMAGES_DIR}[/yellow]")
        console.print("[dim]Add .jpg, .jpeg, .png, .gif, or .webp files to the images/ folder.[/dim]")
        return []

    results = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as prog:
        for img in images:
            task = prog.add_task(f"Processing {img.name}...", total=None)
            try:
                caption = caption_image(img, style)
                record = {"file": img.name, "style": style, "caption": caption}
                if style == "metadata":
                    try:
                        json_start = caption.find("{")
                        json_end   = caption.rfind("}") + 1
                        if json_start != -1:
                            record["parsed"] = json.loads(caption[json_start:json_end])
                    except Exception:
                        pass
                results.append(record)
                prog.update(task, description=f"[green]✓[/green] {img.name}")
            except Exception as e:
                results.append({"file": img.name, "style": style, "error": str(e)})
                prog.update(task, description=f"[red]✗ {img.name}: {e}[/red]")
            prog.stop_task(task)

    return results


def display_results(results: list[dict]) -> None:
    table = Table(show_header=True, header_style="bold dim", border_style="dim", box=None)
    table.add_column("File", style="cyan", max_width=25)
    table.add_column("Caption / Output", max_width=70)
    for r in results:
        if "error" in r:
            table.add_row(r["file"], f"[red]{r['error']}[/red]")
        else:
            table.add_row(r["file"], r["caption"][:200] + ("…" if len(r["caption"]) > 200 else ""))
    console.print(table)


def main():
    console.print(Panel("[bold cyan]Image Captioning Pipeline[/bold cyan]\nGenerates captions, alt text, social posts, or metadata JSON for a folder of images.", expand=False))

    styles = list(CAPTION_STYLES.keys())
    console.print("\n[dim]Caption styles:[/dim]")
    for i, s in enumerate(styles, 1):
        console.print(f"  [cyan]{i}.[/cyan] {s}")

    try:
        choice = console.input("\n[bold]Select style (1-4, default=1):[/bold] ").strip()
        idx = int(choice) - 1 if choice.isdigit() and 1 <= int(choice) <= 4 else 0
    except (ValueError, KeyboardInterrupt):
        idx = 0

    style = styles[idx]
    console.print(f"\n[dim]Using style:[/dim] [cyan]{style}[/cyan]\n")

    results = process_images(style)
    if not results:
        return

    console.print()
    display_results(results)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    console.print(f"\n[dim]Results saved to:[/dim] {OUTPUT_FILE}\n")


if __name__ == "__main__":
    main()
