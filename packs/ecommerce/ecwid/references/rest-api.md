# Ecwid REST API

## Overview

The Ecwid REST API provides server-side access to all store data and operations. The API follows RESTful conventions with JSON request and response bodies. All endpoints use the base URL `https://app.ecwid.com/api/v3/{storeId}/` where `{storeId}` is the numeric store identifier.

Authentication uses OAuth 2.0 bearer tokens. Every request must include the access token in the `Authorization` header or as a `token` query parameter.

## Authentication

### OAuth 2.0 Flow

Apps authenticate through a standard OAuth 2.0 authorization code flow:

1. **Authorization Request** -- Redirect the merchant to the Ecwid authorization page:

```
https://my.ecwid.com/api/oauth/authorize?client_id={client_id}&redirect_uri={redirect_uri}&response_type=code&scope={scopes}
```

2. **Authorization Grant** -- After the merchant approves, Ecwid redirects to the `redirect_uri` with an authorization `code` parameter.

3. **Token Exchange** -- Exchange the authorization code for an access token:

```bash
curl -X POST https://my.ecwid.com/api/oauth/token \
  -d "client_id={client_id}" \
  -d "client_secret={client_secret}" \
  -d "code={authorization_code}" \
  -d "redirect_uri={redirect_uri}" \
  -d "grant_type=authorization_code"
```

4. **Response** -- Ecwid returns a JSON object with the access token and store ID:

```json
{
  "access_token": "secret_abc123def456",
  "token_type": "Bearer",
  "scope": "read_store_profile update_orders read_orders create_catalog",
  "store_id": 12345
}
```

### Access Tokens

- Access tokens do not expire. They remain valid until the merchant uninstalls the app or revokes access.
- Store the access token securely on the server. Never expose it in client-side code.
- Each token is scoped to a single store and limited to the permissions requested during authorization.

### API Scopes

Request only the scopes the app needs:

| Scope | Description |
|-------|-------------|
| `read_store_profile` | Read store settings and company info |
| `update_store_profile` | Modify store settings |
| `read_catalog` | Read products, categories, product types |
| `create_catalog` | Create products and categories |
| `update_catalog` | Modify existing products and categories |
| `read_orders` | Read orders and sales statistics |
| `update_orders` | Modify order status, shipping, tracking |
| `create_orders` | Create orders programmatically |
| `read_customers` | Read customer accounts and addresses |
| `update_customers` | Modify customer data |
| `create_customers` | Create customer accounts |
| `read_discount_coupons` | Read discount coupons |
| `create_discount_coupons` | Create discount coupons |
| `update_discount_coupons` | Modify discount coupons |
| `customize_storefront` | Access storefront customization APIs |

### Using the Token

Include the token in the `Authorization` header:

```bash
curl -H "Authorization: Bearer secret_abc123def456" \
  https://app.ecwid.com/api/v3/12345/products
```

Alternatively, pass it as a query parameter (less secure, avoid in production):

```
https://app.ecwid.com/api/v3/12345/products?token=secret_abc123def456
```

## Products API

### List Products

```
GET /api/v3/{storeId}/products
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `keyword` | String | Search by product name, SKU, or description |
| `priceFrom` | Number | Minimum price filter |
| `priceTo` | Number | Maximum price filter |
| `category` | Number | Filter by category ID |
| `enabled` | Boolean | Filter by enabled/disabled status |
| `inStock` | Boolean | Filter by availability |
| `createdFrom` | String | ISO 8601 date, products created after this date |
| `createdTo` | String | ISO 8601 date, products created before this date |
| `updatedFrom` | String | ISO 8601 date, products updated after this date |
| `updatedTo` | String | ISO 8601 date, products updated before this date |
| `sku` | String | Exact SKU match |
| `productId` | Number | Specific product ID |
| `sortBy` | String | Sort field: `RELEVANCE`, `ADDED_TIME_DESC`, `ADDED_TIME_ASC`, `NAME_ASC`, `NAME_DESC`, `PRICE_ASC`, `PRICE_DESC` |
| `offset` | Number | Pagination offset (default: 0) |
| `limit` | Number | Items per page (default: 100, max: 100) |

**Response:**

```json
{
  "total": 150,
  "count": 100,
  "offset": 0,
  "limit": 100,
  "items": [
    {
      "id": 12345,
      "sku": "SKU-001",
      "name": "Product Name",
      "price": 29.99,
      "compareToPrice": 39.99,
      "weight": 0.5,
      "enabled": true,
      "quantity": 50,
      "unlimited": false,
      "inStock": true,
      "description": "<p>Product description HTML</p>",
      "categoryIds": [67890],
      "defaultCategoryId": 67890,
      "imageUrl": "https://...",
      "thumbnailUrl": "https://...",
      "options": [
        {
          "name": "Size",
          "type": "SELECT",
          "choices": [
            { "text": "Small", "priceModifier": 0, "priceModifierType": "ABSOLUTE" },
            { "text": "Large", "priceModifier": 5.00, "priceModifierType": "ABSOLUTE" }
          ],
          "required": true
        }
      ],
      "created": "2024-01-15T10:30:00Z",
      "updated": "2024-06-20T14:22:00Z"
    }
  ]
}
```

### Get Product

```
GET /api/v3/{storeId}/products/{productId}
```

Returns a single product object with full details including all images, options, variations, and custom attributes.

### Create Product

```
POST /api/v3/{storeId}/products
Content-Type: application/json

