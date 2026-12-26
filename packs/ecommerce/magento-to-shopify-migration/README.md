# magento-to-shopify-migration

![Old Magento URLs on the left, their Shopify targets on the right: product, parent, category, chain, internal and home redirects](assets/banner.png)

A small Python toolkit, also packaged as a [Claude Code](https://claude.ai/code) skill, for
**Magento 2 → Shopify** migrations: the 301 redirect map, the checks that prove it works, the cutover
runbook, and the traps we hit doing a real multi-store, multi-language migration.

Standard library only. No MySQL server needed. Nothing writes to Shopify unless you say so.

---

## Why this exists

Writing the scripts is the easy part of a migration. It goes wrong in other places:

- **Redirects.** Years of URL rewrites, translated slugs per store view, legacy redirects
  chained on top of each other, SEO landings that don't appear in any table. One redirect
  pointing at a collection nobody created is a 404 on launch day.
- **Verification.** "97 % of URLs have a rule" means nothing until you weigh it by
  Search Console clicks. And checking the source of a rule isn't enough: you have to check
  its target too.
- **The cutover.** The day you switch domains, with orders coming in, the ERP mid-switch and
  marketplaces still connected.

This repo has the tools and the checklists for those parts. They come from a real
production migration and contain none of its data.

---

## What's inside

| Tool | What it does |
|---|---|
| `mysqldump_reader.py` | Reads tables straight from a `.sql`, `.sql.gz` or `.zip` dump, streaming, in one pass. Handles MySQL escaping and multi-line values. |
| `build_redirect_map.py` | `url_rewrite` → 301 map per store view, with a fallback ladder so no URL ends in a 404. Writes Shopify's import CSV and flags cross-domain conflicts. |
| `coverage_report.py` | Click-weighted coverage (Search Console), sitemap coverage, and **orphan targets**: rules pointing at pages you won't create. |
| `check_destinations.py` | Against the Shopify store (read-only): every target exists, is published, and no collection is empty. |
| `check_redirects_live.py` | HTTP smoke test, hop by hop. Catches loops, soft 404s on the home, the `/password` page, wrong targets. Rehearse on a test host before the DNS switch. |
| `rewrite_internal_links.py` | Rewrites links to the old store inside migrated HTML (CMS pages, category texts) using the same map. |
| `audit_store.py` | Reads the target store's real plan, limits, languages, markets and API bucket. |
| `shopify_client.py` | Admin GraphQL client: read-only by default, client-credentials auth, waits **before** sending so throttled writes aren't lost. |

And for Claude, in [`SKILL.md`](SKILL.md) and [`references/`](references/):

- [`shopify-limits.md`](references/shopify-limits.md): the Shopify facts that shape the design,
  each linked to the docs (checked Dec 2026), plus field notes.
- [`magento-gotchas.md`](references/magento-gotchas.md): EAV, scopes, stock, prices,
  `url_rewrite`, and the dump table list.
- [`redirects.md`](references/redirects.md): the fallback ladder and how to verify a map.
- [`cutover-runbook.md`](references/cutover-runbook.md): go/no-go gates, T-14d → T+30d hour
  by hour, rollback windows, what to watch for 72 hours.

---

## The redirect map in four commands

```bash
# 1. Pull the tables you need out of the dump (no MySQL server)
python scripts/mysqldump_reader.py extract --src magento.sql.gz --dst tables/ \
    url_rewrite catalog_category_entity catalog_category_entity_varchar \
    catalog_category_product catalog_product_super_link eav_entity_type eav_attribute

# 2. Build the map. products.csv = entity_id,handle of the products that WILL exist in Shopify
python scripts/build_redirect_map.py --tables tables/ --stores examples/stores.example.json \
    --products products.csv --out redirects/

# 3. Is it good enough? Weighted by real clicks, and no rule pointing at nothing
python scripts/coverage_report.py --map redirects/en.csv --gsc search-console-pages.csv --keep /blog
python scripts/check_destinations.py --map redirects/

# 4. After the DNS switch (or before, on a rehearsal host with --rewrite-host)
python scripts/check_redirects_live.py --gsc search-console-pages.csv --top 200 --map redirects/en.csv
```

What the map does with each old URL:

| Old URL | Goes to |
|---|---|
| live product, any of its category paths | `/products/<handle>` |
| product not migrated, child of a configurable | its live parent |
| product not migrated | deepest category it was in that will exist and isn't empty |
| category not migrated | nearest ancestor collection with products |
| legacy custom redirect | followed through the map, chain after chain |
| internal `catalog/product/view/id/N` | that product (or its fallback) |
| nothing left | the home of its market |

Every rule carries a `kind`, so you can count how many fell to each step and weigh them by clicks.

---

## Use it with Claude Code

```bash
git clone https://github.com/txampa/magento-to-shopify-migration \
  ~/.claude/skills/magento-to-shopify
```

Claude Code picks up skills from `~/.claude/skills/`. Then just describe the job:

```
"We're moving a Magento 2 store with 4 store views to Shopify. Where do we start?"
"Build the 301 map from this dump and tell me what share of clicks it covers"
"Check that every redirect target exists in the store before we switch DNS"
"Write the cutover plan for Saturday, two domains, the ERP stays the same"
"Our bulk metafield load keeps losing writes when it gets throttled"
```

The scripts also work on their own, without Claude.

---

## Credentials

Only `audit_store.py`, `check_destinations.py` and `shopify_client.py` talk to Shopify, and they
only read. They take credentials from environment variables or from a file passed with
`--env-file` (keep it out of git):

```bash
SHOPIFY_STORE=your-store.myshopify.com
SHOPIFY_CLIENT_ID=...          # Dev Dashboard app, client credentials grant (24 h token)
SHOPIFY_CLIENT_SECRET=...
# or, for an older admin-created app:
# SHOPIFY_ACCESS_TOKEN=shpat_...
```

---

## What it doesn't do

There is no generic "load my catalog" script, on purpose. Every catalog maps differently:
configurables and their axes, attributes that become metafields or filters, store views that
become markets, price rules, B2B. A one-size loader would be wrong for your store in ways you'd
find out late. `SKILL.md` gives Claude the conventions and the Shopify traps to write that loader
for your data: idempotent, dry-run by default, with its own verifier.

Magento 1 (`core_url_rewrite`) isn't supported by the scripts; most of the method still applies.

---

## Requirements and tests

Python 3.10+. No dependencies.

On Git Bash for Windows, arguments like `--keep /blog` get rewritten into Windows paths before
Python sees them. Run with `MSYS_NO_PATHCONV=1` in front, or use PowerShell.

```bash
python -m unittest discover -s tests
```

The tests run on a synthetic dump of a made-up shop (`tests/fixtures/mini_dump.sql`) and a local
HTTP server. No network, no store.

---

Built by [@Txampa](https://x.com/txampa) · MIT
