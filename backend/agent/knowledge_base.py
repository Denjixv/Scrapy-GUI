"""Paths and helpers for the portable knowledge/ tree."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE = ROOT / "knowledge"
DOCS = KNOWLEDGE / "scrapy_docs"
CHANGELOGS = KNOWLEDGE / "changelogs"
FIXES = KNOWLEDGE / "learned_fixes"
PROJECT_CTX = KNOWLEDGE / "project_context"


def ensure_dirs() -> None:
    for p in (DOCS, CHANGELOGS, FIXES, PROJECT_CTX):
        p.mkdir(parents=True, exist_ok=True)
