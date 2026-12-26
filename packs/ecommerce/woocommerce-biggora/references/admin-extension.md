# WooCommerce Admin Extension

## Adding WooCommerce Settings Tabs and Sections

### Custom Settings Tab

Add a top-level tab to WooCommerce > Settings:

```php
// Register the tab
add_filter('woocommerce_settings_tabs_array', function ($tabs) {
    $tabs['my_plugin'] = __('My Plugin', 'my-woo-plugin');
    return $tabs;
}, 50);

// Render tab content
add_action('woocommerce_settings_tabs_my_plugin', function () {
    $current_section = isset($_GET['section']) ? sanitize_text_field(wp_unslash($_GET['section'])) : '';

    // Output sections navigation
    $sections = [
        ''         => __('General', 'my-woo-plugin'),
        'advanced' => __('Advanced', 'my-woo-plugin'),
        'api'      => __('API Settings', 'my-woo-plugin'),
    ];

    echo '<ul class="subsubsub">';
    $i = 0;
    foreach ($sections as $id => $label) {
        $url = admin_url('admin.php?page=wc-settings&tab=my_plugin&section=' . $id);
        $class = ($current_section === $id) ? 'current' : '';
        $separator = (++$i < count($sections)) ? ' | ' : '';
        echo '<li><a href="' . esc_url($url) . '" class="' . esc_attr($class) . '">' . esc_html($label) . '</a>' . $separator . '</li>';
    }
    echo '</ul><br class="clear" />';

    // Output settings fields for the current section
    woocommerce_admin_fields(my_plugin_get_settings($current_section));
});

// Save settings
add_action('woocommerce_update_options_my_plugin', function () {
    $current_section = isset($_GET['section']) ? sanitize_text_field(wp_unslash($_GET['section'])) : '';
    woocommerce_update_options(my_plugin_get_settings($current_section));
});

function my_plugin_get_settings($section = '') {
    $settings = [];

    switch ($section) {
        case 'advanced':
            $settings = [
                ['title' => __('Advanced Settings', 'my-woo-plugin'), 'type' => 'title', 'id' => 'my_plugin_advanced'],
                [
                    'title'   => __('Cache TTL (seconds)', 'my-woo-plugin'),
                    'id'      => 'my_plugin_cache_ttl',
                    'type'    => 'number',
                    'default' => '3600',
                    'custom_attributes' => ['min' => '0', 'step' => '1'],
                ],
                [
                    'title'   => __('Log Level', 'my-woo-plugin'),
                    'id'      => 'my_plugin_log_level',
                    'type'    => 'select',
                    'options' => [
                        'none'    => __('None', 'my-woo-plugin'),
                        'error'   => __('Errors only', 'my-woo-plugin'),
                        'warning' => __('Warnings and errors', 'my-woo-plugin'),
                        'debug'   => __('Debug (all)', 'my-woo-plugin'),
                    ],
                    'default' => 'error',
                ],
                ['type' => 'sectionend', 'id' => 'my_plugin_advanced'],
            ];
            break;

        case 'api':
            $settings = [
                ['title' => __('API Configuration', 'my-woo-plugin'), 'type' => 'title', 'id' => 'my_plugin_api'],
                [
                    'title'   => __('API Key', 'my-woo-plugin'),
                    'id'      => 'my_plugin_api_key',
                    'type'    => 'password',
                    'default' => '',
                ],
                [
                    'title'   => __('API Endpoint', 'my-woo-plugin'),
                    'id'      => 'my_plugin_api_endpoint',
                    'type'    => 'url',
                    'default' => 'https://api.example.com/v1',
                ],
                [
                    'title'   => __('Sandbox Mode', 'my-woo-plugin'),
                    'id'      => 'my_plugin_sandbox',
                    'type'    => 'checkbox',
                    'default' => 'yes',
                    'desc'    => __('Enable sandbox/test mode', 'my-woo-plugin'),
                ],
                ['type' => 'sectionend', 'id' => 'my_plugin_api'],
            ];
            break;

        default: // General
            $settings = [
                ['title' => __('General Settings', 'my-woo-plugin'), 'type' => 'title', 'id' => 'my_plugin_general'],
                [
                    'title'   => __('Enable Plugin', 'my-woo-plugin'),
                    'id'      => 'my_plugin_enabled',
                    'type'    => 'checkbox',
                    'default' => 'yes',
                    'desc'    => __('Enable or disable the plugin functionality', 'my-woo-plugin'),
                ],
                [
                    'title'   => __('Display Mode', 'my-woo-plugin'),
                    'id'      => 'my_plugin_display_mode',
                    'type'    => 'radio',
                    'options' => [
                        'inline' => __('Inline', 'my-woo-plugin'),
                        'popup'  => __('Popup', 'my-woo-plugin'),
                        'banner' => __('Banner', 'my-woo-plugin'),
                    ],
                    'default' => 'inline',
                ],
                [
                    'title'    => __('Custom Message', 'my-woo-plugin'),
                    'id'       => 'my_plugin_custom_message',
                    'type'     => 'textarea',
                    'default'  => '',
                    'css'      => 'width: 400px; height: 100px;',
                    'desc_tip' => true,
                    'desc'     => __('Message displayed to customers.', 'my-woo-plugin'),
                ],
                ['type' => 'sectionend', 'id' => 'my_plugin_general'],
            ];
            break;
    }

    return $settings;
}
```

