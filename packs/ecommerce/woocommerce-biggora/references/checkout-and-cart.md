# WooCommerce Checkout and Cart

## Classic Checkout Hooks and Field Customization

The classic (shortcode-based) checkout uses the `[woocommerce_checkout]` shortcode and renders form fields via PHP templates. Even with block checkout becoming default, classic checkout remains widely used.

### Checkout Field Structure

WooCommerce organizes checkout fields into three groups:

| Group | Key | Contains |
|-------|-----|----------|
| Billing | `billing` | Billing address, email, phone |
| Shipping | `shipping` | Shipping address fields |
| Order | `order` | Order notes, additional fields |

### Adding Custom Checkout Fields

```php
// Add a custom field to the billing section
add_filter('woocommerce_checkout_fields', function ($fields) {
    $fields['billing']['billing_delivery_date'] = [
        'type'        => 'date',
        'label'       => __('Preferred Delivery Date', 'my-woo-plugin'),
        'placeholder' => '',
        'required'    => false,
        'class'       => ['form-row-wide'],
        'priority'    => 125, // After phone (priority 100)
        'clear'       => true,
    ];

    $fields['billing']['billing_company_id'] = [
        'type'        => 'text',
        'label'       => __('Company Registration Number', 'my-woo-plugin'),
        'placeholder' => __('e.g., 12345678', 'my-woo-plugin'),
        'required'    => false,
        'class'       => ['form-row-first'],
        'priority'    => 35, // After company name
    ];

    return $fields;
});

// Add a field to the order section (after order notes)
add_filter('woocommerce_checkout_fields', function ($fields) {
    $fields['order']['order_gift_wrap'] = [
        'type'  => 'checkbox',
        'label' => __('Gift wrap this order', 'my-woo-plugin'),
        'class' => ['form-row-wide'],
    ];
    return $fields;
});
```

### Field Types Available

| Type | HTML Element |
|------|-------------|
| `text` | `<input type="text">` |
| `password` | `<input type="password">` |
| `email` | `<input type="email">` |
| `tel` | `<input type="tel">` |
| `number` | `<input type="number">` |
| `date` | `<input type="date">` |
| `textarea` | `<textarea>` |
| `select` | `<select>` with `options` array |
| `radio` | Radio buttons with `options` array |
| `checkbox` | `<input type="checkbox">` |
| `country` | Country dropdown |
| `state` | State/province dropdown |

### Modifying Existing Fields

```php
add_filter('woocommerce_checkout_fields', function ($fields) {
    // Make phone number required
    $fields['billing']['billing_phone']['required'] = true;

    // Change label
    $fields['billing']['billing_company']['label'] = __('Organization Name', 'my-woo-plugin');

    // Change placeholder
    $fields['billing']['billing_postcode']['placeholder'] = __('ZIP / Postal Code', 'my-woo-plugin');

    // Reorder fields using priority
    $fields['billing']['billing_email']['priority'] = 5; // Move email to top

    // Remove a field
    unset($fields['billing']['billing_company']);

    // Change field width (CSS class)
    $fields['billing']['billing_phone']['class'] = ['form-row-first'];

    return $fields;
});

// Modify default field values
add_filter('woocommerce_checkout_get_value', function ($value, $input) {
    if ($input === 'billing_country') {
        return 'US'; // Default country
    }
    return $value;
}, 10, 2);
```

### Field Priority (Display Order)

Default billing field priorities:

| Field | Priority |
|-------|----------|
| `billing_first_name` | 10 |
| `billing_last_name` | 20 |
| `billing_company` | 30 |
| `billing_country` | 40 |
| `billing_address_1` | 50 |
| `billing_address_2` | 60 |
| `billing_city` | 70 |
| `billing_state` | 80 |
| `billing_postcode` | 90 |
| `billing_phone` | 100 |
| `billing_email` | 110 |

## woocommerce_form_field() for Custom Fields

Render checkout-style form fields anywhere:

```php
// Render a standalone checkout-style field
woocommerce_form_field('my_custom_field', [
    'type'        => 'text',
    'label'       => __('Custom Field', 'my-woo-plugin'),
    'required'    => true,
    'class'       => ['form-row-wide', 'my-custom-class'],
    'input_class' => ['input-text'],
    'placeholder' => __('Enter value...', 'my-woo-plugin'),
    'maxlength'   => 100,
    'default'     => '',
    'custom_attributes' => [
        'data-validate' => 'required',
    ],
], $current_value);

// Select field with options
woocommerce_form_field('delivery_time', [
    'type'     => 'select',
    'label'    => __('Delivery Time Slot', 'my-woo-plugin'),
    'required' => true,
    'options'  => [
        ''          => __('Select a time slot', 'my-woo-plugin'),
        'morning'   => __('Morning (9am - 12pm)', 'my-woo-plugin'),
        'afternoon' => __('Afternoon (12pm - 5pm)', 'my-woo-plugin'),
        'evening'   => __('Evening (5pm - 9pm)', 'my-woo-plugin'),
    ],
]);
```

