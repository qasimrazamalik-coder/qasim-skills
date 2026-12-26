# WooCommerce Shipping Method Development

## WC_Shipping_Method Class Extension

Shipping methods extend `WC_Shipping_Method` and register with WooCommerce via the `woocommerce_shipping_methods` filter:

```php
add_filter('woocommerce_shipping_methods', function ($methods) {
    $methods['my_shipping'] = 'WC_Shipping_My_Method';
    return $methods;
});
```

### Class Structure

```php
class WC_Shipping_My_Method extends WC_Shipping_Method {

    public function __construct($instance_id = 0) {
        $this->id                 = 'my_shipping';
        $this->instance_id        = absint($instance_id);
        $this->method_title       = __('My Shipping Method', 'my-woo-plugin');
        $this->method_description = __('Custom shipping rates from My Shipping Provider.', 'my-woo-plugin');
        $this->supports           = [
            'shipping-zones',
            'instance-settings',
            'instance-settings-modal',
        ];

        $this->init();
    }

    public function init() {
        $this->init_form_fields();
        $this->init_settings();

        $this->title    = $this->get_option('title');
        $this->enabled  = $this->get_option('enabled');
        $this->tax_status = $this->get_option('tax_status');

        add_action('woocommerce_update_options_shipping_' . $this->id, [$this, 'process_admin_options']);
    }
}
```

## init_form_fields()

Define instance-level settings for the shipping method. These appear when configuring the method within a shipping zone:

```php
public function init_form_fields() {
    $this->instance_form_fields = [
        'title' => [
            'title'       => __('Method Title', 'my-woo-plugin'),
            'type'        => 'text',
            'description' => __('Title displayed to the customer during checkout.', 'my-woo-plugin'),
            'default'     => __('My Shipping', 'my-woo-plugin'),
        ],
        'tax_status' => [
            'title'   => __('Tax Status', 'my-woo-plugin'),
            'type'    => 'select',
            'default' => 'taxable',
            'options' => [
                'taxable' => __('Taxable', 'my-woo-plugin'),
                'none'    => __('None', 'my-woo-plugin'),
            ],
        ],
        'cost_type' => [
            'title'   => __('Cost Calculation', 'my-woo-plugin'),
            'type'    => 'select',
            'default' => 'flat',
            'options' => [
                'flat'   => __('Flat rate', 'my-woo-plugin'),
                'weight' => __('Per weight unit', 'my-woo-plugin'),
                'item'   => __('Per item', 'my-woo-plugin'),
                'api'    => __('Real-time API rates', 'my-woo-plugin'),
            ],
        ],
        'flat_cost' => [
            'title'       => __('Flat Rate Cost', 'my-woo-plugin'),
            'type'        => 'price',
            'default'     => '10.00',
            'description' => __('Fixed shipping cost.', 'my-woo-plugin'),
        ],
        'per_weight_cost' => [
            'title'       => __('Cost Per Weight Unit', 'my-woo-plugin'),
            'type'        => 'price',
            'default'     => '2.00',
            'description' => __('Cost multiplied by total package weight.', 'my-woo-plugin'),
        ],
        'per_item_cost' => [
            'title'       => __('Cost Per Item', 'my-woo-plugin'),
            'type'        => 'price',
            'default'     => '1.50',
            'description' => __('Cost multiplied by the number of items.', 'my-woo-plugin'),
        ],
        'handling_fee' => [
            'title'       => __('Handling Fee', 'my-woo-plugin'),
            'type'        => 'price',
            'default'     => '0.00',
            'description' => __('Additional fee added to every shipment.', 'my-woo-plugin'),
        ],
        'free_shipping_threshold' => [
            'title'       => __('Free Shipping Threshold', 'my-woo-plugin'),
            'type'        => 'price',
            'default'     => '',
            'description' => __('Cart subtotal for free shipping. Leave empty to disable.', 'my-woo-plugin'),
        ],
        'api_key' => [
            'title'       => __('API Key', 'my-woo-plugin'),
            'type'        => 'text',
            'default'     => '',
            'description' => __('Required for real-time API rate calculation.', 'my-woo-plugin'),
        ],
        'fallback_cost' => [
            'title'       => __('Fallback Cost', 'my-woo-plugin'),
            'type'        => 'price',
            'default'     => '15.00',
            'description' => __('Cost used when API is unavailable.', 'my-woo-plugin'),
        ],
    ];
}
```

