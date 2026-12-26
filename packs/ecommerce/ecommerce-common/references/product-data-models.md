# Product Data Models

## Variant and Option Patterns

### Terminology

Different e-commerce platforms use different terms for the same concepts:

| Concept | WooCommerce | Shopify | Magento | PrestaShop |
|---------|-------------|---------|---------|------------|
| Base product | Variable product | Product | Configurable product | Product |
| Variant | Variation | Variant | Simple product (child) | Combination |
| Option type | Attribute | Option | Attribute | Attribute |
| Option value | Term | Value | Attribute option | Attribute value |

Plugins that work across platforms must map between these representations. Define an internal canonical model and write adapters for each platform.

### Canonical Variant Model

A recommended internal representation for product variants:

```
Product
  ├── id: string
  ├── title: string
  ├── description: string
  ├── status: enum (active, draft, archived)
  ├── options: Option[]
  │     ├── name: string (e.g., "Size", "Color")
  │     └── values: string[] (e.g., ["S", "M", "L"])
  ├── variants: Variant[]
  │     ├── id: string
  │     ├── sku: string
  │     ├── optionValues: { optionName: value }
  │     ├── price: Money
  │     ├── compareAtPrice: Money | null
  │     ├── weight: Weight
  │     ├── dimensions: Dimensions
  │     ├── inventory: InventoryLevel
  │     ├── images: Image[]
  │     ├── barcode: string | null
  │     └── taxable: boolean
  ├── images: Image[]
  ├── categories: string[]
  ├── tags: string[]
  ├── metadata: Record<string, any>
  └── timestamps: { created, updated }
```

### Option Combinations

When generating variants from options, compute the cartesian product of all option values. For example, options `Size: [S, M, L]` and `Color: [Red, Blue]` produce 6 variants. Set reasonable limits:

- Maximum 3 option types per product (most platforms enforce this).
- Maximum 100-250 variants per product (Shopify: 100, WooCommerce: no hard limit but performance degrades beyond 100, Magento: no hard limit).
- For products exceeding variant limits, consider using custom options (text fields, dropdowns) instead of true variants.

### Variant Identification

Each variant must be uniquely identifiable:

- **SKU** -- The primary identifier for inventory and fulfillment systems. Must be unique across the store.
- **Platform ID** -- The platform-assigned variant ID. Used for API operations.
- **Barcode (UPC/EAN/ISBN)** -- For POS systems and physical inventory.
- **Option combination** -- The set of option values that define this variant. Used as a fallback identifier.

## Inventory Management

### Inventory Tracking Models

**Single-location inventory:**

Track a single quantity per variant. Suitable for small stores with one warehouse.

```
InventoryLevel
  ├── variantId: string
  ├── quantity: integer
  ├── reserved: integer  (held during checkout)
  └── available: integer  (quantity - reserved)
```

**Multi-location inventory:**

Track inventory per variant per location. Required for stores with multiple warehouses, retail locations, or dropship suppliers.

```
InventoryLevel
  ├── variantId: string
  ├── locationId: string
  ├── quantity: integer
  ├── reserved: integer
  ├── incoming: integer  (expected from purchase orders)
  └── available: integer
```

### Stock Reservation During Checkout

Prevent overselling by reserving inventory when the customer enters checkout:

1. **On checkout start** -- Decrement available stock and increment reserved stock for each cart item.
2. **On order placement** -- Convert reserved stock to sold stock.
3. **On checkout abandonment** -- Release reserved stock after a timeout (15-30 minutes).
4. **On order cancellation** -- Restore sold stock to available stock.

Use atomic database operations (SQL `UPDATE ... WHERE quantity >= requested_amount`, MongoDB `$inc` with conditions) to prevent race conditions.

### Low Stock and Out-of-Stock Handling

- **Low stock threshold** -- Configurable per variant or globally. Trigger a notification (email, webhook, admin alert) when available stock falls below the threshold.
- **Out-of-stock behavior** -- Configurable: hide the product, show "out of stock" label, allow backorders.
- **Backorder management** -- Accept orders for out-of-stock items with a "backordered" flag. Track expected restock date. Notify the customer when the item ships.

### Inventory Sync

Plugins that sync inventory with external systems (ERP, POS, 3PL) must handle conflicts:

- **Source of truth** -- Define which system is authoritative. The authoritative system's quantity overwrites the other.
- **Delta sync** -- Send only quantity changes (adjustments) rather than absolute values. Prevents race conditions during concurrent updates.
- **Conflict resolution** -- If both systems report different quantities, use the lower value to prevent overselling, and flag the discrepancy for manual review.
- **Sync frequency** -- Real-time via webhooks for critical inventory, batch sync every 5-15 minutes for non-critical updates.

## Pricing Models

### Simple Pricing

One price per variant, one compare-at/original price for sale display:

```
Money
  ├── amount: integer  (in smallest currency unit, e.g., cents)
  └── currencyCode: string  (ISO 4217)

Pricing
  ├── price: Money
  ├── compareAtPrice: Money | null  (original price for strikethrough display)
  ├── costPrice: Money | null  (cost of goods for margin calculation)
  └── taxClass: string  (standard, reduced, zero-rated)
```

