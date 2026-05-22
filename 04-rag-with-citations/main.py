import os, json
from pathlib import Path
from typing import Optional
import anthropic
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint

console = Console()
client  = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

DOCS_DIR    = Path(__file__).parent / "docs"
CHUNK_SIZE  = 400   # tokens approx (chars / 4)
CHUNK_OVERLAP = 50
TOP_K       = 3

embedding_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
chroma       = chromadb.PersistentClient(path=str(Path(__file__).parent / ".chroma"))
collection   = chroma.get_or_create_collection("docs", embedding_function=embedding_fn)


def chunk_text(text: str, source: str) -> list[dict]:
    words = text.split()
    chunks, i = [], 0
    while i < len(words):
        chunk = " ".join(words[i : i + CHUNK_SIZE])
        chunks.append({"text": chunk, "source": source, "chunk_idx": len(chunks)})
        i += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def ingest_docs():
    if not DOCS_DIR.exists():
        DOCS_DIR.mkdir()
        console.print("[yellow]Created docs/ — add .txt or .pdf files and restart.[/yellow]")
        return

    files = list(DOCS_DIR.glob("*.txt")) + list(DOCS_DIR.glob("*.pdf"))
    if not files:
        console.print("[yellow]No documents found in docs/ — add some .txt files.[/yellow]")
        return

    existing = set(collection.get()["ids"]) if collection.count() > 0 else set()

    for path in files:
        if path.suffix == ".pdf":
            try:
                from pypdf import PdfReader
                text = "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
            except Exception as e:
                console.print(f"[red]Could not read {path.name}: {e}[/red]")
                continue
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")

        chunks = chunk_text(text, path.name)
        new_chunks = [c for c in chunks if f"{c['source']}_{c['chunk_idx']}" not in existing]

        if new_chunks:
            collection.add(
                ids=[f"{c['source']}_{c['chunk_idx']}" for c in new_chunks],
                documents=[c["text"] for c in new_chunks],
                metadatas=[{"source": c["source"], "chunk_idx": c["chunk_idx"]} for c in new_chunks],
            )
            console.print(f"[green]Ingested {len(new_chunks)} chunks from {path.name}[/green]")


def answer(question: str) -> Optional[dict]:
    if collection.count() == 0:
        console.print("[red]No documents ingested. Add files to docs/ and restart.[/red]")
        return None

    results = collection.query(query_texts=[question], n_results=min(TOP_K, collection.count()))
    chunks  = results["documents"][0]
    metas   = results["metadatas"][0]

    context = "\n\n".join(
        f"[Source {i+1}: {m['source']} chunk {m['chunk_idx']}]\n{c}"
        for i, (c, m) in enumerate(zip(chunks, metas))
    )

    prompt = f"""Answer the question using ONLY the context below. If the answer is not in the context, say "I don't have enough information."

At the end of your answer, output a JSON block like this:
{{"confidence": 0.85, "reasoning": "One sentence on why you are or aren't confident."}}

Context:
{context}

Question: {question}"""

    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = msg.content[0].text.strip()
    confidence = 0.0
    reasoning  = ""
    answer_text = raw

    try:
        json_start = raw.rfind("{")
        json_end   = raw.rfind("}") + 1
        if json_start != -1:
            meta        = json.loads(raw[json_start:json_end])
            confidence  = meta.get("confidence", 0.0)
            reasoning   = meta.get("reasoning", "")
            answer_text = raw[:json_start].strip()
    except Exception:
        pass

    return {
        "answer":     answer_text,
        "confidence": confidence,
        "reasoning":  reasoning,
        "sources":    metas,
        "chunks":     chunks,
    }


def main():
    console.print(Panel("[bold cyan]RAG Pipeline with Source Citations[/bold cyan]\nType a question or 'quit' to exit.", expand=False))

    console.print("\n[dim]Ingesting documents...[/dim]")
    ingest_docs()

    if collection.count() == 0:
        return

    console.print(f"[green]{collection.count()} chunks indexed[/green] — ready for questions.\n")

    while True:
        try:
            question = console.input("[bold]Q:[/bold] ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not question or question.lower() in ("quit", "exit", "q"):
            break

        result = answer(question)
        if not result:
            continue

        console.print(f"\n[bold white]Answer:[/bold white]\n{result['answer']}\n")

        src_table = Table(show_header=True, header_style="bold dim", border_style="dim", box=None)
        src_table.add_column("Source", style="cyan")
        src_table.add_column("Chunk")
        src_table.add_column("Excerpt", max_width=60)
        for meta, chunk in zip(result["sources"], result["chunks"]):
            src_table.add_row(meta["source"], str(meta["chunk_idx"]), chunk[:80] + "…")

        console.print(src_table)
        conf_color = "green" if result["confidence"] >= 0.7 else "yellow" if result["confidence"] >= 0.4 else "red"
        console.print(f"\n[{conf_color}]Confidence: {result['confidence']:.2f}[/{conf_color}]  {result['reasoning']}\n")


if __name__ == "__main__":
    main()
