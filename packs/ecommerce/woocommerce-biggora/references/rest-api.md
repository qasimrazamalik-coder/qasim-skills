# WooCommerce REST API

## Overview

WooCommerce provides a comprehensive REST API (currently v3) for managing store data programmatically. The API covers products, orders, customers, coupons, shipping, taxes, reports, and settings. WooCommerce also ships a separate Store API designed specifically for the block-based cart and checkout experience.

Two distinct APIs serve different purposes:

| API | Base URL | Auth | Purpose |
|-----|----------|------|---------|
| WC REST API v3 | `/wp-json/wc/v3/` | Consumer key/secret | Admin/backend operations |
| WC Store API | `/wp-json/wc/store/v1/` | Nonce (frontend) | Cart/checkout for blocks |

## Authentication

### Consumer Key and Secret

Generate API keys in WooCommerce > Settings > Advanced > REST API. Each key pair has a permission level:

- **Read** -- GET requests only.
- **Write** -- POST, PUT, DELETE requests only.
- **Read/Write** -- Full access.

Pass credentials via query parameters (HTTP only) or HTTP Basic Auth (HTTPS required):

```bash
# Query parameter auth (HTTP -- development only)
curl https://store.example.com/wp-json/wc/v3/products?consumer_key=ck_xxx&consumer_secret=cs_xxx

# HTTP Basic Auth (HTTPS -- production)
curl https://store.example.com/wp-json/wc/v3/products \
  -u ck_xxx:cs_xxx
```

### OAuth 1.0a

For HTTP connections (non-SSL), WooCommerce supports OAuth 1.0a signatures. The consumer key and secret sign each request with a nonce and timestamp. Most HTTP client libraries for WooCommerce handle this automatically.

### Application Passwords (WordPress 5.6+)

WordPress Application Passwords work with the WooCommerce REST API. Generate one in Users > Profile > Application Passwords:

```bash
curl https://store.example.com/wp-json/wc/v3/products \
  -u username:xxxx-xxxx-xxxx-xxxx
```

### JWT Authentication

Third-party JWT plugins (e.g., JWT Auth for WP REST API) can authenticate REST API requests with bearer tokens. This is useful for headless storefronts and mobile apps.

## Key Endpoints

### Products

```bash
# List products
GET /wp-json/wc/v3/products
GET /wp-json/wc/v3/products?category=15&per_page=20&page=2

# Get single product
GET /wp-json/wc/v3/products/{id}

# Create product
POST /wp-json/wc/v3/products
{
    "name": "Premium T-Shirt",
    "type": "simple",
    "regular_price": "29.99",
    "description": "A premium quality t-shirt.",
    "short_description": "Premium t-shirt.",
    "categories": [{"id": 15}],
    "images": [{"src": "https://example.com/image.jpg"}]
}

# Update product
PUT /wp-json/wc/v3/products/{id}
{"regular_price": "24.99", "sale_price": "19.99"}

# Delete product
DELETE /wp-json/wc/v3/products/{id}?force=true

# Product variations
GET /wp-json/wc/v3/products/{id}/variations
POST /wp-json/wc/v3/products/{id}/variations
```

### Orders

```bash
# List orders with filters
GET /wp-json/wc/v3/orders?status=processing&after=2024-01-01T00:00:00&per_page=50

# Get single order
GET /wp-json/wc/v3/orders/{id}

# Create order
POST /wp-json/wc/v3/orders
{
    "payment_method": "stripe",
    "billing": {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john@example.com",
        "address_1": "123 Main St",
        "city": "Springfield",
        "state": "IL",
        "postcode": "62701",
        "country": "US"
    },
    "line_items": [
        {"product_id": 42, "quantity": 2}
    ],
    "shipping_lines": [
        {"method_id": "flat_rate", "method_title": "Flat Rate", "total": "10.00"}
    ]
}

# Update order status
PUT /wp-json/wc/v3/orders/{id}
{"status": "completed"}

# Order notes
GET /wp-json/wc/v3/orders/{id}/notes
POST /wp-json/wc/v3/orders/{id}/notes
{"note": "Tracking number: 1Z999AA10123456784", "customer_note": true}

# Order refunds
POST /wp-json/wc/v3/orders/{id}/refunds
{"amount": "10.00", "reason": "Damaged item"}
```

### Customers

