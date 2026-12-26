# Cutover runbook (template)

Copy this, put real dates and names in, and keep it next to the code. Every step has:
**who · what exactly · how it's checked · how it's undone**. A step without a check or an
undo isn't ready.

Roles used below: **OWN** (the owner who decides go/no-go), **DEV** (whoever runs the
scripts), **OPS** (DNS/CDN), **CAT** (catalog team), **ERP** (whoever runs the ERP side).

## Go/no-go gates (all green before T-14d)

| # | Gate | Check |
|---|---|---|
| G1 | Orders flow end to end: Shopify → ERP/fulfilment → tracking back → customer email, including the odd cases (export, returns, multi-currency) | a real test order per market, documented |
| G2 | Redirect map regenerated from a recent dump, **0 orphan targets** | `coverage_report.py --existing` and `check_destinations.py` exit 0 |
| G3 | Click-weighted coverage ≥ 99 % per property | `coverage_report.py --gsc --min-coverage 99` |
| G4 | Redirect serving rehearsed on a test hostname with the top URLs of each domain | `check_redirects_live.py --rewrite-host …` exit 0 |
| G5 | Delta pipeline (dump → extract → export → diff → load → verify) run twice end to end, times written down | the two timings |
| G6 | Payments live in every market and currency, local methods decided | test payment + refund per market |
| G7 | Shipping zones, rates and taxes per market | checkout of a sample cart per market |
| G8 | Transactional emails in every language, sending domain authenticated | test emails received |
| G9 | Every system that read Magento (marketplaces, feeds, ERP, email, reports) has a new path or is consciously switched off | list, one owner per line |

## T-14d · structural freeze, rehearsal 1

| Who | What | Check | Undo |
|---|---|---|---|
| OWN | Go/no-go 1 against the gates. Write the decision down | written decision | — |
| OWN → team | Freeze notice (template below). One channel for exceptions | acknowledgement from every lead | — |
| CAT | **Structural freeze in Magento:** category tree, URL keys of existing products and categories, attributes and options, layered-nav settings, catalog price rules, CMS pages and blocks, store views, manual URL rewrites. Still open until T-1d: prices, new products, images, stock | DEV diffs a control dump at T-1d: 0 changes in those tables | lift the freeze, move the date |
| OPS | Export every DNS zone involved (rollback copy). Don't touch MX, verification TXT, SPF/DKIM | files saved | — |
| DEV | Rehearsal 1 of the full pipeline on a real dump, timed | times written, verifiers at 0 | none: the store is still locked |

## T-7d · rehearsal 2, dependencies closed

| Who | What | Check |
|---|---|---|
| DEV | Rehearsal 2, timed; compare with rehearsal 1 | times within plan |
| DEV · OPS | Redirect serving rehearsed again on test hostnames | `check_redirects_live.py` exit 0 |
| OWN | Every G9 line closed | list all green |

## T-1d · total freeze and final delta

The new store is still password-protected: none of this is public.

| Time | Who | What | Check | Undo |
|---|---|---|---|---|
| 12:00 | OWN | Final notice: catalog closes at 18:00 | — | — |
| 18:00 | CAT | **Total catalog freeze** in Magento (stock keeps moving in the ERP) | — | — |
| 18:05 | DEV | Final dump (`pipefail`, size, SHA-256 both ends), catalog price rules the same day | sizes and hashes match | — |
| 18:30 | DEV | Extract → export → diff against what is LOADED (not the previous export) | counts vs T-3d | keep the previous export |
| 19:00 | DEV | Delta load, translations of the delta, verifiers | verifiers at 0 | re-run (idempotent) |
| 20:00 | DEV | Products that disappeared: repoint their rules (parent → category) | `coverage_report.py --existing` exit 0 | previous map kept |
| 21:00 | DEV | Collections and pages final; publish the catalog to the Online Store only | counts = plan | ledger + `--revert` |
| 22:00 | DEV | All verifiers + `check_destinations.py` | all exit 0 | — |
| 22:30 | OPS | Second DNS export (the one rollback uses) | files saved | — |
| 23:00 | OWN | **Go/no-go 2.** If no: nothing to undo, Magento stays live | written decision | — |

## T-0 · the switch

