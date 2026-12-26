#!/usr/bin/env python3
"""Every redirect target exists in the Shopify store and a visitor can see it. Read-only.

Run it before the DNS switch, when the old domains still point at Magento: it checks the
other end of every rule through the Admin API.

    product     exists, status ACTIVE and published to the Online Store
    collection  exists, published to the Online Store and NOT empty (an empty
                collection at the end of a 301 is a soft 404)
    page        exists and is published

It asks by handle, 25 per query, so the cost grows with the number of distinct targets,
not with the size of the store (connections stop paginating at 25,000 objects).

    python check_destinations.py --map redirects/
    python check_destinations.py --map redirects/en.csv --out destinations.tsv

The app needs read access to products, online store pages and publications. Exits 1
if any target is missing, hidden or empty; 2 if it can't connect.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coverage_report import load_map  # noqa: E402
from shopify_client import Shopify, ShopifyError  # noqa: E402

TARGET = re.compile(r"/(products|collections|pages)/([^/?#]+)")
BATCH = 25


def online_store_publication(sf: Shopify) -> str | None:
    """The Online Store publication id, or None if it can't be told apart."""
    nodes = sf.graphql("{ publications(first: 50) { nodes { id catalog { title } } } }")["publications"]["nodes"]
    online = [n["id"] for n in nodes if "online store" in ((n.get("catalog") or {}).get("title") or "").lower()]
    return online[0] if len(online) == 1 else None


def check(sf: Shopify, family: str, handles: list[str], pub: str | None) -> dict[str, str]:
    """{handle: problem}; an empty problem means fine."""
    out: dict[str, str] = {}
    for i in range(0, len(handles), BATCH):
        group = handles[i:i + BATCH]
        parts = []
        for j, h in enumerate(group):
            lit = json.dumps(h)
            if family == "products":
                parts.append(f"a{j}: productByIdentifier(identifier: {{handle: {lit}}}) "
                             "{ handle status onlineStoreUrl }")
            elif family == "collections":
                published = f"publishedOnPublication(publicationId: {json.dumps(pub)})" if pub else ""
                parts.append(f"a{j}: collectionByIdentifier(identifier: {{handle: {lit}}}) "
                             f"{{ handle productsCount {{ count }} {published} }}")
            else:
                parts.append(f"a{j}: pages(first: 5, query: {json.dumps('handle:' + h)}) "
                             "{ nodes { handle isPublished } }")
        data = sf.graphql("query { " + " ".join(parts) + " }")
        for j, h in enumerate(group):
            node = data.get(f"a{j}")
            if family == "pages":
                node = next((n for n in (node or {}).get("nodes", []) if n["handle"] == h), None)
            if not node:
                out[h] = "missing"
            elif family == "products":
                out[h] = ("not ACTIVE" if node["status"] != "ACTIVE" else
                          "not on the Online Store" if not node.get("onlineStoreUrl") else "")
            elif family == "collections":
                out[h] = ("empty (soft 404)" if not (node.get("productsCount") or {}).get("count") else
                          "not on the Online Store" if pub and not node.get("publishedOnPublication") else "")
            else:
                out[h] = "" if node["isPublished"] else "not published"
    return out


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--map", type=Path, nargs="+", required=True)
    ap.add_argument("--publication-id", help="Online Store publication id, if auto-detection fails")
    ap.add_argument("--env-file", type=Path)
    ap.add_argument("--out", type=Path, default=Path("destinations.tsv"))
    args = ap.parse_args(argv)

    rules = load_map(args.map)
    targets: dict[str, dict[str, int]] = defaultdict(Counter)  # family -> handle -> rules
    for target, _ in rules.values():
        if m := TARGET.search(target):
            targets[m.group(1)][unquote(m.group(2))] += 1
    print(f"Rules: {len(rules):,} · distinct targets: "
          + ", ".join(f"{f} {len(h):,}" for f, h in targets.items()))

    try:
        sf = Shopify(env_file=args.env_file)
    except ShopifyError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    pub = args.publication_id or online_store_publication(sf)
    if not pub and targets.get("collections"):
        print("⚠ Online Store publication not found: collections are checked for existence and "
              "products, not for publication. Pass --publication-id to check it.")

    problems: list[tuple[str, str, str, int]] = []
    for family, handles in targets.items():
        result = check(sf, family, sorted(handles), pub)
        bad = {h: p for h, p in result.items() if p}
        print(f"  {family:<12} {len(handles):>7,} checked · {len(bad):,} with problems")
        problems += [(family, h, p, handles[h]) for h, p in bad.items()]

    with args.out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["type", "handle", "problem", "rules"])
        w.writerows(sorted(problems, key=lambda p: -p[3]))
    if problems:
        by_problem = Counter(p for _, _, p, _ in problems)
        print("✗ " + " · ".join(f"{p}: {n:,}" for p, n in by_problem.most_common()))
        for family, h, p, n in sorted(problems, key=lambda p: -p[3])[:15]:
            print(f"    {family:<12} {h:<40} {p:<26} {n:>6} rules")
    else:
        print("✓ every target exists and is visible")
    print(f"-> {args.out}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