```bash
# List customers
GET /wp-json/wc/v3/customers?role=all&per_page=20

# Get customer
GET /wp-json/wc/v3/customers/{id}

# Create customer
POST /wp-json/wc/v3/customers
{
    "email": "jane@example.com",
    "first_name": "Jane",
    "last_name": "Doe",
    "billing": {"address_1": "456 Oak Ave", "city": "Chicago", "state": "IL", "country": "US"}
}

# Update customer
PUT /wp-json/wc/v3/customers/{id}
{"first_name": "Janet"}
```

### Coupons

```bash
# List coupons
GET /wp-json/wc/v3/coupons

# Create coupon
POST /wp-json/wc/v3/coupons
{
    "code": "SUMMER20",
    "discount_type": "percent",
    "amount": "20",
    "individual_use": true,
    "usage_limit": 100,
    "date_expires": "2025-09-01T00:00:00",
    "minimum_amount": "50.00"
}
```

### Reports

```bash
# Sales report
GET /wp-json/wc/v3/reports/sales?date_min=2024-01-01&date_max=2024-12-31

# Top sellers
GET /wp-json/wc/v3/reports/top_sellers?period=month

# Orders totals by status
GET /wp-json/wc/v3/reports/orders/totals
```

## Pagination

The API returns paginated results with headers indicating total counts:

| Header | Description |
|--------|-------------|
| `X-WP-Total` | Total number of items |
| `X-WP-TotalPages` | Total number of pages |

Control pagination with query parameters:

- `per_page` -- Items per page (max 100, default 10).
- `page` -- Page number (starts at 1).
- `offset` -- Skip a number of items.

```bash
# First page
GET /wp-json/wc/v3/products?per_page=20&page=1

# Next page
GET /wp-json/wc/v3/products?per_page=20&page=2
```

## Batch Operations

Process up to 100 create, update, and delete operations in a single request:

```bash
POST /wp-json/wc/v3/products/batch
{
    "create": [
        {"name": "Product A", "type": "simple", "regular_price": "10.00"},
        {"name": "Product B", "type": "simple", "regular_price": "20.00"}
    ],
    "update": [
        {"id": 42, "regular_price": "15.00"},
        {"id": 43, "status": "draft"}
    ],
    "delete": [44, 45]
}
```

The response includes results for each operation, including any errors:

```json
{
    "create": [{"id": 46, "name": "Product A"}, {"id": 47, "name": "Product B"}],
    "update": [{"id": 42, "regular_price": "15.00"}, {"id": 43, "status": "draft"}],
    "delete": [{"id": 44}, {"id": 45}]
}
```

Batch endpoints are available for: `products`, `orders`, `customers`, `coupons`, `products/categories`, `products/tags`, `products/attributes`.

## Creating Custom REST Endpoints

Extend the WooCommerce REST API by creating controllers that extend `WC_REST_Controller`:

```php
class My_Plugin_REST_Controller extends WC_REST_Controller {
    protected $namespace = 'my-plugin/v1';
    protected $rest_base = 'records';

    public function register_routes() {
        register_rest_route($this->namespace, '/' . $this->rest_base, [
            [
                'methods'             => WP_REST_Server::READABLE,
                'callback'            => [$this, 'get_items'],
                'permission_callback' => [$this, 'get_items_permissions_check'],
                'args'                => $this->get_collection_params(),
            ],
            [
                'methods'             => WP_REST_Server::CREATABLE,
                'callback'            => [$this, 'create_item'],
                'permission_callback' => [$this, 'create_item_permissions_check'],
                'args'                => $this->get_endpoint_args_for_item_schema(WP_REST_Server::CREATABLE),
            ],
            'schema' => [$this, 'get_public_item_schema'],
        ]);

        register_rest_route($this->namespace, '/' . $this->rest_base . '/(?P<id>[\d]+)', [
            [
                'methods'             => WP_REST_Server::READABLE,
                'callback'            => [$this, 'get_item'],
                'permission_callback' => [$this, 'get_item_permissions_check'],
                'args'                => ['id' => ['validate_callback' => 'absint']],
            ],
            [
                'methods'             => WP_REST_Server::EDITABLE,
                'callback'            => [$this, 'update_item'],
                'permission_callback' => [$this, 'update_item_permissions_check'],
            ],
            [
                'methods'             => WP_REST_Server::DELETABLE,
                'callback'            => [$this, 'delete_item'],
                'permission_callback' => [$this, 'delete_item_permissions_check'],
            ],
        ]);
    }

    public function get_items_permissions_check($request) {
        return current_user_can('manage_woocommerce');
    }

    public function create_item_permissions_check($request) {
        return current_user_can('manage_woocommerce');
    }

    public function get_item_permissions_check($request) {
        return current_user_can('manage_woocommerce');
    }

    public function update_item_permissions_check($request) {
        return current_user_can('manage_woocommerce');
    }

    public function delete_item_permissions_check($request) {
        return current_user_can('manage_woocommerce');
    }

    public function get_items($request) {
        $per_page = $request->get_param('per_page') ?: 10;
        $page     = $request->get_param('page') ?: 1;

        // Fetch data from custom table or WooCommerce objects
        global $wpdb;
        $table = $wpdb->prefix . 'my_plugin_records';
        $total = (int) $wpdb->get_var("SELECT COUNT(*) FROM $table");
        $offset = ($page - 1) * $per_page;

        $results = $wpdb->get_results(
            $wpdb->prepare("SELECT * FROM $table ORDER BY id DESC LIMIT %d OFFSET %d", $per_page, $offset)
        );

        $data = [];
        foreach ($results as $record) {
            $data[] = $this->prepare_item_for_response($record, $request)->get_data();
        }

        $response = rest_ensure_response($data);
        $response->header('X-WP-Total', $total);
        $response->header('X-WP-TotalPages', ceil($total / $per_page));

        return $response;
    }

    public function get_item($request) {
        global $wpdb;
        $table = $wpdb->prefix . 'my_plugin_records';
        $record = $wpdb->get_row($wpdb->prepare("SELECT * FROM $table WHERE id = %d", $request['id']));

        if (!$record) {
            return new WP_Error('not_found', __('Record not found.', 'my-woo-plugin'), ['status' => 404]);
        }

        return $this->prepare_item_for_response($record, $request);
    }

    public function create_item($request) {
        global $wpdb;
        $table = $wpdb->prefix . 'my_plugin_records';

        $wpdb->insert($table, [
            'order_id' => absint($request['order_id']),
            'status'   => sanitize_text_field($request['status']),
            'payload'  => wp_json_encode($request['payload']),
        ]);

        $record = $wpdb->get_row($wpdb->prepare("SELECT * FROM $table WHERE id = %d", $wpdb->insert_id));

        return $this->prepare_item_for_response($record, $request);
    }

    public function prepare_item_for_response($record, $request) {
        $data = [
            'id'         => (int) $record->id,
            'order_id'   => (int) $record->order_id,
            'status'     => $record->status,
            'payload'    => json_decode($record->payload, true),
            'created_at' => $record->created_at,
        ];

        return rest_ensure_response($data);
    }

    public function get_item_schema() {
        return [
            '$schema'    => 'http://json-schema.org/draft-04/schema#',
            'title'      => 'my-plugin-record',
            'type'       => 'object',
            'properties' => [
                'id'         => ['type' => 'integer', 'readonly' => true],
                'order_id'   => ['type' => 'integer', 'required' => true],
                'status'     => ['type' => 'string', 'enum' => ['pending', 'processing', 'completed', 'failed']],
                'payload'    => ['type' => 'object'],
                'created_at' => ['type' => 'string', 'format' => 'date-time', 'readonly' => true],
            ],
        ];
    }
}

// Register the controller
add_action('rest_api_init', function () {
    $controller = new My_Plugin_REST_Controller();
    $controller->register_routes();
});
```

## WooCommerce Store API

The Store API (`/wp-json/wc/store/v1/`) is designed for the block-based cart and checkout. It differs from the main REST API:

- **No authentication required** for cart/checkout operations (uses WordPress nonce).
- **Cart operations** are session-based, tied to the current user's cart cookie.
- **Optimized for frontend use** with smaller response payloads.

### Key Store API Endpoints

```bash
# Get current cart
GET /wp-json/wc/store/v1/cart

# Add item to cart
POST /wp-json/wc/store/v1/cart/add-item
{"id": 42, "quantity": 1}

# Update cart item quantity
POST /wp-json/wc/store/v1/cart/update-item
{"key": "abc123", "quantity": 3}

# Remove cart item
POST /wp-json/wc/store/v1/cart/remove-item
{"key": "abc123"}

# Apply coupon
POST /wp-json/wc/store/v1/cart/apply-coupon
{"code": "SAVE10"}

# Get checkout data
GET /wp-json/wc/store/v1/checkout

# Process checkout
POST /wp-json/wc/store/v1/checkout
{
    "billing_address": {...},
    "shipping_address": {...},
    "payment_method": "stripe",
    "payment_data": [{"key": "token", "value": "tok_visa"}]
}

# Get available payment methods
GET /wp-json/wc/store/v1/payment-methods

# Product catalog
GET /wp-json/wc/store/v1/products
GET /wp-json/wc/store/v1/products/{id}
```

