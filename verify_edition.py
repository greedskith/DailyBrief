#!/usr/bin/env python3
"""Validation gate for Still / Folio (DailyBrief) editions.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse, urlunparse

REPO_ROOT = Path(__file__).resolve().parent
EDITIONS_PATH = REPO_ROOT / "editions.json"

REQUIRED_FIELDS = (
    "number",
    "date",
    "archetype",
    "title",
    "creator",
    "publisher",
    "year",
    "url",
    "format",
    "timeEstimate",
    "summary",
    "file",
)

EXCLUDED_DOMAINS = (
    "bloomberg.com",
    "reuters.com",
    "foam.org",
    "emergencemagazine.org",
)

EXCLUDED_PHRASES = (
    "dicing an onion",
)


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def normalize_url(raw_url: str) -> str:
    parsed = urlparse(raw_url.strip())
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = parsed.path.rstrip("/")
    return urlunparse((scheme, netloc, path, "", "", ""))


def main() -> None:
    if not EDITIONS_PATH.is_file():
        fail(f"Missing {EDITIONS_PATH}")

    try:
        data = json.loads(EDITIONS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in editions.json: {exc}")

    if not isinstance(data, list) or len(data) == 0:
        fail("editions.json must be a non-empty JSON array.")

    seen_dates: set[str] = set()
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()

    for idx, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            fail(f"Entry #{idx} must be a JSON object.")

        for field in REQUIRED_FIELDS:
            if field not in item:
                fail(f"Entry #{idx} missing required field '{field}'.")
            val = item[field]
            if val is None or (isinstance(val, str) and not val.strip()):
                fail(f"Entry #{idx} field '{field}' must be non-empty.")

        date = str(item["date"]).strip()
        title = str(item["title"]).strip()
        url = str(item["url"]).strip()
        summary = str(item["summary"]).strip()
        rel_file = str(item["file"]).strip()

        if date in seen_dates:
            fail(f"Duplicate date '{date}' in entry #{idx}.")
        seen_dates.add(date)

        title_key = title.casefold()
        if title_key in seen_titles:
            fail(f"Duplicate title '{title}' in entry #{idx}.")
        seen_titles.add(title_key)

        if not url.startswith("https://"):
            fail(f"Entry #{idx} url must start with 'https://': {url}")

        norm_url = normalize_url(url)
        if norm_url in seen_urls:
            fail(f"Duplicate normalized url '{norm_url}' in entry #{idx}.")
        seen_urls.add(norm_url)

        parsed = urlparse(url)
        host = parsed.netloc.lower()
        for domain in EXCLUDED_DOMAINS:
            if host == domain or host.endswith(f".{domain}"):
                fail(f"Entry #{idx} uses excluded domain '{domain}': {url}")

        haystack = f"{title} {url} {summary}".casefold()
        for phrase in EXCLUDED_PHRASES:
            if phrase in haystack:
                fail(f"Entry #{idx} contains excluded phrase '{phrase}'.")

        file_path = (REPO_ROOT / rel_file).resolve()
        if not file_path.is_file():
            fail(f"Entry #{idx} referenced file does not exist on disk: {rel_file}")

    print(f"OK: validated {len(data)} edition(s) in {EDITIONS_PATH.name}.")


if __name__ == "__main__":
    main()