## Cart Fee Calculation

### Adding Fees

```php
add_action('woocommerce_cart_calculate_fees', function ($cart) {
    if (is_admin() && !defined('DOING_AJAX')) {
        return;
    }

    // Fixed handling fee
    $cart->add_fee(__('Handling Fee', 'my-woo-plugin'), 3.50, true); // true = taxable

    // Percentage-based fee
    $subtotal = $cart->get_subtotal();
    $insurance_fee = $subtotal * 0.02; // 2% insurance
    $cart->add_fee(__('Shipping Insurance', 'my-woo-plugin'), $insurance_fee, false); // false = not taxable

    // Conditional fee
    $has_fragile = false;
    foreach ($cart->get_cart() as $item) {
        if ($item['data']->get_meta('_is_fragile') === 'yes') {
            $has_fragile = true;
            break;
        }
    }
    if ($has_fragile) {
        $cart->add_fee(__('Fragile Item Handling', 'my-woo-plugin'), 5.00, true);
    }

    // Negative fee (discount)
    if ($subtotal > 200) {
        $cart->add_fee(__('Bulk Order Discount', 'my-woo-plugin'), -10.00, false);
    }
});
```

### Modifying Cart Totals

```php
// Modify cart item price before calculation
add_action('woocommerce_before_calculate_totals', function ($cart) {
    if (is_admin() && !defined('DOING_AJAX')) {
        return;
    }

    foreach ($cart->get_cart() as $cart_item_key => $cart_item) {
        // Apply dynamic pricing based on quantity
        $quantity = $cart_item['quantity'];
        $product = $cart_item['data'];
        $base_price = (float) $product->get_regular_price();

        if ($quantity >= 10) {
            $product->set_price($base_price * 0.85); // 15% off for 10+
        } elseif ($quantity >= 5) {
            $product->set_price($base_price * 0.90); // 10% off for 5+
        }
    }
}, 20);
```

## Checkout Validation

### Server-Side Validation

```php
// Validate during checkout processing
add_action('woocommerce_checkout_process', function () {
    // Validate custom field
    if (empty($_POST['billing_delivery_date'])) {
        // Field not required, skip
    } else {
        $date = sanitize_text_field(wp_unslash($_POST['billing_delivery_date']));
        $timestamp = strtotime($date);

        if (!$timestamp || $timestamp < strtotime('+1 day')) {
            wc_add_notice(
                __('Delivery date must be at least 1 day from today.', 'my-woo-plugin'),
                'error'
            );
        }

        if (date('N', $timestamp) >= 6) { // Saturday or Sunday
            wc_add_notice(
                __('Delivery is not available on weekends.', 'my-woo-plugin'),
                'error'
            );
        }
    }

    // Validate cart contents
    foreach (WC()->cart->get_cart() as $cart_item) {
        $product = $cart_item['data'];
        $max_qty = (int) $product->get_meta('_max_order_qty');

        if ($max_qty > 0 && $cart_item['quantity'] > $max_qty) {
            wc_add_notice(
                sprintf(
                    __('Maximum order quantity for %s is %d.', 'my-woo-plugin'),
                    $product->get_name(),
                    $max_qty
                ),
                'error'
            );
        }
    }

    // Validate minimum order total
    $minimum = 25.00;
    if (WC()->cart->get_subtotal() < $minimum) {
        wc_add_notice(
            sprintf(
                __('Minimum order amount is %s. Your current total is %s.', 'my-woo-plugin'),
                wc_price($minimum),
                wc_price(WC()->cart->get_subtotal())
            ),
            'error'
        );
    }
});
```

### Saving Custom Checkout Data to Order