### Available Field Types

The WooCommerce Settings API supports these field types:

| Type | Description |
|------|-------------|
| `text` | Single-line text input |
| `password` | Password input (masked) |
| `textarea` | Multi-line text area |
| `number` | Numeric input |
| `email` | Email input |
| `url` | URL input |
| `color` | Color picker |
| `select` | Dropdown select |
| `multiselect` | Multi-select dropdown |
| `radio` | Radio button group |
| `checkbox` | Single checkbox |
| `image_width` | Image width/height/crop settings |
| `single_select_page` | WordPress page selector |
| `single_select_country` | Country selector |
| `multi_select_countries` | Multiple countries selector |

## Custom Product Data Tabs and Panels

### Adding a Tab to the Product Editor

```php
// Add tab to product data metabox
add_filter('woocommerce_product_data_tabs', function ($tabs) {
    $tabs['my_plugin_data'] = [
        'label'    => __('My Plugin', 'my-woo-plugin'),
        'target'   => 'my_plugin_product_data',
        'class'    => ['show_if_simple', 'show_if_variable'],
        'priority' => 25,
    ];
    return $tabs;
});

// Tab icon (use Dashicons or WooCommerce icons)
add_action('admin_head', function () {
    echo '<style>
        #woocommerce-product-data ul.wc-tabs li.my_plugin_data_options a::before {
            content: "\f540";
            font-family: dashicons;
        }
    </style>';
});

// Render tab panel content
add_action('woocommerce_product_data_panels', function () {
    global $post;
    echo '<div id="my_plugin_product_data" class="panel woocommerce_options_panel hidden">';

    woocommerce_wp_text_input([
        'id'          => '_my_plugin_external_id',
        'label'       => __('External Product ID', 'my-woo-plugin'),
        'desc_tip'    => true,
        'description' => __('The product ID in the external system.', 'my-woo-plugin'),
    ]);

    woocommerce_wp_select([
        'id'      => '_my_plugin_sync_status',
        'label'   => __('Sync Status', 'my-woo-plugin'),
        'options' => [
            'none'   => __('Not synced', 'my-woo-plugin'),
            'synced' => __('Synced', 'my-woo-plugin'),
            'error'  => __('Sync error', 'my-woo-plugin'),
        ],
    ]);

    woocommerce_wp_checkbox([
        'id'    => '_my_plugin_auto_sync',
        'label' => __('Auto-sync', 'my-woo-plugin'),
        'description' => __('Automatically sync changes to external system', 'my-woo-plugin'),
    ]);

    // Custom HTML within the panel
    $last_sync = get_post_meta($post->ID, '_my_plugin_last_sync', true);
    if ($last_sync) {
        echo '<p class="form-field"><strong>' . esc_html__('Last Synced:', 'my-woo-plugin') . '</strong> ' . esc_html($last_sync) . '</p>';
    }

    echo '</div>';
});

// Save product data
add_action('woocommerce_process_product_meta', function ($post_id) {
    $fields = ['_my_plugin_external_id', '_my_plugin_sync_status'];
    foreach ($fields as $field) {
        if (isset($_POST[$field])) {
            update_post_meta($post_id, $field, sanitize_text_field(wp_unslash($_POST[$field])));
        }
    }

    $checkbox = isset($_POST['_my_plugin_auto_sync']) ? 'yes' : 'no';
    update_post_meta($post_id, '_my_plugin_auto_sync', $checkbox);
});
```

