---
name: woocommerce-attribute-stock
description: Design, audit, configure, troubleshoot, and automate WooCommerce Attribute Stock setups (shared stock pools, match rules, stock multipliers, components/bundles, "Any" variations, REST API, CSV import/export, and PHP hooks). Use whenever working on a WordPress/WooCommerce store that uses Attribute Stock for WooCommerce (Lite or Pro) or asks to set up shared/attribute-level inventory.
---

# WooCommerce Attribute Stock

Official agent skill for **Attribute Stock for WooCommerce** (plugin slug `woocommerce-attribute-stock` for Pro, `attribute-stock-for-woocommerce` for Lite). Documentation: https://mewz.dev/docs (machine-readable index: https://mewz.dev/llms.txt).

## 1. Check Edition First (Lite vs. Pro)

Before proposing or applying changes, verify which edition is installed:

- **Attribute Stock Lite (free):** Includes admin dashboard, match rules & filters, order deduction/restoration, nested components (internal tracking), attribute/term multipliers, Stock History & Analytics, CSV import/export, and native `/wp-json/wc/v3/attribute-stock` REST API & webhooks. **Does NOT limit storefront availability or prevent overselling.**
- **Attribute Stock Pro (paid):** Adds real-time storefront stock syncing, shared cart validation (Classic + Blocks), pending checkout stock holds, product/variation multipliers & decimal product stock, `"Any"` variation expansion & greyed-out/hidden options, per-item & global backorders, dynamic Product SKU/Image inheritance, catalog visibility syncing, `/wc/v3/products` ERP compatibility mode, Multisite shared stock pools, Global Settings, and multilingual/waitlist integrations.

Do not configure Pro-only features (such as storefront stock enforcement, product multipliers, per-item backorders, `internal`, `product_sku`, `product_image`, or `/wc/v3/products` compatibility mode) and expect them to work on Lite.

## 2. Core Mental Model

Keep these exact mechanics in mind — almost every setup mistake comes from misunderstanding one of them:

### Attribute Stock vs. Native WooCommerce Product Stock
- **Attribute Stock sole source of truth (most common):** Set `manage_stock: false` and `stock_status: "instock"` on the WooCommerce product and its variations.
- **Both enabled:** WooCommerce enforces the **lower** of product stock and matching Attribute Stock, and orders deduct from **both**.
- **Opt out a specific product/variation:** Set post meta `_mewz_wcas_exclude = 1` ("Ignore attribute stock" in Inventory tab).

### Match Rules & Filters
- **Top-to-bottom priority:** Rules run in order. Unless `multiplex: true`, matching stops at the **first** matching rule.
- **AND within a rule:** All conditions inside one rule must match (e.g. `Color: Black` AND `Size: Large` go in **one** rule — never split into two rules unless you want OR!).
- **OR within a condition:** Multiple terms/products inside one condition match if any one matches (e.g. `Size: Small | Medium`).
- **Empty term list (`[]` / `*`):** Matches **any term** of that attribute. Be careful combining this with `quantity: 0` without a product/category filter — it can mark an entire catalog out of stock.
- **Product conditions (`type_id = "0"`):** Target specific parent product IDs directly (works for simple products, variable products, and bundles).
- **Special rule multipliers:**
  - `""` (blank): Inherit matching term multiplier, or default to `1`.
  - Positive number/decimal (`"2"`, `"0.5"`): Deduct that amount per purchased unit.
  - `"0"`: Force matched products out of stock (`0` available).
  - `"-1"`: **Stop/exclude rule** — immediately stops evaluating rules on this stock item so it does not match. Place above broader rules.
- **Filters precedence:** `excl_products` (immediate fail) → `products` (immediate pass) → `product_types` → `categories` / `excl_categories` (category filters automatically include descendant categories).

