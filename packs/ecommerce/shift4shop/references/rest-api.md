# Shift4Shop REST API Reference

## Overview

The Shift4Shop REST API provides programmatic access to store data through standard HTTP methods. The API exists in two versions:

- **API v1** -- Legacy endpoints with limited resource coverage. Do not use for new development.
- **API v2** -- Current version with comprehensive resource support, improved filtering, and consistent response formats.

All new integrations must use API v2. The base URL for API v2 is:

```
https://{store-url}/3dCartWebAPI/v2/
```

The API URL retains the `3dCartWebAPI` path from the pre-rebrand era. This is intentional and will not change.

## Authentication

### OAuth 2.0 (Public Apps)

Public apps use OAuth 2.0 authorization code flow. After obtaining an access token, include it in every request:

```
GET /3dCartWebAPI/v2/Products HTTP/1.1
Host: store.shift4shop.com
Authorization: Bearer {access_token}
Content-Type: application/json
```

#### OAuth Flow

1. **Authorization Request**: Redirect the merchant to the authorization endpoint:

```
https://apirest.3dcart.com/oauth/authorize?client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}&response_type=code&state={RANDOM_STATE}
```

2. **Authorization Response**: After merchant approval, Shift4Shop redirects to the callback URL with an authorization code:

```
https://your-app.com/callback?code={AUTH_CODE}&state={RANDOM_STATE}
```

3. **Token Exchange**: Exchange the authorization code for an access token:

```
POST https://apirest.3dcart.com/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code&code={AUTH_CODE}&client_id={CLIENT_ID}&client_secret={CLIENT_SECRET}&redirect_uri={REDIRECT_URI}
```

Response:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400,
  "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4..."
}
```

4. **Token Refresh**: Refresh expired tokens before they expire:

```
POST https://apirest.3dcart.com/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=refresh_token&refresh_token={REFRESH_TOKEN}&client_id={CLIENT_ID}&client_secret={CLIENT_SECRET}
```

### Private Token (Private Apps)

For single-store integrations, generate a private token in the Shift4Shop admin (Settings > API). Include both the store's secure URL and the private key in request headers:

```
GET /3dCartWebAPI/v2/Products HTTP/1.1
Host: store.shift4shop.com
SecureURL: https://store.shift4shop.com
PrivateKey: {PRIVATE_API_KEY}
Content-Type: application/json
```

## Products API

### List Products

```
GET /3dCartWebAPI/v2/Products
GET /3dCartWebAPI/v2/Products?limit=50&offset=0
```

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| limit | integer | Number of results (max 200, default 10) |
| offset | integer | Starting position for results |
| sku | string | Filter by SKU |
| name | string | Filter by product name (partial match) |
| categoryid | integer | Filter by category ID |
| countonly | boolean | Return only the count of matching records |
| lastupdatestart | datetime | Products updated on or after this date |
| lastupdateend | datetime | Products updated on or before this date |

Response:

```json
[
  {
    "SKUInfo": {
      "CatalogID": 1001,
      "SKU": "PROD-001",
      "Name": "Premium Widget",
      "Cost": 15.00,
      "Price": 29.99,
      "RetailPrice": 39.99,
      "SalePrice": 24.99,
      "OnSale": true,
      "Stock": 250,
      "StockAlert": 10,
      "Weight": 0.75,
      "Width": 5.0,
      "Height": 3.0,
      "Depth": 2.0
    },
    "MFGID": "MFG-12345",
    "ManufacturerName": "WidgetCorp",
    "ShortDescription": "A premium quality widget.",
    "Description": "<p>Detailed HTML description of the premium widget.</p>",
    "Keywords": "widget, premium, quality",
    "SEOTitle": "Premium Widget | Store Name",
    "SEODescription": "Buy premium widgets online at competitive prices.",
    "SEOUrl": "premium-widget",
    "MainImageFile": "/assets/images/products/prod-001.jpg",
    "MainImageAltTag": "Premium Widget front view",
    "AdditionalImages": [
      {
        "ImageFile": "/assets/images/products/prod-001-side.jpg",
        "AltTag": "Premium Widget side view",
        "Sort": 1
      }
    ],
    "CategoryList": [
      {
        "CategoryID": 10,
        "CategoryName": "Widgets"
      }
    ],
    "OptionSetList": [
      {
        "OptionSetID": 1,
        "OptionSetName": "Color",
        "OptionSetType": "dropdown",
        "Options": [
          {
            "OptionID": 101,
            "OptionName": "Red",
            "OptionPriceAdjustment": 0.00,
            "OptionStockAdjustment": -50
          },
          {
            "OptionID": 102,
            "OptionName": "Blue",
            "OptionPriceAdjustment": 2.00,
            "OptionStockAdjustment": -30
          }
        ]
      }
    ],
    "AdvancedOptionList": [
      {
        "AdvancedOptionCode": "PROD-001-RED",
        "AdvancedOptionSufix": "-RED",
        "AdvancedOptionName": "Red",
        "AdvancedOptionCost": 14.00,
        "AdvancedOptionPrice": 29.99,
        "AdvancedOptionStock": 100,
        "AdvancedOptionWeight": 0.75
      }
    ],
    "RelatedProductList": [
      {
        "RelatedProductCatalogID": 1002,
        "RelatedProductSKU": "PROD-002"
      }
    ],
    "CustomFields": [
      {
        "FieldName": "Material",
        "FieldValue": "Aluminum"
      },
      {
        "FieldName": "Warranty",
        "FieldValue": "2 Years"
      }
    ],
    "Active": true,
    "FreeShipping": false,
    "NonTaxable": false,
    "GiftCertificate": false,
    "HomeSpecial": false,
    "CategorySpecial": false,
    "DateCreated": "2024-01-10T08:00:00",
    "LastUpdate": "2024-07-15T14:30:00"
  }
]
```

### Get Single Product

```
GET /3dCartWebAPI/v2/Products/{catalogId}
```

### Create Product

```
POST /3dCartWebAPI/v2/Products
Content-Type: application/json