### Extending the Store API

Add custom data to Store API responses using `ExtendSchema`:

```php
use Automattic\WooCommerce\StoreApi\Schemas\V1\CartSchema;
use Automattic\WooCommerce\StoreApi\StoreApi;
use Automattic\WooCommerce\StoreApi\Schemas\ExtendSchema;

add_action('woocommerce_blocks_loaded', function () {
    $extend = StoreApi::container()->get(ExtendSchema::class);

    $extend->register_endpoint_data([
        'endpoint'        => CartSchema::IDENTIFIER,
        'namespace'       => 'my-woo-plugin',
        'data_callback'   => function () {
            return [
                'custom_message' => get_option('my_plugin_cart_message', ''),
                'gift_wrap_available' => true,
            ];
        },
        'schema_callback' => function () {
            return [
                'custom_message' => [
                    'type'        => 'string',
                    'description' => 'Custom cart message',
                    'readonly'    => true,
                ],
                'gift_wrap_available' => [
                    'type'        => 'boolean',
                    'description' => 'Whether gift wrap is available',
                    'readonly'    => true,
                ],
            ];
        },
        'schema_type'     => ARRAY_A,
    ]);
});
```

## Rate Limiting

The WooCommerce REST API inherits WordPress REST API rate limiting. For high-traffic integrations:

- Use batch endpoints to reduce the number of requests.
- Implement client-side rate limiting with exponential backoff.
- Cache responses where appropriate (product catalogs, reports).
- Use webhooks instead of polling for real-time updates.

### Webhook-Based Integration

Configure webhooks in WooCommerce > Settings > Advanced > Webhooks to push events instead of polling:

```bash
# Webhook topics available:
# order.created, order.updated, order.deleted, order.restored
# product.created, product.updated, product.deleted, product.restored
# customer.created, customer.updated, customer.deleted
# coupon.created, coupon.updated, coupon.deleted
```

Each webhook sends a POST request with the full object payload and headers:

| Header | Description |
|--------|-------------|
| `X-WC-Webhook-Source` | Store URL |
| `X-WC-Webhook-Topic` | Event topic (e.g., `order.created`) |
| `X-WC-Webhook-Resource` | Resource type (e.g., `order`) |
| `X-WC-Webhook-Event` | Event type (e.g., `created`) |
| `X-WC-Webhook-Signature` | HMAC-SHA256 signature of the payload |
| `X-WC-Webhook-ID` | Webhook configuration ID |
| `X-WC-Webhook-Delivery-ID` | Unique delivery ID |

Verify the signature:

```php
$payload = file_get_contents('php://input');
$signature = $_SERVER['HTTP_X_WC_WEBHOOK_SIGNATURE'] ?? '';
$secret = 'your-webhook-secret';

$expected = base64_encode(hash_hmac('sha256', $payload, $secret, true));

if (!hash_equals($expected, $signature)) {
    http_response_code(401);
    exit('Invalid signature');
}

$data = json_decode($payload, true);
// Process the webhook event
```

## Error Handling

The API returns standard HTTP status codes with JSON error bodies:

```json
{
    "code": "woocommerce_rest_product_invalid_id",
    "message": "Invalid ID.",
    "data": {"status": 404}
}
```

Common error codes:

| Status | Code | Meaning |
|--------|------|---------|
| 400 | `rest_invalid_param` | Invalid request parameter |
| 401 | `woocommerce_rest_cannot_view` | Authentication failure |
| 403 | `woocommerce_rest_cannot_create` | Insufficient permissions |
| 404 | `woocommerce_rest_invalid_id` | Resource not found |
| 500 | `woocommerce_rest_cannot_edit` | Server-side processing error |

Implement retry logic for 429 (rate limited) and 5xx (server error) responses with exponential backoff.

## Filtering and Searching

The WC REST API supports various query parameters for filtering results:

### Product Filtering

```bash
# Search products by keyword
GET /wp-json/wc/v3/products?search=shirt

# Filter by category
GET /wp-json/wc/v3/products?category=15

# Filter by status
GET /wp-json/wc/v3/products?status=publish

# Filter by type
GET /wp-json/wc/v3/products?type=simple

# Filter by price range
GET /wp-json/wc/v3/products?min_price=10&max_price=50

# Filter by SKU
GET /wp-json/wc/v3/products?sku=PROD-001

# Filter by stock status
GET /wp-json/wc/v3/products?stock_status=instock

# Filter by tag
GET /wp-json/wc/v3/products?tag=42

# Filter by attribute
GET /wp-json/wc/v3/products?attribute=pa_color&attribute_term=red

# Filter by date
GET /wp-json/wc/v3/products?after=2024-01-01T00:00:00&before=2024-12-31T23:59:59

# Sort by specific field
GET /wp-json/wc/v3/products?orderby=price&order=asc
```

