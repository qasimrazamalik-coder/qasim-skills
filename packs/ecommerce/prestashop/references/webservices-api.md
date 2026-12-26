# Webservices API

## Overview

PrestaShop includes a built-in REST-like webservices API that exposes core resources (products, orders, customers, categories, stock, carriers, and more) as HTTP endpoints. The API supports XML and JSON output formats, uses API key authentication, and provides CRUD operations with filtering, sorting, and pagination capabilities.

The webservices API is disabled by default. Enable it in the back office under Advanced Parameters > Webservice. Generate API keys with granular per-resource permissions (GET, POST, PUT, DELETE) for each integration.

## Authentication

### API Key Configuration

Create API keys through the back office (Advanced Parameters > Webservice > Add New Key). Each key has:

- A unique 32-character alphanumeric key.
- Per-resource permissions: select which resources (products, orders, customers, etc.) the key can access.
- Per-method permissions: select which HTTP methods (GET, POST, PUT, DELETE) the key can use on each resource.
- Shop association: in multishop environments, scope the key to specific shops.

### Authentication Methods

Pass the API key using HTTP Basic Authentication with the key as the username and an empty password:

```bash
# Using curl
curl -u "APIKEY123456789:" https://shop.com/api/products

# Base64-encoded header
curl -H "Authorization: Basic QVBJS0VZMTIzNDU2Nzg5Og==" https://shop.com/api/products
```

Alternatively, pass the key as a query parameter (less secure, avoid in production):

```bash
curl "https://shop.com/api/products?ws_key=APIKEY123456789"
```

### Security Considerations

- Always use HTTPS. The API key is transmitted in plaintext with Basic Auth over HTTP.
- Restrict API keys to the minimum required resources and methods.
- Rotate API keys periodically and revoke keys for decommissioned integrations.
- Whitelist IP addresses for API access when possible (configurable per key in the back office).
- Rate-limit API calls from external integrations to prevent abuse. PrestaShop does not enforce rate limits natively -- implement this at the web server or reverse proxy level.

## Output Formats

### XML (Default)

The default output format is XML. Resources are wrapped in a `<prestashop>` root element:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<prestashop>
    <product>
        <id>1</id>
        <name><language id="1">Product Name</language></name>
        <price>29.990000</price>
        <active>1</active>
    </product>
</prestashop>
```

### JSON

Request JSON output by appending `&output_format=JSON` to the URL or setting the `Io-Format: JSON` header:

```bash
curl -u "KEY:" "https://shop.com/api/products/1?output_format=JSON"
```

Response:

```json
{
    "product": {
        "id": 1,
        "name": "Product Name",
        "price": "29.990000",
        "active": "1"
    }
}
```

### Schema Discovery

Retrieve the blank schema (template) for a resource to understand its structure and writable fields:

```bash
# Get blank schema for creating a new product
curl -u "KEY:" "https://shop.com/api/products?schema=blank"

# Get synopsis schema with field descriptions and types
curl -u "KEY:" "https://shop.com/api/products?schema=synopsis"
```

The synopsis schema includes field types, required flags, and maximum lengths -- use it as the reference when constructing POST/PUT payloads.

## Resource Endpoints

### Core Resources

PrestaShop exposes the following commonly used resources:

| Resource | Endpoint | Description |
|----------|----------|-------------|
| Products | `/api/products` | Product catalog |
| Categories | `/api/categories` | Product categories |
| Orders | `/api/orders` | Customer orders |
| Customers | `/api/customers` | Customer accounts |
| Carts | `/api/carts` | Shopping carts |
| Order histories | `/api/order_histories` | Order status changes |
| Order details | `/api/order_details` | Order line items |
| Stock availables | `/api/stock_availables` | Product stock quantities |
| Combinations | `/api/combinations` | Product attribute combinations (variants) |
| Product features | `/api/product_features` | Custom product attributes |
| Manufacturers | `/api/manufacturers` | Product brands |
| Suppliers | `/api/suppliers` | Product suppliers |
| Addresses | `/api/addresses` | Customer addresses |
| Countries | `/api/countries` | Country list |
| Currencies | `/api/currencies` | Active currencies |
| Languages | `/api/languages` | Active languages |
| Carriers | `/api/carriers` | Shipping carriers |
| Images | `/api/images` | Product and category images |
| Tax rules | `/api/tax_rules` | Tax rules and rates |
| Specific prices | `/api/specific_prices` | Product-specific pricing rules |

### Resource Discovery

List all available resources by querying the API root:

```bash
curl -u "KEY:" "https://shop.com/api/"
```

The response lists every resource the API key has permission to access, along with the available methods and schema URLs.

## CRUD Operations

### GET -- List Resources

Retrieve a list of resource IDs:

```bash
curl -u "KEY:" "https://shop.com/api/products"
```

Response contains a list of resource references with IDs. To get full details, request with `display=full`:

```bash
curl -u "KEY:" "https://shop.com/api/products?display=full"
```

### GET -- Retrieve Single Resource

Fetch a specific resource by ID:

```bash
curl -u "KEY:" "https://shop.com/api/products/42"
```

### POST -- Create Resource

Create a new resource by sending an XML or JSON payload:

```bash
curl -u "KEY:" -X POST -d @product.xml \
  -H "Content-Type: application/xml" \
  "https://shop.com/api/products"
