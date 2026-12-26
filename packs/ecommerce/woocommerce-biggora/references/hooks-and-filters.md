# WooCommerce Hooks and Filters

## Hook System Fundamentals

WooCommerce builds on WordPress's hook system. Every significant event in WooCommerce fires one or more hooks that plugins can attach to.

### Registering Hooks

```php
// Action: execute code at a specific point
add_action('woocommerce_new_order', 'my_function', 10, 1);

// Filter: modify a value and return it
add_filter('woocommerce_product_get_price', 'my_price_filter', 10, 2);
```

Parameters:
- **Hook name** -- The event to listen for.
- **Callback** -- Function or method to execute.
- **Priority** -- Execution order (default 10). Lower numbers run first.
- **Accepted args** -- Number of arguments the callback accepts (default 1).

### Priority System

Priority determines execution order when multiple callbacks attach to the same hook:

```php
// Runs first (priority 5)
add_filter('woocommerce_product_get_price', 'apply_wholesale_discount', 5, 2);

// Runs second (priority 10, default)
add_filter('woocommerce_product_get_price', 'apply_membership_discount', 10, 2);

// Runs last (priority 99)
add_filter('woocommerce_product_get_price', 'enforce_minimum_price', 99, 2);
```

Use priority ranges intentionally:

| Range | Use Case |
|-------|----------|
| 1--5 | Pre-processing, data normalization |
| 6--9 | Early modifications |
| 10 | Default. Most hooks. |
| 11--20 | Modifications after default processing |
| 50--99 | Late processing, override other plugins |
| 100+ | Final checks, logging, telemetry |

### Removing Hooks

Remove hooks added by WooCommerce or other plugins:

```php
// Remove a specific callback
remove_action('woocommerce_after_single_product_summary', 'woocommerce_output_related_products', 20);

// Remove inside a class (must have access to the object instance)
remove_action('woocommerce_checkout_process', [$instance, 'validate_checkout'], 10);
```

To remove a hook added by a class, access the same object instance. This is why WooCommerce stores its main instance via `WC()` and most gateway classes are accessible via `WC()->payment_gateways()->get_available_payment_gateways()`.

---

## Product Hooks

### Adding Product Data Fields

Add custom fields to the product editor:

```php
// Add a field to the General tab
add_action('woocommerce_product_options_general_product_data', function () {
    woocommerce_wp_text_input([
        'id'          => '_custom_product_field',
        'label'       => __('Custom Field', 'my-woo-plugin'),
        'desc_tip'    => true,
        'description' => __('Enter a custom value for this product.', 'my-woo-plugin'),
        'type'        => 'text',
    ]);
});

// Save the custom field value
add_action('woocommerce_process_product_meta', function ($post_id) {
    $value = isset($_POST['_custom_product_field'])
        ? sanitize_text_field(wp_unslash($_POST['_custom_product_field']))
        : '';
    update_post_meta($post_id, '_custom_product_field', $value);
});
```

### Product Data Tabs

Add a custom tab to the product editor:

```php
// Register the tab
add_filter('woocommerce_product_data_tabs', function ($tabs) {
    $tabs['my_custom_tab'] = [
        'label'    => __('My Custom Tab', 'my-woo-plugin'),
        'target'   => 'my_custom_product_data',
        'class'    => ['show_if_simple', 'show_if_variable'],
        'priority' => 21,
    ];
    return $tabs;
});

// Render the tab content
add_action('woocommerce_product_data_panels', function () {
    echo '<div id="my_custom_product_data" class="panel woocommerce_options_panel">';
    woocommerce_wp_text_input([
        'id'    => '_my_tab_field',
        'label' => __('Tab Field', 'my-woo-plugin'),
    ]);
    echo '</div>';
});

// Save tab fields
add_action('woocommerce_process_product_meta', function ($post_id) {
    if (isset($_POST['_my_tab_field'])) {
        update_post_meta($post_id, '_my_tab_field', sanitize_text_field(wp_unslash($_POST['_my_tab_field'])));
    }
});
```