```php
// Save custom fields when order is created
add_action('woocommerce_checkout_create_order', function ($order, $data) {
    if (!empty($_POST['billing_delivery_date'])) {
        $order->update_meta_data(
            '_delivery_date',
            sanitize_text_field(wp_unslash($_POST['billing_delivery_date']))
        );
    }

    if (!empty($_POST['billing_company_id'])) {
        $order->update_meta_data(
            '_company_registration_id',
            sanitize_text_field(wp_unslash($_POST['billing_company_id']))
        );
    }

    if (!empty($_POST['order_gift_wrap'])) {
        $order->update_meta_data('_gift_wrap', 'yes');
    }
}, 10, 2);

// Display custom fields in order admin
add_action('woocommerce_admin_order_data_after_billing_address', function ($order) {
    $delivery_date = $order->get_meta('_delivery_date');
    if ($delivery_date) {
        echo '<p><strong>' . esc_html__('Delivery Date:', 'my-woo-plugin') . '</strong> ' .
             esc_html(date_i18n(get_option('date_format'), strtotime($delivery_date))) . '</p>';
    }

    $company_id = $order->get_meta('_company_registration_id');
    if ($company_id) {
        echo '<p><strong>' . esc_html__('Company Reg. No:', 'my-woo-plugin') . '</strong> ' .
             esc_html($company_id) . '</p>';
    }
});

// Display in order emails
add_action('woocommerce_email_after_order_table', function ($order, $sent_to_admin, $plain_text) {
    $delivery_date = $order->get_meta('_delivery_date');
    if ($delivery_date) {
        if ($plain_text) {
            echo "\n" . __('Delivery Date:', 'my-woo-plugin') . ' ' . date_i18n(get_option('date_format'), strtotime($delivery_date)) . "\n";
        } else {
            echo '<p><strong>' . esc_html__('Delivery Date:', 'my-woo-plugin') . '</strong> ' .
                 esc_html(date_i18n(get_option('date_format'), strtotime($delivery_date))) . '</p>';
        }
    }
}, 10, 3);
```

## Block Checkout Integration Points

### Extending Block Checkout with Server-Side Validation

```php
add_action('woocommerce_blocks_loaded', function () {
    // Register validation for block checkout
    add_action(
        'woocommerce_store_api_checkout_update_order_from_request',
        function ($order, $request) {
            $extensions = $request['extensions']['my-woo-plugin'] ?? [];

            if (!empty($extensions['delivery_date'])) {
                $date = sanitize_text_field($extensions['delivery_date']);
                $timestamp = strtotime($date);

                if (!$timestamp || $timestamp < strtotime('+1 day')) {
                    throw new \Automattic\WooCommerce\StoreApi\Exceptions\RouteException(
                        'my_plugin_invalid_date',
                        __('Delivery date must be at least 1 day from today.', 'my-woo-plugin'),
                        400
                    );
                }

                $order->update_meta_data('_delivery_date', $date);
            }

            if (!empty($extensions['gift_wrap'])) {
                $order->update_meta_data('_gift_wrap', 'yes');
            }
        },
        10,
        2
    );
});
```

### Adding Fees in Block Checkout

Fees added via `woocommerce_cart_calculate_fees` work in both classic and block checkout. The Store API returns fees in the cart response automatically.

For fees that depend on block checkout extension data (such as gift wrap toggled in the checkout), use the Store API update callback:

```php
add_action('woocommerce_blocks_loaded', function () {
    woocommerce_store_api_register_update_callback([
        'namespace' => 'my-woo-plugin',
        'callback'  => function ($data) {
            // $data contains the extension data from the frontend
            if (!empty($data['gift_wrap'])) {
                WC()->session->set('my_plugin_gift_wrap', true);
            } else {
                WC()->session->set('my_plugin_gift_wrap', false);
            }
        },
    ]);
});

// Then use the session value in the fee calculation
add_action('woocommerce_cart_calculate_fees', function ($cart) {
    if (is_admin() && !defined('DOING_AJAX')) {
        return;
    }

    if (WC()->session && WC()->session->get('my_plugin_gift_wrap')) {
        $price = (float) get_option('my_plugin_gift_wrap_price', '5.00');
        $cart->add_fee(__('Gift Wrapping', 'my-woo-plugin'), $price, true);
    }
});
```

## Order Review Section Customization

### Adding Content to the Order Review Table

```php
// Add a row to the order review totals
add_action('woocommerce_review_order_after_subtotal', function () {
    $savings = my_plugin_calculate_savings();
    if ($savings > 0) {
        echo '<tr class="my-plugin-savings">';
        echo '<th>' . esc_html__('You Save', 'my-woo-plugin') . '</th>';
        echo '<td>' . wp_kses_post(wc_price($savings)) . '</td>';
        echo '</tr>';
    }
});

// Add content before the payment methods
add_action('woocommerce_review_order_before_payment', function () {
    echo '<div class="my-plugin-trust-badges">';
    echo '<p>' . esc_html__('Secure checkout powered by SSL encryption.', 'my-woo-plugin') . '</p>';
    echo '</div>';
});

// Add content after the place order button
add_action('woocommerce_review_order_after_submit', function () {
    echo '<p class="my-plugin-guarantee">';
    echo esc_html__('30-day money-back guarantee on all orders.', 'my-woo-plugin');
    echo '</p>';
});
```

## Coupon Handling Hooks

### Custom Coupon Validation