### Multiplier Precedence
Strict resolution order:
- **`lock_multipliers: false` (default):** `Variation > Product > Match Rule > Term > 1`
- **`lock_multipliers: true`:** `Match Rule > Term > 1` (ignores product/variation multipliers — essential for internal items like mailer boxes so a `1.5×` bundle still deducts `1` box).
- **Term multipliers warning:** Never set term multipliers on **two different global attributes** used by the same product — resolution between competing attribute terms is non-deterministic. Put term multipliers on one controlling attribute only, or use explicit variation/rule multipliers.
- **Decimal product stock:** Attribute Stock items always support decimals. Using decimal multipliers against **native WooCommerce product stock** requires setting Global Setting **Product stock format** (`mewz_wcas_product_stock_format`) to `decimal` or `decimal_int`.

### Parallel Items vs. Components (Series)
- **Multiple independent matching stock items (parallel — AND):** Both are required simultaneously. Storefront availability = `min(item1_avail, item2_avail)`; orders deduct from **all** matching items.
- **Parent → Child components (series — premade-first / buildable / BOM):** Orders consume the parent's own stock first, then build remaining units from its child components.
  - Effective parent availability = `own_qty + min(floor(child_i_qty / child_i_mult))` (computed recursively up to `components_max_depth`, default `5`, max `28`).
  - For pure kits/BOMs with no pre-assembled shelf stock, set the parent's `quantity` to `0` and add every part under `components.child`.
  - For sequential batches or multi-supplier fallback (`A → B → C`), chain `A` → child `B` → child `C`.
  - Child components do **not** need match rules of their own (unless also sold standalone) and ignore `internal: true` on the child.

## 3. Safety Rules (Mandatory for Live Stores)

Whenever connecting to or mutating a live WooCommerce store:

1. **Read before write:** Always fetch existing products, global attributes/terms, and `/wp-json/wc/v3/attribute-stock` items first before designing or modifying anything.
2. **Confirm before mutating:** Present a concise plan listing exact stock items to create/update, match rules, multipliers, components, affected products, and any WooCommerce product stock changes needed — and wait for explicit user approval before running `POST`, `PUT`, `DELETE`, or `batch`.
3. **Keep deletions reversible:** Prefer disabling (`"enabled": false`) or moving items to Trash so every change can be undone.
4. **Prevent accidental catalog outages:** Never create an enabled `quantity: 0` stock item with an unfiltered broad rule (e.g. attribute with empty terms `[]`) unless explicitly intended.
5. **Protect credentials:** Never hardcode WooCommerce Consumer Keys/Secrets (`ck_...` / `cs_...`) into files or ask the user to paste raw secrets into chat. Reference credentials strictly via environment variables (`$WC_URL`, `$WC_KEY`, `$WC_SECRET`), or use the CSV workflow when API credentials are not configured. Recommend testing big restructures on staging or taking a CSV export backup first.

## 4. Setup Decision Tree

Translate a store owner's inventory requirements using these patterns (see `references/common-setups.md` for full worked blueprints):

| Inventory scenario | Recommended pattern |
| --- | --- |
| Single product sold in multiple weights/lengths/packs (not shared with other products) | Native WooCommerce product stock + **Product stock format: Decimal** + variation multipliers (no Attribute Stock item needed; Pro). |
| Multiple products/variations sharing the same raw blank, bulk pool, or material | One Attribute Stock item per physical pool + match rules (use global attributes or product conditions). Disable WC `manage_stock` on linked products. |
| Premade shelf stock + made-to-order fallback from raw parts | Parent stock item (with premade `quantity`) + raw parts as `components.child`. |
| Bundles, kits, or multi-level BOMs | Parent stock item (`quantity: 0`) + parts (or sub-assembly stock items) in `components.child` with exact multipliers. |
| Sequential lots / multi-supplier fallback (`A` then `B` then `C`) | Chain `A` → child `B` → child `C`; match products only to `A`. |
| Multi-slot custom picker (e.g. pick 3 coasters from 3 colors, repeats allowed) | One `"Any"` variation + one stock item per color with **`multiplex: true`** and one match rule per slot attribute. |
| Internal consumables (mailer boxes, inserts, labels) | Stock item with **`internal: true`** + **`lock_multipliers: true`** so storefront stock is never blocked and multipliers stay `1`. |
| Dynamic SKU or thumbnail per attribute on `"Any"` variations | Assign SKU / `image_id` on stock item and enable **`product_sku`** / **`product_image`** (Pro). |