{
  "name": "New Product",
  "sku": "NEW-001",
  "price": 49.99,
  "compareToPrice": 59.99,
  "weight": 1.2,
  "description": "<p>Product description</p>",
  "categoryIds": [67890],
  "enabled": true,
  "quantity": 100,
  "options": [
    {
      "name": "Color",
      "type": "SELECT",
      "choices": [
        { "text": "Red", "priceModifier": 0, "priceModifierType": "ABSOLUTE" },
        { "text": "Blue", "priceModifier": 0, "priceModifierType": "ABSOLUTE" }
      ],
      "required": true
    }
  ]
}
```

**Response:**

```json
{
  "id": 12346
}
```

### Update Product

```
PUT /api/v3/{storeId}/products/{productId}
Content-Type: application/json

{
  "price": 54.99,
  "quantity": 75,
  "enabled": true
}
```

Only include the fields to update. Omitted fields remain unchanged.

### Delete Product

```
DELETE /api/v3/{storeId}/products/{productId}
```

Returns `200 OK` with `{"deleteCount": 1}` on success.

### Product Images

Upload a product image:

```
POST /api/v3/{storeId}/products/{productId}/image
Content-Type: image/jpeg

[binary image data]
```

Upload gallery images:

```
POST /api/v3/{storeId}/products/{productId}/gallery
Content-Type: image/jpeg

[binary image data]
```

Delete a gallery image:

```
DELETE /api/v3/{storeId}/products/{productId}/gallery/{imageId}
```

### Product Variations (Combinations)

List product variations:

```
GET /api/v3/{storeId}/products/{productId}/combinations
```

Create a variation:

```
POST /api/v3/{storeId}/products/{productId}/combinations
Content-Type: application/json

{
  "options": [
    { "name": "Size", "value": "Large" },
    { "name": "Color", "value": "Red" }
  ],
  "sku": "PROD-LG-RED",
  "price": 54.99,
  "quantity": 25,
  "weight": 1.3
}
```

## Orders API

### List Orders

```
GET /api/v3/{storeId}/orders
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `paymentStatus` | String | `AWAITING_PAYMENT`, `PAID`, `CANCELLED`, `REFUNDED`, `PARTIALLY_REFUNDED`, `INCOMPLETE` |
| `fulfillmentStatus` | String | `AWAITING_PROCESSING`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `WILL_NOT_DELIVER`, `RETURNED`, `READY_FOR_PICKUP` |
| `createdFrom` | String | ISO 8601 date, orders created after this date |
| `createdTo` | String | ISO 8601 date, orders created before this date |
| `updatedFrom` | String | ISO 8601 date, orders updated after this date |
| `updatedTo` | String | ISO 8601 date, orders updated before this date |
| `customerId` | Number | Filter by customer ID |
| `totalFrom` | Number | Minimum order total |
| `totalTo` | Number | Maximum order total |
| `email` | String | Customer email address |
| `offset` | Number | Pagination offset |
| `limit` | Number | Items per page (max 100) |

**Response:**

```json
{
  "total": 500,
  "count": 100,
  "offset": 0,
  "limit": 100,
  "items": [
    {
      "orderNumber": 1001,
      "vendorOrderNumber": "ORD-1001",
      "total": 89.97,
      "subtotal": 79.98,
      "tax": 6.40,
      "shipping": 9.99,
      "paymentStatus": "PAID",
      "fulfillmentStatus": "AWAITING_PROCESSING",
      "paymentMethod": "Credit Card",
      "shippingOption": {
        "shippingMethodName": "Standard Shipping",
        "shippingRate": 9.99
      },
      "items": [
        {
          "productId": 12345,
          "name": "Product Name",
          "quantity": 2,
          "price": 29.99,
          "sku": "SKU-001",
          "selectedOptions": [
            { "name": "Size", "value": "Large" }
          ]
        }
      ],
      "billingPerson": {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+1234567890",
        "street": "123 Main St",
        "city": "New York",
        "stateOrProvinceCode": "NY",
        "postalCode": "10001",
        "countryCode": "US"
      },
      "shippingPerson": {
        "name": "John Doe",
        "street": "123 Main St",
        "city": "New York",
        "stateOrProvinceCode": "NY",
        "postalCode": "10001",
        "countryCode": "US"
      },
      "createDate": "2024-06-15T14:30:00Z",
      "updateDate": "2024-06-15T15:00:00Z"
    }
  ]
}
```

