"""
ChromaDB persistent store under ./knowledge/chroma.db
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = ROOT / "knowledge"
CHROMA_DIR = KNOWLEDGE_DIR / "chroma.db"


class AgentMemory:
    def __init__(self) -> None:
        self._client: Any = None
        self._collections: dict[str, Any] = {}
        self._init_db()

    def _init_db(self) -> None:
        KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
        try:
            import chromadb

            self._client = chromadb.PersistentClient(path=str(CHROMA_DIR))
            self._collections = {
                "scrapy_docs": self._client.get_or_create_collection("scrapy_docs"),
                "changelogs": self._client.get_or_create_collection("changelogs"),
                "learned_fixes": self._client.get_or_create_collection("learned_fixes"),
                "project_context": self._client.get_or_create_collection("project_context"),
                "error_patterns": self._client.get_or_create_collection("error_patterns"),
            }
            print("[MEMORY] Chroma ready at knowledge/chroma.db", flush=True)
        except Exception as e:
            print(f"[MEMORY] Chroma unavailable: {e}", flush=True)
            self._client = None

    def is_ready(self) -> bool:
        return self._client is not None

    def remember(self, collection: str, content: str, metadata: dict | None = None, doc_id: str | None = None) -> None:
        if not self.is_ready() or collection not in self._collections:
            return
        _id = doc_id or f"{collection}_{datetime.now().isoformat()}"
        meta = dict(metadata or {})
        meta["timestamp"] = datetime.now().isoformat()
        self._collections[collection].upsert(ids=[_id], documents=[content], metadatas=[meta])

    def recall(self, collection: str, query: str, n_results: int = 5) -> list[str]:
        if not self.is_ready() or collection not in self._collections:
            return []
        col = self._collections[collection]
        try:
            n = col.count()
        except Exception:
            return []
        if n == 0:
            return []
        k = min(n_results, max(1, n))
        try:
            results = col.query(query_texts=[query], n_results=k)
            docs = results.get("documents") or []
            return docs[0] if docs else []
        except Exception:
            return []

    def remember_fix(self, error: str, broken_code: str, fixed_code: str, context: str = "") -> None:
        import hashlib

        h = hashlib.sha256(f"{error}\n{broken_code}".encode()).hexdigest()[:24]
        content = f"ERROR: {error}\nCONTEXT: {context}\nBROKEN:\n{broken_code}\nFIXED:\n{fixed_code}"
        self.remember(
            "learned_fixes",
            content,
            metadata={"error_type": error[:200], "context": context},
            doc_id=f"fix_{h}",
        )

    def recall_similar_fixes(self, error: str) -> list[str]:
        return self.recall("learned_fixes", error, n_results=3)

    def remember_scrapy_update(self, version: str, changelog: str) -> None:
        self.remember(
            "changelogs",
            changelog,
            metadata={"version": version},
            doc_id=f"scrapy_{version}",
        )

    def get_context_for_prompt(self, query: str) -> str:
        parts: list[str] = []
        fixes = self.recall("learned_fixes", query, 2)
        if fixes:
            parts.append("PAST FIXES:\n" + "\n---\n".join(fixes))
        docs = self.recall("scrapy_docs", query, 2)
        if docs:
            parts.append("DOCS:\n" + "\n---\n".join(docs))
        logs = self.recall("changelogs", query, 1)
        if logs:
            parts.append("CHANGELOG:\n" + "\n---\n".join(logs))
        return "\n\n".join(parts) if parts else ""

    def export_knowledge(self, dest_dir: Path) -> None:
        if not self.is_ready():
            return
        dest_dir.mkdir(parents=True, exist_ok=True)
        for name, col in self._collections.items():
            data = col.get()
            with (dest_dir / f"{name}.json").open("w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)


memory = AgentMemory()