### Product Display Hooks

| Hook | Location | Type |
|------|----------|------|
| `woocommerce_before_single_product` | Before product page | Action |
| `woocommerce_before_single_product_summary` | Before title/price/add-to-cart | Action |
| `woocommerce_single_product_summary` | Title, price, excerpt, add-to-cart | Action |
| `woocommerce_after_single_product_summary` | After main product content | Action |
| `woocommerce_after_single_product` | After product page | Action |
| `woocommerce_product_thumbnails` | In product gallery | Action |
| `woocommerce_short_description` | Product short description | Filter |

### Product Price Filters

```php
// Modify product price dynamically
add_filter('woocommerce_product_get_price', function ($price, $product) {
    // Apply a 10% discount for logged-in users
    if (is_user_logged_in()) {
        $price = $price * 0.9;
    }
    return $price;
}, 10, 2);

// Also filter the variation price for variable products
add_filter('woocommerce_product_variation_get_price', function ($price, $variation) {
    if (is_user_logged_in()) {
        $price = $price * 0.9;
    }
    return $price;
}, 10, 2);
```

### Product Visibility and Query Filters

```php
// Modify the main product query
add_action('woocommerce_product_query', function ($query) {
    // Exclude products from a specific category
    $tax_query = $query->get('tax_query') ?: [];
    $tax_query[] = [
        'taxonomy' => 'product_cat',
        'field'    => 'slug',
        'terms'    => ['hidden-category'],
        'operator' => 'NOT IN',
    ];
    $query->set('tax_query', $tax_query);
});

// Filter products shown in related products
add_filter('woocommerce_related_products', function ($related_posts, $product_id, $args) {
    // Custom logic to determine related products
    return $related_posts;
}, 10, 3);
```

---

## Cart Hooks

### Adding Items to Cart

```php
// Validate before adding to cart
add_filter('woocommerce_add_to_cart_validation', function ($passed, $product_id, $quantity) {
    $product = wc_get_product($product_id);
    $min_qty = $product->get_meta('_minimum_order_qty');

    if ($min_qty && $quantity < $min_qty) {
        wc_add_notice(
            sprintf(__('Minimum order quantity for %s is %d.', 'my-woo-plugin'), $product->get_name(), $min_qty),
            'error'
        );
        return false;
    }
    return $passed;
}, 10, 3);

// Add custom data to cart item
add_filter('woocommerce_add_cart_item_data', function ($cart_item_data, $product_id) {
    if (isset($_POST['gift_message'])) {
        $cart_item_data['gift_message'] = sanitize_textarea_field(wp_unslash($_POST['gift_message']));
    }
    return $cart_item_data;
}, 10, 2);
```

### Cart Calculation Hooks

```php
// Add a fee to the cart
add_action('woocommerce_cart_calculate_fees', function ($cart) {
    if (is_admin() && !defined('DOING_AJAX')) {
        return;
    }

    $total = $cart->get_subtotal();

    // Add handling fee for orders under $50
    if ($total < 50) {
        $cart->add_fee(__('Handling Fee', 'my-woo-plugin'), 5.00, true); // true = taxable
    }
});

// Modify cart item price before totals are calculated
add_action('woocommerce_before_calculate_totals', function ($cart) {
    if (is_admin() && !defined('DOING_AJAX')) {
        return;
    }

    foreach ($cart->get_cart() as $cart_item) {
        // Apply dynamic pricing logic
        if (isset($cart_item['custom_price'])) {
            $cart_item['data']->set_price($cart_item['custom_price']);
        }
    }
}, 20);
```

### Cart Display Hooks

