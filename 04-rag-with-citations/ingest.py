from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

EMBED_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 400
OVERLAP = 50


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    words = text.split()
    if len(words) <= chunk_size:
        return [text]
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start += chunk_size - overlap
    return chunks


def embed_and_store(docs_dir: Path, collection: chromadb.Collection) -> int:
    model = SentenceTransformer(EMBED_MODEL)
    total = 0
    for doc_path in sorted(docs_dir.glob("*.txt")):
        text = doc_path.read_text(encoding="utf-8")
        chunks = chunk_text(text)
        source = doc_path.name
        embeddings = model.encode(chunks).tolist()
        ids = [f"{source}::chunk{i}" for i in range(len(chunks))]
        metadatas = [{"source": source, "chunk_id": i} for i in range(len(chunks))]
        collection.add(documents=chunks, embeddings=embeddings, ids=ids, metadatas=metadatas)
        total += len(chunks)
    return total


def get_or_create_collection(persist_dir: str = "./chroma_db") -> tuple[chromadb.Collection, bool]:
    client = chromadb.PersistentClient(path=persist_dir)
    existing = [c.name for c in client.list_collections()]
    already_exists = "rag_docs" in existing
    collection = client.get_or_create_collection("rag_docs", metadata={"hnsw:space": "cosine"})
    return collection, already_exists
