#!/usr/bin/env python3
"""Build the 301 map from Magento's url_rewrite to Shopify. Offline, read-only.

THE RULE: no indexed URL ends in a 404. A product you don't migrate still gets a
redirect, to the closest page that keeps the search intent:

    live product            -> /products/<handle>
    dead configurable child -> its live parent product (same item, other size/colour)
    dead product            -> the deepest category it belonged to that will exist
                               and still has live products (never an empty collection)
    category not migrated   -> nearest ancestor collection with live products
    legacy custom redirect  -> followed through the map, chain after chain
    nothing left            -> the store's home (rare; check its clicks before you care)

Inputs (see examples/ and the README):

    --tables      folder of extracted tables (mysqldump_reader.py extract). Needs
                  url_rewrite; catalog_product_super_link, catalog_category_product and
                  catalog_category_entity enable the fallbacks; eav_entity_type,
                  eav_attribute and catalog_category_entity_varchar let it derive
                  category handles when you don't pass --categories.
    --stores      JSON: store_id -> {code, source_prefix, target_prefix, host}
    --products    CSV entity_id,handle: the products that WILL exist in Shopify
    --categories  CSV entity_id,handle (optional): the collections that will exist
    --pages       CSV source_slug,handle (optional): CMS pages; empty handle = not migrated

Outputs in --out:

    <code>.csv               source,target,kind for each store view
    shopify-import.csv       "Redirect from,Redirect to", all stores merged
    conflicts.csv            same path, different target in two stores (left out of the import)
    categories-derived.csv   the category handles it derived, to review and pass back
    summary.json

Shopify redirects are paths, shared by every domain of the shop. If your store views
used different domains and the same path meant different things, those rules can't live
in Shopify's redirect table: they land in conflicts.csv and need an edge worker.

    python build_redirect_map.py --tables tables/ --stores stores.json \\
        --products products.csv --out redirects/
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
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handles import find_collisions, handle  # noqa: E402
from mysqldump_reader import iter_rows  # noqa: E402

SHOPIFY_REDIRECT_LIMIT = 100_000  # non-Plus plans; Plus allows 20,000,000
INTERNAL_PRODUCT = re.compile(r"^catalog/product/view/id/(\d+)")
INTERNAL_CATEGORY = re.compile(r"^catalog/category/view/id/(\d+)")


def log(msg: str = "") -> None:
    print(msg, flush=True)


def read_map_csv(path: Path, key: str, value: str) -> dict[str, str]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = {key, value} - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path.name}: missing column(s) {', '.join(sorted(missing))}")
        return {row[key].strip(): (row[value] or "").strip() for row in reader if row[key].strip()}


def table(tables: Path, name: str, required: bool = False) -> Path | None:
    p = tables / f"{name}.sql"
    if p.exists():
        return p
    if required:
        raise SystemExit(f"Missing {p}. Extract it with mysqldump_reader.py extract.")
    return None


# ------------------------------------------------------------------ catalog
class Catalog:
    """What will exist in Shopify, and the category tree to climb when it doesn't."""

    def __init__(self, tables: Path, products: dict[str, str], categories: dict[str, str]):
        self.products = products
        self.categories = categories
        self.parent_of_child: dict[str, str] = {}
        self.cats_of_product: dict[str, list[str]] = defaultdict(list)
        self.cat_parent: dict[str, str] = {}
        self.cat_level: dict[str, int] = {}
        self.cat_has_live: set[str] = set()

        if p := table(tables, "catalog_product_super_link"):
            for row in iter_rows(p):
                self.parent_of_child.setdefault(row["product_id"], row["parent_id"])
        if p := table(tables, "catalog_category_entity"):
            for row in iter_rows(p):
                self.cat_parent[row["entity_id"]] = row["parent_id"]
                self.cat_level[row["entity_id"]] = int(row["level"] or 0)
        if p := table(tables, "catalog_category_product"):
            for row in iter_rows(p):
                self.cats_of_product[row["product_id"]].append(row["category_id"])
                if row["product_id"] in products:
                    # A live product makes its category and every ancestor non-empty
                    # (anchor categories show their children's products).
                    cat = row["category_id"]
                    for _ in range(50):
                        if not cat or cat in self.cat_has_live:
                            break
                        self.cat_has_live.add(cat)
                        cat = self.cat_parent.get(cat, "")

    def usable_category(self, cat: str) -> str:
        """The category itself or its nearest ancestor that will exist and isn't empty."""
        for _ in range(50):
            if not cat:
                return ""
            if cat in self.categories and (not self.cat_has_live or cat in self.cat_has_live):
                return cat
            cat = self.cat_parent.get(cat, "")
        return ""

    def product_fallback(self, entity_id: str) -> tuple[str, str]:
        """(path, kind) for a product that won't exist, or ("", "")."""
        parent = self.parent_of_child.get(entity_id)
        if parent and parent in self.products:
            return f"/products/{self.products[parent]}", "product_to_parent"
        best, best_level = "", -1
        for cat in self.cats_of_product.get(entity_id, []):
            usable = self.usable_category(cat)
            level = self.cat_level.get(usable, 0)
            if usable and level > best_level:
                best, best_level = usable, level
        if best:
            return f"/collections/{self.categories[best]}", "product_to_category"
        return "", ""