### Variation-Level Fields

Add custom fields to each product variation:

```php
// Add field to variation options
add_action('woocommerce_variation_options_pricing', function ($loop, $variation_data, $variation) {
    woocommerce_wp_text_input([
        'id'            => "_my_plugin_variant_code_{$loop}",
        'name'          => "my_plugin_variant_code[$loop]",
        'value'         => get_post_meta($variation->ID, '_my_plugin_variant_code', true),
        'label'         => __('Variant Code', 'my-woo-plugin'),
        'wrapper_class' => 'form-row form-row-first',
    ]);
}, 10, 3);

// Save variation field
add_action('woocommerce_save_product_variation', function ($variation_id, $loop) {
    if (isset($_POST['my_plugin_variant_code'][$loop])) {
        update_post_meta(
            $variation_id,
            '_my_plugin_variant_code',
            sanitize_text_field(wp_unslash($_POST['my_plugin_variant_code'][$loop]))
        );
    }
}, 10, 2);
```

## Order Meta Boxes

### Adding a Meta Box to the Order Edit Screen

```php
add_action('add_meta_boxes', function () {
    // Support both HPOS and legacy order screens
    $screen = wc_get_page_screen_id('shop-order');

    add_meta_box(
        'my-plugin-order-actions',
        __('My Plugin Actions', 'my-woo-plugin'),
        'my_plugin_render_order_meta_box',
        $screen,
        'side',
        'high'
    );
});

function my_plugin_render_order_meta_box($post_or_order) {
    // Handle both WP_Post (legacy) and WC_Order (HPOS) objects
    $order = ($post_or_order instanceof WP_Post)
        ? wc_get_order($post_or_order->ID)
        : $post_or_order;

    if (!$order) return;

    $sync_status = $order->get_meta('_my_plugin_sync_status') ?: 'pending';
    $external_id = $order->get_meta('_my_plugin_external_id');

    wp_nonce_field('my_plugin_order_meta', 'my_plugin_order_nonce');
    ?>
    <div class="my-plugin-order-actions">
        <p>
            <strong><?php esc_html_e('Sync Status:', 'my-woo-plugin'); ?></strong>
            <span class="status-badge status-<?php echo esc_attr($sync_status); ?>">
                <?php echo esc_html(ucfirst($sync_status)); ?>
            </span>
        </p>
        <?php if ($external_id) : ?>
        <p>
            <strong><?php esc_html_e('External ID:', 'my-woo-plugin'); ?></strong>
            <?php echo esc_html($external_id); ?>
        </p>
        <?php endif; ?>
        <p>
            <button type="button" class="button" id="my-plugin-sync-order" data-order-id="<?php echo esc_attr($order->get_id()); ?>">
                <?php esc_html_e('Sync Now', 'my-woo-plugin'); ?>
            </button>
        </p>
    </div>
    <?php
}

// Save meta box data
add_action('woocommerce_process_shop_order_meta', function ($order_id) {
    if (!isset($_POST['my_plugin_order_nonce']) || !wp_verify_nonce(sanitize_text_field(wp_unslash($_POST['my_plugin_order_nonce'])), 'my_plugin_order_meta')) {
        return;
    }

    $order = wc_get_order($order_id);
    if (!$order) return;

    // Save any editable fields from the meta box
    if (isset($_POST['my_plugin_notes'])) {
        $order->update_meta_data('_my_plugin_notes', sanitize_textarea_field(wp_unslash($_POST['my_plugin_notes'])));
        $order->save();
    }
});
```

## Admin Notices and Pointers

### Dismissible Admin Notices

