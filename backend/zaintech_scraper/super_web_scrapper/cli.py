from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import requests
from bs4 import BeautifulSoup


def fetch(url: str, *, timeout: int = 30) -> str:
    r = requests.get(url, timeout=timeout, headers={"User-Agent": "SuperWebScrapper/0.1"})
    r.raise_for_status()
    return r.text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Fetch a URL and print title + optional CSS matches.")
    p.add_argument("url", help="Page URL (https://...)")
    p.add_argument(
        "-s",
        "--select",
        action="append",
        default=[],
        metavar="CSS",
        help="CSS selector; can repeat (prints text of each match)",
    )
    p.add_argument("--json", action="store_true", help="Print JSON {title, matches}")
    args = p.parse_args(argv)

    try:
        html = fetch(args.url)
    except requests.RequestException as e:
        print(f"Request failed: {e}", file=sys.stderr)
        return 1

    soup = BeautifulSoup(html, "html.parser")
    title_el = soup.find("title")
    title = title_el.get_text(strip=True) if title_el else ""

    matches: list[dict[str, Any]] = []
    for sel in args.select:
        texts = [el.get_text(" ", strip=True) for el in soup.select(sel)]
        matches.append({"selector": sel, "values": texts})

    if args.json:
        print(json.dumps({"title": title, "matches": matches}, ensure_ascii=False, indent=2))
    else:
        print(title or "(no <title>)")
        for m in matches:
            print(f"\n[{m['selector']}]")
            for i, t in enumerate(m["values"], 1):
                print(f"  {i}. {t}")

    return 0
