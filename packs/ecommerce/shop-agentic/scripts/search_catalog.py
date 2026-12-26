#!/usr/bin/env python3
"""Search or look up Shopify's Global Catalog. Stdlib only. No API key."""

import argparse
import json
import urllib.request

ENDPOINT = "https://catalog.shopify.com/api/ucp/mcp"
PROFILE = (
    "https://shopify.dev/ucp/agent-profiles/examples/"
    "2026-08-25/valid-with-capabilities.json"
)


def call(name: str, arguments: dict) -> dict:
    body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
    ).encode()
    request = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def main() -> None:
    parser = argparse.ArgumentParser(description="Shopify Global Catalog via UCP")
    parser.add_argument("query", nargs="?", help="What the buyer asked for")
    parser.add_argument("--id", help="Product id, the last segment of gid://shopify/p/<id>")
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--country", default="US")
    args = parser.parse_args()
    meta = {"ucp-agent": {"profile": PROFILE}}
    if args.id:
        payload = call(
            "lookup_catalog",
            {
                "meta": meta,
                "catalog": {
                    "ids": [f"gid://shopify/p/{args.id}"],
                    "context": {"address_country": args.country},
                },
            },
        )
    else:
        if not args.query:
            parser.error("pass a query or --id")
        payload = call(
            "search_catalog",
            {
                "meta": meta,
                "catalog": {
                    "query": args.query,
                    "view": "compact",
                    "filters": {
                        "ships_to": {"country": args.country},
                        "available": True,
                    },
                    "context": {"address_country": args.country},
                    "pagination": {"limit": max(1, min(args.limit, 12))},
                },
            },
        )
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