Always store monetary values as integers in the smallest currency unit. Never use floating-point numbers for prices.

### Tiered Pricing

Different unit prices based on quantity purchased:

```
PricingTier
  ├── minQuantity: integer
  ├── maxQuantity: integer | null  (null = unlimited)
  └── unitPrice: Money

Example:
  1-9:   $10.00 each
  10-49: $8.50 each
  50-99: $7.00 each
  100+:  $5.50 each
```

Apply the tier price at the cart level per line item. Display the tier table on the product page to encourage bulk purchases.

### Wholesale / Customer Group Pricing

Different prices for different customer groups (retail, wholesale, VIP):

```
GroupPricing
  ├── customerGroupId: string
  ├── variantId: string
  └── price: Money

Alternatively, use percentage-based discounts:
  ├── customerGroupId: string
  ├── discountPercent: number  (e.g., 20 for 20% off)
  └── appliesTo: "all" | CategoryId[] | ProductId[]
```

Resolve pricing priority: customer-specific price > group price > tiered price > sale price > regular price.

### Subscription Pricing

Recurring charges for subscription products:

```
SubscriptionPricing
  ├── price: Money  (per billing cycle)
  ├── billingInterval: enum (daily, weekly, monthly, yearly)
  ├── billingFrequency: integer  (e.g., 2 = every 2 months)
  ├── trialPeriodDays: integer | null
  ├── setupFee: Money | null
  ├── maxCycles: integer | null  (null = infinite)
  └── discountOnRenewal: Discount | null
```

Subscription management requires integration with a recurring billing provider (Stripe Subscriptions, PayPal Subscriptions, platform-native subscription module).

### Sale and Promotional Pricing

Time-limited price overrides:

```
SalePricing
  ├── variantId: string
  ├── salePrice: Money
  ├── startDate: DateTime
  ├── endDate: DateTime
  └── priority: integer  (higher priority overrides lower)
```

Use the platform's scheduled task system to activate and deactivate sales automatically. Cache sale prices to avoid checking date ranges on every page load.

## Digital Products

### Download Management

Digital products deliver files instead of physical goods.

**Download model:**

```
DigitalAsset
  ├── productId: string
  ├── fileName: string
  ├── fileSize: integer  (bytes)
  ├── fileType: string  (MIME type)
  ├── storageUrl: string  (cloud storage location, never public)
  ├── version: string
  └── uploadedAt: DateTime

DownloadPermission
  ├── orderId: string
  ├── customerId: string
  ├── assetId: string
  ├── downloadsRemaining: integer | null  (null = unlimited)
  ├── expiresAt: DateTime | null  (null = never)
  └── accessKey: string  (unique, non-guessable)
```

### Secure File Delivery

- Never serve files directly from the application server. Use cloud storage with signed URLs.
- Generate a signed URL with a short TTL (5-15 minutes) when the customer clicks "Download."
- Log every download attempt with customer ID, IP, timestamp, and user agent.
- Implement rate limiting (e.g., max 10 downloads per hour per customer) to prevent abuse.

### License Key Generation

For software products, generate and deliver license keys:

- Generate cryptographically random license keys (UUID v4 or custom format).
- Store the key associated with the order and customer.
- Display the key on the order confirmation page and include it in the confirmation email.
- Support license validation endpoints for the software to verify the key at runtime.
- Support license revocation on refund or chargeback.

### File Versioning

When the digital product is updated (e.g., new edition of an ebook, software update):

- Store multiple versions of the asset.
- Allow customers who purchased the product to download the latest version.
- Optionally notify customers of new versions via email.
- Maintain download history per version for support purposes.

## Product Import/Export

### Data Normalization for Cross-Platform Sync

When importing or exporting product data between platforms:

- **Field mapping** -- Map source fields to destination fields. Handle differences in field names, data types, and required fields.
- **Image handling** -- Download images from the source platform and re-upload to the destination. Store original URLs for reference.
- **Category mapping** -- Categories are hierarchical and platform-specific. Build a category mapping table or use a flat tag-based approach.
- **HTML content** -- Product descriptions may contain platform-specific shortcodes or widgets. Strip or convert them during import.
- **Validation** -- Validate all imported data against the destination platform's constraints (max title length, required fields, image size limits) before import.

### Batch Operations

For large catalogs, support batch import/export:

- Process products in batches of 50-100 to stay within API rate limits.
- Implement a progress tracker (processed/total/failed).
- Write failed records to an error log with the reason for failure.
- Support resume from the last successful batch in case of interruption.
- Provide a dry-run mode that validates data without creating records.

### Change Detection

For ongoing sync between systems:

- Track the last sync timestamp per product.
- Use the source system's `updated_at` timestamp to detect changes.
- Compare checksums (MD5/SHA256 of serialized product data) to detect changes when timestamps are unreliable.
- Only sync changed fields rather than the entire product record to reduce API calls and prevent overwriting concurrent changes.
