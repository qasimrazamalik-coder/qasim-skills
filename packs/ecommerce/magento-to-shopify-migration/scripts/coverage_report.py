#!/usr/bin/env python3
"""Is the 301 map good enough? Offline answers, weighted by what actually matters.

A raw "97 % of URLs have a rule" hides everything. Thousands of 10-year-old redirects
falling back to the home are harmless if they get 0 clicks and a disaster if they get
20,000. So the first report is weighted by Search Console clicks.

Three checks, any combination:

  --gsc pages.csv     click-weighted coverage: share of organic clicks that land on a
                      real target, on the home, or nowhere (no rule = 404 after go-live)
  --sitemap file      raw coverage: every live URL of the old sitemap has a rule
                      (plain list of URLs or a sitemap XML; repeatable)
  --existing f.csv    destination audit: every /products/, /collections/ and /pages/
                      target is something you will actually create (columns type,handle
                      with type = product | collection | page). A 404 at the end of a 301
                      is worse than no redirect: it also burns crawl budget.

    python coverage_report.py --map redirects/en.csv --gsc gsc-pages.csv --keep /blog
    python coverage_report.py --map redirects/ --existing will-exist.csv

Exits 1 when the destination audit finds orphans, or when --min-coverage isn't met.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

TARGET = re.compile(r"/(products|collections|pages)/([^/?#]+)")
FAMILY = {"products": "product", "collections": "collection", "pages": "page"}
URL_COLUMNS = ("Top pages", "Page", "page", "url", "URL", "Landing page")
CLICK_COLUMNS = ("Clicks", "clicks", "Clics", "clics")


def load_map(paths: list[Path]) -> dict[str, tuple[str, str]]:
    files: list[Path] = []
    for p in paths:
        files += sorted(f for f in p.glob("*.csv") if f.name not in (
            "shopify-import.csv", "conflicts.csv", "categories-derived.csv")) if p.is_dir() else [p]
    rules: dict[str, tuple[str, str]] = {}
    for f in files:
        with f.open(encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                rules[row["source"]] = (row["target"], row.get("kind", ""))
    return rules


def path_of(url: str) -> str:
    return unquote(urlparse(url.strip()).path) or "/"


def lookup(rules: dict, path: str) -> tuple[str, str] | None:
    return rules.get(path) or rules.get(path.rstrip("/")) or rules.get(path + "/")


def gap_kind(path: str) -> str:
    if path.startswith(("/catalog/product/view/", "/catalog/category/view/")):
        return "internal Magento URL (no rewrite)"
    if path.lower().endswith((".pdf", ".jpg", ".jpeg", ".png", ".webp", ".gif")):
        return "file (serve it, don't redirect it)"
    if path.endswith(".html"):
        return "deep .html (layered-nav landing?)" if path.count("/") > 1 else ".html at root"
    return "other"


def read_gsc(path: Path, url_col: str | None, clicks_col: str | None) -> list[tuple[str, int]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        u = url_col or next((c for c in URL_COLUMNS if c in cols), None)
        k = clicks_col or next((c for c in CLICK_COLUMNS if c in cols), None)
        if not u or not k:
            raise SystemExit(f"{path.name}: can't find the URL/clicks columns in {cols}. "
                             "Pass --url-col and --clicks-col.")
        return [(row[u], int(float(row[k] or 0))) for row in reader if row[u]]


def by_clicks(rules: dict, traffic: list[tuple[str, int]], keep: list[str], home: list[str]) -> dict:
    clicks: Counter = Counter()
    urls: Counter = Counter()
    missing: list[tuple[int, str]] = []
    for url, n in traffic:
        path = path_of(url)
        if path in home:
            k = "home"
        elif any(path.startswith(p) for p in keep):
            k = "kept on the old origin"
        else:
            rule = lookup(rules, path)
            if not rule:
                k = "NO RULE (404)"
                missing.append((n, path))
            elif rule[1].endswith("_to_home"):
                k = "falls back to home"
            else:
                k = "real target"
        clicks[k] += n
        urls[k] += 1
    total = sum(clicks.values())
    good = clicks["real target"] + clicks["kept on the old origin"] + clicks["home"]
    gaps: Counter = Counter()
    for n, p in missing:
        gaps[gap_kind(p)] += n
    return {"total_clicks": total, "clicks": dict(clicks), "urls": dict(urls),
            "pct_clicks_ok": round(100 * good / total, 2) if total else None,
            "missing_by_kind": dict(gaps.most_common()),
            "top_missing": [{"clicks": n, "path": p} for n, p in sorted(missing, reverse=True)[:50]]}


def read_sitemap(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text) or [
        line.strip() for line in text.splitlines() if line.strip().startswith("http")]
    return {path_of(u) for u in urls}


def by_sitemap(rules: dict, paths: set[str], keep: list[str], home: list[str]) -> dict:
    missing = sorted(p for p in paths if p not in home and not any(p.startswith(k) for k in keep)
                     and not lookup(rules, p))
    return {"urls": len(paths), "missing": len(missing),
            "pct_covered": round(100 * (len(paths) - len(missing)) / len(paths), 2) if paths else None,
            "missing_by_kind": dict(Counter(gap_kind(p) for p in missing).most_common()),
            "examples": missing[:30]}


def orphans(rules: dict, existing: Path) -> dict:
    will_exist: set[tuple[str, str]] = set()
    with existing.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            will_exist.add((row["type"].strip().lower(), row["handle"].strip()))
    missing: Counter = Counter()
    example: dict[tuple[str, str], str] = {}
    for src, (target, _) in rules.items():
        m = TARGET.search(target)
        if not m:
            continue
        key = (FAMILY[m.group(1)], unquote(m.group(2)))
        if key not in will_exist:
            missing[key] += 1
            example.setdefault(key, src)
    return {"orphan_targets": len(missing), "rules_affected": sum(missing.values()),
            "top": [{"type": t, "handle": h, "rules": n, "example_source": example[(t, h)]}
                    for (t, h), n in missing.most_common(50)]}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--map", type=Path, nargs="+", required=True, help="CSV files or folders")
    ap.add_argument("--gsc", type=Path)
    ap.add_argument("--url-col")
    ap.add_argument("--clicks-col")
    ap.add_argument("--sitemap", type=Path, action="append", default=[])
    ap.add_argument("--existing", type=Path)
    ap.add_argument("--only-prefix", help="only URLs whose path starts with this (e.g. /en/)")
    ap.add_argument("--skip-prefix", action="append", default=[],
                    help="ignore URLs under this path (e.g. /en/ when reporting the root store)")
    ap.add_argument("--keep", action="append", default=[],
                    help="paths still served by the old origin, e.g. /blog (counted as OK)")
    ap.add_argument("--home", action="append", default=["/"], help="home paths (default /)")
    ap.add_argument("--min-coverage", type=float, help="fail below this %% of clicks")
    ap.add_argument("--json", type=Path, help="also write the report as JSON")
    args = ap.parse_args(argv)

    rules = load_map(args.map)
    print(f"Rules loaded: {len(rules):,}")

    def wanted(path: str) -> bool:
        return ((not args.only_prefix or path.startswith(args.only_prefix))
                and not any(path.startswith(p) for p in args.skip_prefix))

    report: dict = {}
    failed = False
    if args.gsc:
        traffic = [(u, n) for u, n in read_gsc(args.gsc, args.url_col, args.clicks_col)
                   if wanted(path_of(u))]
        r = report["clicks"] = by_clicks(rules, traffic, args.keep, args.home)
        print(f"\n== Click-weighted coverage ({args.gsc.name}) ==")
        for k, v in sorted(r["clicks"].items(), key=lambda kv: -kv[1]):
            share = 100 * v / r["total_clicks"] if r["total_clicks"] else 0
            print(f"  {k:<26} {r['urls'][k]:>8,} URLs {v:>10,} clicks {share:>6.1f}%")
        print(f"  clicks landing well: {r['pct_clicks_ok']}%")
        if r["top_missing"]:
            print("  no rule, by kind (clicks):")
            for k, v in r["missing_by_kind"].items():
                print(f"    {k:<38} {v:>8,}")
            print("  top URLs with clicks and no rule:")
            for item in r["top_missing"][:15]:
                print(f"    {item['clicks']:>8,}  {item['path']}")
        if args.min_coverage is not None and (r["pct_clicks_ok"] or 0) < args.min_coverage:
            print(f"✗ below --min-coverage {args.min_coverage}%")
            failed = True

    if args.sitemap:
        paths: set[str] = set()
        for s in args.sitemap:
            paths |= read_sitemap(s)
        r = report["sitemap"] = by_sitemap(rules, {p for p in paths if wanted(p)}, args.keep, args.home)
        print(f"\n== Sitemap coverage ({', '.join(s.name for s in args.sitemap)}) ==")
        print(f"  {r['urls']:,} URLs · {r['missing']:,} without a rule · {r['pct_covered']}% covered")
        for k, v in r["missing_by_kind"].items():
            print(f"    {k:<38} {v:>8,}")
        for p in r["examples"][:10]:
            print(f"    e.g. {p}")

    if args.existing:
        r = report["destinations"] = orphans(rules, args.existing)
        print(f"\n== Destination audit ({args.existing.name}) ==")
        if r["orphan_targets"]:
            print(f"✗ {r['orphan_targets']:,} targets won't exist · {r['rules_affected']:,} rules point at them")
            for item in r["top"][:20]:
                print(f"    {item['type']:<10} {item['handle']:<40} {item['rules']:>6} rules"
                      f"  e.g. {item['example_source']}")
            failed = True
        else:
            print("✓ every target is something you will create")

    if args.json:
        args.json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n-> {args.json}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
