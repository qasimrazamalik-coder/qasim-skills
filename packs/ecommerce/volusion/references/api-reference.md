# Volusion REST API Reference

## Overview

The Volusion REST API v1 provides programmatic access to core eCommerce data: Products, Orders, Customers, and Categories. The API follows RESTful conventions with support for XML and JSON response formats. All requests require API key authentication.

The API base URL follows the pattern:

```
https://{store-url}/net/WebService.aspx?Login={email}&EncryptedPassword={api_key}&EDI_Name={endpoint}
```

Alternatively, for the newer REST-style endpoints:

```
https://api.volusion.com/v1/{resource}
```

## Authentication

### API Key Generation

1. Log in to the Volusion admin panel.
2. Navigate to Inventory > Import/Export > Volusion API.
3. Generate or retrieve the encrypted API password.
4. Use the admin email and encrypted password in every API request.

### Request Authentication

Include credentials as query parameters or in the request headers:

```
GET /net/WebService.aspx?Login=admin@store.com&EncryptedPassword=XXXX&EDI_Name=Generic\Products HTTP/1.1
Host: store.volusion.com
```

For the REST API v1 endpoints, pass the API key as a header:

```
GET /v1/products HTTP/1.1
Host: api.volusion.com
Authorization: Bearer {api_key}
```

Security considerations:

- Store the API key in environment variables, never in source code.
- Rotate API keys periodically through the Volusion admin.
- Restrict API access by IP address when the platform supports it.
- Never expose the API key in client-side code or browser requests.

## Products API

### List Products

```
GET /v1/products
GET /v1/products?pageNumber=1&pageSize=50
```

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| pageNumber | integer | Page number for pagination (1-based) |
| pageSize | integer | Number of results per page (max 100) |
| productCode | string | Filter by product code (SKU) |
| categoryId | integer | Filter by category ID |
| isEnabled | boolean | Filter by active/inactive status |
| lastModified | datetime | Filter products modified after this date (ISO 8601) |

Response (JSON):

```json
{
  "data": [
    {
      "productId": 12345,
      "productCode": "SKU-001",
      "productName": "Example Product",
      "productPrice": 29.99,
      "salePrice": null,
      "listPrice": 34.99,
      "productWeight": 1.5,
      "stockStatus": "In Stock",
      "qtyOnHand": 150,
      "isEnabled": true,
      "categoryIds": [10, 15],
      "shortDescription": "Brief product description.",
      "longDescription": "<p>Full HTML product description.</p>",
      "metaTitle": "Example Product | Store Name",
      "metaDescription": "Buy Example Product online.",
      "urlSlug": "example-product",
      "images": [
        {
          "imageId": 1,
          "url": "https://store.volusion.com/v/images/product-1.jpg",
          "altText": "Example Product front view",
          "sortOrder": 1
        }
      ],
      "options": [
        {
          "optionId": 1,
          "optionName": "Size",
          "values": ["S", "M", "L", "XL"]
        }
      ],
      "customFields": [
        {
          "fieldName": "Material",
          "fieldValue": "Cotton"
        }
      ],
      "dateCreated": "2024-01-15T10:30:00Z",
      "lastModified": "2024-06-20T14:22:00Z"
    }
  ],
  "pagination": {
    "totalRecords": 523,
    "pageNumber": 1,
    "pageSize": 50,
    "totalPages": 11
  }
}
```

### Get Single Product

```
GET /v1/products/{productId}
```

Returns the same product object structure as the list endpoint.

### Create Product

```
POST /v1/products
Content-Type: application/json

{
  "productCode": "SKU-002",
  "productName": "New Product",
  "productPrice": 49.99,
  "qtyOnHand": 100,
  "isEnabled": true,
  "categoryIds": [10],
  "shortDescription": "A new product.",
  "longDescription": "<p>Detailed description here.</p>"
}
```

Required fields: `productCode`, `productName`, `productPrice`.

Response: Returns the created product object with assigned `productId`.

### Update Product