## calculate_shipping() Implementation

The `calculate_shipping()` method receives a package (items, destination, origin) and adds rates:

```php
public function calculate_shipping($package = []) {
    $cost_type = $this->get_option('cost_type', 'flat');

    // Check free shipping threshold
    $free_threshold = $this->get_option('free_shipping_threshold');
    if (!empty($free_threshold)) {
        $cart_subtotal = $package['contents_cost'] ?? 0;
        if ($cart_subtotal >= (float) $free_threshold) {
            $this->add_rate([
                'id'      => $this->get_rate_id(),
                'label'   => $this->title . ' (' . __('Free', 'my-woo-plugin') . ')',
                'cost'    => 0,
                'package' => $package,
            ]);
            return;
        }
    }

    $cost = 0;

    switch ($cost_type) {
        case 'flat':
            $cost = (float) $this->get_option('flat_cost', 10.00);
            break;

        case 'weight':
            $total_weight = 0;
            foreach ($package['contents'] as $item) {
                $product = $item['data'];
                $total_weight += (float) $product->get_weight() * $item['quantity'];
            }
            $cost = $total_weight * (float) $this->get_option('per_weight_cost', 2.00);
            break;

        case 'item':
            $total_items = 0;
            foreach ($package['contents'] as $item) {
                $total_items += $item['quantity'];
            }
            $cost = $total_items * (float) $this->get_option('per_item_cost', 1.50);
            break;

        case 'api':
            $cost = $this->get_api_rates($package);
            if ($cost === false) {
                // API failed, use fallback
                $cost = (float) $this->get_option('fallback_cost', 15.00);
            }
            break;
    }

    // Add handling fee
    $handling_fee = (float) $this->get_option('handling_fee', 0.00);
    $cost += $handling_fee;

    $this->add_rate([
        'id'      => $this->get_rate_id(),
        'label'   => $this->title,
        'cost'    => $cost,
        'package' => $package,
    ]);
}
```

### Adding Multiple Rates

A single shipping method can offer multiple service levels:

```php
public function calculate_shipping($package = []) {
    $rates = $this->get_api_rates($package);

    if (empty($rates)) {
        // Fallback rate
        $this->add_rate([
            'id'    => $this->get_rate_id('standard'),
            'label' => __('Standard Shipping', 'my-woo-plugin'),
            'cost'  => (float) $this->get_option('fallback_cost', 15.00),
        ]);
        return;
    }

    foreach ($rates as $rate) {
        $meta_data = [
            'estimated_delivery' => $rate['delivery_days'] . ' ' . __('business days', 'my-woo-plugin'),
            'carrier'            => $rate['carrier'],
            'service_code'       => $rate['service_code'],
        ];

        $this->add_rate([
            'id'        => $this->get_rate_id($rate['service_code']),
            'label'     => $rate['service_name'],
            'cost'      => $rate['price'],
            'meta_data' => $meta_data,
        ]);
    }
}
```

## Shipping Zones and Instances

WooCommerce shipping zones define geographic regions and assign shipping methods. Each zone can have multiple instances of the same method with different settings.

### How Zones Work

1. Customer enters their shipping address at checkout.
2. WooCommerce matches the address to a zone (country, state, postcode).
3. Shipping methods configured for that zone are offered.
4. If no zone matches, the "Rest of the World" zone is used.

### Instance IDs

Each shipping method within a zone has a unique instance ID. Access instance settings via `$this->instance_id`:

```php
public function __construct($instance_id = 0) {
    $this->instance_id = absint($instance_id);
    // Instance settings are stored under 'woocommerce_my_shipping_' . $instance_id . '_settings'
}
```

## Real-Time Rate APIs

### Fetching Rates from a Carrier API

