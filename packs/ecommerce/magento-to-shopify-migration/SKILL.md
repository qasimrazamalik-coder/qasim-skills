---
name: magento-to-shopify
version: "1.0.0"
description: "Use this skill when the user is migrating a store from Magento 2 / Adobe Commerce to Shopify: planning the migration, reading a Magento database dump without MySQL, mapping url_rewrite to Shopify 301 redirects, checking redirect coverage against Search Console clicks, checking that redirect targets exist in the Shopify store, rewriting old links inside migrated content, auditing the target store's real limits, loading data through the Admin GraphQL API without throttling failures, or planning the cutover, go/no-go and rollback. Do NOT trigger for theme work, app development or migrations from other platforms, unless the task is redirects or a cutover plan."
license: MIT. See LICENSE.txt
---

# Magento → Shopify migration

You are running a Magento 2 → Shopify migration with the user. The code is the easy part:
the migration succeeds or fails on mapping decisions, on redirects that keep the SEO, on a
cutover that loses no orders, and on knowing what to do when something breaks.

This skill gives you tested tools for the parts every migration has (reading the dump, the
301 map and its verification, the store audit, link rewriting, live smoke tests) and the
traps found doing it for real. The catalog transformer is NOT here on purpose: every
catalog's mapping is different. Write that one for the user's data, with the conventions
below.

## First questions (ask before writing anything)

1. **Which Magento?** Open source or Adobe Commerce (content staging changes the EAV keys:
   values link by `row_id`, not `entity_id`). Version. Can you get a `mysqldump`?
2. **Store views → markets.** How many websites, store views, languages, currencies,
   domains? Translated URL keys per store view?
3. **Shopify plan.** Basic/Shopify/Advanced or Plus. It decides the redirect ceiling
   (100,000 vs 20 million) and the API speed. Run `audit_store.py` on the target store.
4. **Catalog shape.** Products, configurables and their axes, attributes that must become
   filters, customer groups and tier prices, catalog price rules.
5. **SEO.** Search Console access per property. Layered-navigation SEO extensions
   (their landing URLs are not in `url_rewrite`). Blogs or other apps living under the
   same domain that must keep working.
6. **What else reads Magento.** ERP, marketplaces, feeds, email tools, reports. Each one
   needs a new path before the cutover, or it breaks silently on the day.

## How to work (non-negotiable)

- **Read-only by default.** `shopify_client.py` refuses mutations unless built with
  `allow_writes=True`. Scripts you write: dry-run by default, write only with `--apply`.
- **Every writer has a verifier.** `load_x.py --apply` ships with a read-only
  `verify_x.py`. "It ran without errors" is not verification.
- **Ledger before writing.** Save the previous value of everything you change to a JSON
  file, and give the writer a `--revert` that reads it.
- **Pilot, then all.** 3 items with `--apply` → verify → the rest.
- **Idempotent loads.** Store the Magento `entity_id` on each Shopify product (a
  metafield) and upsert by it. A load that dies halfway must resume where it stopped.
- **Never overwrite your inputs.** Dumps and exports carry a date in the name; extract
  each dump into its own folder. `mysqldump_reader.py extract` refuses a used folder.
- **Resolve, never assume.** IDs from Magento's EAV tables, Shopify plan limits, URL
  separators of SEO extensions: read them from the data, the store or the live site.
- **Weigh by clicks.** Prioritise every SEO decision by Search Console clicks, not by URL
  counts. It tells you what to fix and, just as useful, what to stop worrying about.
- **Same error twice → stop** and show it. Don't try a third variant blindly.

## The phases

| # | Phase | Tools / output | Done when |
|---|---|---|---|
| 0 | Audit target | `audit_store.py` | plan, limits, languages, markets known |
| 1 | Dump | `mysqldump` + `mysqldump_reader.py extract` | tables extracted, size and SHA-256 checked |
| 2 | Decide the model | a written mapping doc | every attribute, axis, category, store view has a destination |
| 3 | Load | your loader + verifier, bulk ops | verifier at 0 differences |
| 4 | Redirects | `build_redirect_map.py` → `coverage_report.py` → `check_destinations.py` | ≥99 % of clicks land on a real target, 0 orphan targets |
| 5 | Content | `rewrite_internal_links.py`, CMS triage | no links to the old store left in content |
| 6 | Rehearse | full pipeline on a fresh dump, timed, twice | times written down, verifiers at 0 |
| 7 | Cutover | `references/cutover-runbook.md`, `check_redirects_live.py` | go/no-go passed |
| 8 | After | 404 log → new rules, Search Console | 404s with traffic resolved |