[
  {
    "SKUInfo": {
      "SKU": "PROD-003",
      "Name": "New Widget",
      "Price": 19.99,
      "Stock": 100,
      "Weight": 0.5
    },
    "ShortDescription": "A new widget product.",
    "Description": "<p>Full description here.</p>",
    "SEOUrl": "new-widget",
    "Active": true,
    "CategoryList": [
      { "CategoryID": 10 }
    ]
  }
]
```

Note: The Products API accepts an array of product objects, even for single-product creation. Always wrap the product object in an array.

Response:

```json
[
  {
    "Key": "PROD-003",
    "Status": "201",
    "Message": "created successfully",
    "ID": "1003"
  }
]
```

### Update Product

```
PUT /3dCartWebAPI/v2/Products/{catalogId}
Content-Type: application/json

[
  {
    "SKUInfo": {
      "CatalogID": 1001,
      "Price": 34.99,
      "Stock": 200
    },
    "Active": true
  }
]
```

Include `CatalogID` in the `SKUInfo` object for updates. Only include fields to change.

### Delete Product

```
DELETE /3dCartWebAPI/v2/Products/{catalogId}
```

Response:

```json
[
  {
    "Key": "PROD-001",
    "Status": "200",
    "Message": "deleted successfully"
  }
]
```

## Orders API

### List Orders

```
GET /3dCartWebAPI/v2/Orders
GET /3dCartWebAPI/v2/Orders?limit=50&offset=0&orderstatus=1
```

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| limit | integer | Number of results (max 200) |
| offset | integer | Starting position |
| orderstatus | integer | Filter by status ID |
| datestart | datetime | Orders placed on or after this date |
| dateend | datetime | Orders placed on or before this date |
| invoicenumberstart | integer | Filter by invoice number range start |
| invoicenumberend | integer | Filter by invoice number range end |
| countonly | boolean | Return count only |
| lastupdatestart | datetime | Orders updated on or after this date |
| lastupdateend | datetime | Orders updated on or before this date |

Response:

```json
[
  {
    "OrderID": 50001,
    "InvoiceNumber": 100050001,
    "InvoiceNumberPrefix": "INV-",
    "OrderDate": "2024-07-20T10:15:00",
    "OrderStatusID": 1,
    "OrderStatus": "New",
    "BillingFirstName": "Jane",
    "BillingLastName": "Doe",
    "BillingEmail": "jane.doe@example.com",
    "BillingPhone": "512-555-0100",
    "BillingCompany": "",
    "BillingAddress": "123 Main St",
    "BillingAddress2": "",
    "BillingCity": "Austin",
    "BillingState": "TX",
    "BillingZipCode": "78701",
    "BillingCountry": "US",
    "ShipmentList": [
      {
        "ShipmentID": 1,
        "ShipmentFirstName": "Jane",
        "ShipmentLastName": "Doe",
        "ShipmentAddress": "123 Main St",
        "ShipmentAddress2": "",
        "ShipmentCity": "Austin",
        "ShipmentState": "TX",
        "ShipmentZipCode": "78701",
        "ShipmentCountry": "US",
        "ShipmentPhone": "512-555-0100",
        "ShipmentMethodName": "USPS Priority Mail",
        "ShipmentCost": 7.99,
        "TrackingCode": "",
        "ShipmentDate": ""
      }
    ],
    "OrderItemList": [
      {
        "CatalogID": 1001,
        "ItemID": "PROD-001",
        "ItemDescription": "Premium Widget",
        "ItemQuantity": 2,
        "ItemUnitPrice": 29.99,
        "ItemTotal": 59.98,
        "ItemOptions": "Color: Red"
      }
    ],
    "OrderDiscount": 0.00,
    "SalesTax": 4.80,
    "OrderAmount": 72.77,
    "PaymentMethod": "Credit Card",
    "PaymentStatus": "Captured",
    "TransactionID": "txn_1234567890",
    "CustomerID": 2001,
    "OrderComment": "",
    "InternalComments": "",
    "LastUpdate": "2024-07-20T10:15:00"
  }
]
```

### Get Single Order

```
GET /3dCartWebAPI/v2/Orders/{orderId}
```

### Update Order

```
PUT /3dCartWebAPI/v2/Orders/{orderId}
Content-Type: application/json

