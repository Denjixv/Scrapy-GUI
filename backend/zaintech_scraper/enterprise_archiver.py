"""
Site file mirror (HTML + downloadable assets) using requests + BeautifulSoup.
Sequential BFS — correct URL de-duplication; same action-link filters as web_scraper.

For SSO / JS-heavy apps (IT Glue, etc.) use the main GUI scraper with Playwright first;
this mirror uses plain HTTP and will not share your Edge session unless you add cookies later.
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import re
import threading
import time
from collections import deque, defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse, unquote, urlunparse

import requests
from bs4 import BeautifulSoup

# --- Shared crawl rules (keep in sync with web_scraper.should_skip_action_crawl_link) ---


def _normalize_url(url: str) -> str:
    try:
        p = urlparse((url or "").strip())
        path = p.path or "/"
        if len(path) > 1 and path.endswith("/"):
            path = path[:-1]
        netloc = (p.netloc or "").lower()
        return urlunparse((p.scheme, netloc, path, p.params, p.query, ""))
    except Exception:
        return (url or "").strip()


def _skip_action_link(url: str, link_text: str) -> bool:
    lt = (link_text or "").strip().lower()
    action_words = (
        "save", "edit", "add", "delete", "update", "remove", "submit", "cancel", "apply", "create",
    )
    if lt in action_words:
        return True
    parts = lt.split()
    if parts and parts[0] in action_words and len(parts) <= 4:
        return True
    try:
        path = (urlparse(url or "").path or "").lower()
        qs = (urlparse(url or "").query or "").lower()
    except Exception:
        path, qs = "", ""
    for seg in ("/save", "/edit", "/add", "/delete", "/update", "/submit", "/remove", "/create", "/new"):
        if seg in path:
            return True
    for needle in (
        "action=save", "action=edit", "action=add", "action=delete", "mode=edit", "operation=save", "btn=save",
    ):
        if needle in qs:
            return True
    return False


def _netloc_allowed(netloc: str, allowed_hosts: List[str]) -> bool:
    """Exact host or subdomain of an allowed base (e.g. wiki.corp.com vs corp.com)."""
    n = (netloc or "").lower().strip()
    if not n:
        return False
    for raw in allowed_hosts:
        a = (raw or "").lower().strip()
        if not a:
            continue
        if n == a:
            return True
        if n.endswith("." + a):
            return True
    return False


def _asset_kind_from_path(url: str) -> Optional[str]:
    path = unquote(urlparse(url).path or "").lower()
    if any(path.endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".ico")):
        return "image"
    if any(path.endswith(ext) for ext in (".mp4", ".webm", ".mov", ".avi", ".mkv")):
        return "video"
    if any(
        path.endswith(ext)
        for ext in (
            ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".csv",
            ".zip", ".rar", ".7z", ".gz",
        )
    ):
        return "document"
    return None


@dataclass
class PageNode:
    url: str
    title: str
    node_type: str
    path: str
    parent: Optional[str]
    metadata: Dict[str, Any]
    downloaded_at: str
    size_bytes: int = 0


class SiteArchiver:
    def __init__(
        self,
        start_url: str,
        output_dir: str | Path,
        *,
        max_depth: int = 10,
        max_pages: int = 5000,
        allowed_domains: Optional[List[str]] = None,
        log: Optional[Callable[[str, str], None]] = None,
        cancel_event: Optional[threading.Event] = None,
        verify_tls: bool = True,
    ):
        self.start_url = (start_url or "").strip()
        self.output_dir = Path(output_dir)
        self.max_depth = max(0, int(max_depth))
        self.max_pages = max(1, int(max_pages))
        host = urlparse(self.start_url).netloc.lower()
        self.allowed_domains = [d.strip().lower() for d in (allowed_domains or []) if d.strip()]
        if host:
            if not self.allowed_domains:
                self.allowed_domains = [host]
            elif not _netloc_allowed(host, self.allowed_domains):
                self.allowed_domains.insert(0, host)

        self._log = log or (lambda msg, level="info": print(f"[{level}] {msg}"))
        self.cancel_event = cancel_event
        self.verify_tls = verify_tls

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )

        self.processed: Set[str] = set()
        self.queued: Set[str] = set()
        self.url_to_node: Dict[str, PageNode] = {}
        self.children_map: Dict[str, List[str]] = defaultdict(list)

        self.stats: Dict[str, Any] = {
            "pages": 0,
            "images": 0,
            "videos": 0,
            "documents": 0,
            "other_assets": 0,
            "total_bytes": 0,
            "errors": 0,
        }

    def _setup_dirs(self) -> None:
        for sub in (
            "pages",
            "assets/images",
            "assets/videos",
            "assets/documents",
            "assets/other",
        ):
            (self.output_dir / sub).mkdir(parents=True, exist_ok=True)

    def _save_asset(self, url: str, kind: str, parent_url: str) -> Optional[Path]:
        try:
            r = None
            for attempt in range(3):
                try:
                    r = self.session.get(url, timeout=45, stream=True, verify=self.verify_tls)
                    if r.status_code == 200:
                        break
                    if r.status_code == 429:
                        wait = (2 ** attempt) * 5
                        self._log(f"Rate limited — waiting {wait}s", "warning")
                        time.sleep(wait)
                except requests.RequestException:
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
            if r is None:
                return None
            if r.status_code != 200:
                return None
            h = hashlib.md5(url.encode("utf-8", errors="ignore")).hexdigest()[:12]
            tail = unquote(urlparse(url).path.split("/")[-1]) or "file"
            tail = re.sub(r"[^\w.\-]", "_", tail)[:80]
            folder = {"image": "images", "video": "videos", "document": "documents"}.get(kind, "other")
            dest_dir = self.output_dir / "assets" / folder
            if Path(tail).suffix:
                fp = dest_dir / f"{h}_{tail}"
            else:
                ct = r.headers.get("content-type", "").split(";")[0].strip()
                g = mimetypes.guess_extension(ct or "") or ""
                ext = g or ".bin"
                fp = dest_dir / f"{h}_{tail}{ext}"

            n = 0
            with open(fp, "wb") as f:
                for chunk in r.iter_content(65536):
                    if chunk:
                        f.write(chunk)
                        n += len(chunk)
            self.stats["total_bytes"] += n
            key = kind + "s"
            if key in self.stats:
                self.stats[key] += 1
            else:
                self.stats["other_assets"] += 1
            return fp
        except Exception as e:
            self._log(f"Asset download failed {url}: {e}", "warning")
            self.stats["errors"] += 1
            return None

    def _process_html_page(self, url: str, depth: int, parent_nu: Optional[str]) -> None:
        try:
            r = None
            for attempt in range(3):
                try:
                    r = self.session.get(url, timeout=45, verify=self.verify_tls)
                    if r.status_code == 200:
                        break
                    if r.status_code == 429:
                        wait = (2 ** attempt) * 5
                        self._log(f"Rate limited — waiting {wait}s", "warning")
                        time.sleep(wait)
                except requests.RequestException:
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
            if r is None:
                return
            if r.status_code != 200:
                self.stats["errors"] += 1
                return
            ct = (r.headers.get("content-type") or "").lower()
            if "text/html" not in ct and "application/xhtml" not in ct:
                self.stats["errors"] += 1
                self._log(f"Not HTML (skipped): {url} — {ct or 'no content-type'}", "warning")
                return

            raw = r.content
            soup = BeautifulSoup(raw, "html.parser")
            title_el = soup.find("title")
            title = title_el.get_text(strip=True) if title_el else url

            page_hash = hashlib.md5(url.encode("utf-8", errors="ignore")).hexdigest()[:16]
            html_path = self.output_dir / "pages" / f"{page_hash}.html"
            html_path.write_text(str(soup), encoding="utf-8", errors="replace")

            nu = _normalize_url(url)
            node = PageNode(
                url=url,
                title=title[:500],
                node_type="page",
                path=str(html_path),
                parent=parent_nu,
                metadata={"depth": depth, "content_type": ct},
                downloaded_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
                size_bytes=len(raw),
            )
            self.url_to_node[nu] = node
            if parent_nu and parent_nu in self.url_to_node:
                self.children_map[parent_nu].append(nu)

            self.stats["pages"] += 1
            self.stats["total_bytes"] += len(raw)

            for a in soup.find_all("a", href=True):
                if self.cancel_event and self.cancel_event.is_set():
                    return
                href = (a.get("href") or "").strip()
                if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
                    continue
                full = urljoin(url, href)
                p = urlparse(full)
                if p.scheme not in ("http", "https"):
                    continue
                if not _netloc_allowed(p.netloc, self.allowed_domains):
                    continue
                link_text = a.get_text(strip=True) or ""
                if _skip_action_link(full, link_text):
                    continue

                asset = _asset_kind_from_path(full)
                if asset:
                    fp = self._save_asset(full, asset, url)
                    if fp:
                        fnu = _normalize_url(full)
                        row = self.children_map[nu]
                        if fnu not in row:
                            row.append(fnu)
                        self.url_to_node[fnu] = PageNode(
                            url=full,
                            title=fp.name,
                            node_type=asset,
                            path=str(fp),
                            parent=nu,
                            metadata={"parent_page": url},
                            downloaded_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
                            size_bytes=fp.stat().st_size if fp.is_file() else 0,
                        )
                    continue

                cnu = _normalize_url(full)
                if depth + 1 > self.max_depth:
                    continue
                row = self.children_map[nu]
                if cnu in self.processed:
                    if cnu not in row:
                        row.append(cnu)
                    continue
                if self.stats["pages"] >= self.max_pages:
                    continue
                if cnu not in row:
                    row.append(cnu)
                if cnu not in self.queued:
                    self.queued.add(cnu)
                    self._queue.append((full, depth + 1, nu))
        except Exception as e:
            self._log(f"Page error {url}: {e}", "danger")
            self.stats["errors"] += 1

    def run(self) -> Dict[str, Any]:
        self._setup_dirs()
        self._queue: deque = deque()
        self.processed.clear()
        self.queued.clear()
        self.url_to_node.clear()
        self.children_map.clear()
        for k in ("pages", "images", "videos", "documents", "other_assets"):
            self.stats[k] = 0
        self.stats["total_bytes"] = 0
        self.stats["errors"] = 0

        su = _normalize_url(self.start_url)
        if not su.startswith("http"):
            raise ValueError("start_url must be http(s)")
        self._queue.append((self.start_url, 0, None))
        self.queued.add(su)

        while self._queue:
            if self.cancel_event and self.cancel_event.is_set():
                self._log("Mirror stopped by user.", "warning")
                break
            if self.stats["pages"] >= self.max_pages:
                break
            url, depth, parent_nu = self._queue.popleft()
            nu = _normalize_url(url)
            if nu in self.processed:
                continue
            self.processed.add(nu)
            self._process_html_page(url, depth, parent_nu)

        self._save_manifests()
        self.stats["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        self.stats["urls_processed"] = len(self.processed)
        return dict(self.stats)

    def _save_manifests(self) -> None:
        tree = self._build_tree(self.start_url)
        od = self.output_dir
        with open(od / "hierarchy_tree.json", "w", encoding="utf-8") as f:
            json.dump(tree, f, ensure_ascii=False, indent=2)
        idx = {k: asdict(v) for k, v in self.url_to_node.items()}
        with open(od / "index.json", "w", encoding="utf-8") as f:
            json.dump(idx, f, ensure_ascii=False, indent=2)
        with open(od / "stats.json", "w", encoding="utf-8") as f:
            json.dump(self.stats, f, ensure_ascii=False, indent=2)
        self._log(f"Saved mirror under {od}", "success")

    def _build_tree(self, start_url: str) -> Any:
        nu = _normalize_url(start_url)
        if nu not in self.url_to_node:
            return {}

        def walk(n: str) -> Dict[str, Any]:
            node = self.url_to_node[n]
            d = {
                "url": node.url,
                "title": node.title,
                "type": node.node_type,
                "path": node.path,
                "metadata": node.metadata,
                "downloaded_at": node.downloaded_at,
                "size_bytes": node.size_bytes,
                "children": [],
            }
            for ch in self.children_map.get(n, []):
                if ch in self.url_to_node:
                    d["children"].append(walk(ch))
            return d

        return walk(nu)


if __name__ == "__main__":
    import sys

    u = sys.argv[1] if len(sys.argv) > 1 else "https://example.com/"
    out = sys.argv[2] if len(sys.argv) > 2 else "./mirror_out"
    a = SiteArchiver(u, out, max_depth=4, max_pages=200)
    print(a.run())
