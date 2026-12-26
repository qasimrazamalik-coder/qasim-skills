# Webhooks and GDPR Compliance

## Webhook Subscription

Webhooks notify apps when events occur in a Shopify store (order created, product updated, app uninstalled). Apps subscribe to topics and receive HTTP POST requests with event payloads.

### Subscription Methods

#### Via shopify.app.toml (Recommended)

Declarative webhook subscriptions deploy with the app:

```toml
# shopify.app.toml

[webhooks]
api_version = "2025-01"

  [[webhooks.subscriptions]]
  topics = ["orders/create"]
  uri = "/webhooks"

  [[webhooks.subscriptions]]
  topics = ["products/update", "products/delete"]
  uri = "/webhooks"

  [[webhooks.subscriptions]]
  topics = ["app/uninstalled"]
  uri = "/webhooks"

  # Mandatory GDPR webhooks
  [[webhooks.subscriptions]]
  topics = ["customers/data_request"]
  uri = "/webhooks"

  [[webhooks.subscriptions]]
  topics = ["customers/redact"]
  uri = "/webhooks"

  [[webhooks.subscriptions]]
  topics = ["shop/redact"]
  uri = "/webhooks"
```

Subscriptions defined in `shopify.app.toml` are created automatically during `shopify app deploy`.

#### Via GraphQL API

Create webhook subscriptions programmatically:

```graphql
mutation createWebhook($topic: WebhookSubscriptionTopic!, $webhookSubscription: WebhookSubscriptionInput!) {
  webhookSubscriptionCreate(
    topic: $topic
    webhookSubscription: $webhookSubscription
  ) {
    webhookSubscription {
      id
      topic
      endpoint {
        ... on WebhookHttpEndpoint {
          callbackUrl
        }
      }
    }
    userErrors { field message }
  }
}
```

Variables:
```json
{
  "topic": "ORDERS_CREATE",
  "webhookSubscription": {
    "callbackUrl": "https://my-app.example.com/webhooks/orders",
    "format": "JSON"
  }
}
```

#### List Existing Subscriptions

```graphql
query {
  webhookSubscriptions(first: 50) {
    edges {
      node {
        id
        topic
        endpoint {
          ... on WebhookHttpEndpoint {
            callbackUrl
          }
          ... on WebhookEventBridgeEndpoint {
            arn
          }
          ... on WebhookPubSubEndpoint {
            pubSubProject
            pubSubTopic
          }
        }
        format
        createdAt
      }
    }
  }
}
```

## Mandatory GDPR Webhooks

All Shopify apps that handle customer data must implement three GDPR webhook endpoints. Missing these is a guaranteed rejection during the App Store review.

### customers/data_request

Triggered when a customer requests their personal data (GDPR Article 15 - Right of Access). The app must respond with all stored data for that customer.

```typescript
async function handleCustomersDataRequest(shop: string, payload: any) {
  const { customer, shop_domain, orders_requested } = payload;

  // customer.id - Shopify customer ID
  // customer.email - Customer email
  // customer.phone - Customer phone
  // orders_requested - Array of order IDs related to the customer

  // Gather all data stored by the app for this customer
  const customerData = await db.customerData.findMany({
    where: {
      shopDomain: shop_domain,
      shopifyCustomerId: customer.id.toString(),
    },
  });

  // Store the data request for manual fulfillment
  // (Shopify does not specify an automated response mechanism;
  // the merchant/app must fulfill the request manually)
  await db.dataRequest.create({
    data: {
      shopDomain: shop_domain,
      customerId: customer.id.toString(),
      customerEmail: customer.email,
      requestedAt: new Date(),
      status: "pending",
      data: JSON.stringify(customerData),
    },
  });

  // Log for audit trail
  logger.info("GDPR data request received", {
    shop: shop_domain,
    customerId: customer.id,
  });
}
```

### customers/redact

Triggered when a customer requests deletion of their personal data (GDPR Article 17 - Right to Erasure). The app must delete all stored data for that customer within 30 days.

```typescript
async function handleCustomersRedact(shop: string, payload: any) {
  const { customer, shop_domain, orders_to_redact } = payload;

  // Delete all customer-specific data
  await db.customerData.deleteMany({
    where: {
      shopDomain: shop_domain,
      shopifyCustomerId: customer.id.toString(),
    },
  });

  // Delete customer-related analytics
  await db.analytics.deleteMany({
    where: {
      shopDomain: shop_domain,
      customerId: customer.id.toString(),
    },
  });

  // Redact customer data from order records (keep order data, remove PII)
  for (const orderId of orders_to_redact) {
    await db.orderData.update({
      where: {
        shopDomain_orderId: {
          shopDomain: shop_domain,
          orderId: orderId.toString(),
        },
      },
      data: {
        customerEmail: null,
        customerName: null,
        customerPhone: null,
        shippingAddress: null,
      },
    });
  }

  logger.info("GDPR customer redact completed", {
    shop: shop_domain,
    customerId: customer.id,
    ordersRedacted: orders_to_redact.length,
  });
}
```

