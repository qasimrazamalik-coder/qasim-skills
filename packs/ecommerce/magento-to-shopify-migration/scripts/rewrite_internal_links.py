#!/usr/bin/env python3
"""Rewrite links to the old store that travel inside migrated content. Offline.

Category texts, CMS pages and product descriptions are full of links like
`https://www.example.com/old-category.html`. Migrated as they are, the new store links
to the old one: one needless 301 per click after go-live, or a 404 if the old URL has
no rule. This rewrites them with the same 301 map, so there is one source of truth.

  - targets are written RELATIVE (`/collections/x`), so content works on every domain;
  - links the map can't resolve are LEFT AS THEY ARE and reported. A working old link
    beats an invented new one;
  - relative links to old paths (`href="/old.html"`) are rewritten too.

Input is a CSV with the HTML in one or more columns (an export of collections, pages,
products...). Output is the same CSV with the HTML rewritten, plus a report.

    python rewrite_internal_links.py --in collections.csv --columns body_html \\
        --old-host www.example.com --old-host example.com \\
        --map redirects/en.csv --out collections.rewritten.csv
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coverage_report import load_map, lookup  # noqa: E402

HREF = re.compile(r"""(href\s*=\s*)(["'])([^"']*)(\2)""", re.IGNORECASE)


def rewrite(html: str, rules: dict, old_hosts: set[str]) -> tuple[str, list[tuple[str, str]]]:
    """(new html, [(old link, new link or '' if unresolved)])."""
    changes: list[tuple[str, str]] = []

    def swap(m: re.Match) -> str:
        link = m.group(3)
        u = urlparse(link)
        if u.scheme in ("http", "https"):
            if u.netloc.lower() not in old_hosts:
                return m.group(0)
        elif u.scheme or u.netloc or not link.startswith("/"):
            return m.group(0)  # mailto:, //cdn..., anchors, relative-to-page links
        rule = lookup(rules, unquote(u.path) or "/")
        if not rule or rule[0].startswith("http"):
            changes.append((link, ""))
            return m.group(0)
        target = rule[0] + (f"#{u.fragment}" if u.fragment else "")
        changes.append((link, target))
        return f"{m.group(1)}{m.group(2)}{target}{m.group(4)}"

    return HREF.sub(swap, html or ""), changes


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--columns", required=True, help="comma-separated HTML columns")
    ap.add_argument("--old-host", action="append", required=True)
    ap.add_argument("--map", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path, help="TSV of every link found (default: next to --out)")
    args = ap.parse_args(argv)

    rules = load_map(args.map)
    hosts = {h.lower() for h in args.old_host}
    columns = [c.strip() for c in args.columns.split(",")]
    report_path = args.report or args.out.with_suffix(".links.tsv")

    stats: Counter = Counter()
    with args.src.open(encoding="utf-8-sig", newline="") as fh_in, \
            args.out.open("w", encoding="utf-8", newline="") as fh_out, \
            report_path.open("w", encoding="utf-8", newline="") as fh_rep:
        reader = csv.DictReader(fh_in)
        missing = set(columns) - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{args.src.name}: no column(s) {', '.join(sorted(missing))}")
        writer = csv.DictWriter(fh_out, fieldnames=reader.fieldnames)
        writer.writeheader()
        rep = csv.writer(fh_rep, delimiter="\t")
        rep.writerow(["row", "column", "old_link", "new_link"])
        for i, row in enumerate(reader, 1):
            for col in columns:
                row[col], changes = rewrite(row[col], rules, hosts)
                for old, new in changes:
                    rep.writerow([i, col, old, new])
                    stats["rewritten" if new else "unresolved"] += 1
            writer.writerow(row)

    print(f"links rewritten: {stats['rewritten']:,} · left as they were (no rule): {stats['unresolved']:,}")
    print(f"-> {args.out}\n-> {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
