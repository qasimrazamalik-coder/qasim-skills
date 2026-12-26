#!/usr/bin/env python3
"""Smoke-test old URLs over HTTP: old URL -> 301 -> a page that answers 200. Read-only.

Run it against a rehearsal host before the DNS switch and against the real domains
right after it. For each URL it follows the redirects by hand, hop by hop, and records
every status code, so you see WHERE a chain breaks, not just that it did.

A URL passes when it ends in 200, within --max-hops, not on Shopify's /password page
and, if you pass --map, on the target the map promised. Landing on the home when the
map promised something else is a soft 404: reported as a failure.

    # the 200 most-clicked URLs from Search Console, after go-live
    python check_redirects_live.py --gsc gsc-pages.csv --top 200 --map redirects/en.csv

    # rehearsal: look the rule up with the real URL, send the request to a test host
    python check_redirects_live.py --urls top.txt --map redirects/en.csv \\
        --rewrite-host www.example.com=rehearsal.example.com

Exits 1 if any URL fails. Results go to --out (TSV) as well.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coverage_report import load_map, lookup, path_of, read_gsc  # noqa: E402

# Some origins and CDNs drop or block requests without a browser User-Agent.
DEFAULT_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
FAMILIES = ("/products/", "/collections/", "/pages/")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None  # surface every 3xx so each hop is recorded


def fetch(url: str, ua: str, timeout: float) -> tuple[int, str]:
    """(status, Location) for one request, without following redirects."""
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html"})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.headers.get("Location", "")
    except urllib.error.HTTPError as e:
        with contextlib.closing(e):
            return e.code, e.headers.get("Location", "") if e.headers else ""


def follow(url: str, ua: str, timeout: float, max_hops: int) -> dict:
    hops: list[str] = []
    seen = {url}
    current = url
    for _ in range(max_hops + 1):
        try:
            code, location = fetch(current, ua, timeout)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return {"hops": hops, "final_url": current, "final_code": 0, "error": str(e)[:200]}
        hops.append(str(code))
        if code in (301, 302, 303, 307, 308) and location:
            current = urljoin(current, location)
            if current in seen:
                return {"hops": hops, "final_url": current, "final_code": code, "error": "loop"}
            seen.add(current)
            continue
        return {"hops": hops, "final_url": current, "final_code": code, "error": ""}
    return {"hops": hops, "final_url": current, "final_code": 0, "error": "too many hops"}


def norm(path: str) -> str:
    return unquote(path).rstrip("/") or "/"


def judge(result: dict, expected: str | None, homes: set[str]) -> tuple[str, str]:
    """(status, reason). status is ok, warn or fail."""
    if result["error"]:
        return "fail", result["error"]
    if result["final_code"] != 200:
        return "fail", f"ends in HTTP {result['final_code']}"
    final = norm(urlparse(result["final_url"]).path)
    if final.startswith("/password"):
        return "fail", "lands on /password (store still locked)"
    if expected is None:
        return "ok", ""
    want = norm(urlparse(expected).path) if expected.startswith("http") else norm(expected)
    if final == want:
        return "ok", ""
    if final in homes and want not in homes:
        return "fail", f"soft 404: lands on the home, map says {want}"
    if any(f in final for f in FAMILIES) and any(f in want for f in FAMILIES) and \
            final.split("/")[-2:-1] == want.split("/")[-2:-1]:
        # Shopify serves a translated handle on a localized domain: same kind of page,
        # different slug. Usually fine; look at a sample.
        return "warn", f"same kind of page, other handle (map says {want})"
    return "fail", f"ends on {final}, map says {want}"


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--urls", type=Path, help="one absolute URL per line")
    src.add_argument("--gsc", type=Path, help="Search Console pages export (CSV)")
    ap.add_argument("--top", type=int, default=200, help="with --gsc: the N most-clicked URLs")
    ap.add_argument("--url-col")
    ap.add_argument("--clicks-col")
    ap.add_argument("--map", type=Path, nargs="+", help="redirect CSVs: compare the final page")
    ap.add_argument("--rewrite-host", action="append", default=[], metavar="OLD=NEW")
    ap.add_argument("--home", action="append", default=["/"], help="home paths (default /)")
    ap.add_argument("--max-hops", type=int, default=5)
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between URLs")
    ap.add_argument("--timeout", type=float, default=20)
    ap.add_argument("--user-agent", default=DEFAULT_UA)
    ap.add_argument("--out", type=Path, default=Path("live-check.tsv"))
    args = ap.parse_args(argv)

    if args.urls:
        targets = [(line.strip(), 0) for line in args.urls.read_text(encoding="utf-8").splitlines()
                   if line.strip().startswith("http")]
    else:
        targets = sorted(read_gsc(args.gsc, args.url_col, args.clicks_col), key=lambda t: -t[1])[:args.top]
    rules = load_map(args.map) if args.map else None
    swaps = dict(s.split("=", 1) for s in args.rewrite_host)
    homes = {norm(h) for h in args.home}

    rows, counts, clicks = [], {"ok": 0, "warn": 0, "fail": 0}, {"ok": 0, "warn": 0, "fail": 0}
    for i, (url, n) in enumerate(targets, 1):
        expected = None
        if rules is not None:
            rule = lookup(rules, path_of(url))
            expected = rule[0] if rule else None
            if rule is None and norm(path_of(url)) not in homes:
                rows.append([url, n, "fail", "no rule in the map", "", "", ""])
                counts["fail"] += 1
                clicks["fail"] += n
                continue
        u = urlparse(url)
        request_url = u._replace(netloc=swaps.get(u.netloc, u.netloc)).geturl()
        result = follow(request_url, args.user_agent, args.timeout, args.max_hops)
        status, reason = judge(result, expected, homes)
        counts[status] += 1
        clicks[status] += n
        rows.append([url, n, status, reason, " > ".join(result["hops"]),
                     result["final_url"], expected or ""])
        if status != "ok":
            print(f"  [{i}/{len(targets)}] {status.upper():<4} {url}  {reason}")
        time.sleep(args.delay)

    with args.out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["url", "clicks", "status", "reason", "hops", "final_url", "expected"])
        w.writerows(rows)

    total = sum(counts.values())
    print(f"\n{total:,} URLs · ok {counts['ok']:,} · warn {counts['warn']:,} · fail {counts['fail']:,}")
    total_clicks = sum(clicks.values())
    if total_clicks:
        print(f"clicks ok: {100 * (clicks['ok'] + clicks['warn']) / total_clicks:.1f}%")
    print(f"-> {args.out}")
    return 1 if counts["fail"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