### Get Order

```
GET /api/v3/{storeId}/orders/{orderNumber}
```

### Update Order

```
PUT /api/v3/{storeId}/orders/{orderNumber}
Content-Type: application/json

{
  "fulfillmentStatus": "SHIPPED",
  "trackingNumber": "1Z999AA10123456784",
  "pickupTime": "2024-06-20T10:00:00Z"
}
```

### Delete Order

```
DELETE /api/v3/{storeId}/orders/{orderNumber}
```

## Customers API

### List Customers

```
GET /api/v3/{storeId}/customers
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `keyword` | String | Search by name, email, or phone |
| `email` | String | Exact email match |
| `name` | String | Search by customer name |
| `minOrderCount` | Number | Minimum number of orders |
| `maxOrderCount` | Number | Maximum number of orders |
| `createdFrom` | String | ISO 8601 date |
| `createdTo` | String | ISO 8601 date |
| `offset` | Number | Pagination offset |
| `limit` | Number | Items per page (max 100) |

### Create Customer

```
POST /api/v3/{storeId}/customers
Content-Type: application/json

{
  "email": "jane@example.com",
  "password": "securepassword",
  "billingPerson": {
    "name": "Jane Smith",
    "street": "456 Oak Ave",
    "city": "Chicago",
    "stateOrProvinceCode": "IL",
    "postalCode": "60601",
    "countryCode": "US",
    "phone": "+1987654321"
  }
}
```

### Update Customer

```
PUT /api/v3/{storeId}/customers/{customerId}
Content-Type: application/json

{
  "billingPerson": {
    "phone": "+1555000000"
  }
}
```

## Categories API

### List Categories

```
GET /api/v3/{storeId}/categories
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `parent` | Number | Parent category ID (use 0 for root categories) |
| `hidden_categories` | Boolean | Include hidden categories |
| `productIds` | Boolean | Include product IDs in each category |
| `offset` | Number | Pagination offset |
| `limit` | Number | Items per page (max 100) |

### Create Category

```
POST /api/v3/{storeId}/categories
Content-Type: application/json

{
  "name": "Summer Collection",
  "description": "<p>Our latest summer products</p>",
  "parentId": 0,
  "enabled": true,
  "orderBy": 10
}
```

### Update Category

```
PUT /api/v3/{storeId}/categories/{categoryId}
Content-Type: application/json

{
  "name": "Summer 2024 Collection",
  "enabled": true
}
```

### Delete Category

```
DELETE /api/v3/{storeId}/categories/{categoryId}
```

## Discount Coupons API

### List Coupons

```
GET /api/v3/{storeId}/discount_coupons
```

**Query parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `code` | String | Exact coupon code match |
| `discount_type` | String | `ABS`, `PERCENT`, `SHIPPING`, `ABS_AND_SHIPPING`, `PERCENT_AND_SHIPPING` |
| `availability` | String | `ACTIVE`, `PAUSED`, `EXPIRED`, `USEDUP` |
| `offset` | Number | Pagination offset |
| `limit` | Number | Items per page (max 100) |

### Create Coupon

```
POST /api/v3/{storeId}/discount_coupons
Content-Type: application/json

{
  "name": "Summer Sale",
  "code": "SUMMER20",
  "discountType": "PERCENT",
  "discount": 20,
  "status": "ACTIVE",
  "launchDate": "2024-06-01T00:00:00Z",
  "expirationDate": "2024-08-31T23:59:59Z",
  "totalLimit": 1000,
  "usesLimit": "UNLIMITED",
  "orderCount": 0,
  "repeatCustomerOnly": false,
  "applicationLimit": "UNLIMITED",
  "catalogLimit": {
    "products": [12345, 12346],
    "categories": [67890]
  }
}
```

**Discount types:**

| Type | Description |
|------|-------------|
| `ABS` | Absolute discount (e.g., $10 off) |
| `PERCENT` | Percentage discount (e.g., 20% off) |
| `SHIPPING` | Free shipping |
| `ABS_AND_SHIPPING` | Absolute discount plus free shipping |
| `PERCENT_AND_SHIPPING` | Percentage discount plus free shipping |

### Update Coupon

```
PUT /api/v3/{storeId}/discount_coupons/{couponCode}
Content-Type: application/json

{
  "status": "PAUSED"
}
```

