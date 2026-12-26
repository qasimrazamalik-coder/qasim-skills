# Squarespace Customization

## Code Injection

### Site-Wide Code Injection

Access site-wide code injection at Settings > Advanced > Code Injection in the Squarespace dashboard.

**Header injection (`<head>`):**

Use for loading external CSS, custom fonts, analytics scripts, meta tags, and CSS variables:

```html
<!-- Custom font loading -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">

<!-- Global CSS variables for commerce styling -->
<style>
  :root {
    --custom-product-title-font: 'Inter', sans-serif;
    --custom-sale-badge-color: #e53e3e;
    --custom-cart-accent: #2d3748;
  }
</style>

<!-- Analytics script -->
<script async src="https://analytics.example.com/tracker.js" data-site-id="abc123"></script>
```

**Footer injection (before `</body>`):**

Use for JavaScript that depends on the DOM being loaded, third-party widget initialization, and tracking pixels:

```html
<script>
document.addEventListener('DOMContentLoaded', function() {
  // Add custom "Sale" badge to products on sale
  document.querySelectorAll('.product-price .original-price').forEach(function(el) {
    var badge = document.createElement('span');
    badge.className = 'custom-sale-badge';
    badge.textContent = 'Sale';
    el.parentNode.insertBefore(badge, el);
  });
});
</script>
```

### Per-Page Code Injection

Individual pages support header code injection. Edit the page in the Squarespace editor, open page settings, and find the "Advanced" tab. Per-page code injection is useful for:

- Page-specific structured data (JSON-LD for product pages).
- Conditional loading of scripts (load a review widget only on product pages).
- Page-specific meta tags (Open Graph, Twitter cards).

```html
<!-- Per-product-page structured data -->
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "Organic Cotton T-Shirt",
  "description": "Soft organic cotton tee in multiple colors",
  "offers": {
    "@type": "Offer",
    "price": "44.99",
    "priceCurrency": "USD",
    "availability": "https://schema.org/InStock"
  }
}
</script>
```

### Code Blocks

Code blocks are content blocks placed within the Fluid Engine layout editor. They render inline HTML, CSS, and JavaScript within the page content. Use code blocks for:

- Embedded third-party widgets (size guides, custom forms, calculators).
- Interactive product displays.
- Custom content sections that require JavaScript functionality.

```html
<!-- Code block: Shipping cost estimator -->
<div id="shipping-estimator">
  <label for="zip-code">Estimate shipping:</label>
  <input type="text" id="zip-code" placeholder="Enter ZIP code" maxlength="5">
  <button onclick="estimateShipping()">Calculate</button>
  <div id="shipping-result"></div>
</div>

<script>
function estimateShipping() {
  var zip = document.getElementById('zip-code').value;
  // Call external shipping rate API via backend proxy
  fetch('https://my-backend.example.com/api/shipping-rate?zip=' + encodeURIComponent(zip))
    .then(function(r) { return r.json(); })
    .then(function(data) {
      document.getElementById('shipping-result').textContent =
        'Estimated shipping: $' + data.rate.toFixed(2);
    })
    .catch(function() {
      document.getElementById('shipping-result').textContent =
        'Unable to estimate. Please proceed to checkout.';
    });
}
</script>
```

Code blocks execute in the page's browser context. They have access to the DOM and can interact with other page elements, but they cannot access Squarespace's backend or server-side data directly.

## Custom CSS

### CSS Injection Points

Add custom CSS through Design > Custom CSS in the Squarespace dashboard. CSS changes apply site-wide and override the template's default styles.

### Commerce Element Selectors

Squarespace assigns class names to commerce elements. Target these for visual customization:

**Product listing pages:**

```css
/* Product grid layout */
.products-flex-container {
  gap: 24px;
}

/* Individual product card */
.products-flex-container .grid-item {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
  transition: box-shadow 0.2s ease;
}

.products-flex-container .grid-item:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

/* Product title */
.products-flex-container .grid-title {
  font-family: var(--custom-product-title-font);
  font-weight: 600;
  font-size: 16px;
}

/* Product price */
.products-flex-container .product-price {
  font-weight: 700;
}

/* Sale price styling */
.products-flex-container .original-price {
  text-decoration: line-through;
  color: #a0aec0;
}

.products-flex-container .sale-price {
  color: var(--custom-sale-badge-color);
}
```

**Product detail pages:**

```css
/* Product detail layout */
.ProductItem {
  max-width: 1200px;
  margin: 0 auto;
}

/* Product image gallery */
.ProductItem-gallery {
  position: sticky;
  top: 80px;
}

/* Variant selector dropdowns */
.variant-select-wrapper select {
  padding: 12px 16px;
  border: 2px solid #e2e8f0;
  border-radius: 6px;
  font-size: 14px;
}

/* Add to cart button */
.sqs-add-to-cart-button {
  background-color: var(--custom-cart-accent) !important;
  border-radius: 6px !important;
  padding: 14px 28px !important;
  font-weight: 600 !important;
  letter-spacing: 0.5px;
  transition: background-color 0.2s ease;
}

.sqs-add-to-cart-button:hover {
  background-color: #1a202c !important;
}
```

