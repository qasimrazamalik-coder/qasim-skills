# BigCommerce REST and GraphQL API

## REST Management API Overview

The REST Management API is the primary server-side interface for reading and writing store data. It provides endpoints for catalog management, order processing, customer management, cart operations, pricing, shipping, and store configuration.

### Base URL and Authentication

All REST API requests use the following base URL pattern:

```
https://api.bigcommerce.com/stores/{store_hash}/v3/{endpoint}
```

For V2 endpoints:

```
https://api.bigcommerce.com/stores/{store_hash}/v2/{endpoint}
```

Include these headers with every request:

| Header | Value |
|--------|-------|
| `X-Auth-Token` | The store's OAuth access token |
| `Content-Type` | `application/json` |
| `Accept` | `application/json` |

The `store_hash` is extracted from the `context` parameter received during the OAuth flow (format: `stores/{store_hash}`).

### API Accounts vs OAuth Tokens

Two authentication methods exist:

- **OAuth tokens** -- Obtained through the app installation OAuth flow. Used by single-click and connector apps. Scoped to the permissions granted during installation.
- **API accounts** -- Created manually in the BigCommerce admin panel under Settings > API Accounts. Used for scripts, integrations, and headless frontends. Scoped at creation time with a specific set of scopes.

Both methods use the `X-Auth-Token` header. OAuth tokens are preferred for apps distributed through the Marketplace. API accounts are suitable for single-store integrations and development.

## REST V3 Endpoints

### Catalog API

The Catalog API manages products, categories, brands, and their relationships.

**Products:**

```
GET    /v3/catalog/products              # List products (supports filtering, sorting, pagination)
POST   /v3/catalog/products              # Create a product
GET    /v3/catalog/products/{id}         # Get a single product
PUT    /v3/catalog/products/{id}         # Update a product
DELETE /v3/catalog/products/{id}         # Delete a product
```

**Product Variants:**

```
GET    /v3/catalog/products/{id}/variants          # List variants
POST   /v3/catalog/products/{id}/variants          # Create a variant
PUT    /v3/catalog/products/{id}/variants/{vid}    # Update a variant
DELETE /v3/catalog/products/{id}/variants/{vid}    # Delete a variant
```

**Categories:**

```
GET    /v3/catalog/categories            # List categories (supports tree structure)
POST   /v3/catalog/categories            # Create a category
PUT    /v3/catalog/categories/{id}       # Update a category
DELETE /v3/catalog/categories/{id}       # Delete a category
GET    /v3/catalog/categories/tree       # Get the full category tree
```

**Brands:**

```
GET    /v3/catalog/brands                # List brands
POST   /v3/catalog/brands                # Create a brand
PUT    /v3/catalog/brands/{id}           # Update a brand
DELETE /v3/catalog/brands/{id}           # Delete a brand
```

**Product filtering parameters** (GET /v3/catalog/products):

| Parameter | Type | Description |
|-----------|------|-------------|
| `name` | string | Filter by product name (partial match) |
| `sku` | string | Filter by SKU (exact match) |
| `price` | number | Filter by price |
| `brand_id` | integer | Filter by brand |
| `categories` | integer | Filter by category ID |
| `is_visible` | boolean | Filter by visibility |
| `date_modified` | date | Filter by modification date |
| `include` | string | Include sub-resources: `variants`, `images`, `custom_fields`, `bulk_pricing_rules`, `primary_image`, `modifiers`, `options`, `videos` |
| `sort` | string | Sort field: `id`, `name`, `sku`, `price`, `date_modified`, `date_last_imported`, `inventory_level`, `is_visible`, `total_sold` |

### Orders API

```
GET    /v3/orders                        # List orders
GET    /v3/orders/{id}                   # Get a single order
PUT    /v3/orders/{id}                   # Update an order (status, staff notes)
GET    /v3/orders/{id}/transactions      # Get payment transactions for an order
```

**Order statuses** (numeric IDs):

| ID | Status |
|----|--------|
| 0 | Incomplete |
| 1 | Pending |
| 2 | Shipped |
| 3 | Partially Shipped |
| 4 | Refunded |
| 5 | Cancelled |
| 6 | Declined |
| 7 | Awaiting Payment |
| 8 | Awaiting Pickup |
| 9 | Awaiting Shipment |
| 10 | Completed |
| 11 | Awaiting Fulfillment |
| 12 | Manual Verification Required |
| 13 | Disputed |
| 14 | Partially Refunded |

Note: Some order endpoints remain on V2. Check the BigCommerce API reference for the latest migration status.

**V2 Order Endpoints (still in use):**

