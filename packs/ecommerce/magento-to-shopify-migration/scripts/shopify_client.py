#!/usr/bin/env python3
"""Small Shopify Admin GraphQL client for migrations. Standard library only.

READ-ONLY BY DEFAULT. Any `mutation` raises unless you build the client with
`allow_writes=True`. A migration script that writes to production by accident is
expensive; make writing a decision you type, not a default you forget.

Credentials, from the environment (or a KEY=value file passed as `env_file`):

    SHOPIFY_STORE=your-store.myshopify.com
    # either a static Admin API token...
    SHOPIFY_ACCESS_TOKEN=shpat_...
    # ...or the client id + secret of a Dev Dashboard app (client credentials grant)
    SHOPIFY_CLIENT_ID=...
    SHOPIFY_CLIENT_SECRET=...
    # optional
    SHOPIFY_API_VERSION=2026-10

Admin-created custom apps (the ones that gave a static `shpat_` token) can no longer be
created. Apps from the Dev Dashboard give a client id and secret instead, and the client
credentials grant turns them into a token that lasts ~24 h. It only works when the app
and the store belong to the same organization. This client requests it and renews it
before it expires; the token stays in memory.

THROTTLING. A throttled GraphQL call comes back as HTTP 200 with
`errors[].extensions.code == "THROTTLED"`, not as a 429. Treating it as a failed query
aborts work that only needed to wait. Every response carries
`extensions.cost.throttleStatus`; the client remembers it and waits BEFORE sending the
next query if the bucket can't pay for it. Several threads share one bucket, so the
wait is computed under a lock.

    from shopify_client import Shopify
    sf = Shopify()                                     # read-only
    shop = sf.graphql("{ shop { name } }")["shop"]
    for p in sf.paginate("query($c: String) { products(first: 250, after: $c) "
                         "{ nodes { handle } pageInfo { hasNextPage endCursor } } }",
                         "products"):
        ...

    python shopify_client.py          # connection check
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterator

# Pin the version: a contract change halfway through a migration is the last thing you
# want. Shopify releases quarterly and supports each version for at least 12 months.
DEFAULT_API_VERSION = "2026-10"


class ShopifyError(RuntimeError):
    pass


def load_env(env_file: Path | None = None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k.startswith("SHOPIFY_")}
    if env_file:
        for line in Path(env_file).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    if not env.get("SHOPIFY_STORE"):
        raise ShopifyError("SHOPIFY_STORE is not set (your-store.myshopify.com)")
    if not env.get("SHOPIFY_ACCESS_TOKEN") and not (
            env.get("SHOPIFY_CLIENT_ID") and env.get("SHOPIFY_CLIENT_SECRET")):
        raise ShopifyError("Set SHOPIFY_ACCESS_TOKEN, or SHOPIFY_CLIENT_ID + SHOPIFY_CLIENT_SECRET")
    return env


def is_mutation(query: str) -> bool:
    head = query.lstrip().split("{", 1)[0].split("(", 1)[0].strip().lower()
    return head.startswith("mutation")


class Shopify:
    def __init__(self, allow_writes: bool = False, env_file: Path | None = None,
                 timeout: int = 60, env: dict[str, str] | None = None) -> None:
        self.env = env if env is not None else load_env(env_file)
        self.store = self.env["SHOPIFY_STORE"]
        self.api_version = self.env.get("SHOPIFY_API_VERSION", DEFAULT_API_VERSION)
        self.allow_writes = allow_writes
        self.timeout = timeout
        self.url = f"https://{self.store}/admin/api/{self.api_version}/graphql.json"
        self.last_cost: dict = {}
        self._token = self.env.get("SHOPIFY_ACCESS_TOKEN")
        self._token_exp = float("inf") if self._token else 0.0
        self._token_lock = threading.Lock()
        self._bucket_lock = threading.Lock()
        self._bucket = 0.0        # points available when Shopify last told us
        self._bucket_t = 0.0      # when it told us
        self._bucket_rate = 0.0   # points restored per second
        self._bucket_max = 0.0
        self._typical_cost = 0.0  # largest query cost seen: reserving too little is what throttles

    # ---------------------------------------------------------------- auth
    def _access_token(self) -> str:
        if self._token and time.time() < self._token_exp - 300:
            return self._token
        with self._token_lock:
            if self._token and time.time() < self._token_exp - 300:
                return self._token
            body = urllib.parse.urlencode({
                "client_id": self.env["SHOPIFY_CLIENT_ID"],
                "client_secret": self.env["SHOPIFY_CLIENT_SECRET"],
                "grant_type": "client_credentials",
            }).encode()
            req = urllib.request.Request(
                f"https://{self.store}/admin/oauth/access_token", data=body,
                headers={"Content-Type": "application/x-www-form-urlencoded"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    data = json.loads(r.read())
            except urllib.error.HTTPError as e:
                raise ShopifyError(
                    f"Token request failed ({e.code}). Is the app installed on {self.store} and "
                    f"owned by the same organization?\n{e.read().decode('utf-8', 'replace')[:300]}"
                ) from e
            self._token = data["access_token"]
            self._token_exp = time.time() + int(data.get("expires_in", 86400))
            return self._token

    # ------------------------------------------------------------- graphql
    def graphql(self, query: str, variables: dict | None = None) -> Any:
        if is_mutation(query) and not self.allow_writes:
            raise ShopifyError("mutation blocked: this client is read-only. "
                               "Build Shopify(allow_writes=True) if you really mean to write.")
        body = json.dumps({"query": query, "variables": variables or {}}).encode()
        last_error: Exception | None = None
        for attempt in range(7):
            self._reserve()
            req = urllib.request.Request(self.url, data=body, method="POST", headers={
                "X-Shopify-Access-Token": self._access_token(),
                "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    data = json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code == 429 or (e.code >= 500 and attempt < 6):
                    last_error = e
                    time.sleep(float(e.headers.get("Retry-After") or 2 ** attempt))
                    continue
                raise ShopifyError(f"GraphQL HTTP {e.code}: "
                                   f"{e.read().decode('utf-8', 'replace')[:400]}") from e
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                # A TLS handshake timeout says nothing about the query: retry. Long bulk
                # loads keep a connection busy for hours and will hit one eventually.
                last_error = e
                if attempt < 6:
                    time.sleep(2 ** attempt)
                continue

            self._note_bucket(data)
            if "errors" in data:
                codes = {(e.get("extensions") or {}).get("code") for e in data["errors"]}
                if "THROTTLED" in codes and attempt < 6:
                    last_error = ShopifyError("THROTTLED")
                    time.sleep(self.throttle_wait(data, attempt))
                    continue
                raise ShopifyError(f"GraphQL errors: {json.dumps(data['errors'])[:400]}")
            return data["data"]
        raise ShopifyError(f"GraphQL: gave up after 7 attempts ({last_error})")

    def paginate(self, query: str, root: str, variables: dict | None = None,
                 cursor_var: str = "c") -> Iterator[dict]:
        """Yield the nodes of a connection. The query must take `$c: String` as `after`
        and select `nodes` and `pageInfo { hasNextPage endCursor }`.

        Shopify caps pagination at 25,000 objects: for bigger catalogs use a bulk
        operation, or look things up by handle (see check_destinations.py).
        """
        cursor = None
        while True:
            conn = self.graphql(query, {**(variables or {}), cursor_var: cursor})[root]
            yield from conn["nodes"]
            if not conn["pageInfo"]["hasNextPage"]:
                return
            cursor = conn["pageInfo"]["endCursor"]

    # ------------------------------------------------------- bucket control
    def _reserve(self) -> None:
        """Sleep just long enough for the next query to fit in the bucket."""
        while True:
            with self._bucket_lock:
                if self._bucket_rate <= 0 or self._typical_cost <= 0:
                    return  # nothing known yet
                now = time.monotonic()
                available = min(self._bucket + (now - self._bucket_t) * self._bucket_rate,
                                self._bucket_max)
                if available >= self._typical_cost:
                    self._bucket, self._bucket_t = available - self._typical_cost, now
                    return
                missing = (self._typical_cost - available) / self._bucket_rate
            time.sleep(min(missing, 5.0))

    def _note_bucket(self, data: dict) -> None:
        cost = (data.get("extensions") or {}).get("cost") or {}
        self.last_cost = cost
        ts = cost.get("throttleStatus") or {}
        if ts.get("currentlyAvailable") is None or not ts.get("restoreRate"):
            return
        with self._bucket_lock:
            self._bucket = float(ts["currentlyAvailable"])
            self._bucket_t = time.monotonic()
            self._bucket_rate = float(ts["restoreRate"])
            self._bucket_max = float(ts.get("maximumAvailable") or self._bucket)
            asked = cost.get("requestedQueryCost") or cost.get("actualQueryCost") or 0
            self._typical_cost = max(self._typical_cost, float(asked))

    @staticmethod
    def throttle_wait(data: dict, attempt: int) -> float:
        """Seconds to wait after THROTTLED: (cost - available) / restoreRate.

        Floor of 1 s so a high restore rate can't spin; ceiling of 30 s so an empty
        bucket doesn't stall a batch for minutes; plus `attempt` seconds so threads that
        wake together don't drain the bucket again at once.
        """
        cost = (data.get("extensions") or {}).get("cost") or {}
        ts = cost.get("throttleStatus") or {}
        asked = cost.get("requestedQueryCost") or 0
        available, rate = ts.get("currentlyAvailable"), ts.get("restoreRate") or 0
        if available is not None and rate > 0 and asked:
            wait = max(asked - available, 0) / rate
        else:
            wait = 2 ** attempt
        return min(max(wait + attempt, 1.0), 30.0)


def main() -> int:
    try:
        sf = Shopify()
        shop = sf.graphql("{ shop { name myshopifyDomain plan { publicDisplayName shopifyPlus } "
                          "currencyCode } }")["shop"]
    except ShopifyError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    print(f"✓ connected to {shop['myshopifyDomain']} ({shop['name']}) · "
          f"plan {shop['plan']['publicDisplayName']} · {shop['currencyCode']} · "
          f"API {sf.api_version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