| Hook | Location | Type |
|------|----------|------|
| `woocommerce_before_cart` | Before cart table | Action |
| `woocommerce_after_cart` | After cart table | Action |
| `woocommerce_cart_contents` | Inside cart table (after items) | Action |
| `woocommerce_after_cart_item_name` | After item name in cart | Action |
| `woocommerce_cart_item_price` | Cart item unit price | Filter |
| `woocommerce_cart_item_subtotal` | Cart item line total | Filter |
| `woocommerce_cart_item_quantity` | Cart item quantity input | Filter |

### Cart Item Display Filter

```php
// Display custom cart item data
add_filter('woocommerce_get_item_data', function ($item_data, $cart_item) {
    if (isset($cart_item['gift_message'])) {
        $item_data[] = [
            'key'     => __('Gift Message', 'my-woo-plugin'),
            'value'   => $cart_item['gift_message'],
            'display' => esc_html($cart_item['gift_message']),
        ];
    }
    return $item_data;
}, 10, 2);
```

---

## Checkout Hooks

### Checkout Field Manipulation

```php
// Add custom checkout field
add_filter('woocommerce_checkout_fields', function ($fields) {
    $fields['billing']['billing_vat_number'] = [
        'type'        => 'text',
        'label'       => __('VAT Number', 'my-woo-plugin'),
        'placeholder' => __('EU VAT Number', 'my-woo-plugin'),
        'required'    => false,
        'class'       => ['form-row-wide'],
        'priority'    => 120,
    ];
    return $fields;
});

// Validate checkout fields
add_action('woocommerce_checkout_process', function () {
    if (!empty($_POST['billing_vat_number'])) {
        $vat = sanitize_text_field(wp_unslash($_POST['billing_vat_number']));
        if (!preg_match('/^[A-Z]{2}[0-9A-Z]{2,12}$/', $vat)) {
            wc_add_notice(__('Invalid VAT number format.', 'my-woo-plugin'), 'error');
        }
    }
});

// Save custom checkout field to order meta
add_action('woocommerce_checkout_create_order', function ($order, $data) {
    if (!empty($_POST['billing_vat_number'])) {
        $order->update_meta_data('_billing_vat_number', sanitize_text_field(wp_unslash($_POST['billing_vat_number'])));
    }
}, 10, 2);
```

### Checkout Process Hooks (in order of execution)

1. `woocommerce_checkout_process` -- Validate form data before order creation.
2. `woocommerce_checkout_create_order` -- Modify the order object before save.
3. `woocommerce_checkout_create_order_line_item` -- Modify each line item.
4. `woocommerce_checkout_order_created` -- Fires after the order is saved but before payment.
5. `woocommerce_checkout_order_processed` -- Fires after payment processing.

### Checkout Display Hooks

| Hook | Location |
|------|----------|
| `woocommerce_before_checkout_form` | Before the checkout form |
| `woocommerce_checkout_before_customer_details` | Before billing/shipping fields |
| `woocommerce_checkout_after_customer_details` | After billing/shipping fields |
| `woocommerce_checkout_before_order_review` | Before order summary |
| `woocommerce_checkout_after_order_review` | After order summary |
| `woocommerce_review_order_before_submit` | Before place order button |
| `woocommerce_review_order_after_submit` | After place order button |
| `woocommerce_checkout_order_review` | Order review section |

---

## Order Hooks

### Order Lifecycle

```php
// New order created
add_action('woocommerce_new_order', function ($order_id, $order) {
    // Perform initial processing
    $logger = wc_get_logger();
    $logger->info("New order #{$order_id} created.", ['source' => 'my-woo-plugin']);
}, 10, 2);

// Order status changed
add_action('woocommerce_order_status_changed', function ($order_id, $old_status, $new_status, $order) {
    if ($new_status === 'completed') {
        // Grant access to digital content, trigger external API, etc.
    }
}, 10, 4);

// Specific status transition
add_action('woocommerce_order_status_processing_to_completed', function ($order_id, $order) {
    // Fires only when status changes from processing to completed
}, 10, 2);

// Payment completed
add_action('woocommerce_payment_complete', function ($order_id) {
    $order = wc_get_order($order_id);
    // Send data to external service, update inventory in external system, etc.
});
```

