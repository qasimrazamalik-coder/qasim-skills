# Squarespace Commerce API

## API Overview

The Squarespace Commerce API provides REST endpoints for reading and managing commerce data: orders, transactions, products, inventory, and customer profiles. All endpoints use the base URL `https://api.squarespace.com/1.0/commerce/` and return JSON responses.

The API follows standard REST conventions: GET for reading, POST for creating and updating, and cursor-based pagination for list endpoints. All timestamps use ISO 8601 format in UTC.

## Authentication

### API Key Authentication

Generate API keys in the Squarespace site dashboard: Settings > Developer API Keys > Generate Key. Each key is scoped to a single site and provides the permissions selected at creation time.

Include the API key in every request:

```
Authorization: Bearer YOUR_API_KEY
```

API key permissions:

| Permission | Access |
|-----------|--------|
| Orders Read | Read orders and fulfillments |
| Orders Write | Create fulfillments, update orders |
| Transactions Read | Read transaction data |
| Products Read | Read products and variants |
| Inventory Write | Update inventory quantities |
| Profiles Read | Read customer profiles |

Generate separate keys for different integrations with minimal required permissions. Revoke keys immediately if compromised.

### OAuth 2.0 Authentication

Register an application in the Squarespace Developer Portal to obtain OAuth credentials.

**Authorization request:**

```
GET https://login.squarespace.com/api/1/login/oauth/provider/authorize
  ?client_id=YOUR_CLIENT_ID
  &redirect_uri=https://your-app.example.com/callback
  &scope=website.orders,website.orders.read,website.products.read,website.inventory
  &state=random_csrf_token
  &access_type=offline
```

**Token exchange:**

```bash
POST https://login.squarespace.com/api/1/login/oauth/provider/tokens
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code
&code=AUTHORIZATION_CODE
&client_id=YOUR_CLIENT_ID
&client_secret=YOUR_CLIENT_SECRET
&redirect_uri=https://your-app.example.com/callback
```

**Token response:**

```json
{
  "access_token": "eyJ...",
  "access_token_expires_at": "2025-01-15T12:30:00Z",
  "refresh_token": "rt_abc123...",
  "token_type": "bearer"
}
```

**Token refresh:**

```bash
POST https://login.squarespace.com/api/1/login/oauth/provider/tokens
Content-Type: application/x-www-form-urlencoded

grant_type=refresh_token
&refresh_token=rt_abc123...
&client_id=YOUR_CLIENT_ID
&client_secret=YOUR_CLIENT_SECRET
```

Access tokens expire after 30 minutes. Refresh tokens do not expire but are invalidated if the site owner revokes access. Implement proactive token refresh before expiration to avoid failed API calls.

### OAuth Scopes

| Scope | Description |
|-------|-------------|
| `website.orders` | Full read/write access to orders |
| `website.orders.read` | Read-only access to orders |
| `website.transactions` | Read access to transactions |
| `website.products` | Read access to products |
| `website.products.read` | Read-only access to products |
| `website.inventory` | Write access to inventory |
| `website.profiles` | Read access to customer profiles |

Request only the scopes required by the integration. Site owners see the requested scopes during authorization and may decline installations that request excessive access.

## Orders API

### List Orders

```
GET /1.0/commerce/orders
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `cursor` | string | Pagination cursor from previous response |
| `modifiedAfter` | ISO 8601 | Orders modified after this timestamp |
| `modifiedBefore` | ISO 8601 | Orders modified before this timestamp |
| `fulfillmentStatus` | string | Filter: `PENDING`, `FULFILLED`, `CANCELED` |

**Response:**

```json
{
  "result": [
    {
      "id": "6234a6f8c12b4a001e5d7abc",
      "orderNumber": "1042",
      "createdOn": "2025-01-10T14:30:00.000Z",
      "modifiedOn": "2025-01-11T09:15:00.000Z",
      "channel": "web",
      "testmode": false,
      "customerEmail": "buyer@example.com",
      "fulfillmentStatus": "PENDING",
      "subtotal": { "value": "89.99", "currency": "USD" },
      "shippingTotal": { "value": "9.95", "currency": "USD" },
      "discountTotal": { "value": "0.00", "currency": "USD" },
      "taxTotal": { "value": "7.20", "currency": "USD" },
      "refundedTotal": { "value": "0.00", "currency": "USD" },
      "grandTotal": { "value": "107.14", "currency": "USD" },
      "lineItems": [
        {
          "id": "item_abc123",
          "productId": "prod_def456",
          "productName": "Organic Cotton T-Shirt",
          "variantId": "var_ghi789",
          "sku": "TSHIRT-BLU-M",
          "quantity": 2,
          "unitPricePaid": { "value": "44.99", "currency": "USD" },
          "variantOptions": [
            { "optionName": "Color", "value": "Blue" },
            { "optionName": "Size", "value": "M" }
          ],
          "imageUrl": "https://images.squarespace-cdn.com/..."
        }
      ],
      "shippingAddress": {
        "firstName": "Jane",
        "lastName": "Doe",
        "address1": "123 Main Street",
        "address2": "Apt 4B",
        "city": "Portland",
        "state": "OR",
        "countryCode": "US",
        "postalCode": "97201",
        "phone": "503-555-0199"
      },
      "billingAddress": { "..." : "..." },
      "fulfillments": []
    }
  ],
  "pagination": {
    "nextPageUrl": "https://api.squarespace.com/1.0/commerce/orders?cursor=abc123",
    "nextPageCursor": "abc123",
    "hasNextPage": true
  }
}
```

### Get Single Order

```
GET /1.0/commerce/orders/{orderId}
```

Returns the full order object including line items, addresses, fulfillments, and internal notes.

### Create Fulfillment

```
POST /1.0/commerce/orders/{orderId}/fulfillments
Content-Type: application/json