[
  {
    "OrderID": 50001,
    "OrderStatusID": 4,
    "InternalComments": "Shipped via USPS",
    "ShipmentList": [
      {
        "ShipmentID": 1,
        "TrackingCode": "9400111899223100000000",
        "ShipmentDate": "2024-07-21T09:00:00"
      }
    ]
  }
]
```

### Order Status Values

| Status ID | Status Name |
|-----------|-------------|
| 1 | New |
| 2 | Processing |
| 3 | Partial |
| 4 | Shipped |
| 5 | Cancel |
| 6 | Hold |
| 7 | Not Completed |
| 8 | Custom (store-defined) |
| 9 | Return |
| 10 | Refund |
| 11 | Unpaid |

## Customers API

### List Customers

```
GET /3dCartWebAPI/v2/Customers
GET /3dCartWebAPI/v2/Customers?limit=50&offset=0
```

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| limit | integer | Number of results (max 200) |
| offset | integer | Starting position |
| email | string | Filter by email |
| firstname | string | Filter by first name |
| lastname | string | Filter by last name |
| countonly | boolean | Return count only |
| lastupdatestart | datetime | Customers updated after this date |
| lastupdateend | datetime | Customers updated before this date |

Response:

```json
[
  {
    "CustomerID": 2001,
    "Email": "jane.doe@example.com",
    "Password": "",
    "BillingFirstName": "Jane",
    "BillingLastName": "Doe",
    "BillingCompany": "",
    "BillingAddress1": "123 Main St",
    "BillingAddress2": "",
    "BillingCity": "Austin",
    "BillingState": "TX",
    "BillingZipCode": "78701",
    "BillingCountry": "US",
    "BillingPhone": "512-555-0100",
    "ShippingFirstName": "Jane",
    "ShippingLastName": "Doe",
    "ShippingAddress1": "123 Main St",
    "ShippingAddress2": "",
    "ShippingCity": "Austin",
    "ShippingState": "TX",
    "ShippingZipCode": "78701",
    "ShippingCountry": "US",
    "ShippingPhone": "512-555-0100",
    "CustomerGroupID": 1,
    "CustomerGroupName": "Retail",
    "Enabled": true,
    "MailList": true,
    "NonTaxable": false,
    "TotalOrders": 5,
    "TotalOrderAmount": 450.75,
    "DateCreated": "2023-06-15T12:00:00",
    "LastUpdate": "2024-07-10T08:30:00"
  }
]
```

### Create Customer

```
POST /3dCartWebAPI/v2/Customers
Content-Type: application/json