**Cart and checkout:**

```css
/* Cart sidebar */
.cart-container {
  font-family: var(--custom-product-title-font);
}

/* Cart line items */
.cart-row {
  padding: 16px 0;
  border-bottom: 1px solid #e2e8f0;
}

/* Cart total */
.cart-total {
  font-weight: 700;
  font-size: 18px;
}

/* Checkout button */
.checkout-button {
  background-color: var(--custom-cart-accent) !important;
  border-radius: 6px !important;
}
```

Note: Squarespace class names may change between template versions and platform updates. Test custom CSS after each Squarespace platform update. Avoid selectors that depend on deeply nested DOM structure, as internal HTML can change without notice.

## JavaScript APIs

### Page JSON Endpoint

Every Squarespace page exposes a JSON representation at `?format=json`. This undocumented endpoint provides page metadata, collection items (products, blog posts), and navigation data:

```javascript
// Fetch product data for current collection page
fetch(window.location.pathname + '?format=json')
  .then(function(r) { return r.json(); })
  .then(function(data) {
    var products = data.items || [];
    products.forEach(function(product) {
      console.log(product.title, product.variants);
    });
  });
```

**Warning:** The `?format=json` endpoint is undocumented. Its schema can change without notice. Do not build critical business logic on this endpoint. Use the official Commerce APIs for reliable data access.

### Static Object

Squarespace exposes a global `Static` object on the `window` with site configuration data:

```javascript
// Access site metadata
var siteId = Static.SQUARESPACE_CONTEXT.website.id;
var siteUrl = Static.SQUARESPACE_CONTEXT.website.baseUrl;
var isCommerce = Static.SQUARESPACE_CONTEXT.website.storeSettings !== undefined;
```

The `Static` object is populated during initial page render and is available in footer-injected JavaScript. Like the JSON endpoint, this is undocumented and subject to change.

### Cart Interaction

Manipulate the Squarespace cart via the undocumented cart API:

```javascript
// Add item to cart
fetch('/api/commerce/shopping-cart/entries', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    itemId: 'product_id_here',
    sku: 'variant_sku_here',
    quantity: 1
  })
}).then(function(r) { return r.json(); })
  .then(function(cart) {
    console.log('Cart updated:', cart);
  });

// Get current cart
fetch('/api/commerce/shopping-cart')
  .then(function(r) { return r.json(); })
  .then(function(cart) {
    console.log('Cart items:', cart.entries.length);
    console.log('Cart total:', cart.grandTotal);
  });
```

**Warning:** The `/api/commerce/shopping-cart` endpoint is internal and undocumented. It may change or break without notice. Use for progressive enhancement only, not for critical functionality.

## Member Areas

Squarespace Member Areas provide gated content behind a login wall. Commerce integrations can leverage member areas for:

- **Digital product delivery** -- Gate downloadable content behind a member area accessible after purchase.
- **Wholesale pricing** -- Show different prices or products to logged-in members.
- **Customer portals** -- Create members-only pages with order history or account management.

Detect member login status via JavaScript:

```javascript
// Check if visitor is a logged-in member
var memberData = window.__MEMBER_DATA__;
if (memberData && memberData.isLoggedIn) {
  console.log('Member email:', memberData.email);
  // Show member-only content or pricing
  document.querySelectorAll('.member-only').forEach(function(el) {
    el.style.display = 'block';
  });
}
```

Member area data is populated by Squarespace at render time. The `__MEMBER_DATA__` object is available only on pages within a member area or when the member bar is enabled.

## JSON-T Template Syntax (Legacy -- 7.0 Only)

JSON-T is Squarespace's proprietary template language used in developer mode on 7.0 sites. It binds JSON data to HTML templates using a curly-brace syntax.

### Basic Syntax

```html
<!-- Variable output -->
<h1>{title}</h1>

<!-- Conditional -->
{.if productType}
  <span class="product-type">{productType}</span>
{.end}

<!-- Repeated section (loop) -->
{.repeated section items}
  <div class="product-item">
    <h2>{title}</h2>
    <p class="price">{@|product-price}</p>
    <img src="{assetUrl}" alt="{title}">
  </div>
{.end}

<!-- Alternates with (else) -->
{.if onSale}
  <span class="sale-price">{salePrice|money}</span>
{.or}
  <span class="regular-price">{structuredContent.priceMoney|money}</span>
{.end}

<!-- Formatters (pipes) -->
<p>{body|htmlattr}</p>
<time>{publishOn|date %B %e, %Y}</time>
<a href="{sourceUrl|htmlattr}">{title|htmltag}</a>
```

### Commerce-Specific Formatters