### shop/redact

Triggered 48 hours after a merchant uninstalls the app. The app must delete all data associated with that shop.

```typescript
async function handleShopRedact(shop: string, payload: any) {
  const { shop_domain, shop_id } = payload;

  // Delete all shop-related data
  await db.session.deleteMany({ where: { shop: shop_domain } });
  await db.customerData.deleteMany({ where: { shopDomain: shop_domain } });
  await db.orderData.deleteMany({ where: { shopDomain: shop_domain } });
  await db.analytics.deleteMany({ where: { shopDomain: shop_domain } });
  await db.appSettings.deleteMany({ where: { shopDomain: shop_domain } });

  logger.info("GDPR shop redact completed", {
    shop: shop_domain,
    shopId: shop_id,
  });
}
```

## Webhook Verification with HMAC

All incoming webhooks must be verified using HMAC-SHA256 to ensure they originate from Shopify.

### Verification in Remix

The `authenticate.webhook(request)` function in `@shopify/shopify-app-remix` handles HMAC verification automatically:

```typescript
// app/routes/webhooks.tsx
import type { ActionFunctionArgs } from "@remix-run/node";
import { authenticate } from "../shopify.server";

export async function action({ request }: ActionFunctionArgs) {
  const { topic, shop, payload, admin, session } =
    await authenticate.webhook(request);

  // If verification fails, authenticate.webhook throws a 401 response

  switch (topic) {
    case "ORDERS_CREATE":
      await handleOrderCreated(shop, payload);
      break;
    case "PRODUCTS_UPDATE":
      await handleProductUpdated(shop, payload);
      break;
    case "APP_UNINSTALLED":
      await handleAppUninstalled(shop);
      break;
    case "CUSTOMERS_DATA_REQUEST":
      await handleCustomersDataRequest(shop, payload);
      break;
    case "CUSTOMERS_REDACT":
      await handleCustomersRedact(shop, payload);
      break;
    case "SHOP_REDACT":
      await handleShopRedact(shop, payload);
      break;
    default:
      logger.warn("Unhandled webhook topic", { topic, shop });
  }

  return new Response(null, { status: 200 });
}
```

### Manual HMAC Verification

For apps not using `@shopify/shopify-app-remix`, verify manually:

```typescript
import crypto from "crypto";

function verifyWebhookHmac(
  body: string,
  hmacHeader: string,
  secret: string
): boolean {
  const digest = crypto
    .createHmac("sha256", secret)
    .update(body, "utf8")
    .digest("base64");

  return crypto.timingSafeEqual(
    Buffer.from(digest),
    Buffer.from(hmacHeader)
  );
}

// In the request handler:
const hmacHeader = request.headers.get("X-Shopify-Hmac-Sha256");
const rawBody = await request.text();

if (!hmacHeader || !verifyWebhookHmac(rawBody, hmacHeader, process.env.SHOPIFY_API_SECRET!)) {
  return new Response("Unauthorized", { status: 401 });
}

const payload = JSON.parse(rawBody);
```

### Relevant Headers

| Header | Content |
|--------|---------|
| `X-Shopify-Hmac-Sha256` | Base64-encoded HMAC digest |
| `X-Shopify-Topic` | Webhook topic (e.g., `orders/create`) |
| `X-Shopify-Shop-Domain` | Shop domain (e.g., `my-store.myshopify.com`) |
| `X-Shopify-API-Version` | API version used for the payload |
| `X-Shopify-Webhook-Id` | Unique webhook delivery ID (for idempotency) |
| `X-Shopify-Triggered-At` | ISO 8601 timestamp of when the event occurred |

## Event Topics Catalog

### Order Topics

| Topic | Trigger |
|-------|---------|
| `orders/create` | New order placed |
| `orders/updated` | Order modified (status, tags, note, etc.) |
| `orders/paid` | Order payment captured |
| `orders/partially_fulfilled` | Some line items fulfilled |
| `orders/fulfilled` | All line items fulfilled |
| `orders/cancelled` | Order cancelled |
| `orders/delete` | Order deleted (rare, only in test stores) |

### Product Topics

| Topic | Trigger |
|-------|---------|
| `products/create` | New product created |
| `products/update` | Product or variant modified |
| `products/delete` | Product deleted |
| `collections/create` | Collection created |
| `collections/update` | Collection modified |
| `collections/delete` | Collection deleted |

### Customer Topics

| Topic | Trigger |
|-------|---------|
| `customers/create` | New customer registered |
| `customers/update` | Customer profile modified |
| `customers/delete` | Customer deleted |
| `customers/enable` | Customer account enabled |
| `customers/disable` | Customer account disabled |

### Inventory Topics

