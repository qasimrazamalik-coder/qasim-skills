# Velo Runtime and eCommerce APIs

## Velo by Wix Runtime

### Execution Environment

Velo provides a JavaScript runtime for both frontend (browser) and backend (server-side) code within a Wix site. The runtime is split into two contexts:

- **Page code** -- Runs in the browser. Access DOM elements via `$w()` selectors, handle user interactions, call backend functions. Page code files are located at `src/pages/<pageName>.js` in the Velo file structure.
- **Backend code** -- Runs on Wix's serverless infrastructure. Access Wix backend APIs, perform database operations, call external services. Backend files are located at `src/backend/` and exported functions are callable from page code via web modules.

### Web Modules

Web modules bridge frontend and backend code. Define a backend function in a `.web.js` file and import it from page code. Wix handles the RPC mechanism, serialization, and authentication automatically.

```javascript
// src/backend/orders.web.js
import { Permissions, webMethod } from 'wix-web-module';
import { orders } from 'wix-ecom-backend';

export const getRecentOrders = webMethod(
  Permissions.Admin,
  async (limit) => {
    const result = await orders.searchOrders({
      search: { cursorPaging: { limit } },
    });
    return result.orders;
  }
);
```

```javascript
// src/pages/Dashboard.js
import { getRecentOrders } from 'backend/orders.web';

$w.onReady(async () => {
  const recentOrders = await getRecentOrders(10);
  $w('#ordersRepeater').data = recentOrders;
});
```

### Permissions Model

Web module functions declare their permission level:

- `Permissions.Anyone` -- Callable by any site visitor, including anonymous users.
- `Permissions.SiteMember` -- Callable only by logged-in site members.
- `Permissions.Admin` -- Callable only by site owners and collaborators.

Always use the most restrictive permission level appropriate for the operation. Never expose admin-level eCommerce operations (order modification, product deletion) with `Permissions.Anyone`.

### Scheduled Jobs

Velo supports scheduled jobs (cron-like) for recurring tasks. Define jobs in `src/backend/jobs.config` with a cron expression and a handler function. Use scheduled jobs for periodic data syncs, report generation, inventory checks, and cleanup tasks.

```javascript
// src/backend/jobs.config
{
  "jobs": [
    {
      "functionLocation": "/syncInventory.js",
      "functionName": "syncInventory",
      "description": "Sync inventory with external system",
      "executionConfig": {
        "cronExpression": "0 */6 * * *"
      }
    }
  ]
}
```

Maximum execution time per job is 14 seconds. Long-running operations must be split across multiple invocations or use the Wix Data bulk API with pagination.

## eCommerce Backend APIs

### Products API (wix-ecom-backend)

The `wix-stores-backend` and `wix-ecom-backend` modules provide product management operations.

**Query products:**

```javascript
import { products } from 'wix-stores-backend';

export async function getProductsByCategorySlug(slug) {
  const result = await products.queryProducts()
    .eq('collections.slug', slug)
    .ge('price', 10)
    .limit(50)
    .ascending('name')
    .find();
  return result.items;
}
```

**Product fields:** `name`, `slug`, `description`, `sku`, `price`, `discountedPrice`, `formattedPrice`, `weight`, `productType` (physical/digital), `ribbon`, `brand`, `media` (images/videos), `customTextFields`, `productOptions` (variants), `stock` (inventory), `collections`.

**Create and update products:**

```javascript
import { products } from 'wix-stores-backend';

export async function createProduct(productData) {
  const product = await products.createProduct({
    name: productData.name,
    productType: 'physical',
    priceData: { price: productData.price },
    description: productData.description,
    sku: productData.sku,
    weight: productData.weight,
    manageVariants: true,
    productOptions: [
      {
        name: 'Size',
        choices: [
          { value: 'S', description: 'Small' },
          { value: 'M', description: 'Medium' },
          { value: 'L', description: 'Large' },
        ],
      },
    ],
  });
  return product;
}
```

### Variants and Inventory

Manage product variants and inventory levels through the variants API:

```javascript
import { products } from 'wix-stores-backend';

export async function updateVariantInventory(productId, variantId, quantity) {
  await products.updateVariantData(productId, [
    {
      variantId,
      stock: { trackInventory: true, quantity },
    },
  ]);
}
```

Inventory tracking supports both tracked (finite quantity) and untracked (always in stock) modes. Enable `trackInventory` per variant to enforce stock limits during checkout.

### Orders API

Query, create, and manage orders programmatically:

```javascript
import { orders } from 'wix-ecom-backend';

export async function getOrdersByStatus(status) {
  const result = await orders.searchOrders({
    search: {
      filter: { 'paymentStatus': status },
      cursorPaging: { limit: 50 },
    },
  });
  return result.orders;
}

export async function fulfillOrder(orderId) {
  await orders.updateOrder(orderId, {
    order: {
      fulfillmentStatus: 'FULFILLED',
    },
  });
}
```