def derive_categories(tables: Path, out: Path) -> dict[str, str]:
    """Category handles from the store-0 url_key, made unique.

    The entity_type_id of catalog_category is RESOLVED, never assumed: the textbook
    value (3) is not what every install has, and a wrong id silently matches nothing.
    """
    etype = next((r["entity_type_id"] for r in iter_rows(table(tables, "eav_entity_type", True))
                  if r["entity_type_code"] == "catalog_category"), None)
    if etype is None:
        raise SystemExit("eav_entity_type has no 'catalog_category'")
    attr = next((r["attribute_id"] for r in iter_rows(table(tables, "eav_attribute", True))
                 if r["attribute_code"] == "url_key" and r["entity_type_id"] == etype), None)
    if attr is None:
        raise SystemExit(f"eav_attribute has no url_key for entity_type {etype}")

    keys: dict[str, str] = {}
    for row in iter_rows(table(tables, "catalog_category_entity_varchar", True)):
        if "entity_id" not in row:
            raise SystemExit("This dump links EAV values by row_id (Adobe Commerce with content "
                             "staging). Build categories.csv yourself and pass --categories.")
        if row["attribute_id"] == attr and row["store_id"] == "0" and row["value"]:
            keys[row["entity_id"]] = row["value"]

    levels: dict[str, int] = {}
    parents: dict[str, str] = {}
    if p := table(tables, "catalog_category_entity"):
        for row in iter_rows(p):
            levels[row["entity_id"]] = int(row["level"] or 0)
            parents[row["entity_id"]] = row["parent_id"]
    # Levels 0 and 1 are the tree root and the store root ("Default Category").
    keys = {c: k for c, k in keys.items() if levels.get(c, 2) >= 2}

    handles = {c: handle(k) for c, k in keys.items()}
    renamed: dict[str, str] = {}
    for h, ids in find_collisions(keys.items()).items():
        # url_key is unique per level in Magento, a handle is global in Shopify.
        for c in ids:
            parent_key = keys.get(parents.get(c, ""), "")
            handles[c] = handle(f"{parent_key}-{keys[c]}") if parent_key else h
            renamed[c] = h
    for h, ids in find_collisions(handles.items()).items():
        for c in ids[1:]:
            handles[c] = f"{h}-{c}"
            renamed[c] = h

    out.mkdir(parents=True, exist_ok=True)
    with (out / "categories-derived.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["entity_id", "handle", "url_key", "renamed_from"])
        for c in sorted(handles, key=int):
            w.writerow([c, handles[c], keys[c], renamed.get(c, "")])
    log(f"  categories derived from url_key: {len(handles):,}"
        f" ({len(renamed):,} renamed to avoid collisions, see categories-derived.csv)")
    return handles


# --------------------------------------------------------------------- map
def build(tables: Path, stores: dict[str, dict], catalog: Catalog,
          pages: dict[str, str] | None, max_rounds: int) -> tuple[dict[str, list], Counter]:
    by_code = {s["code"]: s for s in stores.values()}
    rules: dict[str, dict[str, tuple[str, str]]] = {code: {} for code in by_code}
    pending: dict[str, dict[str, str]] = defaultdict(dict)  # code -> src -> magento target_path
    index: dict[str, dict[str, str]] = defaultdict(dict)  # code -> raw magento path -> target
    stats: Counter = Counter()
    hosts = {s.get("host", "").lower() for s in stores.values() if s.get("host")}

    def resolve_entity(kind: str, ident: str) -> tuple[str, str]:
        if kind == "product":
            if ident in catalog.products:
                return f"/products/{catalog.products[ident]}", "product"
            return catalog.product_fallback(ident)
        usable = catalog.usable_category(ident)
        if usable:
            return f"/collections/{catalog.categories[usable]}", (
                "category" if usable == ident else "category_to_ancestor")
        return "", ""

    for row in iter_rows(table(tables, "url_rewrite", True)):
        store = stores.get(row["store_id"])
        if not store:
            stats["skipped_store"] += 1
            continue
        code = store["code"]
        raw = (row["request_path"] or "").lstrip("/")
        if not raw:
            continue
        src = f"{store.get('source_prefix', '')}/{raw}"
        etype = row["entity_type"]

        if etype in ("product", "category"):
            target, kind = resolve_entity(etype, row["entity_id"])
            if not target:
                rules[code][src] = ("", f"{etype}_to_home")
                continue
        elif etype == "cms-page":
            slug = raw[:-5] if raw.endswith(".html") else raw
            if pages is None:
                target, kind = f"/pages/{handle(slug)}", "page"
            elif pages.get(slug):
                target, kind = f"/pages/{pages[slug]}", "page"
            else:
                rules[code][src] = ("", "page_not_migrated_to_home")
                continue
        elif etype == "custom":
            pending[code][src] = (row["target_path"] or "").strip()
            continue
        else:
            stats[f"skipped_type_{etype or 'empty'}"] += 1
            continue
        rules[code][src] = (target, kind)
        index[code][raw] = target

    # Legacy redirects point to Magento paths, often to other redirects (chains built
    # up over the years). Each round, what got resolved can resolve what pointed at it.
    for code, items in pending.items():
        prefix = by_code[code].get("source_prefix", "")
        for _ in range(max_rounds):
            progress = 0
            for src, raw_target in list(items.items()):
                key = _raw(raw_target, hosts)
                if key and key in index[code]:
                    rules[code][src] = (index[code][key], "custom_chain")
                    index[code][src[len(prefix):].lstrip("/")] = index[code][key]
                    del items[src]
                    progress += 1
            if not progress:
                break

    # Legacy redirects left: internal Magento paths, external URLs, or the home.
    for code, items in pending.items():
        for src, raw_target in items.items():
            target, kind = "", ""
            if m := INTERNAL_PRODUCT.match(raw_target.lstrip("/")):
                target, kind = resolve_entity("product", m.group(1))
            elif m := INTERNAL_CATEGORY.match(raw_target.lstrip("/")):
                target, kind = resolve_entity("category", m.group(1))
            elif raw_target.startswith(("http://", "https://")) and \
                    urlparse(raw_target).netloc.lower() not in hosts:
                target, kind = raw_target, "external"
            rules[code][src] = (target, kind) if target else ("", "custom_to_home")

    # Targets were kept as bare Shopify paths so chains could match them. Now prefix
    # them for their market (e.g. /fr) and point the leftovers at that market's home.
    out: dict[str, list] = {}
    for code, items in rules.items():
        prefix = by_code[code].get("target_prefix", "")
        final = []
        for src, (target, kind) in items.items():
            if kind != "external":
                target = f"{prefix}{target}" if target else (prefix or "/")
            if src != target:
                final.append((src, target, kind))
        out[code] = sorted(final)
    for items in out.values():
        stats.update(k for _, _, k in items)
    return out, stats


def _raw(target_path: str, hosts: set[str]) -> str:
    """A url_rewrite target_path as the key it would have in the index."""
    if target_path.startswith(("http://", "https://")):
        u = urlparse(target_path)
        if u.netloc.lower() not in hosts:
            return ""
        target_path = u.path
    return target_path.split("#", 1)[0].lstrip("/")


def write_outputs(out: Path, rules: dict[str, list], stats: Counter) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    for code, items in rules.items():
        with (out / f"{code}.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["source", "target", "kind"])
            w.writerows(items)

    by_path: dict[str, dict[str, str]] = defaultdict(dict)  # path -> {code: target}
    for code, items in rules.items():
        for src, target, _ in items:
            by_path[src][code] = target
    conflicts = {p: t for p, t in by_path.items() if len(set(t.values())) > 1}
    with (out / "shopify-import.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Redirect from", "Redirect to"])
        for path in sorted(by_path):
            if path not in conflicts:
                w.writerow([path, next(iter(by_path[path].values()))])
    with (out / "conflicts.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "store", "target"])
        for path in sorted(conflicts):
            for code, target in sorted(conflicts[path].items()):
                w.writerow([path, code, target])

    importable = len(by_path) - len(conflicts)
    summary = {
        "rules_per_store": {c: len(v) for c, v in rules.items()},
        "by_kind": dict(stats.most_common()),
        "shopify_import_rows": importable,
        "conflicts": len(conflicts),
        "fits_non_plus_limit": importable <= SHOPIFY_REDIRECT_LIMIT,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tables", type=Path, required=True)
    ap.add_argument("--stores", type=Path, required=True)
    ap.add_argument("--products", type=Path, required=True)
    ap.add_argument("--categories", type=Path)
    ap.add_argument("--pages", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--max-rounds", type=int, default=10)
    args = ap.parse_args(argv)

    stores = json.loads(args.stores.read_text(encoding="utf-8"))
    for sid, s in stores.items():
        if not s.get("code"):
            raise SystemExit(f"{args.stores.name}: store {sid} has no 'code'")
    products = read_map_csv(args.products, "entity_id", "handle")
    log(f"  products that will exist: {len(products):,}")
    categories = (read_map_csv(args.categories, "entity_id", "handle") if args.categories
                  else derive_categories(args.tables, args.out))
    pages = read_map_csv(args.pages, "source_slug", "handle") if args.pages else None

    catalog = Catalog(args.tables, products, categories)
    rules, stats = build(args.tables, stores, catalog, pages, args.max_rounds)
    summary = write_outputs(args.out, rules, stats)

    total = sum(summary["rules_per_store"].values())
    to_home = sum(v for k, v in stats.items() if k.endswith("_to_home"))
    log("\nRules per store:")
    for code, n in summary["rules_per_store"].items():
        log(f"  {code:<10} {n:>9,}")
    log("\nBy kind:")
    for kind, n in stats.most_common():
        log(f"  {kind:<28} {n:>9,}")
    if total:
        log(f"\nFalling back to the home: {to_home:,} ({100 * to_home / total:.1f}%)."
            " Weigh them by clicks (coverage_report.py) before spending time on them.")
    log(f"Shopify import rows: {summary['shopify_import_rows']:,} · conflicts: {summary['conflicts']:,}")
    if not summary["fits_non_plus_limit"]:
        log(f"⚠ More than {SHOPIFY_REDIRECT_LIMIT:,} redirects: over the non-Plus limit. "
            "Serve the map from an edge worker, or trim by clicks.")
    log(f"\n-> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