| Topic | Trigger |
|-------|---------|
| `inventory_items/create` | Inventory item created |
| `inventory_items/update` | Inventory item modified |
| `inventory_items/delete` | Inventory item deleted |
| `inventory_levels/connect` | Inventory level connected to location |
| `inventory_levels/update` | Inventory quantity changed |
| `inventory_levels/disconnect` | Inventory level disconnected from location |

### App Topics

| Topic | Trigger |
|-------|---------|
| `app/uninstalled` | App uninstalled from shop |
| `app/scopes_update` | App scopes changed (re-authorization) |
| `app_subscriptions/update` | Billing subscription changed |
| `bulk_operations/finish` | Bulk operation completed |

### Fulfillment Topics

| Topic | Trigger |
|-------|---------|
| `fulfillments/create` | Fulfillment created |
| `fulfillments/update` | Fulfillment updated (tracking, status) |
| `fulfillment_events/create` | Tracking event added |
| `fulfillment_orders/fulfillment_request_submitted` | Fulfillment request sent to service |

## Webhook Reliability and Retry Policy

### Delivery Guarantees

Shopify guarantees **at-least-once delivery**. The same webhook may be delivered multiple times due to:

- Network timeouts
- App server returning non-2xx status
- Shopify infrastructure retries

### Retry Schedule

If the app returns a non-2xx response, Shopify retries the webhook:

| Attempt | Delay |
|---------|-------|
| 1st retry | ~5 seconds |
| 2nd retry | ~10 seconds |
| 3rd retry | ~1 minute |
| 4th-19th retry | Increasing intervals up to ~48 hours |

After 19 failed attempts over 48 hours, Shopify marks the subscription as failed and stops retrying. The subscription remains active and resumes for the next event.

### Idempotency

Design webhook handlers to be idempotent:

```typescript
async function handleOrderCreated(shop: string, payload: any) {
  const webhookId = payload.admin_graphql_api_id; // Or use X-Shopify-Webhook-Id header
  const orderId = payload.id;

  // Check if already processed
  const existing = await db.processedWebhook.findUnique({
    where: { webhookId },
  });

  if (existing) {
    logger.info("Duplicate webhook skipped", { webhookId, orderId, shop });
    return;
  }

  // Process the webhook
  await db.$transaction(async (tx) => {
    // Record the webhook as processed
    await tx.processedWebhook.create({
      data: { webhookId, topic: "orders/create", shop, processedAt: new Date() },
    });

    // Business logic
    await tx.orderSync.create({
      data: {
        shopDomain: shop,
        orderId: orderId.toString(),
        orderName: payload.name,
        totalPrice: payload.total_price,
        currency: payload.currency,
      },
    });
  });
}
```

### Response Time

- Return HTTP 200 within **5 seconds**
- Process the payload asynchronously (queue the work, respond immediately)
- Long-running processing should happen in a background job

```typescript
export async function action({ request }: ActionFunctionArgs) {
  const { topic, shop, payload } = await authenticate.webhook(request);

  // Enqueue for async processing
  await queue.add("webhook", { topic, shop, payload });

  // Respond immediately
  return new Response(null, { status: 200 });
}
```

## EventBridge and Pub/Sub Delivery

For high-volume or enterprise deployments, deliver webhooks to Amazon EventBridge or Google Cloud Pub/Sub instead of HTTP endpoints.

### Amazon EventBridge

```graphql
mutation {
  eventBridgeWebhookSubscriptionCreate(
    topic: ORDERS_CREATE
    webhookSubscription: {
      arn: "arn:aws:events:us-east-1:123456789:event-bus/shopify-events"
    }
  ) {
    webhookSubscription {
      id
      topic
    }
    userErrors { field message }
  }
}
```

### Google Cloud Pub/Sub

```graphql
mutation {
  pubSubWebhookSubscriptionCreate(
    topic: ORDERS_CREATE
    webhookSubscription: {
      pubSubProject: "my-gcp-project"
      pubSubTopic: "shopify-orders"
    }
  ) {
    webhookSubscription {
      id
      topic
    }
    userErrors { field message }
  }
}
```

### Benefits of Managed Delivery

- **No HTTP endpoint to maintain** -- No server availability concerns
- **Built-in retry** -- EventBridge and Pub/Sub handle retries natively
- **Fan-out** -- Route events to multiple consumers
- **Buffering** -- Handle traffic spikes without losing events
- **Dead letter queues** -- Automatic dead letter handling for failed processing
- **Ordering** -- EventBridge preserves event ordering within a partition

### When to Use

| Scenario | Recommended Delivery |
|----------|---------------------|
| Simple app, low volume | HTTP endpoint |
| High-volume store (1000+ orders/day) | EventBridge or Pub/Sub |
| Microservices architecture | EventBridge or Pub/Sub |
| Serverless backend (Lambda, Cloud Functions) | EventBridge or Pub/Sub |
| Multi-region deployment | EventBridge or Pub/Sub |
