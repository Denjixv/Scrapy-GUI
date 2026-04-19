import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from config import settings


def _db_path() -> Path:
    return settings.data_dir / "app.db"


def init_db() -> None:
    with sqlite3.connect(_db_path()) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                spider_name TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                stats_json TEXT,
                FOREIGN KEY(project_id) REFERENCES projects(id)
            );
            """
        )
        conn.commit()


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def insert_project(name: str, path: Path) -> dict[str, Any]:
    pid = str(uuid.uuid4())
    created = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO projects (id, name, path, created_at) VALUES (?, ?, ?, ?)",
            (pid, name, str(path.resolve()), created),
        )
        conn.commit()
    return {"id": pid, "name": name, "path": str(path.resolve()), "created_at": created}


def list_projects() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT id, name, path, created_at FROM projects ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


def get_project(project_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT id, name, path, created_at FROM projects WHERE id = ?", (project_id,)).fetchone()
    return dict(row) if row else None


def insert_job(project_id: str, spider_name: str) -> str:
    jid = str(uuid.uuid4())
    started = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO jobs (id, project_id, spider_name, status, started_at) VALUES (?, ?, ?, ?, ?)",
            (jid, project_id, spider_name, "running", started),
        )
        conn.commit()
    return jid


def finish_job(job_id: str, status: str, stats: dict[str, Any] | None = None) -> None:
    ended = datetime.now(timezone.utc).isoformat()
    stats_json = json.dumps(stats or {})
    with get_conn() as conn:
        conn.execute(
            "UPDATE jobs SET status = ?, ended_at = ?, stats_json = ? WHERE id = ?",
            (status, ended, stats_json, job_id),
        )
        conn.commit()


def list_jobs(limit: int = 100) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT j.id, j.project_id, j.spider_name, j.status, j.started_at, j.ended_at, j.stats_json, p.name AS project_name
            FROM jobs j
            JOIN projects p ON p.id = j.project_id
            ORDER BY j.started_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