### 1 · The dump

Take only the catalog tables, not the whole database (often 30–40 tables, a few % of the
size, no locks):

```bash
set -o pipefail   # otherwise a failing mysqldump hides behind gzip's exit code 0
mysqldump --single-transaction --quick --no-tablespaces --skip-lock-tables \
  "$DB" $TABLES | gzip > magento_catalog_$(date +%Y%m%d).sql.gz
ls -l magento_catalog_*.sql.gz && sha256sum magento_catalog_*.sql.gz
```

Check the size (a 20-byte file means mysqldump failed) and compare the SHA-256 on the
server and locally. The table list is in `references/magento-gotchas.md`.

```bash
python scripts/mysqldump_reader.py list    --src magento_catalog_20270105.sql.gz
python scripts/mysqldump_reader.py extract --src magento_catalog_20270105.sql.gz \
    --dst tables_20270105/ url_rewrite eav_entity_type eav_attribute ...
```

### 3 · Loading the catalog

Write the loader for this catalog. What holds everywhere:

- **GraphQL only.** The REST Admin API is legacy. For thousands of products use bulk
  operations; product by product over REST takes hours per pass, and you will iterate.
- **`productSet` replaces lists.** Variants, metafields and collections you don't send are
  deleted. Use it to create or fully sync; use `productUpdate`,
  `productVariantsBulkUpdate` and `metafieldsSet` for partial changes, or you will wipe
  what the merchant's team edited in Shopify meanwhile.
- **Limits come from the shop.** `shop.resourceLimits` gives max variants and options per
  product. Check every configurable against them before loading.
- **Translations:** `translationsRegister`, at most 250 per call. Send only the keys that
  changed: re-sending everything for one new metafield costs hours.
- **Throttling:** use `shopify_client.py` (it waits before firing, from
  `throttleStatus`) or copy its bucket logic. A throttled call is HTTP 200 with
  `THROTTLED`; treating it as an error loses writes.
- **Keep Magento live until the cutover.** Plan a delta cycle from day one: the base is
  what is LOADED in Shopify, never the newest export. Diff new export vs base, send only
  changes, and keep what the team edited in Shopify.

### 4 · Redirects

```bash
python scripts/build_redirect_map.py --tables tables/ --stores stores.json \
    --products products.csv [--categories categories.csv] [--pages pages.csv] --out redirects/
python scripts/coverage_report.py --map redirects/en.csv --gsc gsc-pages.csv --keep /blog
python scripts/coverage_report.py --map redirects/ --existing will-exist.csv
python scripts/check_destinations.py --map redirects/        # against the store, read-only
```

`products.csv` (`entity_id,handle`) is the list of products that WILL exist in Shopify;
the loader should write it. The rules and why: `references/redirects.md`.

### 7 · Cutover

Domains go one by one, lowest traffic first. Before the switch, rehearse on a test host:

```bash
python scripts/check_redirects_live.py --gsc gsc-pages.csv --top 200 \
    --map redirects/en.csv --rewrite-host www.example.com=rehearsal.example.com
```

After the switch, the same command without `--rewrite-host`. Full template with gates,
timings, rollback windows and the 72-hour watch list: `references/cutover-runbook.md`.

## Tools

| Script | Writes? | What it does |
|---|---|---|
| `mysqldump_reader.py` | local files | list/extract tables from .sql/.gz/.zip in one pass; rows as dicts; table → CSV |
| `shopify_client.py` | only with `allow_writes=True` | Admin GraphQL client: token or client credentials, bucket-aware throttling, retries |
| `audit_store.py` | no | plan, limits, languages, markets, counts, API bucket of the target store |
| `build_redirect_map.py` | local files | url_rewrite → per-store 301 map + Shopify import CSV + conflicts |
| `coverage_report.py` | no | click-weighted coverage, sitemap coverage, orphan targets |
| `check_destinations.py` | no | every target exists, is visible, collections aren't empty |
| `check_redirects_live.py` | no | HTTP smoke test, hop by hop, soft-404 and /password detection |
| `rewrite_internal_links.py` | local files | old-store links inside HTML content → new relative paths |
| `handles.py` | — | the one handle normaliser + collision finder |

Python 3.10+, standard library only. Tests: `python -m unittest discover -s tests`.

## References

- `references/shopify-limits.md`: the Shopify facts that shape the design, with sources.
- `references/magento-gotchas.md`: data traps in Magento, and the dump table list.
- `references/redirects.md`: the redirect rules, the fallback ladder, how to verify.
- `references/cutover-runbook.md`: go/no-go gates, T-14d to T+30d, rollback, monitoring.