### Order Filtering

```bash
# Filter by status
GET /wp-json/wc/v3/orders?status=processing

# Filter by customer
GET /wp-json/wc/v3/orders?customer=42

# Filter by product
GET /wp-json/wc/v3/orders?product=15

# Filter by date range
GET /wp-json/wc/v3/orders?after=2024-06-01T00:00:00&before=2024-06-30T23:59:59

# Include specific fields only (partial response)
GET /wp-json/wc/v3/orders?_fields=id,status,total,date_created
```

## Modifying REST API Responses

### Adding Custom Fields to Responses

```php
// Add custom data to product responses
add_filter('woocommerce_rest_prepare_product_object', function ($response, $product, $request) {
    $response->data['custom_badge'] = $product->get_meta('_my_plugin_badge');
    $response->data['estimated_delivery'] = my_plugin_estimate_delivery($product->get_id());
    return $response;
}, 10, 3);

// Add custom data to order responses
add_filter('woocommerce_rest_prepare_shop_order_object', function ($response, $order, $request) {
    $response->data['my_plugin_status'] = $order->get_meta('_my_plugin_sync_status');
    $response->data['tracking_numbers'] = $order->get_meta('_my_plugin_tracking') ?: [];
    return $response;
}, 10, 3);
```

### Handling Custom Data on Write

```php
// Process custom fields when creating/updating products via API
add_action('woocommerce_rest_insert_product_object', function ($product, $request, $creating) {
    if (isset($request['custom_badge'])) {
        $product->update_meta_data('_my_plugin_badge', sanitize_text_field($request['custom_badge']));
        $product->save();
    }
}, 10, 3);
```

## API Client Libraries

Official and community WooCommerce REST API client libraries:

| Language | Package |
|----------|---------|
| PHP | `automattic/woocommerce` (Composer) |
| JavaScript/Node | `@woocommerce/woocommerce-rest-api` (npm) |
| Python | `woocommerce` (pip) |
| Ruby | `woocommerce_api` (gem) |
| .NET | `WooCommerceNET` (NuGet) |

### PHP Client Example

```php
use Automattic\WooCommerce\Client;

$woocommerce = new Client(
    'https://store.example.com',
    'ck_consumer_key',
    'cs_consumer_secret',
    [
        'version'   => 'wc/v3',
        'timeout'   => 30,
        'verify_ssl' => true,
    ]
);

// List products
$products = $woocommerce->get('products', ['per_page' => 20]);

// Create an order
$order = $woocommerce->post('orders', [
    'payment_method' => 'bacs',
    'billing'        => ['first_name' => 'John', 'email' => 'john@example.com'],
    'line_items'     => [['product_id' => 42, 'quantity' => 1]],
]);

// Update order status
$woocommerce->put('orders/' . $order->id, ['status' => 'completed']);

// Batch update products
$woocommerce->post('products/batch', [
    'update' => [
        ['id' => 42, 'regular_price' => '15.00'],
        ['id' => 43, 'stock_quantity' => 100],
    ],
]);
```

### JavaScript/Node Client Example

```javascript
import WooCommerceRestApi from '@woocommerce/woocommerce-rest-api';

const api = new WooCommerceRestApi({
    url: 'https://store.example.com',
    consumerKey: 'ck_consumer_key',
    consumerSecret: 'cs_consumer_secret',
    version: 'wc/v3',
});

// List orders
const { data: orders } = await api.get('orders', { status: 'processing', per_page: 50 });

// Create product
const { data: product } = await api.post('products', {
    name: 'New Product',
    type: 'simple',
    regular_price: '29.99',
});
```

## Programmatic Webhook Registration

Register webhooks programmatically from a plugin instead of the admin UI:

```php
function my_plugin_register_webhook() {
    $webhook = new WC_Webhook();
    $webhook->set_name('My Plugin Order Hook');
    $webhook->set_user_id(get_current_user_id());
    $webhook->set_topic('order.created');
    $webhook->set_secret('my-webhook-secret');
    $webhook->set_delivery_url('https://my-service.example.com/webhook');
    $webhook->set_status('active');
    $webhook->save();

    return $webhook->get_id();
}
```