```php
add_action('admin_notices', function () {
    if (!current_user_can('manage_woocommerce')) {
        return;
    }

    // Check if notice was dismissed
    $dismissed = get_user_meta(get_current_user_id(), 'my_plugin_notice_dismissed', true);
    if ($dismissed) {
        return;
    }

    $screen = get_current_screen();
    if (!$screen || strpos($screen->id, 'woocommerce') === false) {
        return;
    }
    ?>
    <div class="notice notice-info is-dismissible" data-dismiss-nonce="<?php echo esc_attr(wp_create_nonce('my_plugin_dismiss')); ?>">
        <p>
            <?php echo wp_kses_post(sprintf(
                // translators: %s is the settings page URL
                __('<strong>My WooCommerce Plugin</strong> is active. <a href="%s">Configure settings</a> to get started.', 'my-woo-plugin'),
                esc_url(admin_url('admin.php?page=wc-settings&tab=my_plugin'))
            )); ?>
        </p>
    </div>
    <?php
});

// Handle AJAX dismissal
add_action('wp_ajax_my_plugin_dismiss_notice', function () {
    check_ajax_referer('my_plugin_dismiss', 'nonce');
    update_user_meta(get_current_user_id(), 'my_plugin_notice_dismissed', true);
    wp_die();
});
```

## WooCommerce Admin (React-Based) Pages

WooCommerce Admin uses a React-based SPA for modern admin pages. Register pages that appear in the WooCommerce admin navigation:

```php
add_action('admin_menu', function () {
    if (!function_exists('wc_admin_register_page')) {
        return;
    }

    wc_admin_register_page([
        'id'       => 'my-plugin-dashboard',
        'title'    => __('My Plugin', 'my-woo-plugin'),
        'parent'   => 'woocommerce',
        'path'     => '/my-plugin',
        'nav_args' => [
            'order'  => 60,
            'parent' => 'woocommerce',
        ],
    ]);

    wc_admin_register_page([
        'id'       => 'my-plugin-reports',
        'title'    => __('Reports', 'my-woo-plugin'),
        'parent'   => 'my-plugin-dashboard',
        'path'     => '/my-plugin/reports',
    ]);
});
```

The React components for these pages are enqueued as scripts:

```php
add_action('admin_enqueue_scripts', function () {
    if (!function_exists('wc_admin_is_registered_page') || !wc_admin_is_registered_page()) {
        return;
    }

    $screen = get_current_screen();
    if ($screen && strpos($screen->id, 'my-plugin') !== false) {
        wp_enqueue_script(
            'my-plugin-admin-app',
            MY_WOO_PLUGIN_URL . 'assets/js/admin-app.js',
            ['wp-element', 'wp-components', 'wp-i18n', 'wc-components'],
            MY_WOO_PLUGIN_VERSION,
            true
        );
    }
});
```

The JavaScript component uses `@wordpress/element` (React wrapper) and `@woocommerce/components`:

```javascript
import { render } from '@wordpress/element';
import { Card, CardBody, CardHeader } from '@wordpress/components';
import { TableCard } from '@woocommerce/components';

const MyPluginDashboard = () => {
    return (
        <Card>
            <CardHeader>
                <h2>My Plugin Dashboard</h2>
            </CardHeader>
            <CardBody>
                <p>Plugin dashboard content here.</p>
            </CardBody>
        </Card>
    );
};

// Render into the WooCommerce Admin container
const container = document.getElementById('root');
if (container) {
    render(<MyPluginDashboard />, container);
}
```

## Custom Report Pages

Add a report tab under WooCommerce > Analytics:

```php
add_filter('woocommerce_analytics_report_menu_items', function ($items) {
    $items[] = [
        'id'     => 'my-plugin-report',
        'title'  => __('My Plugin Report', 'my-woo-plugin'),
        'parent' => '/analytics/overview',
        'path'   => '/analytics/my-plugin',
    ];
    return $items;
});
```

For stores using the classic reports interface (WooCommerce > Reports), register a custom report tab:

```php
add_filter('woocommerce_admin_reports', function ($reports) {
    $reports['my_plugin'] = [
        'title'   => __('My Plugin', 'my-woo-plugin'),
        'reports' => [
            'overview' => [
                'title'       => __('Overview', 'my-woo-plugin'),
                'description' => '',
                'hide_title'  => true,
                'callback'    => function () {
                    // Render report HTML
                    echo '<div class="my-plugin-report">';
                    echo '<h2>' . esc_html__('Report Overview', 'my-woo-plugin') . '</h2>';
                    // Report content
                    echo '</div>';
                },
            ],
        ],
    ];
    return $reports;
});
```

## Dashboard Widgets

Add a widget to the WordPress admin dashboard:

```php
add_action('wp_dashboard_setup', function () {
    if (!current_user_can('manage_woocommerce')) {
        return;
    }

    wp_add_dashboard_widget(
        'my_plugin_dashboard_widget',
        __('My Plugin Overview', 'my-woo-plugin'),
        function () {
            $stats = my_plugin_get_stats();
            ?>
            <div class="my-plugin-widget">
                <ul>
                    <li>
                        <strong><?php esc_html_e('Synced Orders:', 'my-woo-plugin'); ?></strong>
                        <?php echo esc_html($stats['synced']); ?>
                    </li>
                    <li>
                        <strong><?php esc_html_e('Pending:', 'my-woo-plugin'); ?></strong>
                        <?php echo esc_html($stats['pending']); ?>
                    </li>
                    <li>
                        <strong><?php esc_html_e('Errors:', 'my-woo-plugin'); ?></strong>
                        <?php echo esc_html($stats['errors']); ?>
                    </li>
                </ul>
                <p>
                    <a href="<?php echo esc_url(admin_url('admin.php?page=wc-settings&tab=my_plugin')); ?>" class="button">
                        <?php esc_html_e('View Details', 'my-woo-plugin'); ?>
                    </a>
                </p>
            </div>
            <?php
        }
    );
});
```

## Bulk Actions on Orders List

Add custom bulk actions to the WooCommerce orders list:

```php
// Register bulk action
add_filter('bulk_actions-woocommerce_page_wc-orders', function ($actions) {
    $actions['my_plugin_export'] = __('Export to My Plugin', 'my-woo-plugin');
    return $actions;
});

// Handle bulk action
add_filter('handle_bulk_actions-woocommerce_page_wc-orders', function ($redirect_to, $action, $order_ids) {
    if ($action !== 'my_plugin_export') {
        return $redirect_to;
    }

    $processed = 0;
    foreach ($order_ids as $order_id) {
        $order = wc_get_order($order_id);
        if ($order) {
            // Process export
            $order->update_meta_data('_my_plugin_exported', 'yes');
            $order->save();
            $processed++;
        }
    }

    return add_query_arg([
        'my_plugin_exported' => $processed,
    ], $redirect_to);
}, 10, 3);

// Show result notice
add_action('admin_notices', function () {
    if (!isset($_GET['my_plugin_exported'])) {
        return;
    }
    $count = absint($_GET['my_plugin_exported']);
    echo '<div class="notice notice-success is-dismissible"><p>';
    echo esc_html(sprintf(
        // translators: %d is the number of exported orders
        _n('%d order exported.', '%d orders exported.', $count, 'my-woo-plugin'),
        $count
    ));
    echo '</p></div>';
});
```

## AJAX Handlers for Admin

Register secure AJAX endpoints for admin operations:

```php
// Register AJAX action (admin only)
add_action('wp_ajax_my_plugin_sync_order', function () {
    check_ajax_referer('my_plugin_admin', 'nonce');

    if (!current_user_can('manage_woocommerce')) {
        wp_send_json_error(['message' => __('Permission denied.', 'my-woo-plugin')], 403);
    }

    $order_id = isset($_POST['order_id']) ? absint($_POST['order_id']) : 0;
    $order = wc_get_order($order_id);

    if (!$order) {
        wp_send_json_error(['message' => __('Order not found.', 'my-woo-plugin')], 404);
    }

    // Perform sync operation
    $result = my_plugin_sync_order($order);

    if (is_wp_error($result)) {
        wp_send_json_error(['message' => $result->get_error_message()], 500);
    }

    wp_send_json_success([
        'message'     => __('Order synced successfully.', 'my-woo-plugin'),
        'external_id' => $result['external_id'],
    ]);
});
```
