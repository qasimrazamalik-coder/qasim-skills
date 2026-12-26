# WooCommerce Testing

## WP_UnitTestCase and WC_Unit_Test_Case

WooCommerce provides `WC_Unit_Test_Case`, which extends `WP_UnitTestCase` with WooCommerce-specific setup and teardown logic. It initializes the WooCommerce environment, resets cart and session state between tests, and provides access to WooCommerce test helpers.

```php
class My_Plugin_Test extends WC_Unit_Test_Case {

    public function setUp(): void {
        parent::setUp();
        // Test-specific setup
    }

    public function tearDown(): void {
        // Test-specific cleanup
        parent::tearDown();
    }

    public function test_example() {
        $this->assertTrue(true);
    }
}
```

## Setting Up PHPUnit with WordPress Test Suite

### Directory Structure

```
tests/
├── bootstrap.php
├── phpunit.xml
└── unit/
    ├── test-gateway.php
    ├── test-shipping.php
    └── test-checkout.php
```

### bootstrap.php

```php
<?php
/**
 * PHPUnit bootstrap file.
 */

// Locate the WordPress test library
$_tests_dir = getenv('WP_TESTS_DIR');
if (!$_tests_dir) {
    $_tests_dir = rtrim(sys_get_temp_dir(), '/\\') . '/wordpress-tests-lib';
}

// Locate WooCommerce
$_wc_tests_dir = getenv('WC_TESTS_DIR');
if (!$_wc_tests_dir) {
    // Try common locations
    $_wc_tests_dir = dirname(dirname(dirname(__DIR__))) . '/woocommerce/tests';
}

if (!file_exists("{$_tests_dir}/includes/functions.php")) {
    echo "Could not find {$_tests_dir}/includes/functions.php" . PHP_EOL;
    exit(1);
}

// Load WordPress test functions
require_once "{$_tests_dir}/includes/functions.php";

// Load plugins before WordPress initializes
tests_add_filter('muplugins_loaded', function () {
    // Load WooCommerce
    require dirname(dirname(dirname(__DIR__))) . '/woocommerce/woocommerce.php';

    // Load the plugin being tested
    require dirname(__DIR__) . '/my-woo-plugin.php';
});

// Load the WordPress test framework
require "{$_tests_dir}/includes/bootstrap.php";

// Load WooCommerce test helpers
if (file_exists("{$_wc_tests_dir}/legacy/framework/class-wc-unit-test-case.php")) {
    require_once "{$_wc_tests_dir}/legacy/framework/class-wc-unit-test-case.php";
    require_once "{$_wc_tests_dir}/legacy/framework/helpers/class-wc-helper-product.php";
    require_once "{$_wc_tests_dir}/legacy/framework/helpers/class-wc-helper-order.php";
    require_once "{$_wc_tests_dir}/legacy/framework/helpers/class-wc-helper-shipping.php";
    require_once "{$_wc_tests_dir}/legacy/framework/helpers/class-wc-helper-customer.php";
    require_once "{$_wc_tests_dir}/legacy/framework/helpers/class-wc-helper-coupon.php";
}
```

### phpunit.xml

```xml
<?xml version="1.0"?>
<phpunit
    bootstrap="bootstrap.php"
    backupGlobals="false"
    colors="true"
    convertErrorsToExceptions="true"
    convertNoticesToExceptions="true"
    convertWarningsToExceptions="true"
>
    <testsuites>
        <testsuite name="My WooCommerce Plugin Tests">
            <directory prefix="test-" suffix=".php">./unit/</directory>
        </testsuite>
    </testsuites>
    <filter>
        <whitelist processUncoveredFilesFromWhitelist="true">
            <directory suffix=".php">../includes</directory>
        </whitelist>
    </filter>
    <php>
        <env name="WP_TESTS_DIR" value="/tmp/wordpress-tests-lib" />
    </php>
</phpunit>
```

### wp-env Configuration for Testing

Use `@wordpress/env` for a Docker-based test environment. Create `.wp-env.json`:

```json
{
    "core": "WordPress/WordPress#6.5",
    "plugins": [
        "https://downloads.wordpress.org/plugin/woocommerce.latest-stable.zip",
        "."
    ],
    "phpVersion": "8.1",
    "env": {
        "tests": {
            "config": {
                "WP_DEBUG": true,
                "SCRIPT_DEBUG": true,
                "WP_DEBUG_LOG": true
            }
        }
    }
}
```

Run tests:

```bash
npx @wordpress/env start
npx @wordpress/env run tests-cli --env-cwd=wp-content/plugins/my-woo-plugin phpunit
```

## WooCommerce Test Helpers

### WC_Helper_Product

Create test products without manual setup:

```php
class Test_My_Plugin_Products extends WC_Unit_Test_Case {

    public function test_simple_product() {
        // Create a simple product
        $product = WC_Helper_Product::create_simple_product();

        $this->assertInstanceOf(WC_Product_Simple::class, $product);
        $this->assertEquals('simple', $product->get_type());
        $this->assertGreaterThan(0, $product->get_id());

        // Test plugin behavior with this product
        $result = my_plugin_process_product($product);
        $this->assertTrue($result);

        // Clean up
        $product->delete(true);
    }

    public function test_variable_product() {
        $product = WC_Helper_Product::create_variation_product();

        $this->assertEquals('variable', $product->get_type());
        $this->assertGreaterThan(0, count($product->get_children()));

        $variations = $product->get_available_variations();
        $this->assertNotEmpty($variations);

        $product->delete(true);
    }

    public function test_product_with_custom_meta() {
        $product = WC_Helper_Product::create_simple_product();
        $product->update_meta_data('_my_plugin_field', 'test_value');
        $product->save();

        // Reload and verify
        $loaded = wc_get_product($product->get_id());
        $this->assertEquals('test_value', $loaded->get_meta('_my_plugin_field'));

        $product->delete(true);
    }
}
```

### WC_Helper_Order

Create test orders:

```php
class Test_My_Plugin_Orders extends WC_Unit_Test_Case {

    public function test_order_processing() {
        // Create a simple order
        $order = WC_Helper_Order::create_order();

        $this->assertInstanceOf(WC_Order::class, $order);
        $this->assertEquals('pending', $order->get_status());
        $this->assertGreaterThan(0, $order->get_total());

        // Test plugin processing
        $result = my_plugin_process_order($order);
        $this->assertTrue($result);

        // Verify order meta was set
        $this->assertEquals('processed', $order->get_meta('_my_plugin_status'));

        $order->delete(true);
    }

    public function test_order_with_custom_product() {
        $product = WC_Helper_Product::create_simple_product(['regular_price' => '25.00']);
        $customer = WC_Helper_Customer::create_customer();

        $order = wc_create_order([
            'customer_id' => $customer->get_id(),
        ]);

        $order->add_product($product, 2); // Add 2 units
        $order->set_address([
            'first_name' => 'John',
            'last_name'  => 'Doe',
            'email'      => 'john@example.com',
            'address_1'  => '123 Main St',
            'city'       => 'Springfield',
            'state'      => 'IL',
            'postcode'   => '62701',
            'country'    => 'US',
        ], 'billing');

        $order->calculate_totals();
        $order->save();

        $this->assertEquals(50.00, (float) $order->get_total());
        $this->assertCount(1, $order->get_items());

        $order->delete(true);
        $product->delete(true);
        $customer->delete(true);
    }

    public function test_order_status_transitions() {
        $order = WC_Helper_Order::create_order();

        // Track status changes
        $status_changes = [];
        add_action('woocommerce_order_status_changed', function ($order_id, $old, $new) use (&$status_changes) {
            $status_changes[] = ['from' => $old, 'to' => $new];
        }, 10, 3);

        $order->update_status('processing');
        $order->update_status('completed');

        $this->assertCount(2, $status_changes);
        $this->assertEquals('processing', $status_changes[0]['to']);
        $this->assertEquals('completed', $status_changes[1]['to']);

        $order->delete(true);
    }
}
```

### Testing Payment Gateways

```php
class Test_My_Payment_Gateway extends WC_Unit_Test_Case {

    private $gateway;

    public function setUp(): void {
        parent::setUp();
        $this->gateway = new WC_Gateway_My_Payment();
    }

    public function test_gateway_properties() {
        $this->assertEquals('my_payment', $this->gateway->id);
        $this->assertNotEmpty($this->gateway->method_title);
        $this->assertContains('products', $this->gateway->supports);
        $this->assertContains('refunds', $this->gateway->supports);
    }

    public function test_form_fields_defined() {
        $this->assertArrayHasKey('enabled', $this->gateway->form_fields);
        $this->assertArrayHasKey('title', $this->gateway->form_fields);
        $this->assertArrayHasKey('testmode', $this->gateway->form_fields);
    }

    public function test_is_available_without_api_key() {
        $this->gateway->update_option('enabled', 'yes');
        $this->gateway->update_option('test_api_key', '');

        // Should not be available without API key
        $this->assertFalse($this->gateway->is_available());
    }

    public function test_process_payment_missing_token() {
        $order = WC_Helper_Order::create_order();

        // Simulate missing payment token
        $_POST['my_payment_token'] = '';

        $result = $this->gateway->process_payment($order->get_id());

        $this->assertEquals('failure', $result['result']);

        $order->delete(true);
    }

    public function test_process_refund_invalid_order() {
        $result = $this->gateway->process_refund(999999, 10.00, 'Test refund');

        $this->assertInstanceOf(WP_Error::class, $result);
    }
}
```