### Order Meta and Data

```php
// Add data to order after checkout (HPOS-compatible)
add_action('woocommerce_checkout_create_order', function ($order, $data) {
    $order->update_meta_data('_my_plugin_processed', 'no');
    $order->update_meta_data('_my_plugin_source', 'web');
}, 10, 2);

// Read order meta (HPOS-compatible)
$order = wc_get_order($order_id);
$processed = $order->get_meta('_my_plugin_processed');

// Query orders by meta (HPOS-compatible)
$orders = wc_get_orders([
    'meta_key'   => '_my_plugin_processed',
    'meta_value' => 'no',
    'limit'      => 50,
]);
```

### Order Item Hooks

```php
// Add custom meta to order items
add_action('woocommerce_checkout_create_order_line_item', function ($item, $cart_item_key, $values, $order) {
    if (isset($values['gift_message'])) {
        $item->add_meta_data(__('Gift Message', 'my-woo-plugin'), $values['gift_message'], true);
    }
}, 10, 4);

// Modify order item display in admin
add_action('woocommerce_after_order_itemmeta', function ($item_id, $item, $product) {
    $gift_message = $item->get_meta('Gift Message');
    if ($gift_message) {
        echo '<p class="gift-message"><strong>' . esc_html__('Gift:', 'my-woo-plugin') . '</strong> ' . esc_html($gift_message) . '</p>';
    }
}, 10, 3);
```

---

## Admin Hooks

### Order Admin Page

```php
// Add content after billing address in order admin
add_action('woocommerce_admin_order_data_after_billing_address', function ($order) {
    $vat = $order->get_meta('_billing_vat_number');
    if ($vat) {
        echo '<p><strong>' . esc_html__('VAT Number:', 'my-woo-plugin') . '</strong> ' . esc_html($vat) . '</p>';
    }
});

// Add content after shipping address in order admin
add_action('woocommerce_admin_order_data_after_shipping_address', function ($order) {
    $delivery_notes = $order->get_meta('_delivery_notes');
    if ($delivery_notes) {
        echo '<p><strong>' . esc_html__('Delivery Notes:', 'my-woo-plugin') . '</strong> ' . esc_html($delivery_notes) . '</p>';
    }
});

// Add order meta box
add_action('add_meta_boxes', function () {
    add_meta_box(
        'my-plugin-order-meta',
        __('My Plugin Data', 'my-woo-plugin'),
        function ($post_or_order) {
            $order = ($post_or_order instanceof WP_Post)
                ? wc_get_order($post_or_order->ID)
                : $post_or_order;

            if (!$order) return;

            echo '<p>' . esc_html($order->get_meta('_my_plugin_data')) . '</p>';
        },
        wc_get_page_screen_id('shop-order'),
        'side',
        'default'
    );
});
```

### Admin Notices

```php
// Display admin notice
add_action('admin_notices', function () {
    if (!current_user_can('manage_woocommerce')) {
        return;
    }

    $api_key = get_option('my_plugin_api_key', '');
    if (empty($api_key)) {
        echo '<div class="notice notice-warning is-dismissible">';
        echo '<p>' . sprintf(
            // translators: %s is the settings page URL
            esc_html__('My WooCommerce Plugin: Please configure your API key in %s.', 'my-woo-plugin'),
            '<a href="' . esc_url(admin_url('admin.php?page=wc-settings&tab=integration&section=my-woo-plugin')) . '">' .
            esc_html__('Settings', 'my-woo-plugin') . '</a>'
        ) . '</p>';
        echo '</div>';
    }
});
```

---

## Email Hooks

### Modifying Order Emails