## 5. Operating Workflows

### A. REST API Workflow (`/wp-json/wc/v3/attribute-stock`)
1. Discover IDs first:
   - Attributes: `GET /wp-json/wc/v3/products/attributes`
   - Attribute terms: `GET /wp-json/wc/v3/products/attributes/{attr_id}/terms?per_page=100`
   - Products: `GET /wp-json/wc/v3/products?per_page=100`
   - Existing Attribute Stock: `GET /wp-json/wc/v3/attribute-stock?per_page=100&status=any`
2. Build payloads using exact schemas from `references/rest-api.md` (pay close attention to `match_rules` condition keys `"0"` for products vs `"<attribute_id>"` for global attributes, and `components.child` maps `{ "<stock_id>": qty }`).
3. Create/update via `POST /wp-json/wc/v3/attribute-stock`, `PUT /wp-json/wc/v3/attribute-stock/{id}`, or `POST /wp-json/wc/v3/attribute-stock/batch`.
4. Audit changes or troubleshoot stock movements via `GET /wp-json/wc/v3/attribute-stock/history` and `GET /wp-json/wc/v3/attribute-stock/{id}/history`.

### B. CSV Workflow (Bulk Setup / Backups / No API Access)
When the user prefers spreadsheet import or doesn't want to grant REST API keys:
- Generate a UTF-8 CSV with dot decimals (`.`) using the exact column names and DSL/JSON syntax in `references/csv-format.md`.
- Only include columns being updated (omitted columns and blank cells are untouched; use `[]` or `()` to explicitly clear a field).
- Use `add_quantity` for relative restock adjustments (e.g. `+25`).

### C. WordPress / WP-CLI / PHP Customization
- Reference the verified option keys (`mewz_wcas_*`) and meta keys (`_mewz_wcas_multiplier`, `_mewz_wcas_exclude`, `mewz_wcas_multiplier`) in `references/settings-and-meta.md` when inspecting settings or writing custom integrations.
- For custom PHP integrations, always verify exact hook names and parameter lists in `references/hooks.md` — never guess hook names.
- For frontend display in templates/blocks, use `[attribute_stock id=42]`, `[attribute_stock sku="..."]`, or `[attribute_stock title="..."]`.

## 6. Fast Troubleshooting Checklist

- **All products out of stock:** Look for a `quantity <= 0` enabled stock item with an unfiltered broad rule (empty term array `[]`, or AND conditions split into separate OR rules). Check v3 Broad Zero-Stock Warnings or filter `Products → Attribute Stock` by an affected product.
- **Wrong stock number on one product:** Check (1) all matching stock items (lowest wins), (2) native WooCommerce `manage_stock` still enabled on product/variation, (3) active pending checkout holds (`WooCommerce → Status → Attribute Stock` / Pending Payment orders).
- **Greyed-out / hidden variation options not working:** WooCommerce's **Hide out of stock items from catalog** must be unchecked, and **Ajax variation threshold** (`mewz_wcas_ajax_variation_threshold`) must exceed the product's variation count (default `30`; raise to `150`–`300`).
- **Waitlist plugin not notifying:** Switch products from `"Any"` variations to defined variations and keep `Trigger product stock actions` set to `Yes`.
- **Page cache showing stale stock:** Keep `Trigger product stock actions` set to `Yes` and exclude Cart/Checkout from full-page caching.

## References

Load these on demand as needed:
- `references/rest-api.md` — Full `/wc/v3/attribute-stock` endpoints, exact `match_rules`/`components`/`filters` JSON schemas, `/wc/v3/products` ERP mode, history endpoints, and webhooks.
- `references/csv-format.md` — CSV columns, human-readable & JSON rule/filter/component DSL, partial updates, and `add_quantity`.
- `references/common-setups.md` — Five worked production blueprints (custom tees, bulk coffee/tea, 3-level gift hampers, multiplex coasters, internal packaging).
- `references/settings-and-meta.md` — WordPress option names, product/variation/term meta keys, shortcode, and Lite vs. Pro capability matrix.
- `references/hooks.md` — Complete verified PHP actions and filters reference with signatures and parameters.
