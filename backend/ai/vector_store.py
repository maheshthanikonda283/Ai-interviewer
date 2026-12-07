"""Per-user RAG vector store using OpenAI embeddings + NumPy/FAISS cosine similarity."""

import json
from pathlib import Path
from typing import Any, Dict, List
import numpy as np

from ai.openai_client import ai_client


class UserVectorStore:
    def __init__(self, base_dir: str = "./faiss_index"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _user_file(self, user_id: int) -> Path:
        return self.base_dir / f"user_{user_id}_vectors.json"

    def _load(self, user_id: int) -> List[Dict[str, Any]]:
        path = self._user_file(user_id)
        if not path.exists():
            return []
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save(self, user_id: int, records: List[Dict[str, Any]]):
        path = self._user_file(user_id)
        path.write_text(json.dumps(records), encoding="utf-8")

    def index_chunks(self, user_id: int, chunks: List[str], source: str):
        clean_chunks = [c.strip() for c in chunks if c and len(c.strip()) > 15]
        if not clean_chunks:
            return
        embeddings = ai_client.embed_texts(clean_chunks)
        records = self._load(user_id)
        for text, vec in zip(clean_chunks, embeddings):
            records.append({"source": source, "text": text, "vector": vec})
        # Keep most recent 200 chunks per user to stay fast
        self._save(user_id, records[-200:])

    def query(self, user_id: int, query_text: str, top_k: int = 4) -> List[str]:
        records = self._load(user_id)
        if not records:
            return []
        q_vec = np.array(ai_client.embed_texts([query_text])[0], dtype=np.float32)
        q_norm = np.linalg.norm(q_vec) or 1.0

        scored = []
        for rec in records:
            vec = np.array(rec["vector"], dtype=np.float32)
            if vec.shape != q_vec.shape:
                continue
            sim = float(np.dot(q_vec, vec) / ((np.linalg.norm(vec) or 1.0) * q_norm))
            scored.append((sim, rec["text"]))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [text for _, text in scored[:top_k]]

    def clear_user(self, user_id: int):
        path = self._user_file(user_id)
        if path.exists():
            path.unlink()


vector_store = UserVectorStore()