```

Example XML payload for creating a product:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<prestashop>
    <product>
        <id_category_default>2</id_category_default>
        <id_tax_rules_group>1</id_tax_rules_group>
        <name><language id="1">New Product</language></name>
        <description><language id="1">Product description</language></description>
        <price>19.990000</price>
        <active>1</active>
        <reference>PROD-001</reference>
        <weight>0.500000</weight>
        <associations>
            <categories>
                <category><id>2</id></category>
            </categories>
        </associations>
    </product>
</prestashop>
```

### PUT -- Update Resource

Update an existing resource. Include the full resource representation (not partial updates):

```bash
# First, GET the current resource
curl -u "KEY:" "https://shop.com/api/products/42" > product.xml

# Modify the XML, then PUT it back
curl -u "KEY:" -X PUT -d @product.xml \
  -H "Content-Type: application/xml" \
  "https://shop.com/api/products/42"
```

Important: PUT replaces the entire resource. Always fetch the current state, modify the desired fields, and send the complete representation back. Omitting a field resets it to its default value.

### DELETE -- Remove Resource

Delete a resource by ID:

```bash
curl -u "KEY:" -X DELETE "https://shop.com/api/products/42"
```

Returns HTTP 200 on success. Deletion is permanent and cannot be undone through the API.

### PATCH (Not Supported)

PrestaShop's webservices API does not support PATCH for partial updates. Always use PUT with the full resource representation.

## Filtering and Display Options

### Filtering

Filter results using the `filter` parameter with field names and operators:

```bash
# Exact match
curl -u "KEY:" "https://shop.com/api/products?filter[active]=1"

# Range (between)
curl -u "KEY:" "https://shop.com/api/products?filter[price]=[10,50]"

# Pattern match (SQL LIKE)
curl -u "KEY:" "https://shop.com/api/products?filter[reference]=[PROD%25]"

# Multiple values (OR)
curl -u "KEY:" "https://shop.com/api/products?filter[id]=[1|5|9]"

# Date range
curl -u "KEY:" "https://shop.com/api/orders?filter[date_add]=[2024-01-01,2024-12-31]"

# Not equal
curl -u "KEY:" "https://shop.com/api/products?filter[active]=![0]"
```

### Display Options

Control which fields are returned:

```bash
# Return only specific fields
curl -u "KEY:" "https://shop.com/api/products?display=[id,name,price]"

# Return all fields
curl -u "KEY:" "https://shop.com/api/products?display=full"
```

### Sorting

Sort results by field:

```bash
# Ascending
curl -u "KEY:" "https://shop.com/api/products?sort=[name_ASC]"

# Descending
curl -u "KEY:" "https://shop.com/api/products?sort=[price_DESC]"

# Multiple sort fields
curl -u "KEY:" "https://shop.com/api/products?sort=[active_DESC,name_ASC]"
```

### Pagination

Limit the number of returned results:

```bash
# First 10 results
curl -u "KEY:" "https://shop.com/api/products?limit=10"

# Results 20-29 (offset, limit)
curl -u "KEY:" "https://shop.com/api/products?limit=20,10"
```

### Combining Parameters

Combine filtering, display, sorting, and pagination:

```bash
curl -u "KEY:" "https://shop.com/api/products?\
  filter[active]=1&\
  display=[id,name,price,quantity]&\
  sort=[price_DESC]&\
  limit=0,25&\
  output_format=JSON"
```

## Image Management

### Uploading Product Images

Upload images using multipart form data:

```bash
curl -u "KEY:" -X POST \
  -F "image=@product_photo.jpg;type=image/jpeg" \
  "https://shop.com/api/images/products/42"
```

### Retrieving Images

Get the image URL for a product:

```bash
# List image IDs for a product
curl -u "KEY:" "https://shop.com/api/images/products/42"

# Get a specific image
curl -u "KEY:" "https://shop.com/api/images/products/42/1"

# Get a specific size
curl -u "KEY:" "https://shop.com/api/images/products/42/1/medium_default"
```

