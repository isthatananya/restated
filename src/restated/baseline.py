"""Vector RAG baseline: ONE shared index over every page of every doc (FinanceBench "shared vector store").

Chunks: ~512 tokens, 64 overlap, within a page so every chunk cites doc#page.
Embeddings: BAAI/bge-small-en-v1.5 on CPU, cosine via FAISS inner product on normalized vectors.
The LLM sees each chunk with a [doc_name p.N] label (the same citation labels Restated gets).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # bge v1.5 query instruction


def chunk_pages(pages: list[dict], size: int, overlap: int) -> list[dict]:
    chunks = []
    step = size - overlap
    for p in pages:
        toks = ENC.encode(p["text"])
        if len(toks) < 20:
            continue
        for start in range(0, max(1, len(toks) - overlap), step):
            piece = toks[start:start + size]
            chunks.append({"doc_name": p["doc_name"], "page": p["page"], "text": ENC.decode(piece),
                           "n_tokens": len(piece)})
            if start + size >= len(toks):
                break
    return chunks


class VectorIndex:
    def __init__(self, model_name: str, index_dir: Path):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name, device="cpu")
        self.dir = index_dir
        self.chunks: list[dict] = []
        self.index = None

    def build(self, chunks: list[dict], batch_size: int = 64) -> None:
        import faiss
        self.chunks = chunks
        emb = self.model.encode([c["text"] for c in chunks], batch_size=batch_size,
                                normalize_embeddings=True, show_progress_bar=True,
                                convert_to_numpy=True).astype("float32")
        self.dir.mkdir(parents=True, exist_ok=True)
        np.save(self.dir / "emb.npy", emb)
        with open(self.dir / "chunks.jsonl", "w") as f:
            for c in chunks:
                f.write(json.dumps(c) + "\n")
        self.index = faiss.IndexFlatIP(emb.shape[1])
        self.index.add(emb)

    def load(self) -> bool:
        import faiss
        if not (self.dir / "emb.npy").exists():
            return False
        emb = np.load(self.dir / "emb.npy")
        self.chunks = [json.loads(line) for line in open(self.dir / "chunks.jsonl")]
        self.index = faiss.IndexFlatIP(emb.shape[1])
        self.index.add(emb)
        return True

    def search(self, query: str, k: int) -> list[dict]:
        q = self.model.encode([QUERY_PREFIX + query], normalize_embeddings=True,
                              convert_to_numpy=True).astype("float32")
        scores, idx = self.index.search(q, k)
        return [{**self.chunks[i], "score": float(s)} for s, i in zip(scores[0], idx[0]) if i >= 0]


class ApiVectorIndex(VectorIndex):
    """Same shared index, embeddings from text-embedding-3-small via the router (CPU fallback was too slow)."""

    def __init__(self, llm, model: str, price_per_m: float, index_dir: Path):
        self.llm, self.emb_model, self.price = llm, model, price_per_m
        self.dir = index_dir
        self.chunks, self.index = [], None

    def _embed(self, texts: list[str]) -> np.ndarray:
        from concurrent.futures import ThreadPoolExecutor
        batches = [texts[i:i + 128] for i in range(0, len(texts), 128)]
        with ThreadPoolExecutor(max_workers=6) as ex:
            out = list(ex.map(lambda b: self.llm.embed(b, self.emb_model, self.price, tag="baseline_embed"), batches))
        e = np.array([v for b in out for v in b], dtype="float32")
        return e / np.linalg.norm(e, axis=1, keepdims=True)

    def build(self, chunks: list[dict], batch_size: int = 128) -> None:
        import faiss
        self.chunks = chunks
        emb = self._embed([c["text"] for c in chunks])
        self.dir.mkdir(parents=True, exist_ok=True)
        np.save(self.dir / "emb.npy", emb)
        with open(self.dir / "chunks.jsonl", "w") as f:
            for c in chunks:
                f.write(json.dumps(c) + "\n")
        self.index = faiss.IndexFlatIP(emb.shape[1])
        self.index.add(emb)

    def search(self, query: str, k: int) -> list[dict]:
        q = self._embed([query])
        scores, idx = self.index.search(q, k)
        return [{**self.chunks[i], "score": float(s)} for s, i in zip(scores[0], idx[0]) if i >= 0]


def format_context(hits: list[dict], max_tokens: int) -> str:
    parts, used = [], 0
    for h in hits:
        n = h.get("n_tokens") or len(ENC.encode(h["text"]))
        if used + n > max_tokens:
            break
        parts.append(f"[{h['doc_name']} p.{h['page']}]\n{h['text']}")
        used += n
    return "\n\n---\n\n".join(parts)