```
PUT /v1/products/{productId}
Content-Type: application/json

{
  "productPrice": 39.99,
  "qtyOnHand": 75,
  "isEnabled": true
}
```

Include only the fields to update. Omitted fields retain their current values.

### Delete Product

```
DELETE /v1/products/{productId}
```

Returns `204 No Content` on success. Deleting a product is permanent -- there is no soft-delete or trash mechanism.

## Orders API

### List Orders

```
GET /v1/orders
GET /v1/orders?pageNumber=1&pageSize=50&orderStatus=New
```

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| pageNumber | integer | Page number (1-based) |
| pageSize | integer | Results per page (max 100) |
| orderStatus | string | Filter by status: New, Processing, Shipped, Returned, Cancelled |
| orderDateStart | datetime | Orders placed on or after this date |
| orderDateEnd | datetime | Orders placed on or before this date |
| customerId | integer | Filter by customer ID |
| lastModified | datetime | Orders modified after this date |

Response (JSON):

```json
{
  "data": [
    {
      "orderId": 50001,
      "orderNumber": "ORD-50001",
      "orderDate": "2024-07-10T08:15:00Z",
      "orderStatus": "New",
      "paymentStatus": "Paid",
      "paymentMethod": "Credit Card",
      "orderTotal": 89.97,
      "subtotal": 79.98,
      "taxTotal": 6.40,
      "shippingTotal": 3.59,
      "discountTotal": 0.00,
      "currencyCode": "USD",
      "customer": {
        "customerId": 2001,
        "email": "customer@example.com",
        "firstName": "Jane",
        "lastName": "Doe"
      },
      "shippingAddress": {
        "firstName": "Jane",
        "lastName": "Doe",
        "address1": "123 Main St",
        "address2": "",
        "city": "Austin",
        "state": "TX",
        "postalCode": "78701",
        "country": "US",
        "phone": "512-555-0100"
      },
      "billingAddress": {
        "firstName": "Jane",
        "lastName": "Doe",
        "address1": "123 Main St",
        "address2": "",
        "city": "Austin",
        "state": "TX",
        "postalCode": "78701",
        "country": "US"
      },
      "lineItems": [
        {
          "lineItemId": 1,
          "productId": 12345,
          "productCode": "SKU-001",
          "productName": "Example Product",
          "quantity": 2,
          "unitPrice": 29.99,
          "totalPrice": 59.98,
          "options": "Size: M"
        },
        {
          "lineItemId": 2,
          "productId": 12346,
          "productCode": "SKU-003",
          "productName": "Another Product",
          "quantity": 1,
          "unitPrice": 20.00,
          "totalPrice": 20.00,
          "options": ""
        }
      ],
      "shippingMethod": "USPS Priority Mail",
      "trackingNumber": "",
      "notes": "",
      "lastModified": "2024-07-10T08:15:00Z"
    }
  ],
  "pagination": {
    "totalRecords": 1250,
    "pageNumber": 1,
    "pageSize": 50,
    "totalPages": 25
  }
}
```

### Get Single Order

```
GET /v1/orders/{orderId}
```

### Update Order

```
PUT /v1/orders/{orderId}
Content-Type: application/json

{
  "orderStatus": "Shipped",
  "trackingNumber": "1Z999AA10123456784"
}
```

Updatable fields: `orderStatus`, `trackingNumber`, `notes`, `shippingMethod`. Order line items and totals cannot be modified via the API.

### Order Status Values

| Status | Description |
|--------|-------------|
| New | Order received, awaiting processing |
| Processing | Order being prepared |
| Partially Shipped | Some items shipped |
| Shipped | All items shipped |
| Returned | Order returned by customer |
| Cancelled | Order cancelled |

## Customers API

### List Customers

```
GET /v1/customers
GET /v1/customers?pageNumber=1&pageSize=50
```

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| pageNumber | integer | Page number (1-based) |
| pageSize | integer | Results per page (max 100) |
| email | string | Filter by email address |
| lastModified | datetime | Customers modified after this date |

Response (JSON):