[
  {
    "Email": "new.customer@example.com",
    "Password": "SecurePassword123!",
    "BillingFirstName": "John",
    "BillingLastName": "Smith",
    "BillingAddress1": "456 Oak Ave",
    "BillingCity": "Austin",
    "BillingState": "TX",
    "BillingZipCode": "78702",
    "BillingCountry": "US",
    "Enabled": true
  }
]
```

### Update Customer

```
PUT /3dCartWebAPI/v2/Customers/{customerId}
Content-Type: application/json

[
  {
    "CustomerID": 2001,
    "BillingPhone": "512-555-0300",
    "CustomerGroupID": 2
  }
]
```

### Delete Customer

```
DELETE /3dCartWebAPI/v2/Customers/{customerId}
```

## Categories API

### List Categories

```
GET /3dCartWebAPI/v2/Categories
GET /3dCartWebAPI/v2/Categories?limit=100&offset=0
```

Query parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| limit | integer | Number of results (max 200) |
| offset | integer | Starting position |
| categoryname | string | Filter by category name |
| parentcategoryid | integer | Filter by parent category |
| countonly | boolean | Return count only |

Response:

```json
[
  {
    "CategoryID": 10,
    "CategoryName": "Widgets",
    "CategoryDescription": "<p>Browse our widget collection.</p>",
    "Link": "/Widgets_c_10.html",
    "ParentCategoryID": 0,
    "Sorting": 1,
    "SEOTitle": "Widgets | Store Name",
    "SEODescription": "Shop premium widgets online.",
    "SEOUrl": "widgets",
    "ImageFile": "/assets/images/categories/widgets.jpg",
    "AltTag": "Widget Category",
    "ProductCount": 45,
    "Active": true,
    "DateCreated": "2023-01-05T10:00:00",
    "LastUpdate": "2024-06-01T09:15:00"
  }
]
```

### Create Category

```
POST /3dCartWebAPI/v2/Categories
Content-Type: application/json

[
  {
    "CategoryName": "Premium Widgets",
    "ParentCategoryID": 10,
    "Sorting": 3,
    "SEOUrl": "premium-widgets",
    "Active": true
  }
]
```

### Update Category

```
PUT /3dCartWebAPI/v2/Categories/{categoryId}
Content-Type: application/json

[
  {
    "CategoryID": 10,
    "CategoryName": "All Widgets",
    "Sorting": 1
  }
]
```

## Manufacturers API

### List Manufacturers

```
GET /3dCartWebAPI/v2/Manufacturers
```

Response:

```json
[
  {
    "ManufacturerID": 1,
    "ManufacturerName": "WidgetCorp",
    "ManufacturerLogo": "/assets/images/brands/widgetcorp.png",
    "ManufacturerURL": "https://widgetcorp.com",
    "ManufacturerDescription": "Leading manufacturer of premium widgets.",
    "SEOUrl": "widgetcorp",
    "Active": true,
    "LastUpdate": "2024-03-10T11:00:00"
  }
]
```

### Create/Update/Delete Manufacturers

Follow the same patterns as other resources (POST array, PUT with ID, DELETE with ID).

## Webhooks

### Configuring Webhooks

Configure webhooks through the Shift4Shop admin panel (Settings > Webhooks) or via the API:

```
POST /3dCartWebAPI/v2/Webhooks
Content-Type: application/json