**Order fields:** `_id`, `number`, `buyerInfo`, `billingInfo`, `shippingInfo`, `lineItems`, `totals` (subtotal, shipping, tax, discount, total), `paymentStatus`, `fulfillmentStatus`, `activities`, `customFields`, `channelInfo`, `createdDate`, `updatedDate`.

### Order Events

Register backend event handlers for order lifecycle events:

```javascript
// src/backend/events.js
import { orders } from 'wix-ecom-backend';

export function wixEcom_onOrderApproved(event) {
  const order = event.data.order;
  // Trigger fulfillment, send to ERP, update external inventory
  console.log(`Order ${order.number} approved. Total: ${order.priceSummary.total.amount}`);
}

export function wixEcom_onOrderCanceled(event) {
  const order = event.data.order;
  // Restore inventory, process refund, notify warehouse
  console.log(`Order ${order.number} canceled.`);
}
```

Available order events: `onOrderApproved`, `onOrderCanceled`, `onOrderUpdated`, `onNewOrder`, `onOrderPaid`, `onOrderRefunded`, `onOrderFulfilled`.

### Cart API

Manipulate the visitor's shopping cart from backend code:

```javascript
import { cart } from 'wix-ecom-backend';

export async function addItemToCart(cartId, catalogReferenceId, quantity) {
  const updatedCart = await cart.addToCart(cartId, {
    lineItems: [
      {
        catalogReference: {
          catalogItemId: catalogReferenceId,
          appId: '1380b703-ce81-ff05-f115-39571d94dfcd', // Wix Stores app ID
        },
        quantity,
      },
    ],
  });
  return updatedCart;
}
```

### Checkout API

Control the checkout flow programmatically. Create checkouts, apply coupons, set shipping options, and redirect to payment:

```javascript
import { checkout } from 'wix-ecom-backend';

export async function createCheckoutFromCart(cartId) {
  const checkoutObj = await checkout.createCheckout({
    cartId,
    channelType: 'WEB',
  });
  return checkoutObj;
}

export async function applyCheckoutCoupon(checkoutId, couponCode) {
  const updated = await checkout.addCoupon(checkoutId, couponCode);
  return updated;
}
```

### Payments SPI (Service Provider Interface)

Build custom payment gateways by implementing the Wix Payments SPI. The SPI defines a contract that the payment provider app must fulfill:

- `createTransaction(transactionRequest)` -- Initiate a payment transaction. Return a redirect URL or transaction result.
- `refundTransaction(refundRequest)` -- Process a full or partial refund for a completed transaction.
- `getTransactionStatus(transactionId)` -- Return the current status of a transaction.

Register the payment provider in the app manifest and implement the SPI endpoints. Wix routes payment requests to the provider's endpoints during checkout.

## Wix Data (Collections)

### Data Model

Wix Data provides a NoSQL-like database with collections (tables), items (documents/rows), and fields (columns). Each collection has a schema defined in the Wix Editor or programmatically.

**Built-in eCommerce collections:** `Stores/Products`, `Stores/Orders`, `Stores/InventoryItems`, `Stores/Collections`, `Members/PrivateMembersData`.

**Custom collections:** Create custom collections for plugin-specific data (loyalty points, custom attributes, integration sync logs). Define field types: text, number, boolean, date, reference, image, rich text, URL.

### CRUD Operations

```javascript
import wixData from 'wix-data';

// Insert
export async function saveCustomerPreference(memberId, preferences) {
  const item = {
    memberId,
    preferences: JSON.stringify(preferences),
    updatedAt: new Date(),
  };
  return await wixData.insert('CustomerPreferences', item);
}

// Query
export async function getPreferencesByMember(memberId) {
  const result = await wixData.query('CustomerPreferences')
    .eq('memberId', memberId)
    .find();
  return result.items[0] || null;
}

// Update
export async function updatePreference(itemId, updates) {
  const existing = await wixData.get('CustomerPreferences', itemId);
  const updated = { ...existing, ...updates, updatedAt: new Date() };
  return await wixData.update('CustomerPreferences', updated);
}

// Delete
export async function deletePreference(itemId) {
  return await wixData.remove('CustomerPreferences', itemId);
}
```

### Query Limitations

Wix Data queries have constraints that differ from traditional databases:

- Maximum 1000 items returned per query. Use cursor-based pagination for larger result sets.
- No joins. Use reference fields and `include()` to fetch referenced items (limited to 1 level of depth).
- No aggregation pipelines. Use `wixData.aggregate()` for basic group-by, sum, average, count, min, max operations.
- No full-text search with ranking. Use `contains()` or `startsWith()` for basic text matching, or integrate an external search service (Algolia, Elasticsearch).
- No transactions. Concurrent writes to the same item may cause lost updates. Implement optimistic locking by checking a version field before updating.

### Data Hooks

Register hooks on collections to intercept CRUD operations:

```javascript
// src/backend/data.js
export function CustomerPreferences_beforeInsert(item, context) {
  item.createdAt = new Date();
  item.version = 1;
  return item;
}

export function CustomerPreferences_beforeUpdate(item, context) {
  item.updatedAt = new Date();
  item.version = (item.version || 0) + 1;
  return item;
}
```

Available hooks: `beforeInsert`, `afterInsert`, `beforeUpdate`, `afterUpdate`, `beforeRemove`, `afterRemove`, `beforeQuery`, `afterQuery`.

## HTTP Functions

Expose custom REST endpoints from a Wix site for external integrations:

```javascript
// src/backend/http-functions.js
import { ok, badRequest, forbidden } from 'wix-http-functions';
import wixData from 'wix-data';

export async function get_products(request) {
  const category = request.query.category;
  if (!category) {
    return badRequest({ body: { error: 'Missing category parameter' } });
  }
  const result = await wixData.query('Stores/Products')
    .eq('collections.slug', category)
    .limit(50)
    .find();
  return ok({
    headers: { 'Content-Type': 'application/json' },
    body: { products: result.items },
  });
}

export async function post_webhook(request) {
  const payload = await request.body.json();
  const signature = request.headers['x-webhook-signature'];
  // Verify signature before processing
  if (!verifySignature(payload, signature)) {
    return forbidden({ body: { error: 'Invalid signature' } });
  }
  await processWebhookPayload(payload);
  return ok({ body: { received: true } });
}
```

HTTP function URLs follow the pattern: `https://<site-domain>/_functions/<functionName>`. The function name is derived from the export name: `get_products` maps to `GET /_functions/products`, `post_webhook` maps to `POST /_functions/webhook`.

### Rate Limits on HTTP Functions

HTTP functions are subject to rate limits based on the site's plan:

| Plan | Requests/minute | Monthly invocations |
|------|----------------|---------------------|
| Free | 40 | 5,000 |
| Business | 120 | 50,000 |
| Business Elite | 500 | 100,000 |

Exceed these limits and requests receive HTTP 429 responses. For high-traffic integrations, implement caching and consider using the external REST API from a CLI app instead.

## Dashboard Widgets and Custom Pages

### Dashboard Page Development

CLI apps register dashboard pages that render as React components inside the Wix site dashboard:

```typescript
// src/dashboard/pages/analytics.tsx
import React, { useEffect, useState } from 'react';
import { dashboard } from '@wix/dashboard';
import { httpClient } from '@wix/essentials';

export default function AnalyticsPage() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    async function fetchStats() {
      const response = await httpClient.fetchWithAuth(
        'https://my-backend.example.com/api/stats'
      );
      const data = await response.json();
      setStats(data);
    }
    fetchStats();
  }, []);

  return (
    <dashboard.Page>
      <dashboard.Page.Header title="eCommerce Analytics" />
      <dashboard.Page.Content>
        {stats ? (
          <div>
            <p>Total Orders: {stats.totalOrders}</p>
            <p>Revenue: {stats.totalRevenue}</p>
          </div>
        ) : (
          <p>Loading...</p>
        )}
      </dashboard.Page.Content>
    </dashboard.Page>
  );
}
```

### Widget Configuration Panel

Site widgets expose a settings panel in the Wix Editor. Define configurable properties (colors, text, layout options) in the widget manifest. Access configuration values in the widget component through the widget SDK:

```typescript
// src/widgets/product-badge/widget.tsx
import React from 'react';
import { widget } from '@wix/widget';

export default function ProductBadge() {
  const props = widget.useProps();
  const { badgeText, badgeColor, position } = props;

  return (
    <div style={{
      backgroundColor: badgeColor || '#FF5733',
      position: 'absolute',
      [position || 'top-right']: 0,
      padding: '4px 8px',
      borderRadius: '4px',
    }}>
      {badgeText || 'Sale'}
    </div>
  );
}
```

### Wix Design System

Dashboard pages should use Wix's design system components (`@wix/design-system`) for visual consistency with the Wix dashboard. Components include buttons, tables, modals, form fields, cards, notifications, and layout primitives. Using the design system is required for App Market approval.

## Webhooks (External)

CLI apps can register webhook subscriptions to receive real-time notifications for site events:

```typescript
import { webhooks } from '@wix/webhooks';

// Register in app manifest
{
  "webhooks": {
    "ecom": {
      "order": {
        "created": {
          "url": "https://my-app.example.com/webhooks/order-created"
        },
        "paid": {
          "url": "https://my-app.example.com/webhooks/order-paid"
        }
      }
    }
  }
}
```

Verify webhook payloads using the app secret and the `X-Wix-Signature` header. The signature is an HMAC-SHA256 hash of the request body computed with the app's webhook signing key.

Webhook delivery follows at-least-once semantics. Implement idempotency by tracking processed event IDs. Wix retries failed deliveries (non-2xx responses) up to 5 times with exponential backoff over 24 hours.
