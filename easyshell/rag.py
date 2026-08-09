from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import ollama
from .schemas import CommandRecord, RetrievedCommand

class CommandIndex:
    def __init__(self, records: list[CommandRecord], embed_model: str, cache_dir: Path):
        self.records = records
        self.embed_model = embed_model
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.matrix = self._load_or_build()

    def _text(self, r: CommandRecord) -> str:
        examples = "; ".join(r.examples)
        return f"Command: {r.name}\nDescription: {r.description}\nCategory: {r.category}\nExamples: {examples}"

    def _load_or_build(self) -> np.ndarray:
        vec_path = self.cache_dir / "embeddings.npy"
        meta_path = self.cache_dir / "embedding_meta.json"
        fingerprint = [r.model_dump() for r in self.records]
        if vec_path.exists() and meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("model") == self.embed_model and meta.get("records") == fingerprint:
                return np.load(vec_path)
        texts = [self._text(r) for r in self.records]
        response = ollama.embed(model=self.embed_model, input=texts)
        matrix = np.asarray(response["embeddings"], dtype=np.float32)
        # Ollama returns normalized vectors, but normalize defensively.
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        matrix = matrix / np.clip(norms, 1e-12, None)
        np.save(vec_path, matrix)
        meta_path.write_text(json.dumps({"model": self.embed_model, "records": fingerprint}, indent=2), encoding="utf-8")
        return matrix

    def search(self, query: str, top_k: int = 6) -> list[RetrievedCommand]:
        response = ollama.embed(model=self.embed_model, input=query)
        q = np.asarray(response["embeddings"][0], dtype=np.float32)
        q = q / max(np.linalg.norm(q), 1e-12)
        scores = self.matrix @ q
        idxs = np.argsort(scores)[::-1][:top_k]
        return [RetrievedCommand(
            name=self.records[i].name,
            description=self.records[i].description,
            category=self.records[i].category,
            risk=self.records[i].risk,
            score=float(scores[i]),
        ) for i in idxs]
