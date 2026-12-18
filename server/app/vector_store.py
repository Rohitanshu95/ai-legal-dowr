from typing import Any, Dict, List
import chromadb
from app.config import CHROMA_DIR
from langfuse import observe
from langsmith import traceable


_client = None
_collection = None


def get_collection():
    global _client, _collection
    if _client is None:
        _client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        _collection = _client.get_or_create_collection(
            name="litigation_chunks",
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def chunk_pages(doc_name: str, pages: List[Dict[str, Any]], max_chars: int = 1200) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    for p in pages:
        page_num = p["page"]
        text = p["text"].strip()
        if not text:
            continue
        if len(text) <= max_chars:
            chunks.append({"doc_name": doc_name, "page": page_num, "text": f"[{doc_name} - Page {page_num}] {text}"})
        else:
            start = 0
            part = 0
            while start < len(text):
                end = min(start + max_chars, len(text))
                snippet = text[start:end].strip()
                chunks.append({
                    "doc_name": doc_name,
                    "page": page_num,
                    "part": part,
                    "text": f"[{doc_name} - Page {page_num}] {snippet}",
                })
                start = end - 150 if end < len(text) else end
                part += 1
    return chunks


def index_case_chunks(case_no: str, category: str, chunks: List[Dict[str, Any]]) -> int:
    """Strictly isolate chunks by case_no metadata."""
    collection = get_collection()
    # Remove existing chunks for this case_no before re-indexing
    try:
        existing = collection.get(where={"case_no": case_no})
        if existing and existing.get("ids"):
            collection.delete(ids=existing["ids"])
    except Exception:
        pass

    if not chunks:
        return 0

    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[Dict[str, Any]] = []

    for idx, ch in enumerate(chunks):
        ids.append(f"{case_no}::{ch['doc_name']}::p{ch['page']}::{idx}")
        documents.append(ch["text"])
        metadatas.append({
            "case_no": case_no,
            "category": category,
            "doc_name": ch["doc_name"],
            "page": int(ch["page"]),
        })

    # Batch upsert to avoid ChromaDB batch size limits
    batch_size = 100
    for i in range(0, len(ids), batch_size):
        collection.upsert(
            ids=ids[i : i + batch_size],
            documents=documents[i : i + batch_size],
            metadatas=metadatas[i : i + batch_size],
        )
    return len(ids)


@observe(name="retrieve-case-chunks", as_type="retriever")
@traceable(name="query_case_chunks", run_type="retriever")
def query_case_chunks(case_no: str, query: str, top_k: int = 6) -> List[Dict[str, Any]]:
    """Retrieve chunks strictly scoped to a single case_no."""
    collection = get_collection()
    try:
        results = collection.query(
            query_texts=[query],
            n_results=top_k,
            where={"case_no": case_no},
        )
    except Exception:
        return []

    hits: List[Dict[str, Any]] = []
    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    for doc, meta in zip(docs, metas):
        hits.append({
            "text": doc,
            "doc_name": meta.get("doc_name", ""),
            "page": meta.get("page", 1),
            "case_no": meta.get("case_no", case_no),
        })
    return hits


@observe(name="retrieve-precedent-chunks", as_type="retriever")
@traceable(name="query_other_cases", run_type="retriever")
def query_other_cases(case_no: str, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Retrieve precedent chunks from other cases when explicitly requested."""
    collection = get_collection()
    try:
        results = collection.query(
            query_texts=[query],
            n_results=top_k,
            where={"case_no": {"$ne": case_no}},
        )
    except Exception:
        return []

    hits: List[Dict[str, Any]] = []
    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    for doc, meta in zip(docs, metas):
        hits.append({
            "text": doc,
            "doc_name": meta.get("doc_name", ""),
            "page": meta.get("page", 1),
            "case_no": meta.get("case_no", ""),
        })
    return hits
