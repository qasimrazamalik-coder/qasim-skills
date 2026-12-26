# REST API & Webhooks

> Read, create, update, and batch-sync Attribute Stock items via native /wc/v3/attribute-stock endpoints, per-key /wc/v3/products ERP compatibility mode, stock history endpoints, and WooCommerce Webhooks.

Attribute Stock integrates directly into WooCommerce's REST API (`wc/v3`) and Webhook engine so ERPs, warehouse management systems, POS terminals, and automation workflows can read and update shared stock using standard WooCommerce credentials.

## Authentication

All endpoints use standard **WooCommerce REST API Consumer Key & Consumer Secret** authentication over HTTPS.

1. Go to **WooCommerce → Settings → Advanced → REST API**.
2. Click **Add key**, select an administrator or shop manager user, and set permissions to **Read** or **Read/Write**.
3. Authenticate requests using HTTP Basic Auth (`-u "$WC_KEY:$WC_SECRET"`) over HTTPS.

For general WooCommerce REST API authentication details, see the [official WooCommerce REST API documentation](https://woocommerce.github.io/woocommerce-rest-api-docs/).

---

## Native Attribute Stock endpoints

### List Attribute Stock items

- `GET /wp-json/wc/v3/attribute-stock`
Returns a paginated array of Attribute Stock items with `X-WP-Total` and `X-WP-TotalPages` response headers.

#### Collection query parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `context` | `string` | `view` | Response scope: `view` or `edit`. |
| `page` | `integer` | `1` | Current page of the collection. |
| `per_page` | `integer` | `10` | Maximum number of items per page (up to `100`). |
| `status` | `string \| array` | `["any"]` | Post status filter: `any` (`publish` + `draft`), `publish`, `draft`, `pending`, `private`, `trash`. |
| `enabled` | `boolean` | — | Overrides `status` when supplied (`true` → `publish`, `false` → `draft`). |
| `search` | `string` | — | Search stock items by keyword. |
| `after` / `before` | `string` | — | Filter items created after/before an ISO 8601 date-time. |
| `include` / `exclude` | `integer[]` | — | Limit results to, or exclude, specific stock item IDs. |
| `offset` | `integer` | — | Offset the result set by a number of items. |
| `orderby` | `string` | `title` | Sort by `title`, `sku`, `quantity`, `date`, `id`, `include`, or `slug`. |
| `order` | `string` | `asc` | Sort direction: `asc` or `desc`. |

### Retrieve, create, update, delete & batch

- `GET /wp-json/wc/v3/attribute-stock/{id}`
- `POST /wp-json/wc/v3/attribute-stock`
- `PUT /wp-json/wc/v3/attribute-stock/{id}`
- `DELETE /wp-json/wc/v3/attribute-stock/{id}`
- `POST /wp-json/wc/v3/attribute-stock/batch`
`DELETE` moves the stock item to Trash so changes remain reversible.

#### cURL
```bash
curl -X PUT "https://yourstore.com/wp-json/wc/v3/attribute-stock/42" \
  -u "$WC_KEY:$WC_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "quantity": 120,
    "low_stock": 10,
    "backorders": "notify"
  }'
```

#### PHP
```php
$response = wp_remote_request(
    'https://yourstore.com/wp-json/wc/v3/attribute-stock/42',
    [
        'method'  => 'PUT',
        'headers' => [
            'Authorization' => 'Basic ' . base64_encode( getenv( 'WC_KEY' ) . ':' . getenv( 'WC_SECRET' ) ),
            'Content-Type'  => 'application/json',
        ],
        'body'    => wp_json_encode( [
            'quantity'   => 120,
            'low_stock'  => 10,
            'backorders' => 'notify',
        ] ),
    ]
);
```

#### JSON Response
```json
{
  "id": 42,
  "title": "Blank Shirt — Ladies 20",
  "slug": "blank-shirt-ladies-20",
  "sku": "BLK-LAD-20",
  "enabled": true,
  "status": "publish",
  "quantity": 120,
  "low_stock": 10,
  "backorders": "notify",
  "internal": false,
  "multiplex": false,
  "lock_multipliers": false,
  "product_sku": false,
  "product_image": false,
  "image_id": 0,
  "components": { "parent": [], "child": [] },
  "match_rules": [],
  "filters": {
    "products": [],
    "excl_products": [],
    "categories": [],
    "excl_categories": [],
    "product_types": []
  },
  "tags": [],
  "notes": "",
  "created": "2026-12-01T10:15:00",
  "created_gmt": "2026-12-01T10:15:00",
  "modified": "2026-12-14T14:22:08",
  "modified_gmt": "2026-12-14T14:22:08"
}
```

### Stock item schema

| Property | Type | Access | Description |
| --- | --- | --- | --- |
| `id` | `integer` | `readonly` | Unique Attribute Stock post ID. |
| `title` | `string` | read/write | Stock item name. |
| `slug` | `string` | `readonly` | Post slug (auto-updated when `title` changes). |
| `sku` | `string` | read/write | Internal Stock Keeping Unit. |
| `enabled` | `boolean` | read/write | Whether the stock item is enabled (`publish`) or disabled (`draft`). |
| `status` | `string` | read/write | Post status: `publish`, `draft`, `pending`, or `private`. |
| `quantity` | `number \| string` | read/write | Current stock quantity (supports decimals and negative numbers). |
| `low_stock` | `number \| string` | read/write | Low-stock threshold (`""` inherits global WooCommerce setting). |
| `backorders` (v3) | `string` | read/write | Per-item backorder override: `""` (default), `no`, `notify`, or `yes`. |
| `internal` | `boolean` | read/write | Tracks stock internally without limiting storefront availability. |
| `multiplex` | `boolean` | read/write | Sums multipliers across all matching rules instead of stopping at the first match. |
| `lock_multipliers` | `boolean` | read/write | Prevents product/variation multipliers from overriding this item's multipliers. |
| `product_sku` | `boolean` | read/write | Allows matched products without an SKU to inherit this item's SKU. |
| `product_image` | `boolean` | read/write | Allows matched products without an image to inherit this item's Stock Image. |
| `image_id` | `integer` | read/write | WordPress media attachment ID for the Stock Image. |
| `components` | `object` | read/write | `{ parent: [...], child: [...] }` component relationships and multipliers. |
| `match_rules` | `object[]` | read/write | Ordered array of match rules and conditions. |
| `filters` | `object` | read/write | `{ products, excl_products, categories, excl_categories, product_types }`. |
| `tags` | `Array<string \| int>` | read/write | List of tag names or term IDs (`product_tag` taxonomy). |
| `notes` | `string` | read/write | Internal admin notes. |
| `created` / `created_gmt` | `date-time` | `readonly` | Creation timestamp (site timezone / GMT). |
| `modified` / `modified_gmt` | `date-time` | `readonly` | Last modified timestamp (site timezone / GMT). |

### `match_rules`, `components`, and `filters` JSON schemas

When creating or updating an Attribute Stock item, omitting `match_rules`, `components`, or `filters` leaves those fields unchanged. Supplying them replaces that field's saved configuration.

#### `match_rules`

An ordered array of rule objects evaluated top-to-bottom (array order defines priority). On `GET`, rules are returned keyed by internal `rule_id`; on `POST`/`PUT`, pass a standard JSON array:

```json
{
  "match_rules": [
    {
      "multiplier": "-1",
      "conditions": {
        "0": [412]
      }
    },
    {
      "multiplier": "",
      "conditions": {
        "1": [14, 15],
        "2": []
      }
    },
    {
      "multiplier": "2",
      "conditions": {
        "0": [508, 509]
      }
    }
  ]
}
```

- **`multiplier`** (`string | number`): `""` inherits any matching term multiplier (or defaults to `1`); a positive number/decimal string (e.g. `"2"`, `"0.5"`) deducts that exact amount; `"0"` forces matched products out of stock; `"-1"` acts as a **stop/exclusion rule** that prevents this stock item from matching.
- **`conditions`** (`Record<string, int[]>`): Object keyed by condition type ID (as stringified integers):
  - **`"0"` (Products):** Array of WooCommerce parent product IDs (`[508, 509]`). Empty arrays are discarded.
  - **`"<attribute_id>"` (Global attribute):** WooCommerce global attribute ID from `GET /wp-json/wc/v3/products/attributes` mapped to an array of term IDs from `GET /wp-json/wc/v3/products/attributes/{id}/terms`. Passing an empty array `[]` matches **any term** of that attribute.
- **Evaluation logic:** Multiple term/product IDs inside one condition use **OR**; multiple conditions inside one rule use **AND**. Rules stop at the first match unless `multiplex` is `true` (which sums all matching rules). Send `"match_rules": []` to clear all rules.

#### `components`

An object mapping related Attribute Stock IDs (as stringified integer keys) to component quantity multipliers (`number | string`):

```json
{
  "components": {
    "child": {
      "55": 1,
      "56": 0.25
    }
  }
}
```

- **`child`**: Stock items this item consumes when fulfilling orders (`child_stock_id → quantity`).
- **`parent`**: Stock items that consume this item as a child component (`parent_stock_id → quantity`).
- Passing only `"child"` updates child links without clearing `"parent"` links (and vice versa). Pass `{"parent": [], "child": []}` to clear all component relationships. Values `<= 0` or `1` normalize to `1`. Circular references are stripped automatically.

#### `filters`

Scopes every match rule on the stock item by product, category, or product type:

```json
{
  "filters": {
    "products": [],
    "excl_products": [412],
    "categories": [18],
    "excl_categories": [24],
    "product_types": ["simple", "variable"]
  }
}
```

- `products`, `excl_products`, `categories`, and `excl_categories` accept arrays of positive integer IDs; category filters match descendant categories automatically.
- `product_types` accepts WooCommerce product type slugs (such as `"simple"`, `"variable"`, `"bundle"`).
- Precedence: `excl_products` always excludes first, then `products` explicitly includes, then `product_types`, `categories`, and `excl_categories` are evaluated.

---

## Products REST API compatibility mode (v3)

Many off-the-shelf ERP, warehouse, accounting, and POS connectors only integrate with WooCommerce's standard `/wp-json/wc/v3/products` endpoint and cannot be configured to call custom `/wc/v3/attribute-stock` routes.

Attribute Stock v3 solves this with **per-API-key Products Compatibility Mode** — zero custom middleware required:

1. Go to **WooCommerce → Settings → Advanced → REST API**.
2. Create or edit the specific WooCommerce REST API key used by your ERP/POS connector.
3. Configure the **Attribute Stock** options on that key:

| Per-Key Setting | Options | Purpose |
| --- | --- | --- |
| **Products endpoint mode** | `Default (products only)` · `Include attribute stock` · `Attribute stock only` | Controls whether `/wc/v3/products` returns standard products only, standard products + virtual Attribute Stock items together, or Attribute Stock items exclusively. |
| **Virtual product type** | `Simple product (simple)` *(default)* · `Attribute stock (attribute_stock)` | Controls the `type` field returned for virtual stock items (`simple` gives broadest ERP compatibility; `attribute_stock` lets custom clients distinguish them cleanly). |
| **Include internal stock** | Checked *(default)* / Unchecked | Whether Attribute Stock items marked **Internal stock** are included in `/wc/v3/products`. |
| **Allow delete** | Unchecked *(default)* / Checked | Safety guard controlling whether `DELETE /wc/v3/products/{id}` is permitted to trash/delete Attribute Stock items. |

Virtual Attribute Stock records returned via `/wc/v3/products` map `name`, `sku`, `stock_quantity`, `low_stock_amount`, `backorders`, `stock_status`, `manage_stock: true`, and `catalog_visibility: "hidden"`, plus identifying meta keys `_mewz_wcas_attribute_stock: "yes"` and `_mewz_wcas_internal: "yes" | "no"`. Updating `stock_quantity`, `sku`, `low_stock_amount`, or `backorders` via `PUT /wc/v3/products/{id}` or `POST /wc/v3/products/batch` updates the underlying Attribute Stock item directly and logs a `REST API` entry in Stock History.

> **Scope per integration:**
Because compatibility mode is configured **per REST API key**, your storefront mobile app or normal WooCommerce integrations keep seeing standard products untouched while your warehouse ERP key syncs Attribute Stock effortlessly.

---

## Stock history & analytics endpoints (v3)

When Stock History is enabled, Attribute Stock exposes read-only history endpoints under both `wc/v3` (for external integrations using API keys) and `wc-analytics` (used by the WooCommerce Analytics dashboard):

- `GET /wp-json/wc/v3/attribute-stock/history`
- `GET /wp-json/wc/v3/attribute-stock/{id}/history`
Supported query parameters include `page`, `per_page` (`1`–`100`, default `20`), `source` (comma-separated source keys), `after`, `before`, `orderby` (`created_at`, `id`, `delta`, `new_quantity`, `source`), and `order` (`asc` / `desc`), plus `stock_id`, `object_type`, and `object_id` on the collection route.

For WooCommerce Admin / Analytics reporting, the following internal Analytics routes are also registered:

- `GET /wp-json/wc-analytics/reports/attribute-stock/stats` (aggregated movement & interval chart buckets: `hour`, `day`, `week`, `month`, `quarter`, `year`)
- `GET /wp-json/wc-analytics/reports/attribute-stock/history` (paginated Analytics history rows)
- `GET /wp-json/wc-analytics/reports/attribute-stock/items` (stock item search for Analytics pickers)
- `GET /wp-json/wc-analytics/reports/attribute-stock/sites` (Multisite subsite list)

---

## Webhooks & automation

Attribute Stock registers four native WooCommerce Webhook topics under **WooCommerce → Settings → Advanced → Webhooks**:

- `attribute_stock.created` — **Attribute Stock created**
- `attribute_stock.updated` — **Attribute Stock updated**
- `attribute_stock.deleted` — **Attribute Stock deleted**
- `attribute_stock.restored` — **Attribute Stock restored**

Each webhook delivers the full `/wc/v3/attribute-stock/{id}` JSON payload. In addition, when **Trigger product stock actions** is enabled, linked product updates also trigger WooCommerce's built-in `product.updated` webhook topic.

### Automation ideas

- **Zapier / Make.com:** Trigger a Slack or Teams message whenever a shared raw material drops below its low-stock threshold, or push updates to an external fulfillment sheet.
- **Google Sheets (Apps Script):** Mirror live Attribute Stock quantities to a shared purchasing spreadsheet automatically on every `attribute_stock.updated` webhook.
- **ERP / Warehouse sync:** Pair `attribute_stock.updated` outbound webhooks with inbound `PUT /wc/v3/attribute-stock/{id}` (or `/wc/v3/products/{id}` compatibility mode) for two-way inventory synchronization.

## Related developer docs

- [Hooks Reference](https://mewz.dev/docs/developers/hooks) — Browse curated PHP actions and filters for REST API customization, stock lifecycle events, matching, multipliers, and Multisite.
- [AI Agent Skill](https://mewz.dev/docs/developers/agent-skill) — Install the official woocommerce-attribute-stock agent skill for Antigravity/Gemini, Codex/ChatGPT, Claude Code/Desktop, Grok Build, Hermes, and more.
- [Stock History & Analytics](https://mewz.dev/docs/workflows/stock-history-analytics) — Learn about tracked event sources, Analytics charts, retention settings, and CSV history exports.