```php
// Add content before the order table in emails
add_action('woocommerce_email_before_order_table', function ($order, $sent_to_admin, $plain_text, $email) {
    if ($email->id === 'customer_completed_order') {
        echo '<h2>' . esc_html__('Thank you for your purchase!', 'my-woo-plugin') . '</h2>';
        echo '<p>' . esc_html__('Your order has been shipped and is on its way.', 'my-woo-plugin') . '</p>';
    }
}, 10, 4);

// Add content after the order table
add_action('woocommerce_email_after_order_table', function ($order, $sent_to_admin, $plain_text, $email) {
    $tracking = $order->get_meta('_tracking_number');
    if ($tracking) {
        echo '<p><strong>' . esc_html__('Tracking Number:', 'my-woo-plugin') . '</strong> ' . esc_html($tracking) . '</p>';
    }
}, 10, 4);

// Add custom email header content
add_action('woocommerce_email_order_details', function ($order, $sent_to_admin, $plain_text, $email) {
    // Add custom content in the order details section
}, 10, 4);
```

### Custom Email Classes

Register a custom email type:

```php
add_filter('woocommerce_email_classes', function ($emails) {
    $emails['My_Custom_Email'] = new My_Custom_Email();
    return $emails;
});

class My_Custom_Email extends WC_Email {
    public function __construct() {
        $this->id             = 'my_custom_email';
        $this->title          = __('Custom Notification', 'my-woo-plugin');
        $this->description    = __('Sent when a custom event occurs.', 'my-woo-plugin');
        $this->heading        = __('Custom Notification', 'my-woo-plugin');
        $this->subject        = __('[{site_title}] Custom Notification for Order #{order_number}', 'my-woo-plugin');
        $this->template_html  = 'emails/custom-notification.php';
        $this->template_plain = 'emails/plain/custom-notification.php';
        $this->template_base  = MY_WOO_PLUGIN_PATH . 'templates/';
        $this->customer_email = true;

        // Trigger on custom action
        add_action('my_plugin_custom_event', [$this, 'trigger'], 10, 2);

        parent::__construct();
    }

    public function trigger($order_id, $order = null) {
        if ($order_id && !is_a($order, 'WC_Order')) {
            $order = wc_get_order($order_id);
        }

        if (!$order) return;

        $this->object = $order;
        $this->recipient = $order->get_billing_email();

        if (!$this->is_enabled() || !$this->get_recipient()) {
            return;
        }

        $this->send(
            $this->get_recipient(),
            $this->get_subject(),
            $this->get_content(),
            $this->get_headers(),
            $this->get_attachments()
        );
    }

    public function get_content_html() {
        return wc_get_template_html(
            $this->template_html,
            [
                'order'              => $this->object,
                'email_heading'      => $this->get_heading(),
                'additional_content' => $this->get_additional_content(),
                'sent_to_admin'      => false,
                'plain_text'         => false,
                'email'              => $this,
            ],
            '',
            $this->template_base
        );
    }

    public function get_content_plain() {
        return wc_get_template_html(
            $this->template_plain,
            [
                'order'              => $this->object,
                'email_heading'      => $this->get_heading(),
                'additional_content' => $this->get_additional_content(),
                'sent_to_admin'      => false,
                'plain_text'         => true,
                'email'              => $this,
            ],
            '',
            $this->template_base
        );
    }
}
```

---

## Shipping and Tax Hooks

```php
// Modify available shipping methods
add_filter('woocommerce_package_rates', function ($rates, $package) {
    // Remove free shipping if cart has specific product category
    foreach ($package['contents'] as $item) {
        if (has_term('heavy-items', 'product_cat', $item['product_id'])) {
            unset($rates['free_shipping:1']);
            break;
        }
    }
    return $rates;
}, 10, 2);

// Modify tax calculation
add_filter('woocommerce_calc_tax', function ($taxes, $price, $rates, $price_includes_tax, $suppress_rounding) {
    // Custom tax calculation logic
    return $taxes;
}, 10, 5);
```

---

## REST API Hooks