```
GET    /v2/orders                        # List orders with full details
GET    /v2/orders/{id}                   # Get order with line items
POST   /v2/orders/{id}/shipments        # Create a shipment
GET    /v2/orders/{id}/products          # Get order line items
```

### Customers API

```
GET    /v3/customers                     # List customers
POST   /v3/customers                     # Create customers (batch)
PUT    /v3/customers                     # Update customers (batch)
DELETE /v3/customers                     # Delete customers (batch, via query params)
GET    /v3/customers/addresses           # List customer addresses
POST   /v3/customers/addresses           # Create addresses (batch)
PUT    /v3/customers/addresses           # Update addresses (batch)
```

The V3 Customers API uses batch operations -- send an array of customer objects to create or update multiple customers in a single request.

### Carts API

```
POST   /v3/carts                         # Create a cart
GET    /v3/carts/{id}                    # Get a cart
PUT    /v3/carts/{id}/items              # Add items to a cart
PUT    /v3/carts/{id}/items/{item_id}    # Update a cart item
DELETE /v3/carts/{id}/items/{item_id}    # Remove a cart item
DELETE /v3/carts/{id}                    # Delete a cart
POST   /v3/carts/{id}/redirect_urls     # Create checkout redirect URLs
```

Carts are used in headless storefronts to build a shopping cart via the API and then redirect the customer to the BigCommerce hosted checkout.

### Checkout API

```
GET    /v3/checkouts/{id}                # Get checkout details
PUT    /v3/checkouts/{id}/billing-address    # Set billing address
POST   /v3/checkouts/{id}/consignments       # Add shipping consignment
PUT    /v3/checkouts/{id}/consignments/{cid} # Update consignment
DELETE /v3/checkouts/{id}/consignments/{cid} # Delete consignment
POST   /v3/checkouts/{id}/coupons            # Apply a coupon
DELETE /v3/checkouts/{id}/coupons/{code}     # Remove a coupon
POST   /v3/checkouts/{id}/orders             # Create an order from checkout
```

### Pricing API

```
POST   /v3/pricing/products              # Get pricing for products (batch, supports customer group pricing)
```

The Pricing API returns the effective price for a set of products, accounting for sale prices, customer group pricing, bulk pricing rules, and currency. Use this in headless storefronts instead of calculating prices manually.

### Shipping API

```
GET    /v3/shipping/zones                # List shipping zones
GET    /v3/shipping/zones/{id}/methods   # List shipping methods for a zone
POST   /v3/shipping/carrier/connection   # Register a shipping carrier
```

### Store Information

```
GET    /v2/store                         # Get store metadata (name, domain, currency, timezone)
GET    /v2/time                          # Get current server time
```

## GraphQL Storefront API

The GraphQL Storefront API provides client-side access to catalog, customer, and cart data. It is designed for headless commerce frontends and runs in the browser context.

### Authentication

Create a Storefront API token via the REST Management API:

```
POST /v3/storefront/api-token
{
  "channel_id": 1,
  "expires_at": 1893456000,
  "allowed_cors_origins": ["https://your-headless-frontend.com"]
}
```

The response includes a `token` that the frontend sends as a `Authorization: Bearer {token}` header with GraphQL requests.

### Endpoint

```
POST https://{store_domain}/graphql
Authorization: Bearer {storefront_api_token}
Content-Type: application/json
```

### Common Queries

**Fetch products with variants:**

```graphql
query ProductsQuery {
  site {
    products(first: 10) {
      edges {
        node {
          entityId
          name
          sku
          path
          prices {
            price { value currencyCode }
            salePrice { value currencyCode }
          }
          images {
            edges {
              node { url(width: 500) altText }
            }
          }
          variants(first: 50) {
            edges {
              node {
                entityId
                sku
                prices { price { value currencyCode } }
                inventory { isInStock aggregated { availableToSell } }
                options {
                  edges {
                    node { displayName values { edges { node { label } } } }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
```

**Fetch category tree:**

```graphql
query CategoryTree {
  site {
    categoryTree {
      entityId
      name
      path
      children {
        entityId
        name
        path
      }
    }
  }
}
```

**Get cart:**

```graphql
query CartQuery {
  site {
    cart {
      entityId
      currencyCode
      amount { value currencyCode }
      lineItems {
        physicalItems {
          entityId
          name
          quantity
          listPrice { value currencyCode }
          extendedSalePrice { value currencyCode }
        }
      }
    }
  }
}
```

**Customer login (mutation):**

```graphql
mutation LoginCustomer($email: String!, $password: String!) {
  login(email: $email, password: $password) {
    result
    customer {
      entityId
      firstName
      lastName
      email
    }
  }
}
```