### Testing Shipping Methods

```php
class Test_My_Shipping_Method extends WC_Unit_Test_Case {

    private $method;

    public function setUp(): void {
        parent::setUp();
        $this->method = new WC_Shipping_My_Method();
    }

    public function test_flat_rate_calculation() {
        $this->method->update_option('cost_type', 'flat');
        $this->method->update_option('flat_cost', '10.00');
        $this->method->update_option('handling_fee', '2.00');

        $product = WC_Helper_Product::create_simple_product(['weight' => '1']);

        $package = [
            'contents' => [
                [
                    'data'       => $product,
                    'quantity'   => 1,
                    'product_id' => $product->get_id(),
                ],
            ],
            'contents_cost' => 25.00,
            'destination'   => [
                'country'  => 'US',
                'state'    => 'CA',
                'postcode' => '90210',
                'city'     => 'Beverly Hills',
            ],
        ];

        $this->method->calculate_shipping($package);

        $rates = $this->method->rates;
        $this->assertNotEmpty($rates);

        $rate = reset($rates);
        $this->assertEquals(12.00, (float) $rate->get_cost()); // 10 + 2 handling

        $product->delete(true);
    }

    public function test_free_shipping_threshold() {
        $this->method->update_option('free_shipping_threshold', '50.00');

        $product = WC_Helper_Product::create_simple_product();

        $package = [
            'contents' => [
                ['data' => $product, 'quantity' => 1],
            ],
            'contents_cost' => 75.00, // Above threshold
            'destination'   => ['country' => 'US', 'state' => 'CA', 'postcode' => '90210'],
        ];

        $this->method->calculate_shipping($package);

        $rates = $this->method->rates;
        $rate = reset($rates);
        $this->assertEquals(0, (float) $rate->get_cost());

        $product->delete(true);
    }
}
```

## Integration Testing with WP-CLI

Run integration tests using WP-CLI commands:

```bash
# Create a test product
wp wc product create --name="Test Product" --type=simple --regular_price=25 --user=admin

# Create a test order
wp wc order create --customer_id=1 --line_items='[{"product_id":42,"quantity":2}]' --user=admin

# List orders with a specific status
wp wc order list --status=processing --user=admin --format=table

# Update order status
wp wc order update 123 --status=completed --user=admin

# Delete test data
wp wc product delete 42 --force --user=admin
wp wc order delete 123 --force --user=admin
```

### Custom WP-CLI Test Command

```php
if (defined('WP_CLI') && WP_CLI) {
    WP_CLI::add_command('my-plugin test', function ($args, $assoc_args) {
        WP_CLI::log('Running My Plugin integration tests...');

        // Test 1: Create a product and process it
        $product = new WC_Product_Simple();
        $product->set_name('Integration Test Product');
        $product->set_regular_price('19.99');
        $product->save();

        WP_CLI::log("Created product #{$product->get_id()}");

        $result = my_plugin_process_product($product);
        if ($result) {
            WP_CLI::success('Product processing passed.');
        } else {
            WP_CLI::error('Product processing failed.');
        }

        // Clean up
        $product->delete(true);

        // Test 2: Order lifecycle
        $order = wc_create_order();
        $order->add_product(wc_get_product($product->get_id()), 1);
        $order->calculate_totals();
        $order->save();

        WP_CLI::log("Created order #{$order->get_id()}");

        $order->update_status('processing');
        $status = $order->get_status();

        if ($status === 'processing') {
            WP_CLI::success('Order status transition passed.');
        } else {
            WP_CLI::error("Expected 'processing', got '{$status}'.");
        }

        $order->delete(true);

        WP_CLI::success('All integration tests passed.');
    });
}
```

## E2E Testing with Playwright

### Setup

```bash
npm init playwright@latest
npm install --save-dev @playwright/test
```

### playwright.config.ts

```typescript
import { defineConfig } from '@playwright/test';

export default defineConfig({
    testDir: './tests/e2e',
    baseURL: 'http://localhost:8888',
    use: {
        httpCredentials: {
            username: 'admin',
            password: 'password',
        },
    },
    projects: [
        { name: 'chromium', use: { browserName: 'chromium' } },
    ],
});
```

### Example E2E Test