```php
// Modify REST API response for products
add_filter('woocommerce_rest_prepare_product_object', function ($response, $product, $request) {
    $response->data['custom_field'] = $product->get_meta('_custom_product_field');
    return $response;
}, 10, 3);

// Modify REST API response for orders
add_filter('woocommerce_rest_prepare_shop_order_object', function ($response, $order, $request) {
    $response->data['vat_number'] = $order->get_meta('_billing_vat_number');
    return $response;
}, 10, 3);

// Add custom data to REST API product creation
add_action('woocommerce_rest_insert_product_object', function ($product, $request, $creating) {
    if (isset($request['custom_field'])) {
        $product->update_meta_data('_custom_product_field', sanitize_text_field($request['custom_field']));
        $product->save();
    }
}, 10, 3);
```

---

## Coupon Hooks

```php
// Add custom coupon type
add_filter('woocommerce_coupon_discount_types', function ($types) {
    $types['custom_discount'] = __('Custom Discount', 'my-woo-plugin');
    return $types;
});

// Validate coupon
add_filter('woocommerce_coupon_is_valid', function ($valid, $coupon, $discount) {
    if ($coupon->get_discount_type() === 'custom_discount') {
        // Custom validation logic
        $min_items = $coupon->get_meta('_min_items');
        if ($min_items && WC()->cart->get_cart_contents_count() < $min_items) {
            throw new Exception(__('This coupon requires a minimum number of items.', 'my-woo-plugin'));
        }
    }
    return $valid;
}, 10, 3);

// Calculate custom coupon discount
add_filter('woocommerce_coupon_get_discount_amount', function ($discount, $discounting_amount, $cart_item, $single, $coupon) {
    if ($coupon->get_discount_type() === 'custom_discount') {
        // Custom discount calculation
        $discount = $discounting_amount * 0.15; // 15% off
    }
    return $discount;
}, 10, 5);
```

---

## Account and Login Hooks

```php
// Add content to My Account page
add_action('woocommerce_account_dashboard', function () {
    echo '<h3>' . esc_html__('My Plugin Dashboard', 'my-woo-plugin') . '</h3>';
    // Display custom account content
});

// Add custom My Account tab
add_filter('woocommerce_account_menu_items', function ($items) {
    $items['my-plugin'] = __('My Plugin', 'my-woo-plugin');
    return $items;
});

add_action('woocommerce_account_my-plugin_endpoint', function () {
    // Display content for the custom tab
    wc_get_template('myaccount/my-plugin.php', [], 'my-woo-plugin/', MY_WOO_PLUGIN_PATH . 'templates/');
});

// Register the endpoint for the custom tab
add_action('init', function () {
    add_rewrite_endpoint('my-plugin', EP_ROOT | EP_PAGES);
});

// Add query var
add_filter('query_vars', function ($vars) {
    $vars[] = 'my-plugin';
    return $vars;
});
```

---

## Useful Filter Reference Table

| Filter | Return Type | Description |
|--------|-------------|-------------|
| `woocommerce_currency` | `string` | Active currency code |
| `woocommerce_currencies` | `array` | List of available currencies |
| `woocommerce_product_get_price` | `string` | Product price |
| `woocommerce_get_price_html` | `string` | Formatted price HTML |
| `woocommerce_cart_item_name` | `string` | Item name in cart |
| `woocommerce_checkout_fields` | `array` | All checkout form fields |
| `woocommerce_order_number` | `string` | Display order number |
| `woocommerce_available_payment_gateways` | `array` | Active payment gateways |
| `woocommerce_package_rates` | `array` | Available shipping rates |
| `woocommerce_email_recipient_{email_id}` | `string` | Email recipient |
| `woocommerce_email_subject_{email_id}` | `string` | Email subject line |
| `woocommerce_add_to_cart_validation` | `bool` | Allow/block add to cart |
| `woocommerce_coupon_is_valid` | `bool` | Allow/block coupon usage |
| `woocommerce_order_button_text` | `string` | Place order button text |
| `woocommerce_registration_redirect` | `string` | Redirect URL after registration |