### GraphQL Limitations

- The Storefront API is read-heavy. Most mutations are limited to customer login/logout, cart operations, and wishlist management.
- Administrative operations (create products, update orders, manage customers) require the REST Management API.
- Query complexity limits apply. Deeply nested queries or queries requesting large result sets may be rejected.
- The API does not support subscriptions (real-time updates). Use webhooks via the REST API for event-driven updates.

## Pagination

### V3 Pagination

V3 endpoints use cursor-based pagination via `page` and `limit` query parameters, with pagination metadata in the response:

```json
{
  "data": [...],
  "meta": {
    "pagination": {
      "total": 250,
      "count": 50,
      "per_page": 50,
      "current_page": 1,
      "total_pages": 5,
      "links": {
        "next": "?page=2&limit=50",
        "current": "?page=1&limit=50"
      }
    }
  }
}
```

Default `limit` is 50. Maximum `limit` is 250 for most endpoints. Iterate through pages until `current_page` equals `total_pages`.

### V2 Pagination

V2 endpoints use `page` and `limit` query parameters without the structured metadata. Check the response count -- if fewer results than `limit` are returned, there are no more pages.

### GraphQL Pagination

The GraphQL API uses Relay-style cursor pagination:

```graphql
query {
  site {
    products(first: 10, after: "cursor_value") {
      pageInfo {
        hasNextPage
        endCursor
      }
      edges {
        cursor
        node { entityId name }
      }
    }
  }
}
```

Use `first` and `after` for forward pagination. Use `last` and `before` for backward pagination.

## Rate Limiting

BigCommerce enforces rate limits to protect API stability. Limits vary by plan tier:

| Plan | Requests per Second |
|------|-------------------|
| Standard | ~150 |
| Plus | ~150 |
| Pro | ~450 |
| Enterprise | ~450+ (negotiable) |

### Rate Limit Headers

Every API response includes rate limit headers:

| Header | Description |
|--------|-------------|
| `X-Rate-Limit-Requests-Left` | Remaining requests in the current window |
| `X-Rate-Limit-Time-Reset-Ms` | Milliseconds until the rate limit window resets |
| `X-Rate-Limit-Requests-Quota` | Total requests allowed in the window |
| `X-Rate-Limit-Time-Window-Ms` | Duration of the rate limit window in milliseconds |

### Handling 429 Responses

When rate limited (HTTP 429), the response includes:

```json
{
  "status": 429,
  "title": "Too Many Requests",
  "errors": {}
}
```

Read the `X-Rate-Limit-Time-Reset-Ms` header and wait that duration before retrying. Do not implement fixed-delay retries -- always use the reset header.

### Best Practices for Rate Limit Management

- **Track remaining requests.** Before each request, check `X-Rate-Limit-Requests-Left` from the previous response. If fewer than 10 requests remain, slow down.
- **Implement request queuing.** For bulk operations (product import, order export), queue requests and process them at a controlled rate rather than firing them in parallel.
- **Use batch endpoints.** The Customers V3 API supports batch create/update (up to 10 records per request). Use batch operations to reduce the total number of API calls.
- **Cache responses.** Cache product, category, and brand data with a configurable TTL. Avoid fetching the same data repeatedly.
- **Use webhooks instead of polling.** Register webhooks for resource changes instead of polling the API at intervals.

## Webhooks

Register webhooks via the REST API to receive real-time notifications when store data changes.

### Creating a Webhook

```
POST /v3/hooks
{
  "scope": "store/order/created",
  "destination": "https://your-app.com/webhooks/bigcommerce",
  "is_active": true,
  "headers": {
    "X-Webhook-Secret": "your-secret-value"
  }
}
```

### Managing Webhooks

```
GET    /v3/hooks                         # List all webhooks
GET    /v3/hooks/{id}                    # Get a webhook
PUT    /v3/hooks/{id}                    # Update a webhook (destination, active status)
DELETE /v3/hooks/{id}                    # Delete a webhook
```

### Webhook Event Payload

All webhook payloads follow the same structure:

```json
{
  "scope": "store/order/created",
  "store_id": "1234567",
  "data": {
    "type": "order",
    "id": 42
  },
  "hash": "abc123def456",
  "created_at": 1234567890,
  "producer": "stores/abc123"
}
```

The `data` field contains only the resource type and ID. Fetch the full resource from the corresponding REST API endpoint using the provided ID. This design keeps webhook payloads small and ensures the app always processes the latest data.

### Webhook Best Practices