Available image sizes depend on the theme configuration: `cart_default`, `small_default`, `medium_default`, `home_default`, `large_default`.

### Deleting Images

```bash
curl -u "KEY:" -X DELETE "https://shop.com/api/images/products/42/1"
```

## Stock Management

### Reading Stock Levels

```bash
# Get stock for a specific product/attribute combination
curl -u "KEY:" "https://shop.com/api/stock_availables?\
  filter[id_product]=42&\
  filter[id_product_attribute]=0&\
  display=full"
```

### Updating Stock

Fetch the stock_available record, modify the quantity, and PUT it back:

```bash
# Get current stock
curl -u "KEY:" "https://shop.com/api/stock_availables/123" > stock.xml

# Modify quantity in stock.xml, then update
curl -u "KEY:" -X PUT -d @stock.xml \
  -H "Content-Type: application/xml" \
  "https://shop.com/api/stock_availables/123"
```

## Custom Webservice Resources

### Registering a Custom Resource

Modules can expose custom data through the webservices API by registering resources via the `addWebserviceResources` hook:

```php
public function hookAddWebserviceResources($params)
{
    return [
        'mymodule_items' => [
            'description' => 'My Module Items',
            'class' => 'MyModuleItem',
            'forbidden_method' => ['DELETE'], // Optional: restrict methods
        ],
    ];
}
```

### ObjectModel for Custom Resources

The custom resource class must extend `ObjectModel` with a `$webserviceParameters` property:

```php
class MyModuleItem extends ObjectModel
{
    public $id;
    public $name;
    public $value;
    public $active;
    public $date_add;

    public static $definition = [
        'table' => 'mymodule_item',
        'primary' => 'id_mymodule_item',
        'fields' => [
            'name' => ['type' => self::TYPE_STRING, 'validate' => 'isGenericName', 'size' => 255],
            'value' => ['type' => self::TYPE_STRING, 'validate' => 'isCleanHtml'],
            'active' => ['type' => self::TYPE_BOOL, 'validate' => 'isBool'],
            'date_add' => ['type' => self::TYPE_DATE, 'validate' => 'isDate'],
        ],
    ];

    protected $webserviceParameters = [
        'objectNodeName' => 'mymodule_item',
        'objectsNodeName' => 'mymodule_items',
        'fields' => [
            'name' => ['required' => true],
            'value' => [],
            'active' => [],
        ],
    ];
}
```

### Associations in Custom Resources

Expose related data through associations:

```php
protected $webserviceParameters = [
    'objectNodeName' => 'mymodule_item',
    'objectsNodeName' => 'mymodule_items',
    'associations' => [
        'products' => [
            'resource' => 'products',
            'fields' => [
                'id' => ['required' => true],
            ],
        ],
    ],
];
```

### Virtual Fields

Expose computed values that do not correspond to database columns:

```php
protected $webserviceParameters = [
    'fields' => [
        'computed_value' => [
            'getter' => 'getComputedValue',
            'setter' => false,
        ],
    ],
];

public function getComputedValue()
{
    return $this->value * 2;
}
```

## Error Handling

### HTTP Status Codes

The API returns standard HTTP status codes:

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created (POST) |
| 401 | Unauthorized (invalid or missing API key) |
| 403 | Forbidden (insufficient permissions) |
| 404 | Resource not found |
| 405 | Method not allowed |
| 500 | Internal server error |

### Error Response Format

Errors are returned in the same format as the request (XML or JSON):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<prestashop>
    <errors>
        <error>
            <code>66</code>
            <message>Property "name" is required.</message>
        </error>
    </errors>
</prestashop>
```

### Common Errors

- **Missing required field** -- Check the synopsis schema for required fields before sending POST/PUT requests.
- **Invalid field value** -- The API validates fields using the same validators as ObjectModel. Check field type constraints.
- **Resource not found** -- Verify the resource ID exists and the API key has GET permission for the resource.
- **Permission denied** -- The API key lacks the required method permission for the resource. Update key permissions in the back office.

## Performance Considerations

- **Use `display` to limit fields** -- Fetching `display=full` for large collections is expensive. Request only the fields needed.
- **Paginate large collections** -- Always use `limit` when fetching products, orders, or customers. Default responses can contain thousands of records.
- **Cache API responses** -- Cache GET responses with appropriate TTLs. Invalidate on webhook notifications or after PUT/POST operations.
- **Batch operations** -- The API does not support batch POST/PUT/DELETE. For bulk operations, pipeline requests but respect rate limits.
- **Image optimization** -- Request the appropriate image size instead of the full-resolution original. Use `medium_default` or `small_default` for thumbnails.
