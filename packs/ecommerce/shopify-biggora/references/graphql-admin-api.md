# Shopify GraphQL Admin API

## Overview and Versioning

The GraphQL Admin API is the primary interface for reading and writing Shopify store data. It provides access to products, orders, customers, collections, inventory, fulfillments, metafields, and nearly every other Shopify resource.

### API Versioning

Shopify releases a new API version every quarter (January, April, July, October). The version format is `YYYY-MM` (e.g., `2025-01`, `2025-04`). Each version is supported for 12 months after release.

- **Stable versions** -- Named by quarter (e.g., `2025-01`). Use these in production.
- **Release candidate** -- The upcoming quarterly release, available for testing.
- **Unstable** -- The latest development version. Not recommended for production. Breaking changes may occur.

Set the API version in the Shopify client configuration:

```typescript
const shopify = shopifyApp({
  apiVersion: "2025-01",
  // ...other config
});
```

### Endpoint

All GraphQL Admin API requests go to:

```
POST https://{shop}.myshopify.com/admin/api/{version}/graphql.json
```

Headers:
```
Content-Type: application/json
X-Shopify-Access-Token: {access_token}
```

In a Remix app, the `admin.graphql()` client handles the endpoint, headers, and authentication automatically.

## Key Queries

### Products

```graphql
# List products with variants
query getProducts($first: Int!, $after: String) {
  products(first: $first, after: $after) {
    edges {
      cursor
      node {
        id
        title
        handle
        status
        productType
        vendor
        tags
        createdAt
        updatedAt
        variants(first: 10) {
          edges {
            node {
              id
              title
              sku
              price
              inventoryQuantity
              selectedOptions {
                name
                value
              }
            }
          }
        }
        images(first: 5) {
          edges {
            node {
              id
              url
              altText
              width
              height
            }
          }
        }
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

### Orders

```graphql
# List orders with line items and fulfillment status
query getOrders($first: Int!, $query: String) {
  orders(first: $first, query: $query) {
    edges {
      node {
        id
        name
        email
        createdAt
        displayFinancialStatus
        displayFulfillmentStatus
        totalPriceSet {
          shopMoney {
            amount
            currencyCode
          }
        }
        lineItems(first: 50) {
          edges {
            node {
              title
              quantity
              variant {
                id
                sku
              }
              originalUnitPriceSet {
                shopMoney {
                  amount
                  currencyCode
                }
              }
            }
          }
        }
        shippingAddress {
          address1
          city
          province
          country
          zip
        }
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

### Customers

```graphql
query getCustomers($first: Int!, $query: String) {
  customers(first: $first, query: $query) {
    edges {
      node {
        id
        firstName
        lastName
        email
        phone
        numberOfOrders
        amountSpent {
          amount
          currencyCode
        }
        addresses(first: 5) {
          address1
          city
          province
          country
          zip
        }
        tags
        metafields(first: 10) {
          edges {
            node {
              namespace
              key
              value
              type
            }
          }
        }
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

### Collections

```graphql
query getCollections($first: Int!) {
  collections(first: $first) {
    edges {
      node {
        id
        title
        handle
        productsCount {
          count
        }
        ruleSet {
          appliedDisjunctively
          rules {
            column
            relation
            condition
          }
        }
      }
    }
  }
}
```

### Inventory

```graphql
query getInventoryLevels($locationId: ID!) {
  location(id: $locationId) {
    name
    inventoryLevels(first: 50) {
      edges {
        node {
          id
          quantities(names: ["available", "committed", "on_hand"]) {
            name
            quantity
          }
          item {
            id
            sku
            variant {
              title
              product {
                title
              }
            }
          }
        }
      }
    }
  }
}
```

## Key Mutations

### Create Product

```graphql
mutation createProduct($input: ProductInput!, $media: [CreateMediaInput!]) {
  productCreate(input: $input, media: $media) {
    product {
      id
      title
      handle
      variants(first: 10) {
        edges {
          node {
            id
            title
            price
          }
        }
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "input": {
    "title": "Premium T-Shirt",
    "bodyHtml": "<p>High-quality cotton t-shirt</p>",
    "vendor": "My Brand",
    "productType": "Shirts",
    "tags": ["clothing", "summer"],
    "variants": [
      { "title": "Small", "price": "29.99", "sku": "TSHIRT-S", "inventoryQuantities": [{ "locationId": "gid://shopify/Location/123", "availableQuantity": 100 }] },
      { "title": "Medium", "price": "29.99", "sku": "TSHIRT-M", "inventoryQuantities": [{ "locationId": "gid://shopify/Location/123", "availableQuantity": 150 }] },
      { "title": "Large", "price": "29.99", "sku": "TSHIRT-L", "inventoryQuantities": [{ "locationId": "gid://shopify/Location/123", "availableQuantity": 75 }] }
    ],
    "options": ["Size"]
  }
}
```

### Update Product

```graphql
mutation updateProduct($input: ProductInput!) {
  productUpdate(input: $input) {
    product {
      id
      title
      updatedAt
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "input": {
    "id": "gid://shopify/Product/123456789",
    "title": "Updated Premium T-Shirt",
    "tags": ["clothing", "summer", "sale"]
  }
}
```

### Fulfill Order

```graphql
mutation fulfillOrder($fulfillment: FulfillmentV2Input!) {
  fulfillmentCreateV2(fulfillment: $fulfillment) {
    fulfillment {
      id
      status
      trackingInfo {
        company
        number
        url
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "fulfillment": {
    "lineItemsByFulfillmentOrder": [
      {
        "fulfillmentOrderId": "gid://shopify/FulfillmentOrder/123",
        "fulfillmentOrderLineItems": [
          { "id": "gid://shopify/FulfillmentOrderLineItem/456", "quantity": 1 }
        ]
      }
    ],
    "trackingInfo": {
      "company": "UPS",
      "number": "1Z999AA10123456784",
      "url": "https://www.ups.com/track?tracknum=1Z999AA10123456784"
    },
    "notifyCustomer": true
  }
}
```

### Manage Inventory

```graphql
mutation adjustInventory($input: InventoryAdjustQuantitiesInput!) {
  inventoryAdjustQuantities(input: $input) {
    inventoryAdjustmentGroup {
      reason
      changes {
        name
        delta
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "input": {
    "reason": "correction",
    "name": "available",
    "changes": [
      {
        "delta": -5,
        "inventoryItemId": "gid://shopify/InventoryItem/123",
        "locationId": "gid://shopify/Location/456"
      }
    ]
  }
}
```

## Pagination

The Admin API uses cursor-based pagination following the Relay connection specification.

### Forward Pagination

```graphql
query {
  products(first: 50, after: "eyJsYXN0X2lkIjo1fQ==") {
    edges {
      cursor
      node { id title }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

### Backward Pagination

```graphql
query {
  products(last: 50, before: "eyJsYXN0X2lkIjoxMDB9") {
    edges {
      cursor
      node { id title }
    }
    pageInfo {
      hasPreviousPage
      startCursor
    }
  }
}
```

### Iterating All Pages

```typescript
async function fetchAllProducts(admin: AdminApiClient) {
  const products: any[] = [];
  let hasNextPage = true;
  let cursor: string | null = null;

  while (hasNextPage) {
    const response = await admin.graphql(`
      query ($first: Int!, $after: String) {
        products(first: 250, after: $after) {
          edges {
            cursor
            node { id title status }
          }
          pageInfo {
            hasNextPage
            endCursor
          }
        }
      }
    `, {
      variables: { first: 250, after: cursor },
    });

    const { data } = await response.json();
    products.push(...data.products.edges.map((e: any) => e.node));
    hasNextPage = data.products.pageInfo.hasNextPage;
    cursor = data.products.pageInfo.endCursor;
  }

  return products;
}
```

Maximum page size is 250 items per request.

## Bulk Operations

For large datasets (thousands or millions of records), use bulk operations instead of paginated queries. Bulk operations run asynchronously and produce a JSONL file for download.

### Creating a Bulk Query

```graphql
mutation {
  bulkOperationRunQuery(
    query: """
      {
        products {
          edges {
            node {
              id
              title
              handle
              variants {
                edges {
                  node {
                    id
                    sku
                    price
                    inventoryQuantity
                  }
                }
              }
            }
          }
        }
      }
    """
  ) {
    bulkOperation {
      id
      status
    }
    userErrors {
      field
      message
    }
  }
}
```

### Polling for Completion

```graphql
query {
  currentBulkOperation {
    id
    status
    errorCode
    objectCount
    fileSize
    url
    createdAt
    completedAt
  }
}
```

Status values: `CREATED`, `RUNNING`, `COMPLETED`, `FAILED`, `CANCELED`.

### Processing Results

The result file contains one JSON object per line (JSONL format). Parent-child relationships are expressed via `__parentId`:

```jsonl
{"id":"gid://shopify/Product/1","title":"T-Shirt"}
{"id":"gid://shopify/ProductVariant/10","sku":"TS-S","price":"29.99","__parentId":"gid://shopify/Product/1"}
{"id":"gid://shopify/ProductVariant/11","sku":"TS-M","price":"29.99","__parentId":"gid://shopify/Product/1"}
```

### Webhooks for Bulk Operations

Subscribe to `bulk_operations/finish` to receive a webhook when the operation completes instead of polling:

```typescript
// shopify.app.toml
[webhooks]
  [[webhooks.subscriptions]]
  topics = ["bulk_operations/finish"]
  uri = "/webhooks"
```

## Rate Limiting

The GraphQL Admin API uses calculated query cost for rate limiting, not a simple request count.

### How It Works

Each query has a calculated cost based on the fields requested and the number of objects returned. The response includes throttle status:

```json
{
  "extensions": {
    "cost": {
      "requestedQueryCost": 152,
      "actualQueryCost": 52,
      "throttleStatus": {
        "maximumAvailable": 2000,
        "currentlyAvailable": 1948,
        "restoreRate": 100
      }
    }
  }
}
```

- **maximumAvailable** -- The bucket size (2000 points for most plans, higher for Shopify Plus)
- **currentlyAvailable** -- Remaining points
- **restoreRate** -- Points restored per second (100/s)

### Cost Calculation Rules

- Querying a single object: 1 point
- Querying a connection: `requested_fields * first/last` points
- Nested connections multiply: `outer_first * inner_first * requested_fields`

### Handling Throttling

When the bucket is empty, the API returns a `THROTTLED` error:

```json
{
  "errors": [
    {
      "message": "Throttled",
      "extensions": {
        "code": "THROTTLED"
      }
    }
  ]
}
```

Implement exponential backoff:

```typescript
async function graphqlWithRetry(admin: AdminApiClient, query: string, variables?: any, maxRetries = 3) {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    const response = await admin.graphql(query, { variables });
    const result = await response.json();

    if (result.errors?.some((e: any) => e.extensions?.code === "THROTTLED")) {
      const waitMs = Math.pow(2, attempt) * 1000;
      await new Promise(resolve => setTimeout(resolve, waitMs));
      continue;
    }

    return result;
  }
  throw new Error("Max retries exceeded due to throttling");
}
```

## Metafields and Metaobjects

### Metafields

Metafields store custom data on Shopify resources (products, orders, customers, collections, shops). Define metafield definitions to enforce types and validation.

#### Creating a Metafield Definition

```graphql
mutation createMetafieldDefinition($definition: MetafieldDefinitionInput!) {
  metafieldDefinitionCreate(definition: $definition) {
    createdDefinition {
      id
      name
      namespace
      key
      type {
        name
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "definition": {
    "name": "Warranty Period",
    "namespace": "custom",
    "key": "warranty_months",
    "type": "number_integer",
    "ownerType": "PRODUCT",
    "description": "Product warranty duration in months",
    "validations": [
      { "name": "min", "value": "0" },
      { "name": "max", "value": "120" }
    ]
  }
}
```

#### Setting Metafield Values

```graphql
mutation setMetafield($metafields: [MetafieldsSetInput!]!) {
  metafieldsSet(metafields: $metafields) {
    metafields {
      id
      namespace
      key
      value
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "metafields": [
    {
      "ownerId": "gid://shopify/Product/123",
      "namespace": "custom",
      "key": "warranty_months",
      "value": "24",
      "type": "number_integer"
    }
  ]
}
```

### Metaobjects

Metaobjects are custom content types with defined schemas. Use them for structured data that does not fit standard Shopify resources (FAQ entries, team members, size guides, testimonials).

#### Creating a Metaobject Definition

```graphql
mutation createMetaobjectDefinition($definition: MetaobjectDefinitionCreateInput!) {
  metaobjectDefinitionCreate(definition: $definition) {
    metaobjectDefinition {
      id
      type
      fieldDefinitions {
        name
        key
        type { name }
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "definition": {
    "type": "$app:faq_entry",
    "name": "FAQ Entry",
    "fieldDefinitions": [
      { "name": "Question", "key": "question", "type": "single_line_text_field" },
      { "name": "Answer", "key": "answer", "type": "multi_line_text_field" },
      { "name": "Category", "key": "category", "type": "single_line_text_field" },
      { "name": "Order", "key": "sort_order", "type": "number_integer" }
    ],
    "access": {
      "storefront": "PUBLIC_READ"
    }
  }
}
```

## REST Admin API

The REST Admin API is the older HTTP-based API. While GraphQL is preferred, REST remains useful for:

- Simple CRUD operations on single resources
- Resources not yet available in GraphQL
- Integrations that require REST (some third-party middleware)
- Script tag management (legacy)

### Key REST Endpoints

| Resource | Endpoint | Methods |
|----------|----------|---------|
| Products | `/admin/api/{version}/products.json` | GET, POST |
| Single Product | `/admin/api/{version}/products/{id}.json` | GET, PUT, DELETE |
| Orders | `/admin/api/{version}/orders.json` | GET, POST |
| Customers | `/admin/api/{version}/customers.json` | GET, POST |
| Inventory Levels | `/admin/api/{version}/inventory_levels.json` | GET, POST |
| Locations | `/admin/api/{version}/locations.json` | GET |
| Webhooks | `/admin/api/{version}/webhooks.json` | GET, POST |

### REST Rate Limiting

REST uses a bucket-based rate limit:
- **Standard plans** -- 2 requests/second, bucket of 40
- **Shopify Plus** -- 4 requests/second, bucket of 80

Check the `X-Shopify-Shop-Api-Call-Limit` header:
```
X-Shopify-Shop-Api-Call-Limit: 32/40
```

### REST Pagination

REST uses cursor-based pagination via Link headers:

```
Link: <https://{shop}.myshopify.com/admin/api/2025-01/products.json?page_info=abc123&limit=50>; rel="next"
```

Extract the `page_info` parameter and pass it as a query parameter in the next request. The `page` query parameter is deprecated.

### When to Use REST vs GraphQL

| Scenario | Recommended API |
|----------|----------------|
| Fetching multiple related resources | GraphQL (single query) |
| Creating a product with variants and images | GraphQL (single mutation) |
| Simple webhook CRUD | REST (simpler for basic operations) |
| Bulk data export | GraphQL (bulk operations) |
| Real-time inventory updates | GraphQL (inventory mutations) |
| Legacy script tags | REST (not in GraphQL) |
| Accessing newest features | GraphQL (new features land here first) |