### Delete Coupon

```
DELETE /api/v3/{storeId}/discount_coupons/{couponCode}
```

## Application Storage API

Apps can store per-store configuration data using the application storage API:

### Set Public Config

```
PUT /api/v3/{storeId}/storage/{appNamespace}
Content-Type: application/json

{
  "value": "{\"displayBadge\":true,\"badgeColor\":\"#e74c3c\"}"
}
```

Public config is readable from the storefront JavaScript SDK via `Ecwid.getAppPublicConfig()`.

### Get Public Config

```
GET /api/v3/{storeId}/storage/{appNamespace}
```

## Webhooks

### Registering Webhooks

Register a webhook URL to receive event notifications:

```
POST /api/v3/{storeId}/webhooks
Content-Type: application/json
Authorization: Bearer {token}

{
  "eventType": "order.created",
  "url": "https://myapp.example.com/webhooks/ecwid"
}
```

### Event Types

| Event | Description |
|-------|-------------|
| `order.created` | New order placed |
| `order.updated` | Order modified (status change, tracking added) |
| `order.deleted` | Order deleted |
| `product.created` | New product added |
| `product.updated` | Product modified |
| `product.deleted` | Product removed |
| `category.created` | New category added |
| `category.updated` | Category modified |
| `category.deleted` | Category removed |
| `profile.updated` | Store settings changed |
| `application.installed` | App installed by merchant |
| `application.uninstalled` | App removed by merchant |
| `application.subscriptionStatusChanged` | App subscription status changed |

### Webhook Payload

Webhooks send a POST request with minimal data -- only the event type and entity ID:

```json
{
  "eventId": "abc123",
  "eventType": "order.created",
  "eventCreated": 1718462400,
  "storeId": 12345,
  "entityId": 1001
}
```

The app must call the REST API to fetch full entity details. This design keeps webhook payloads small and ensures the app always reads the latest data.

### Webhook Security

Verify webhook authenticity by checking the `X-Ecwid-Webhook-Signature` header. Compute the HMAC-SHA256 of the request body using the app's client secret and compare it to the signature value.

## Rate Limiting

The Ecwid REST API enforces rate limits per access token:

- **Standard limit**: 500 requests per minute per access token.
- **Burst allowance**: Short bursts above the limit are tolerated; sustained overuse triggers HTTP 429 responses.
- **Response headers**: Check `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` headers to monitor usage.

When rate-limited, implement exponential backoff:

1. Wait 1 second after the first 429 response.
2. Double the wait time on each subsequent 429 (2s, 4s, 8s...).
3. Cap at 60 seconds.
4. Add random jitter (0-500ms) to prevent thundering herd.

## Pagination

All list endpoints use offset-based pagination:

- `offset` -- Number of items to skip (default: 0).
- `limit` -- Number of items to return (default: 100, max: 100).
- `total` -- Total number of matching items (returned in the response).
- `count` -- Number of items in the current page.

Iterate through all items:

```python
offset = 0
limit = 100
all_products = []

while True:
    response = requests.get(
        f"https://app.ecwid.com/api/v3/{store_id}/products",
        params={"offset": offset, "limit": limit},
        headers={"Authorization": f"Bearer {token}"}
    )
    data = response.json()
    all_products.extend(data["items"])

    if offset + data["count"] >= data["total"]:
        break
    offset += limit
```

## Batch Operations

Some endpoints support batch operations to reduce API calls:

### Batch Product Update

Update multiple products in a single request:

```
PUT /api/v3/{storeId}/products
Content-Type: application/json

[
  { "id": 12345, "price": 29.99, "quantity": 50 },
  { "id": 12346, "price": 39.99, "quantity": 25 },
  { "id": 12347, "enabled": false }
]
```

### Batch Delete

Delete multiple products:

```
DELETE /api/v3/{storeId}/products?productId=12345,12346,12347
```

## Error Handling

The API returns standard HTTP status codes:

| Code | Description |
|------|-------------|
| `200` | Success |
| `400` | Bad request (invalid parameters) |
| `401` | Unauthorized (invalid or missing token) |
| `403` | Forbidden (insufficient scope) |
| `404` | Resource not found |
| `409` | Conflict (e.g., duplicate SKU) |
| `415` | Unsupported media type |
| `429` | Rate limit exceeded |
| `500` | Internal server error |

Error responses include a JSON body with details:

```json
{
  "errorMessage": "Product with SKU 'SKU-001' already exists",
  "errorCode": "PRODUCT_SKU_ALREADY_EXISTS"
}
```

Always check the response status code and handle errors gracefully. Log error responses for debugging and surface user-friendly messages when appropriate.