| Formatter | Description |
|-----------|-------------|
| `product-price` | Render formatted product price with sale/regular display |
| `product-status` | Render "Sold Out" badge when inventory is zero |
| `product-checkout` | Render the add-to-cart form with variant selectors |
| `product-quick-view` | Render the quick view modal trigger |
| `money` | Format a number as currency |
| `product-scarcity` | Show low-stock warning based on inventory threshold |

### Template Files

Developer mode exposes the following template files:

- `.region` files -- Top-level page layouts (header, footer, content area).
- `.block` files -- Individual content block templates.
- `.list` files -- Collection listing templates (product grids, blog lists).
- `.item` files -- Collection detail templates (product detail page, blog post).
- `.conf` files -- Template configuration (layout options, style tweaks).

Edit templates via SFTP or the developer mode Git integration. Changes deploy immediately to the live site.

### Migration Warning

JSON-T and developer mode are legacy features confined to Squarespace 7.0. Squarespace 7.1 does not support developer mode. All new Squarespace sites use 7.1 with the Fluid Engine. Do not invest in JSON-T template development for new projects.

## Fluid Engine

The Fluid Engine is Squarespace 7.1's layout system. It renders content as CSS Grid containers:

```css
/* Fluid Engine sections use CSS Grid */
.fluid-engine {
  display: grid;
  grid-template-columns: repeat(24, minmax(0, 1fr));
  gap: 20px;
}

/* Target specific blocks within the grid */
.fluid-engine .fe-block {
  /* Each block has grid-column and grid-row set inline */
}
```

Customize Fluid Engine layouts with CSS by targeting `.fe-block` elements. Squarespace sets `grid-column` and `grid-row` as inline styles, so use `!important` cautiously when overriding positioning.

## Third-Party Integrations

### Zapier Integration

Squarespace offers native Zapier integration for connecting to 5000+ services without code. Common commerce automation patterns:

- Order placed -> Add row to Google Sheets.
- Order placed -> Create task in project management tool.
- Order placed -> Send customer data to email marketing platform.
- Inventory low -> Send Slack notification.

Configure Zapier triggers in the Squarespace Extensions panel. Zapier polls the Squarespace API on a schedule (1-15 minute intervals depending on plan).

### Custom Webhook Consumers

Build external services that consume Squarespace webhooks for real-time automation:

```javascript
// Express.js webhook handler example
const express = require('express');
const app = express();

app.post('/webhooks/squarespace', express.json(), async (req, res) => {
  const { topic, data, websiteId } = req.body;

  // Validate the webhook source
  if (websiteId !== process.env.SQUARESPACE_SITE_ID) {
    return res.status(403).send('Invalid site');
  }

  // Return 200 immediately
  res.status(200).send('OK');

  // Process asynchronously
  switch (topic) {
    case 'order.create':
      await processNewOrder(data.orderId);
      break;
    case 'order.update':
      await processOrderUpdate(data.orderId);
      break;
  }
});

async function processNewOrder(orderId) {
  // Fetch full order data from Commerce API
  const response = await fetch(
    `https://api.squarespace.com/1.0/commerce/orders/${orderId}`,
    { headers: { Authorization: `Bearer ${process.env.SQUARESPACE_API_KEY}` } }
  );
  const order = await response.json();

  // Forward to fulfillment system, ERP, notification service, etc.
  await fulfillmentService.createShipment(order);
  await erpService.syncOrder(order);
}
```

### Email Marketing Integration

Connect Squarespace to email platforms for post-purchase automation:

- Integrate with Mailchimp, Klaviyo, or ConvertKit using their APIs.
- Capture customer emails from Squarespace orders via the Orders API or webhooks.
- Segment customers by purchase history, product categories, or order value.
- Trigger post-purchase email sequences (thank you, review request, cross-sell).

Implement the integration as an external service that listens for `order.create` webhooks and pushes customer data to the email platform's API. Use the Profiles API to enrich customer records with historical data.

### Inventory Synchronization

Synchronize Squarespace inventory with external systems (POS, warehouse, marketplace):

```javascript
// Periodic inventory sync from external warehouse system
async function syncInventory() {
  // Fetch current inventory from warehouse API
  const warehouseInventory = await warehouseApi.getInventory();

  // Build Squarespace inventory update payload
  const setOperations = warehouseInventory.map(item => ({
    variantId: item.squarespaceVariantId,
    quantity: item.availableQuantity,
  }));

  // Update Squarespace inventory in batches of 50
  for (let i = 0; i < setOperations.length; i += 50) {
    const batch = setOperations.slice(i, i + 50);
    await fetch('https://api.squarespace.com/1.0/commerce/inventory', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${process.env.SQUARESPACE_API_KEY}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ setFiniteOperations: batch }),
    });
    // Respect rate limits
    await new Promise(resolve => setTimeout(resolve, 500));
  }
}
```

Run inventory sync on a schedule (every 15-60 minutes) or trigger it from the warehouse system via webhooks for near-real-time updates.
