"""Future: ingest arbitrary text/PDF into Chroma collections."""

from __future__ import annotations

from pathlib import Path

from agent.memory import memory


def ingest_text_file(path: Path, collection: str = "project_context") -> None:
    if not memory.is_ready():
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    memory.remember(collection, text, metadata={"source": str(path)}, doc_id=path.stem)