```php
// Add custom coupon validation
add_filter('woocommerce_coupon_is_valid', function ($valid, $coupon, $discount) {
    // Restrict coupon to first-time customers
    if ($coupon->get_meta('_first_order_only') === 'yes') {
        $customer_id = get_current_user_id();
        if ($customer_id) {
            $order_count = wc_get_customer_order_count($customer_id);
            if ($order_count > 0) {
                throw new Exception(__('This coupon is for first-time customers only.', 'my-woo-plugin'));
            }
        }
    }

    // Restrict coupon to specific payment method
    $required_payment = $coupon->get_meta('_required_payment_method');
    if ($required_payment) {
        $chosen_payment = WC()->session->get('chosen_payment_method');
        if ($chosen_payment && $chosen_payment !== $required_payment) {
            throw new Exception(
                sprintf(
                    __('This coupon is only valid with %s payment.', 'my-woo-plugin'),
                    $required_payment
                )
            );
        }
    }

    return $valid;
}, 10, 3);

// Add custom coupon data fields in admin
add_action('woocommerce_coupon_options', function ($coupon_id, $coupon) {
    woocommerce_wp_checkbox([
        'id'          => '_first_order_only',
        'label'       => __('First order only', 'my-woo-plugin'),
        'description' => __('Restrict to customers who have not placed any orders.', 'my-woo-plugin'),
        'value'       => $coupon->get_meta('_first_order_only'),
    ]);
}, 10, 2);

// Save custom coupon fields
add_action('woocommerce_coupon_options_save', function ($post_id, $coupon) {
    $first_order = isset($_POST['_first_order_only']) ? 'yes' : 'no';
    $coupon->update_meta_data('_first_order_only', $first_order);
    $coupon->save();
}, 10, 2);
```

### Coupon Display Hooks

```php
// Modify coupon display on cart/checkout
add_filter('woocommerce_cart_totals_coupon_label', function ($label, $coupon) {
    if ($coupon->get_discount_type() === 'percent') {
        return sprintf(
            __('Coupon: %s (%s%% off)', 'my-woo-plugin'),
            $coupon->get_code(),
            $coupon->get_amount()
        );
    }
    return $label;
}, 10, 2);

// Add message after coupon is applied
add_action('woocommerce_applied_coupon', function ($coupon_code) {
    $coupon = new WC_Coupon($coupon_code);
    $remaining = $coupon->get_usage_limit() - $coupon->get_usage_count();

    if ($coupon->get_usage_limit() > 0 && $remaining <= 5) {
        wc_add_notice(
            sprintf(__('Hurry! Only %d uses of this coupon remain.', 'my-woo-plugin'), $remaining),
            'notice'
        );
    }
});
```

## Cart Page Customization

### Controlling Cart Behavior

```php
// Redirect to checkout after adding to cart
add_filter('woocommerce_add_to_cart_redirect', function ($url) {
    return wc_get_checkout_url();
});

// Prevent certain product combinations in cart
add_filter('woocommerce_add_to_cart_validation', function ($passed, $product_id, $quantity) {
    $product = wc_get_product($product_id);

    // Prevent mixing digital and physical products
    foreach (WC()->cart->get_cart() as $cart_item) {
        $cart_product = $cart_item['data'];
        if ($product->is_virtual() !== $cart_product->is_virtual()) {
            wc_add_notice(
                __('Digital and physical products cannot be purchased together.', 'my-woo-plugin'),
                'error'
            );
            return false;
        }
    }

    return $passed;
}, 10, 3);

// Empty cart before adding specific product (e.g., subscription)
add_filter('woocommerce_add_to_cart_validation', function ($passed, $product_id) {
    $product = wc_get_product($product_id);
    if ($product->get_meta('_exclusive_cart') === 'yes') {
        WC()->cart->empty_cart();
        wc_add_notice(__('Cart cleared. This product must be purchased separately.', 'my-woo-plugin'), 'notice');
    }
    return $passed;
}, 10, 2);
```

### Cross-Sells and Upsells

```php
// Modify cross-sell display on cart page
add_filter('woocommerce_cross_sells_total', function ($total) {
    return 4; // Show 4 cross-sell products
});

add_filter('woocommerce_cross_sells_columns', function ($columns) {
    return 4;
});

// Custom cross-sell logic
add_filter('woocommerce_cart_crosssell_ids', function ($cross_sells, $cart) {
    // Add products from the same category as cart items
    $category_ids = [];
    foreach ($cart->get_cart() as $item) {
        $terms = get_the_terms($item['product_id'], 'product_cat');
        if ($terms) {
            foreach ($terms as $term) {
                $category_ids[] = $term->term_id;
            }
        }
    }

    if (!empty($category_ids)) {
        $related = wc_get_products([
            'category'  => $category_ids,
            'limit'     => 8,
            'exclude'   => array_column($cart->get_cart(), 'product_id'),
            'return'    => 'ids',
            'orderby'   => 'rand',
        ]);
        $cross_sells = array_unique(array_merge($cross_sells, $related));
    }

    return $cross_sells;
}, 10, 2);
```