{
  "shouldSendNotification": true,
  "shipments": [
    {
      "shipDate": "2025-01-12T10:00:00.000Z",
      "carrierName": "USPS",
      "service": "Priority Mail",
      "trackingNumber": "9400111899223456789012",
      "trackingUrl": "https://tools.usps.com/go/TrackConfirmAction?tLabels=9400111899223456789012"
    }
  ]
}
```

Setting `shouldSendNotification` to `true` triggers Squarespace's built-in shipping notification email to the customer with the tracking information.

## Transactions API

### List Transactions

```
GET /1.0/commerce/transactions
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `cursor` | string | Pagination cursor |
| `createdAfter` | ISO 8601 | Transactions after this date |
| `createdBefore` | ISO 8601 | Transactions before this date |

**Response fields per transaction:**

- `id` -- Transaction identifier.
- `createdOn` -- Transaction timestamp.
- `documentType` -- `INVOICE` (sale) or `CREDIT_NOTE` (refund).
- `totalNetPayment` -- Net amount after fees.
- `totalSalesTax` -- Tax collected.
- `salesOrderId` -- Associated order ID.
- `payerInfo` -- Customer name and email.

Use the Transactions API for accounting reconciliation and financial reporting. Combine with the Orders API for complete order-to-payment mapping.

## Products API

### List Products

```
GET /1.0/commerce/products
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `cursor` | string | Pagination cursor |
| `modifiedAfter` | ISO 8601 | Products modified after this date |
| `modifiedBefore` | ISO 8601 | Products modified before this date |
| `type` | string | Filter: `PHYSICAL`, `DIGITAL`, `SERVICE`, `GIFT_CARD` |

**Response fields per product:**

```json
{
  "id": "prod_abc123",
  "type": "PHYSICAL",
  "storePageId": "page_def456",
  "name": "Organic Cotton T-Shirt",
  "description": "<p>Soft organic cotton...</p>",
  "url": "/shop/organic-cotton-t-shirt",
  "urlSlug": "organic-cotton-t-shirt",
  "tags": ["organic", "cotton", "basics"],
  "isVisible": true,
  "createdOn": "2024-12-01T08:00:00.000Z",
  "modifiedOn": "2025-01-05T16:30:00.000Z",
  "variantAttributes": ["Color", "Size"],
  "variants": [
    {
      "id": "var_ghi789",
      "sku": "TSHIRT-BLU-M",
      "pricing": {
        "basePrice": { "value": "49.99", "currency": "USD" },
        "salePrice": { "value": "44.99", "currency": "USD" },
        "onSale": true
      },
      "stock": { "quantity": 25, "unlimited": false },
      "attributes": { "Color": "Blue", "Size": "M" },
      "shippingMeasurements": {
        "weight": { "value": 0.3, "unit": "POUND" },
        "dimensions": {
          "length": 12, "width": 10, "height": 1, "unit": "INCH"
        }
      },
      "image": { "id": "img_001", "url": "https://images.squarespace-cdn.com/..." }
    }
  ],
  "images": [
    {
      "id": "img_001",
      "url": "https://images.squarespace-cdn.com/...",
      "altText": "Blue cotton t-shirt front view",
      "orderIndex": 0
    }
  ]
}
```

The Products API is read-only. Products must be created and managed through the Squarespace dashboard.

### Get Single Product

```
GET /1.0/commerce/products/{productId}
```

Returns the full product object with all variants, images, and metadata.

## Inventory API

### Update Inventory

```
POST /1.0/commerce/inventory
Content-Type: application/json

{
  "incrementOperations": [
    {
      "variantId": "var_ghi789",
      "quantity": 10
    }
  ],
  "decrementOperations": [
    {
      "variantId": "var_xyz456",
      "quantity": 3
    }
  ],
  "setFiniteOperations": [
    {
      "variantId": "var_qrs123",
      "quantity": 50
    }
  ],
  "setUnlimitedOperations": [
    {
      "variantId": "var_lmn789"
    }
  ]
}
```

The Inventory API supports four operation types per request:

- `incrementOperations` -- Increase stock by a relative quantity.
- `decrementOperations` -- Decrease stock by a relative quantity.
- `setFiniteOperations` -- Set stock to an absolute quantity.
- `setUnlimitedOperations` -- Mark a variant as unlimited stock.

Multiple operations can be included in a single request. Operations on the same variant within a single request are applied in order: increments, decrements, then set operations.

## Profiles API

### List Profiles

```
GET /1.0/commerce/profiles
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `cursor` | string | Pagination cursor |
| `modifiedAfter` | ISO 8601 | Profiles modified after this date |
| `modifiedBefore` | ISO 8601 | Profiles modified before this date |