- Return HTTP 200 immediately from the webhook endpoint. Process the payload asynchronously.
- Implement idempotent handlers. BigCommerce may deliver the same event multiple times.
- After receiving a webhook, fetch the full resource from the REST API before processing. The webhook payload does not contain the complete resource data.
- Monitor webhook health via the GET /v3/hooks endpoint. Check the `is_active` field -- BigCommerce deactivates webhooks after repeated delivery failures.
- Reactivate deactivated webhooks by sending a PUT request with `"is_active": true` after fixing the delivery issue.
- Register separate webhook endpoints per event type if the processing logic differs significantly, or use a single endpoint with scope-based routing.

## Channels API

The Channels API manages sales channels -- different storefronts or selling surfaces connected to a single BigCommerce store.

### Channel Types

| Type | Description |
|------|-------------|
| `storefront` | BigCommerce-hosted Stencil storefront |
| `marketplace` | External marketplace (Amazon, eBay, Walmart) |
| `marketing` | Social commerce (Facebook, Instagram, Google Shopping) |
| `pos` | Point-of-sale integration |
| `headless` | Custom headless frontend |

### Channel Endpoints

```
GET    /v3/channels                      # List channels
POST   /v3/channels                      # Create a channel
GET    /v3/channels/{id}                 # Get a channel
PUT    /v3/channels/{id}                 # Update a channel
GET    /v3/channels/{id}/site            # Get channel site (domain, URLs)
PUT    /v3/channels/{id}/site            # Update channel site
GET    /v3/channels/{id}/listings        # List channel product listings
```

Apps that inject scripts or widgets should scope content to the appropriate channel ID. Multi-channel merchants expect apps to work across all their active channels.

### Channel-Aware API Calls

Many V3 endpoints accept a `channel_id` query parameter or request body field to scope operations to a specific channel. For example, creating a cart for a headless channel:

```json
POST /v3/carts
{
  "channel_id": 456,
  "line_items": [
    { "product_id": 77, "quantity": 1 }
  ]
}
```

## Error Response Format

All V3 API errors follow a consistent JSON structure:

```json
{
  "status": 422,
  "title": "Unprocessable Entity",
  "type": "https://developer.bigcommerce.com/api-docs/getting-started/api-status-codes",
  "errors": {
    "name": "Product name is required.",
    "price": "Price must be a positive number."
  }
}
```

### Common HTTP Status Codes

| Status | Meaning | Action |
|--------|---------|--------|
| 200 | Success | Process the response |
| 201 | Created | Resource created successfully |
| 204 | No Content | Deletion succeeded |
| 400 | Bad Request | Fix the request body or parameters |
| 401 | Unauthorized | Check the access token |
| 403 | Forbidden | Token lacks the required scope |
| 404 | Not Found | Resource does not exist |
| 409 | Conflict | Resource already exists or version conflict |
| 422 | Unprocessable Entity | Validation failed -- check the `errors` object |
| 429 | Too Many Requests | Rate limited -- wait and retry |
| 500 | Internal Server Error | BigCommerce server error -- retry with backoff |

### Idempotency

BigCommerce REST API does not natively support idempotency keys. Implement client-side idempotency for critical operations:

- Before creating a resource, check if it already exists (by SKU, email, or external ID).
- Use unique external IDs or reference fields to prevent duplicate creation on retries.
- For order updates, check the current order status before applying changes to avoid race conditions.

## Metafields API

Metafields store custom key-value data on BigCommerce resources (products, categories, brands, customers, orders). Use metafields to extend the data model without modifying BigCommerce's core schema.

### Endpoints

```
GET    /v3/catalog/products/{id}/metafields          # List product metafields
POST   /v3/catalog/products/{id}/metafields          # Create a metafield
GET    /v3/catalog/products/{id}/metafields/{mid}    # Get a metafield
PUT    /v3/catalog/products/{id}/metafields/{mid}    # Update a metafield
DELETE /v3/catalog/products/{id}/metafields/{mid}    # Delete a metafield
```

Metafields also exist on categories, brands, customers, orders, and the store itself. Replace the resource path accordingly.

### Metafield Structure

```json
{
  "namespace": "my_app",
  "key": "custom_field",
  "value": "field_value",
  "permission_set": "app_only",
  "description": "Custom data stored by my app"
}
```

**Permission sets** control visibility:

| Permission Set | Visibility |
|----------------|-----------|
| `app_only` | Only the app that created the metafield can read/write it |
| `read` | Other apps and the storefront can read it |
| `write` | Other apps can read and write it |
| `read_and_sf_access` | Readable by the storefront (GraphQL Storefront API) |

Use `app_only` for internal app data. Use `read_and_sf_access` for data that must appear on the storefront (e.g., custom product attributes displayed on the product page).