```json
{
  "data": [
    {
      "customerId": 2001,
      "email": "customer@example.com",
      "firstName": "Jane",
      "lastName": "Doe",
      "companyName": "",
      "phone": "512-555-0100",
      "billingAddress": {
        "address1": "123 Main St",
        "address2": "",
        "city": "Austin",
        "state": "TX",
        "postalCode": "78701",
        "country": "US"
      },
      "shippingAddresses": [
        {
          "addressId": 1,
          "address1": "123 Main St",
          "address2": "",
          "city": "Austin",
          "state": "TX",
          "postalCode": "78701",
          "country": "US",
          "isDefault": true
        }
      ],
      "customerGroup": "Retail",
      "isEnabled": true,
      "dateCreated": "2023-05-12T09:00:00Z",
      "lastModified": "2024-06-15T11:30:00Z"
    }
  ],
  "pagination": {
    "totalRecords": 3200,
    "pageNumber": 1,
    "pageSize": 50,
    "totalPages": 64
  }
}
```

### Create Customer

```
POST /v1/customers
Content-Type: application/json

{
  "email": "new.customer@example.com",
  "firstName": "John",
  "lastName": "Smith",
  "phone": "512-555-0200",
  "billingAddress": {
    "address1": "456 Oak Ave",
    "city": "Austin",
    "state": "TX",
    "postalCode": "78702",
    "country": "US"
  }
}
```

Required fields: `email`, `firstName`, `lastName`.

### Update Customer

```
PUT /v1/customers/{customerId}
Content-Type: application/json

{
  "phone": "512-555-0300",
  "billingAddress": {
    "address1": "789 Elm St",
    "city": "Dallas",
    "state": "TX",
    "postalCode": "75201",
    "country": "US"
  }
}
```

### Delete Customer

```
DELETE /v1/customers/{customerId}
```

Returns `204 No Content`. Customer deletion may fail if the customer has associated orders.

## Categories API

### List Categories

```
GET /v1/categories
```

Response (JSON):

```json
{
  "data": [
    {
      "categoryId": 10,
      "categoryName": "Electronics",
      "parentCategoryId": null,
      "sortOrder": 1,
      "isEnabled": true,
      "urlSlug": "electronics",
      "metaTitle": "Electronics | Store Name",
      "metaDescription": "Shop electronics online.",
      "description": "<p>Browse our electronics collection.</p>",
      "imageUrl": "https://store.volusion.com/v/images/cat-electronics.jpg",
      "subcategories": [
        {
          "categoryId": 15,
          "categoryName": "Phones",
          "parentCategoryId": 10,
          "sortOrder": 1
        },
        {
          "categoryId": 16,
          "categoryName": "Laptops",
          "parentCategoryId": 10,
          "sortOrder": 2
        }
      ]
    }
  ]
}
```

### Create Category

```
POST /v1/categories
Content-Type: application/json

{
  "categoryName": "Accessories",
  "parentCategoryId": 10,
  "sortOrder": 3,
  "isEnabled": true,
  "urlSlug": "accessories",
  "metaTitle": "Accessories | Store Name"
}
```

### Update Category

```
PUT /v1/categories/{categoryId}
Content-Type: application/json

{
  "categoryName": "Phone Accessories",
  "sortOrder": 4
}
```

### Delete Category

```
DELETE /v1/categories/{categoryId}
```

Deleting a category does not delete its products. Products previously assigned to the category retain their other category assignments.

## Pagination

All list endpoints support pagination with two parameters:

| Parameter | Default | Max | Description |
|-----------|---------|-----|-------------|
| pageNumber | 1 | -- | 1-based page index |
| pageSize | 25 | 100 | Number of records per page |

Response pagination metadata:

```json
{
  "pagination": {
    "totalRecords": 523,
    "pageNumber": 1,
    "pageSize": 50,
    "totalPages": 11
  }
}
```

Implement pagination in integration code by iterating through pages until `pageNumber` equals `totalPages`:

```javascript
async function fetchAllProducts(apiClient) {
  let allProducts = [];
  let page = 1;
  let totalPages = 1;

  do {
    const response = await apiClient.get('/v1/products', {
      params: { pageNumber: page, pageSize: 100 }
    });
    allProducts = allProducts.concat(response.data.data);
    totalPages = response.data.pagination.totalPages;
    page++;
  } while (page <= totalPages);

  return allProducts;
}
```

## Rate Limiting

Volusion enforces rate limits per API key. Limits vary by plan tier:

| Plan | Requests per Minute | Requests per Day |
|------|---------------------|------------------|
| Mini | 30 | 5,000 |
| Personal | 60 | 10,000 |
| Professional | 120 | 25,000 |
| Business | 240 | 50,000 |

When rate-limited, the API returns `429 Too Many Requests` with a `Retry-After` header (value in seconds).

Implement exponential backoff:

```javascript
async function apiRequestWithRetry(apiClient, config, maxRetries = 5) {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      return await apiClient.request(config);
    } catch (error) {
      if (error.response?.status === 429) {
        const retryAfter = parseInt(error.response.headers['retry-after'] || '10', 10);
        const delay = retryAfter * 1000 * Math.pow(2, attempt);
        await new Promise(resolve => setTimeout(resolve, delay));
        continue;
      }
      throw error;
    }
  }
  throw new Error('Max retries exceeded');
}
```

## Batch Operations

Volusion does not support native batch/bulk API operations. Implement batch processing client-side:

1. Collect all operations (e.g., product updates) into an array.
2. Process sequentially with delays between requests to stay within rate limits.
3. Track success/failure for each operation.
4. Retry failed operations after processing the full batch.

```javascript
async function batchUpdateProducts(apiClient, updates, delayMs = 500) {
  const results = { success: [], failed: [] };

  for (const update of updates) {
    try {
      await apiClient.put(`/v1/products/${update.productId}`, update.data);
      results.success.push(update.productId);
    } catch (error) {
      results.failed.push({ productId: update.productId, error: error.message });
    }
    await new Promise(resolve => setTimeout(resolve, delayMs));
  }

  return results;
}
```

## Response Formats

### XML (Default)

The legacy WebService endpoint returns XML by default:

```xml
<?xml version="1.0" encoding="utf-8"?>
<Products>
  <Product>
    <ProductID>12345</ProductID>
    <ProductCode>SKU-001</ProductCode>
    <ProductName>Example Product</ProductName>
    <ProductPrice>29.99</ProductPrice>
  </Product>
</Products>
```

### JSON

Request JSON responses by setting the `Accept` header:

```
Accept: application/json
```

Or append `&ResponseFormat=JSON` as a query parameter on the legacy endpoint.

## Error Responses

The API returns standard HTTP status codes:

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 204 | No Content (successful delete) |
| 400 | Bad Request (invalid parameters) |
| 401 | Unauthorized (invalid API key) |
| 403 | Forbidden (insufficient permissions) |
| 404 | Not Found (resource does not exist) |
| 429 | Too Many Requests (rate limited) |
| 500 | Internal Server Error |

Error response body:

```json
{
  "error": {
    "code": "INVALID_PARAMETER",
    "message": "The 'productPrice' field must be a positive number.",
    "field": "productPrice"
  }
}
```

## Legacy WebService API

Older Volusion stores may use the WebService.aspx endpoint exclusively. This endpoint uses a different URL structure and returns XML by default. The EDI_Name parameter specifies the resource:

| EDI_Name | Resource |
|----------|----------|
| Generic\Products | Products |
| Generic\Orders | Orders |
| Generic\Customers | Customers |
| Generic\Categories | Categories |

Example legacy request:

```
GET /net/WebService.aspx?Login=admin@store.com&EncryptedPassword=XXXX&EDI_Name=Generic\Products&Where_ProductCode=SKU-001
```

Filtering uses `Where_` prefixed field names (e.g., `Where_ProductCode`, `Where_OrderID`, `Where_CustomerEmail`). Results are limited to 100 records per request. Use `Select_Columns` to specify which fields to return.

When building new integrations, prefer the REST API v1 (`/v1/`) endpoints. Use the legacy WebService endpoint only when the REST API lacks required functionality.