**Response fields per profile:**

- `id` -- Profile identifier.
- `firstName`, `lastName` -- Customer name.
- `email` -- Customer email address.
- `hasAccount` -- Whether the customer has a Squarespace member account.
- `orderCount` -- Total number of orders placed.
- `createdOn` -- First interaction date.
- `address` -- Stored address information.

### Get Single Profile

```
GET /1.0/commerce/profiles/{profileId}
```

Returns the full profile with order history summary and stored addresses.

## Webhooks

### Webhook Subscriptions API

Create and manage webhook subscriptions programmatically:

**Create subscription:**

```
POST /1.0/commerce/webhooks
Content-Type: application/json

{
  "endpointUrl": "https://my-app.example.com/webhooks/squarespace",
  "topics": ["order.create", "order.update"]
}
```

**List subscriptions:**

```
GET /1.0/commerce/webhooks
```

**Delete subscription:**

```
DELETE /1.0/commerce/webhooks/{webhookId}
```

### Webhook Payload Structure

```json
{
  "websiteId": "site_abc123",
  "topic": "order.create",
  "data": {
    "orderId": "6234a6f8c12b4a001e5d7abc"
  },
  "createdOn": "2025-01-10T14:30:00.000Z",
  "subscriptionId": "wh_sub_001"
}
```

Webhook payloads contain only the entity ID, not the full entity data. Fetch the complete order or product data using the corresponding API endpoint after receiving the webhook.

### Retry Policy

Squarespace retries failed webhook deliveries (non-2xx responses) up to 19 times over approximately 3 days with exponential backoff. After all retries are exhausted, the subscription is marked as failing. Persistent failures may cause the subscription to be disabled.

Return HTTP 200 within 5 seconds to acknowledge receipt. Process the payload asynchronously after acknowledgment.

## Pagination

All list endpoints use cursor-based pagination:

```javascript
async function getAllOrders(apiKey) {
  let allOrders = [];
  let cursor = null;
  let hasNextPage = true;

  while (hasNextPage) {
    const url = cursor
      ? `https://api.squarespace.com/1.0/commerce/orders?cursor=${cursor}`
      : `https://api.squarespace.com/1.0/commerce/orders`;

    const response = await fetch(url, {
      headers: { Authorization: `Bearer ${apiKey}` },
    });
    const data = await response.json();

    allOrders = allOrders.concat(data.result);
    cursor = data.pagination?.nextPageCursor;
    hasNextPage = data.pagination?.hasNextPage || false;
  }

  return allOrders;
}
```

Default page size is 50 items. Maximum page size is 200 items (set via `pageSize` query parameter where supported). Always check `hasNextPage` rather than assuming a fixed number of pages.

## Rate Limiting

Squarespace enforces rate limits on API requests:

| Limit Type | Threshold |
|-----------|-----------|
| Per-second burst | ~40 requests/second |
| Daily quota | ~20,000 requests/day (varies by plan) |
| Concurrent connections | 10 per API key |

When rate limited, the API returns HTTP 429 with a `Retry-After` header indicating the number of seconds to wait before retrying. Implement exponential backoff:

```javascript
async function rateLimitedFetch(url, options, maxRetries = 5) {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    const response = await fetch(url, options);
    if (response.status !== 429) return response;

    const retryAfter = parseInt(response.headers.get('Retry-After') || '1', 10);
    const delay = retryAfter * 1000 * Math.pow(2, attempt);
    await new Promise(resolve => setTimeout(resolve, delay));
  }
  throw new Error('Rate limit exceeded after maximum retries');
}
```

## Error Handling

### HTTP Status Codes

| Status | Meaning | Action |
|--------|---------|--------|
| 200 | Success | Process response |
| 201 | Created | Resource created successfully |
| 400 | Bad Request | Check request body and parameters |
| 401 | Unauthorized | Check API key or refresh OAuth token |
| 403 | Forbidden | Check API key permissions or OAuth scopes |
| 404 | Not Found | Resource does not exist |
| 409 | Conflict | Resource state conflict (concurrent modification) |
| 422 | Unprocessable Entity | Validation error in request body |
| 429 | Too Many Requests | Rate limited; retry after delay |
| 500 | Internal Server Error | Squarespace server error; retry with backoff |

### Error Response Format

```json
{
  "type": "INVALID_REQUEST_ERROR",
  "message": "The fulfillment could not be created because the order is already canceled.",
  "details": [
    {
      "field": "orderId",
      "message": "Order 6234a6f8c12b4a001e5d7abc has status CANCELED"
    }
  ]
}
```

Parse the `type` and `details` fields for programmatic error handling. Display the `message` field for human-readable error reporting.