```typescript
import { test, expect } from '@playwright/test';

test.describe('My Plugin Checkout', () => {
    test('adds custom field to checkout', async ({ page }) => {
        // Add a product to cart
        await page.goto('/product/test-product/');
        await page.click('button.single_add_to_cart_button');

        // Navigate to checkout
        await page.goto('/checkout/');

        // Verify custom field exists
        const deliveryDate = page.locator('#billing_delivery_date');
        await expect(deliveryDate).toBeVisible();

        // Fill in checkout fields
        await page.fill('#billing_first_name', 'John');
        await page.fill('#billing_last_name', 'Doe');
        await page.fill('#billing_address_1', '123 Main St');
        await page.fill('#billing_city', 'Springfield');
        await page.selectOption('#billing_state', 'IL');
        await page.fill('#billing_postcode', '62701');
        await page.fill('#billing_phone', '555-0100');
        await page.fill('#billing_email', 'john@example.com');
        await page.fill('#billing_delivery_date', '2025-12-25');

        // Select payment method
        await page.click('#payment_method_my_payment');

        // Verify custom field validation works
        await page.fill('#billing_delivery_date', '2020-01-01'); // Past date
        await page.click('#place_order');

        // Should show validation error
        const error = page.locator('.woocommerce-error');
        await expect(error).toBeVisible();
    });

    test('plugin settings page loads', async ({ page }) => {
        await page.goto('/wp-admin/admin.php?page=wc-settings&tab=my_plugin');
        await expect(page.locator('h2')).toContainText('My Plugin');

        // Verify settings fields exist
        await expect(page.locator('#my_plugin_enabled')).toBeVisible();
    });
});
```

## Debug Logging with wc_get_logger()

WooCommerce provides a structured logging system:

```php
// Get the logger instance
$logger = wc_get_logger();

// Log levels (from least to most severe)
$logger->debug('Detailed debug info', ['source' => 'my-woo-plugin']);
$logger->info('General information', ['source' => 'my-woo-plugin']);
$logger->notice('Normal but significant events', ['source' => 'my-woo-plugin']);
$logger->warning('Warning conditions', ['source' => 'my-woo-plugin']);
$logger->error('Error conditions', ['source' => 'my-woo-plugin']);
$logger->critical('Critical conditions', ['source' => 'my-woo-plugin']);
$logger->alert('Action must be taken immediately', ['source' => 'my-woo-plugin']);
$logger->emergency('System is unusable', ['source' => 'my-woo-plugin']);

// Log with context
$logger->info('Payment processed', [
    'source'   => 'my-woo-plugin',
    'order_id' => $order_id,
    'amount'   => $amount,
    'gateway'  => 'my_payment',
]);
```

Log files are stored in `wp-content/uploads/wc-logs/` and viewable in WooCommerce > Status > Logs.

### Conditional Logging

Only log when debug mode is enabled:

```php
class My_Plugin {
    private function log($message, $level = 'debug', $context = []) {
        if (get_option('my_plugin_debug', 'no') !== 'yes' && $level === 'debug') {
            return;
        }

        $logger = wc_get_logger();
        $context['source'] = 'my-woo-plugin';
        $logger->log($level, $message, $context);
    }
}
```

### Using WP_DEBUG_LOG

For development, WordPress debug log writes to `wp-content/debug.log`:

```php
if (defined('WP_DEBUG') && WP_DEBUG) {
    error_log('My Plugin: ' . print_r($data, true));
}
```

Use `wc_get_logger()` in production -- never leave `error_log()` in released code.

## Mocking External APIs

```php
class Test_API_Integration extends WC_Unit_Test_Case {

    public function test_api_success_response() {
        // Mock the HTTP response
        add_filter('pre_http_request', function ($preempt, $args, $url) {
            if (strpos($url, 'api.mypayment.com') !== false) {
                return [
                    'response' => ['code' => 200],
                    'body'     => wp_json_encode([
                        'id'     => 'txn_test_123',
                        'status' => 'succeeded',
                        'amount' => 2500,
                    ]),
                ];
            }
            return $preempt;
        }, 10, 3);

        $gateway = new WC_Gateway_My_Payment();
        $order = WC_Helper_Order::create_order();

        // Set up token
        $_POST['my_payment_token'] = 'tok_test';

        $result = $gateway->process_payment($order->get_id());

        $this->assertEquals('success', $result['result']);
        $this->assertNotEmpty($result['redirect']);

        // Verify order status
        $order = wc_get_order($order->get_id());
        $this->assertTrue($order->is_paid());

        $order->delete(true);
    }

    public function test_api_failure_response() {
        add_filter('pre_http_request', function ($preempt, $args, $url) {
            if (strpos($url, 'api.mypayment.com') !== false) {
                return [
                    'response' => ['code' => 402],
                    'body'     => wp_json_encode([
                        'error' => [
                            'code'    => 'card_declined',
                            'message' => 'Your card was declined.',
                        ],
                    ]),
                ];
            }
            return $preempt;
        }, 10, 3);

        $gateway = new WC_Gateway_My_Payment();
        $order = WC_Helper_Order::create_order();

        $_POST['my_payment_token'] = 'tok_test';

        $result = $gateway->process_payment($order->get_id());

        $this->assertEquals('failure', $result['result']);

        $order = wc_get_order($order->get_id());
        $this->assertEquals('failed', $order->get_status());

        $order->delete(true);
    }
}
```