```php
private function get_api_rates($package) {
    $api_key = $this->get_option('api_key');
    if (empty($api_key)) {
        return false;
    }

    // Build request payload
    $destination = $package['destination'];
    $origin = $this->get_origin_address();

    // Calculate package dimensions
    $total_weight = 0;
    $items = [];
    foreach ($package['contents'] as $item) {
        $product = $item['data'];
        $total_weight += (float) $product->get_weight() * $item['quantity'];
        $items[] = [
            'weight'   => (float) $product->get_weight(),
            'length'   => (float) $product->get_length(),
            'width'    => (float) $product->get_width(),
            'height'   => (float) $product->get_height(),
            'quantity' => $item['quantity'],
            'value'    => $product->get_price() * $item['quantity'],
        ];
    }

    $request_body = [
        'origin'      => [
            'postal_code' => $origin['postcode'],
            'country'     => $origin['country'],
            'state'       => $origin['state'],
            'city'        => $origin['city'],
        ],
        'destination' => [
            'postal_code' => $destination['postcode'],
            'country'     => $destination['country'],
            'state'       => $destination['state'],
            'city'        => $destination['city'],
        ],
        'weight'      => $total_weight,
        'weight_unit' => get_option('woocommerce_weight_unit'),
        'items'       => $items,
        'currency'    => get_woocommerce_currency(),
    ];

    // Check cache first
    $cache_key = 'my_shipping_rates_' . md5(wp_json_encode($request_body));
    $cached = get_transient($cache_key);
    if ($cached !== false) {
        return $cached;
    }

    // Make API request
    $response = wp_remote_post('https://api.myshipping.com/v1/rates', [
        'headers' => [
            'Content-Type'  => 'application/json',
            'Authorization' => 'Bearer ' . $api_key,
        ],
        'body'    => wp_json_encode($request_body),
        'timeout' => 15,
    ]);

    if (is_wp_error($response)) {
        $this->log('Rate API error: ' . $response->get_error_message());
        return false;
    }

    $body = json_decode(wp_remote_retrieve_body($response), true);
    $status = wp_remote_retrieve_response_code($response);

    if ($status !== 200 || !isset($body['rates'])) {
        $this->log('Rate API unexpected response: ' . wp_json_encode($body));
        return false;
    }

    $rates = $body['rates'];

    // Cache rates for 1 hour
    set_transient($cache_key, $rates, HOUR_IN_SECONDS);

    return $rates;
}

private function get_origin_address() {
    return [
        'country'  => WC()->countries->get_base_country(),
        'state'    => WC()->countries->get_base_state(),
        'city'     => WC()->countries->get_base_city(),
        'postcode' => WC()->countries->get_base_postcode(),
    ];
}

private function log($message) {
    $logger = wc_get_logger();
    $logger->debug($message, ['source' => $this->id]);
}
```

## Handling Free Shipping Thresholds

```php
// Check if free shipping should apply
private function is_free_shipping($package) {
    $threshold = (float) $this->get_option('free_shipping_threshold');

    if ($threshold <= 0) {
        return false;
    }

    $subtotal = $package['contents_cost'] ?? 0;

    // Check if a free shipping coupon is applied
    if (WC()->cart) {
        foreach (WC()->cart->get_applied_coupons() as $coupon_code) {
            $coupon = new WC_Coupon($coupon_code);
            if ($coupon->get_free_shipping()) {
                return true;
            }
        }
    }

    return $subtotal >= $threshold;
}
```

## Tracking Number Integration

### Storing Tracking Information

```php
// Add tracking info to an order
function my_plugin_add_tracking($order_id, $tracking_number, $carrier, $tracking_url = '') {
    $order = wc_get_order($order_id);
    if (!$order) return false;

    $tracking_data = $order->get_meta('_my_plugin_tracking') ?: [];

    $tracking_data[] = [
        'number'  => sanitize_text_field($tracking_number),
        'carrier' => sanitize_text_field($carrier),
        'url'     => esc_url_raw($tracking_url),
        'date'    => current_time('mysql'),
    ];

    $order->update_meta_data('_my_plugin_tracking', $tracking_data);
    $order->save();

    // Add order note
    $note = sprintf(
        __('Tracking added: %1$s via %2$s', 'my-woo-plugin'),
        $tracking_number,
        $carrier
    );
    if ($tracking_url) {
        $note .= ' - ' . $tracking_url;
    }
    $order->add_order_note($note, true); // true = notify customer

    return true;
}
```

### Displaying Tracking in Admin

