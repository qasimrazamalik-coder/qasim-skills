# CSV Import & Export

> Export Attribute Stock items to CSV for backups and rule audits, bulk-edit quantities and match rules in Excel or Google Sheets, and re-import safely without accidental data loss.

Attribute Stock includes built-in **CSV Export** and **CSV Import** right on the **Products → Attribute Stock** dashboard. It is the fastest way to bulk-update hundreds of stock levels, audit complex match rules in a spreadsheet, or keep offline backups before major catalog changes.

## Exporting Attribute Stock to CSV

1. Go to **Products → Attribute Stock**.
2. Click **Export** at the top of the screen.
3. WordPress downloads a UTF-8 CSV file named `attribute-stock-YYYY-MM-DD-HHMMSS.csv` containing all valid Attribute Stock items sorted alphabetically by title.

### Why export regularly?

- **Quick backups:** Snapshot your entire stock pool, rule, filter, and component configuration in seconds.
- **Auditing rules:** Scanning match rules and quantities side by side in a spreadsheet makes it easy to spot overly broad rules or `0`-quantity items.
- **Inventory counts:** Export current levels, update physical warehouse counts offline, and re-import only the updated columns.

## CSV column structure

Exported CSV files include the following columns (header names are matched case-insensitively on import):

| Column | Description |
| --- | --- |
| `title` | Stock item name (used for matching on import if `sku` is absent or unmatched) |
| `sku` | Stock item SKU (used for matching on import) |
| `quantity` | Current stock quantity (supports whole numbers, decimals, and negative values) |
| `low_stock` | Per-item low-stock threshold (blank inherits WooCommerce global setting) |
| `backorders` | Per-item backorder setting (`no`, `notify`, `yes`, or blank for global default) |
| `enabled` | `1` (enabled / published) or `0` (disabled / draft) |
| `internal` | `1` for internal-only tracking, `0` to affect storefront availability *(Pro)* |
| `multiplex` | `1` to sum all matching rules, `0` for first matching rule only |
| `lock_multipliers` | `1` to lock stock item multipliers against product/variation overrides, `0` otherwise |
| `product_sku` | `1` to inherit this SKU on matched products without an SKU *(Pro)* |
| `product_image` | `1` to inherit this Stock Image on matched products without an image *(Pro)* |
| `image_id` | WordPress media attachment ID for the featured Stock Image |
| `components` | Serialized parent/child component relationships and multipliers |
| `match_rules` | Serialized match rule definitions and rule multipliers |
| `filters` | Serialized include/exclude products, categories, and product type filters |
| `tags` | Comma-separated list of product tags assigned to the stock item |
| `notes` | Internal notes |

## Importing & matching rules

1. Go to **Products → Attribute Stock** and click **Import**.
2. Choose your `.csv` file and upload it.
3. Attribute Stock processes each row and reports how many items were **added**, **updated**, or **skipped** — logging any quantity changes in [Stock History](https://mewz.dev/docs/workflows/stock-history-analytics) (v3) under the **CSV import** source.

### How rows match existing items

- On import, Attribute Stock attempts to match each CSV row to an existing stock item by **`sku`** or **`title`**.
- If a matching item is found, that item is **updated**.
- If no match is found, a **new** Attribute Stock item is **created**.

### Partial column updates

You do **not** need to include every column when importing. For example, to do a fast warehouse restock, create a 2-column CSV with just `sku` (or `title`) and `quantity`:

```text
sku,quantity
BLK-LAD-20,45
COF-COL-KG,18.5
RAW-JAR,30
```

Any omitted columns remain untouched on the existing stock items.

### Clearing fields safely

> **Blank cells never delete existing data:**
To guard against accidental data loss, **empty cells are always skipped** during import rather than clearing the existing field value. If you intentionally want to clear a field (such as removing notes, tags, filters, or a SKU), set the cell value to **`[]`** or **`()`**.

## Spreadsheet formatting tips

- **Save as UTF-8 CSV:** In Excel, choose **CSV UTF-8 (Comma delimited) (.csv)** so accented characters, currency symbols, and non-Latin titles stay intact. Google Sheets exports UTF-8 CSV by default.
- **Use periods for decimals:** Always format decimal stock quantities and multipliers using a dot (`.`) as the decimal separator (for example, `12.5`, not `12,5`).
- **Leading zeros in SKUs:** Format the `sku` column as **Plain text** in Excel or Google Sheets before editing so SKUs like `00412` are not stripped to `412`.
- **Automatic formula protection** (v3): To protect spreadsheet users from CSV formula/DDE injection, Attribute Stock automatically prefixes non-numeric text values starting with `=`, `+`, `-`, `@`, tab, or carriage return with a single apostrophe (`'`) on export, and cleanly strips that escape prefix back out during round-trip CSV import.

## Verified CSV Syntax Details (for Automation & Agent-Generated CSVs)

### Relative Stock Adjustments (`add_quantity`)
In addition to `quantity` (absolute), CSV import supports an `add_quantity` column that adjusts existing stock relatively (e.g. `25` adds 25 units; `-5` subtracts 5 units).

### Booleans
Boolean columns (`enabled`, `internal`, `multiplex`, `lock_multipliers`, `product_sku`, `product_image`) accept `yes`/`no`, `1`/`0`, or `true`/`false`. Export emits `yes`/`no`.

### `match_rules` Cell Format
Accepts **either** a JSON array matching the REST API schema (`[{"multiplier":"","conditions":{"1":[14]}}]`) **or** human-readable lines (one rule per newline inside the quoted CSV cell):

```text
[products]: SKU-1|SKU-2, size: large|xl (2)
color: black, size: *
```

- Separate conditions within a rule with `, ` (AND).
- Separate multiple terms/products within a condition with `|` (OR).
- Use `*` to match any term of an attribute.
- Use `[products]: SKU1|SKU2` (or `{id}-{slug}`) for product conditions.
- Append ` (multiplier)` at the end of a rule line when multiplier != 1 (e.g. ` (0.5)`, ` (2)`, ` (-1)` stop rule, ` (0)` force out of stock).

### `filters` Cell Format
Accepts **either** a JSON object matching the REST API schema **or** newline-separated key/value lines:

```text
categories: apparel|shirts
excl_products: MUG-COLLECTOR
product_types: simple, variable
```

### `components` Cell Format
Comma-separated list of **child** stock item SKUs (or `{id}-{slug}`), with optional ` (qty)` multiplier suffix:

```text
JAR-RAW, WAX-SOY (0.25), BOX-GIFT (1)
```
