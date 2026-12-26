# Settings, Meta Keys, Shortcode & Editions Reference

Verified against the Attribute Stock v3 plugin source code (`woocommerce-attribute-stock`).

## WordPress Options (`wp_options`)

All global settings use the `mewz_wcas_` prefix and are configured under **WooCommerce → Settings → Products → Inventory** (Pro) or **WooCommerce → Analytics → Settings** (Stock History, Lite & Pro):

| Option Key | Default | Values | Purpose |
| --- | --- | --- | --- |
| `mewz_wcas_modify_product_stock` | `'auto'` | `'auto'`, `'everywhere'`, `'no'` | Where Attribute Stock enforces limits (`auto` = storefront/cron/compat, `everywhere` = also WP Admin, `no` = internal only). |
| `mewz_wcas_sync_product_visibility` | `'auto'` | `'auto'`, `'yes'`, `'no'` | Sync WooCommerce `outofstock` catalog visibility term on top-level products. |
| `mewz_wcas_trigger_product_stock_actions` | `'yes'` | `'yes'`, `'no'` | Fire standard WC stock actions (`woocommerce_product_set_stock`, etc.) when linked Attribute Stock changes. Keep `'yes'` for cache/waitlist compatibility. |
| `mewz_wcas_allow_backorders` | `'no'` | `'no'`, `'notify'`, `'yes'` | Site-wide default backorder mode for Attribute Stock–managed products. |
| `mewz_wcas_product_stock_format` | `''` | `''` (integer), `'decimal'`, `'decimal_int'` (decimal stored, whole number displayed) | Required (`'decimal'` or `'decimal_int'`) when using decimal multipliers on native WooCommerce product stock. |
| `mewz_wcas_outofstock_variations` | `'outofstock'` | `'outofstock'`, `'disabled'` (greyed out), `'hidden'` | How out-of-stock variation options appear when WC's "Hide out of stock items from catalog" is disabled. |
| `mewz_wcas_unmatched_any_variations` | `'no'` | `'no'` (visible), `'outofstock'`, `'disabled'`, `'hidden'` | Display mode for `"Any"` variation combinations that match no Attribute Stock item. |
| `mewz_wcas_ajax_variation_threshold` | `''` (WC default `30`) | integer string (e.g. `'300'`) | Overrides `woocommerce_ajax_variation_threshold` so variable products with >30 variations can grey out/hide sold-out options upfront. |
| `mewz_wcas_components_max_depth` | `''` (effective `5`) | `'0'`–`'28'` | Max nested parent→child traversal depth (`0` disables components). |
| `mewz_wcas_stock_history_enabled` | `'yes'` | `'yes'`, `'no'` | Record Stock History & Analytics audit log (available in Lite & Pro). |
| `mewz_wcas_stock_history_retention` | `'365'` | integer days (`'0'` = keep forever) | Retention window for Stock History rows. |

Standard WooCommerce options respected automatically:
- `woocommerce_manage_stock`
- `woocommerce_hold_stock_minutes` (controls v3 pending checkout stock holds; `0` or blank disables holds)
- `woocommerce_notify_low_stock_amount` / `woocommerce_notify_no_stock_amount`
- `woocommerce_hide_out_of_stock_items`

## Product, Variation & Term Meta Keys

### Post Meta (Products & Variations)
Readable/writable via WooCommerce REST API (`meta_data` array on `/wc/v3/products/{id}` or `/wc/v3/products/{id}/variations/{vid}`) or WP-CLI (`wp post meta`):

| Meta Key | Type | Values | Meaning |
| --- | --- | --- | --- |
| `_mewz_wcas_exclude` | `int` | `1` (or delete meta) | **Ignore attribute stock** — excludes this product or variation from all Attribute Stock rules (including internal stock). |
| `_mewz_wcas_multiplier` | `string` | positive decimal string (e.g. `"0.5"`, `"2"`) | Product or variation stock multiplier (Pro). Applies to native product stock when `manage_stock` is enabled, or overrides Attribute Stock rule/term multipliers unless `lock_multipliers` is enabled. |

### Term Meta (Global Attribute Terms, e.g. `pa_weight`)
Writable via WP-CLI (`wp term meta update <term_id> mewz_wcas_multiplier 0.25`):

| Meta Key | Type | Values | Meaning |
| --- | --- | --- | --- |
| `mewz_wcas_multiplier` | `string` | positive decimal string | Default stock multiplier inherited by products and Attribute Stock match rules matching this global attribute term. |

### Virtual Product Meta (in `/wc/v3/products` Compatibility Mode, Pro)
When Products REST API Compatibility Mode is enabled on a WooCommerce REST API key, virtual Attribute Stock records returned via `/wc/v3/products` carry:
- `_mewz_wcas_attribute_stock`: `"yes"`
- `_mewz_wcas_internal`: `"yes"` | `"no"`

## Custom Post Type & PHP Model

- **Post type:** `attribute_stock` (enabled = `publish`, disabled = `draft`).
- **PHP model:** `Mewz\WCAS\Models\AttributeStock`
  - Load: `$stock = Mewz\WCAS\Models\AttributeStock::instance($id, 'edit');`
  - Adjust quantity safely: `$stock->adjust_quantity(-2.5); $stock->save();`
  - Save rules/components: `$stock->save_match_rules($rules);` / `$stock->save_components($components);`
- **System Status Diagnostics:** `WooCommerce → Status` includes an **Attribute Stock** section reporting edition, version, DB tables, settings, aggregate counts, active holds, and WP-Cron/background task health (no private SKUs, emails, or tokens).

## Shortcode

```text
[attribute_stock id=42]
[attribute_stock sku="BLK-LAD-20"]
[attribute_stock title="Blank Shirt — Ladies 20"]
```

- Pass exactly one of `id`, `sku`, or `title`.
- Outputs `-` if missing, disabled, or marked `internal: true`.
- In v3, automatically subtracts active pending checkout holds when storefront stock limits are active.

## Lite vs. Pro Capability Matrix

| Capability | Lite (Free) | Pro (Paid) |
| --- | :---: | :---: |
| Admin dashboard, match rules, filters, stop rules (`-1`/`0`) | Yes | Yes |
| Order deduction, restoration & refunds | Yes | Yes |
| Components & nested component trees (internal tracking) | Yes | Yes |
| Attribute/term multipliers (for Attribute Stock deduction) | Yes | Yes |
| Stock History & WooCommerce Analytics (v3) | Yes | Yes |
| CSV Import & Export | Yes | Yes |
| Native `/wc/v3/attribute-stock` REST API & Webhooks | Yes | Yes |
| Frontend storefront availability & oversell prevention | No | Yes |
| Shared cart validation (Classic + Blocks) & pending checkout holds | No | Yes |
| Product/variation multipliers & decimal native product stock | No | Yes |
| `"Any"` variation expansion & greyed-out/hidden options | No | Yes |
| Per-item & global backorders (`backorders`) | No | Yes |
| Internal-only flag (`internal`), `product_sku`, `product_image` | No | Yes |
| Catalog visibility syncing & product stock actions | No | Yes |
| `/wc/v3/products` ERP Compatibility Mode (v3) | No | Yes |
| WordPress Multisite Shared Stock Pools (v3) | No | Yes |
| WPML, Polylang, YITH/Xootix Waitlists, Flatsome integrations | No | Yes |