```php
add_action('woocommerce_admin_order_data_after_shipping_address', function ($order) {
    $tracking = $order->get_meta('_my_plugin_tracking');
    if (empty($tracking)) return;

    echo '<h3>' . esc_html__('Tracking Information', 'my-woo-plugin') . '</h3>';
    foreach ($tracking as $item) {
        echo '<p>';
        echo '<strong>' . esc_html($item['carrier']) . ':</strong> ';
        if (!empty($item['url'])) {
            echo '<a href="' . esc_url($item['url']) . '" target="_blank">' . esc_html($item['number']) . '</a>';
        } else {
            echo esc_html($item['number']);
        }
        echo '<br><small>' . esc_html($item['date']) . '</small>';
        echo '</p>';
    }
});
```

### Tracking in Customer Emails

```php
add_action('woocommerce_email_after_order_table', function ($order, $sent_to_admin, $plain_text) {
    $tracking = $order->get_meta('_my_plugin_tracking');
    if (empty($tracking)) return;

    if ($plain_text) {
        echo "\n" . __('Tracking Information:', 'my-woo-plugin') . "\n";
        foreach ($tracking as $item) {
            echo $item['carrier'] . ': ' . $item['number'] . "\n";
            if (!empty($item['url'])) echo $item['url'] . "\n";
        }
    } else {
        echo '<h2>' . esc_html__('Tracking Information', 'my-woo-plugin') . '</h2>';
        echo '<table cellspacing="0" cellpadding="6" border="1" style="border-collapse:collapse;">';
        echo '<tr><th>' . esc_html__('Carrier', 'my-woo-plugin') . '</th><th>' . esc_html__('Tracking Number', 'my-woo-plugin') . '</th></tr>';
        foreach ($tracking as $item) {
            echo '<tr>';
            echo '<td>' . esc_html($item['carrier']) . '</td>';
            echo '<td>';
            if (!empty($item['url'])) {
                echo '<a href="' . esc_url($item['url']) . '">' . esc_html($item['number']) . '</a>';
            } else {
                echo esc_html($item['number']);
            }
            echo '</td>';
            echo '</tr>';
        }
        echo '</table>';
    }
}, 10, 3);
```

### Tracking in My Account

```php
// Add tracking to the order view on My Account page
add_action('woocommerce_order_details_after_order_table', function ($order) {
    $tracking = $order->get_meta('_my_plugin_tracking');
    if (empty($tracking)) return;

    echo '<h2>' . esc_html__('Tracking Information', 'my-woo-plugin') . '</h2>';
    echo '<table class="woocommerce-table woocommerce-table--tracking">';
    echo '<thead><tr><th>' . esc_html__('Carrier', 'my-woo-plugin') . '</th><th>' . esc_html__('Tracking Number', 'my-woo-plugin') . '</th><th>' . esc_html__('Date', 'my-woo-plugin') . '</th></tr></thead>';
    echo '<tbody>';
    foreach ($tracking as $item) {
        echo '<tr>';
        echo '<td>' . esc_html($item['carrier']) . '</td>';
        echo '<td>';
        if (!empty($item['url'])) {
            echo '<a href="' . esc_url($item['url']) . '" target="_blank">' . esc_html($item['number']) . '</a>';
        } else {
            echo esc_html($item['number']);
        }
        echo '</td>';
        echo '<td>' . esc_html(date_i18n(get_option('date_format'), strtotime($item['date']))) . '</td>';
        echo '</tr>';
    }
    echo '</tbody></table>';
});
```

## Dimensional Weight Calculation

```php
private function calculate_dimensional_weight($product, $divisor = 5000) {
    $length = (float) $product->get_length();
    $width  = (float) $product->get_width();
    $height = (float) $product->get_height();
    $actual_weight = (float) $product->get_weight();

    if ($length <= 0 || $width <= 0 || $height <= 0) {
        return $actual_weight;
    }

    // Convert dimensions to cm if needed
    $dim_unit = get_option('woocommerce_dimension_unit');
    $multiplier = 1;
    switch ($dim_unit) {
        case 'mm': $multiplier = 0.1; break;
        case 'in': $multiplier = 2.54; break;
        case 'yd': $multiplier = 91.44; break;
        case 'm':  $multiplier = 100; break;
    }

    $length_cm = $length * $multiplier;
    $width_cm  = $width * $multiplier;
    $height_cm = $height * $multiplier;

    $dimensional_weight = ($length_cm * $width_cm * $height_cm) / $divisor;

    // Return the greater of actual weight and dimensional weight
    return max($actual_weight, $dimensional_weight);
}
```