| Time | Who | What | Check | Undo |
|---|---|---|---|---|
| 06:00 | OPS | Pause marketplace listings / channels fed by Magento | 0 new channel orders | reopen |
| 06:00 | DEV | Magento maintenance mode (503, temporary, doesn't hurt SEO), whitelisting the team's IPs | `curl -I` → 503; paths that stay on the old origin → 200 | disable maintenance |
| 06:00 | DEV · ERP | Stop sync jobs that write to Magento; final stock into Shopify | stock per SKU equal on both sides | restart jobs |
| 09:00 | OWN | Test order on the locked store: payment → ERP → email in its language → refund | order visible downstream | refund |
| 09:30 | OPS | **Canary domain** (least traffic): point it at Shopify, add it in Shopify admin, wait for the certificate | home 200 with valid cert; `check_redirects_live.py` on its top URLs | restore DNS record |
| 10:15 | OPS | Remaining domains, **from least to most traffic**, same steps | per domain: cert + top URLs | restore DNS record |
| — | OPS | Primary domain and languages per domain set in Shopify (remove languages that shouldn't hang off a domain before switching it, or duplicate URLs appear) | `hreflang` and canonical correct | — |
| 11:30 | OWN | Remove the store password | home 200 without password | put it back |
| 11:35 | DEV | Smoke test: `check_redirects_live.py --gsc … --top 200 --map …` per domain, plus robots.txt, sitemap.xml host, `hreflang`, canonical | ≥ 99 % OK, 0 5xx | — |
| 12:00 | OWN | Small real orders in the main markets with card and a local method | captured, downstream, emailed, refunded | refund |
| 12:30 | OWN · OPS | Reopen channels **only** if their new path is tested | first channel order downstream | pause again |
| **13:00** | **OWN** | **GO / NO-GO.** Smoke ≥ 99 %, 0 5xx, test orders complete, stock balanced. After GO there is no clean way back | written decision | rollback below until 13:00 |

## Rollback

| When | How | Loses |
|---|---|---|
| Before T-0 06:00 | Nothing to undo: the new store is still locked | nothing |
| T-0 06:00 → GO | Restore DNS from the T-1d export; password back on Shopify; Magento maintenance off; restart sync jobs; reopen channels; refund test orders | the morning |
| After GO | **Fix forward**: new redirect rules, native Shopify redirects for single paths. Design the redirect layer with a pass-through switch from day one. Full rollback means re-keying real orders by hand: owner's call only | — |

## First 72 hours

| Signal | Where | Alarm | Who · how often |
|---|---|---|---|
| Old paths with no rule | edge/CDN logs | any path > 20 hits/h | DEV · hourly day 1, then every 4 h |
| 404 and 5xx per domain | CDN analytics | 5xx > 0.5 %, 404 at 2× normal | DEV · hourly |
| Orders per market | Shopify vs the 4-week average before | < 50 % of expected at 6 h | OWN · every 2 h |
| Payments | payment provider: authorisation rate per method/country | drop > 10 points | OWN · twice a day |
| Stuck orders | ERP/connector queue | any order > 30 min | ERP · every 2 h |
| Stock | ERP vs Shopify per SKU | > 0.5 % SKUs differ | DEV · twice a day |
| Emails | Shopify notifications, bounces | bounce > 2 % | OWN · daily |
| Search Console | pages report, crawl stats, clicks per property (1–3 days delay) | 404 rise or clicks −20 % week on week | DEV · T+2d, T+7d |

## T+1d … T+30d

- **T+1d:** 404 report → new rules. Submit the new sitemaps in each Search Console
  property, remove the old ones. No "Change of address" if domains don't change.
- **T+2d:** first full working day: fulfilment, tracking, emails per language; orders per
  market vs plan.
- **T+7d:** Search Console review; switch off the old sync jobs; Magento admin read-only.
  Don't shut the old server down while anything (a blog, files) still lives on it.
- **T+30d:** final verified backup (by SHA-256) before any decommissioning; close the 404
  report.

## Freeze notice (T-14d)

> From **[date] 18:00** the catalog structure in Magento is frozen until we're live on
> Shopify: categories, URLs, attributes, filters, price rules, content pages.
> You can still change prices, add products, upload images and move stock until
> **[T-1d] 18:00**, when everything freezes.
> Anything urgent in between: write it in **[channel]** and we'll apply it in both systems.
> Go-live: **[date]**. Thanks for your patience.
