#!/usr/bin/env python3
"""Read the target Shopify store's real settings and limits before you design anything.

Don't plan a migration on what a blog post says the plan allows: read it from the
store. Read-only.

    python audit_store.py                   # prints the report
    python audit_store.py --json audit.json

Reports: plan, country/currency/weight unit/timezone/taxes, the shop's own resource
limits (variants and options per product), languages, markets, how many products,
collections, pages and redirects exist, and the API bucket you get on this plan.
Sections that fail are reported and the exit code is 1; nothing is silently skipped.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shopify_client import Shopify, ShopifyError  # noqa: E402

REDIRECT_LIMIT_NON_PLUS = 100_000

Q_SHOP = """{ shop { name myshopifyDomain currencyCode weightUnit ianaTimezone
  taxesIncluded primaryDomain { host }
  plan { publicDisplayName shopifyPlus partnerDevelopment }
  resourceLimits { maxProductVariants maxProductOptions locationLimit redirectLimitReached } } }"""

# Count queries stop at 10,000 unless you pass limit: null.
Q_COUNTS = """{ products: productsCount(limit: null) { count precision }
  collections: collectionsCount(limit: null) { count precision }
  pages: pagesCount(limit: null) { count precision }
  redirects: urlRedirectsCount(limit: null) { count precision } }"""

Q_LOCALES = "{ shopLocales { locale name primary published } }"

Q_MARKETS = """{ markets(first: 50) { nodes { name handle status
  currencySettings { baseCurrency { currencyCode } }
  conditions { regionsCondition { regions(first: 250) { nodes { ... on MarketRegionCountry { code } } } } }
  webPresences(first: 5) { nodes { domain { host } subfolderSuffix rootUrls { locale url } } } } } }"""


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--env-file", type=Path)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)

    try:
        sf = Shopify(env_file=args.env_file)
    except ShopifyError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    report: dict = {}
    errors: dict[str, str] = {}

    def section(name: str, query: str):
        try:
            data = sf.graphql(query)
            report[name] = data
            return data
        except ShopifyError as e:
            errors[name] = str(e)[:300]
            print(f"\n✗ {name}: {errors[name]}")
            return None

    if data := section("shop", Q_SHOP):
        s = data["shop"]
        print(f"== {s['name']} ({s['myshopifyDomain']}) ==")
        print(f"  plan             {s['plan']['publicDisplayName']}"
              f"{' (Plus)' if s['plan']['shopifyPlus'] else ''}")
        print(f"  primary domain   {s['primaryDomain']['host']}")
        print(f"  currency         {s['currencyCode']} · weight {s['weightUnit']} · {s['ianaTimezone']}")
        print(f"  taxes included   {s['taxesIncluded']}")
        lim = s["resourceLimits"]
        print(f"  per product      {lim['maxProductVariants']} variants · {lim['maxProductOptions']} options")
        print(f"  locations        {lim['locationLimit']} · redirect limit reached: {lim['redirectLimitReached']}")
        print("  ↳ get country, currency and weight unit right before loading anything:"
              " changing the store's country later is not a simple edit.")
        bucket = (sf.last_cost.get("throttleStatus") or {})
        if bucket:
            print(f"  API bucket       {bucket.get('maximumAvailable')} points, "
                  f"restores {bucket.get('restoreRate')}/s")

    if data := section("counts", Q_COUNTS):
        print("\n== Content already in the store ==")
        for k, v in data.items():
            print(f"  {k:<12} {v['count']:>9,}{'+' if v['precision'] != 'EXACT' else ''}")
        plus = (report.get("shop") or {}).get("shop", {}).get("plan", {}).get("shopifyPlus")
        if not plus:
            room = REDIRECT_LIMIT_NON_PLUS - data["redirects"]["count"]
            print(f"  redirect room  {room:>9,} of {REDIRECT_LIMIT_NON_PLUS:,} (non-Plus limit)")

    if data := section("locales", Q_LOCALES):
        print("\n== Languages ==")
        for loc in data["shopLocales"]:
            flags = ("primary " if loc["primary"] else "") + ("published" if loc["published"] else "NOT published")
            print(f"  {loc['locale']:<8} {loc['name']:<24} {flags}")

    if data := section("markets", Q_MARKETS):
        print("\n== Markets ==")
        for m in data["markets"]["nodes"]:
            regions = ((m.get("conditions") or {}).get("regionsCondition") or {}).get("regions") or {}
            countries = ",".join(r["code"] for r in regions.get("nodes", []) if r.get("code")) or "-"
            currency = ((m.get("currencySettings") or {}).get("baseCurrency") or {}).get("currencyCode")
            print(f"  {m['name']:<24} {m['status']:<10} {currency or '?':<4} {countries}")
            for wp in (m.get("webPresences") or {}).get("nodes", []):
                host = (wp.get("domain") or {}).get("host") or "(primary domain)"
                sub = f"/{wp['subfolderSuffix']}" if wp.get("subfolderSuffix") else ""
                print(f"      -> {host}{sub}  {[u['locale'] for u in wp.get('rootUrls') or []]}")

    if args.json:
        args.json.write_text(json.dumps({"report": report, "errors": errors}, indent=2,
                                        ensure_ascii=False), encoding="utf-8")
        print(f"\n-> {args.json}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