[
  {
    "WebhookUrl": "https://your-app.com/webhooks/orders",
    "EventType": "order.created",
    "Active": true
  }
]
```

### Supported Events

| Event | Description |
|-------|-------------|
| order.created | New order placed |
| order.updated | Order status or details changed |
| order.shipped | Order marked as shipped |
| product.created | New product created |
| product.updated | Product details changed |
| product.deleted | Product removed |
| customer.created | New customer registered |
| customer.updated | Customer details changed |
| inventory.updated | Product stock level changed |

### Webhook Payload

```json
{
  "event": "order.created",
  "timestamp": "2024-07-20T10:15:00Z",
  "store_url": "https://store.shift4shop.com",
  "resource_id": 50001,
  "resource_type": "Order"
}
```

Webhook payloads contain the event type and resource ID only. Fetch the full resource data from the API using the provided ID.

### Webhook Verification

Verify webhook authenticity by checking the `X-Webhook-Signature` header. The signature is an HMAC-SHA256 hash of the request body using the webhook secret as the key:

```javascript
const crypto = require('crypto');

function verifyWebhookSignature(body, signature, secret) {
  const computed = crypto
    .createHmac('sha256', secret)
    .update(body, 'utf8')
    .digest('hex');
  return crypto.timingSafeEqual(
    Buffer.from(signature),
    Buffer.from(computed)
  );
}
```

## Pagination

All list endpoints use offset-based pagination:

| Parameter | Default | Max | Description |
|-----------|---------|-----|-------------|
| limit | 10 | 200 | Number of records to return |
| offset | 0 | -- | Number of records to skip |

The API does not return total count in list responses by default. Use the `countonly=true` parameter in a separate request to get the total record count:

```
GET /3dCartWebAPI/v2/Products?countonly=true
```

Response:

```json
{
  "TotalCount": 523
}
```

Pagination implementation:

```javascript
async function fetchAllOrders(apiClient, params = {}) {
  const limit = 200;
  let offset = 0;
  let allOrders = [];

  // Get total count first
  const countResponse = await apiClient.get('/3dCartWebAPI/v2/Orders', {
    params: { ...params, countonly: true }
  });
  const totalCount = countResponse.data.TotalCount;

  while (offset < totalCount) {
    const response = await apiClient.get('/3dCartWebAPI/v2/Orders', {
      params: { ...params, limit, offset }
    });
    allOrders = allOrders.concat(response.data);
    offset += limit;
  }

  return allOrders;
}
```

## Rate Limiting

Rate limits apply per access token:

| Authentication Type | Requests per Minute | Daily Limit |
|---------------------|---------------------|-------------|
| OAuth (Public App) | 150 | 50,000 |
| Private Token | 100 | 25,000 |

Rate-limited responses:

```
HTTP/1.1 429 Too Many Requests
Retry-After: 30
Content-Type: application/json

{
  "Status": "429",
  "Message": "Rate limit exceeded. Retry after 30 seconds."
}
```

Implement rate limit handling:

```javascript
async function apiRequestWithRateLimit(apiClient, config, maxRetries = 5) {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      return await apiClient.request(config);
    } catch (error) {
      if (error.response?.status === 429) {
        const retryAfter = parseInt(
          error.response.headers['retry-after'] || '30',
          10
        );
        const delay = retryAfter * 1000;
        await new Promise(resolve => setTimeout(resolve, delay));
        continue;
      }
      throw error;
    }
  }
  throw new Error('Max retries exceeded due to rate limiting');
}
```

## Error Responses

Standard HTTP status codes with JSON error bodies:

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 429 | Rate Limited |
| 500 | Internal Server Error |

Error response format:

```json
[
  {
    "Key": "PROD-999",
    "Status": "400",
    "Message": "Product not found or invalid data provided."
  }
]
```

Note: Error responses are wrapped in arrays, consistent with the API's array-based request/response pattern.

## API v1 vs v2 Comparison

| Feature | API v1 | API v2 |
|---------|--------|--------|
| Base URL | /3dCartWebAPI/v1/ | /3dCartWebAPI/v2/ |
| Response format | JSON | JSON |
| Array wrapping | No | Yes (requests and responses) |
| Product options | Limited | Full (OptionSets, AdvancedOptions) |
| Webhooks | Not supported | Supported |
| Filtering | Basic | Advanced (date ranges, status, fields) |
| Pagination | limit/offset | limit/offset (max 200) |
| Manufacturers | Not available | Available |
| CRM | Not available | Available |
| Maintenance | Legacy, minimal updates | Active development |

Always use API v2 for new integrations. Migrate existing v1 integrations to v2 when possible.
