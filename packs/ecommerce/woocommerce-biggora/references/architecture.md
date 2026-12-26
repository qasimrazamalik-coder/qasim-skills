# WooCommerce Plugin Architecture

## Plugin File Structure

A well-organized WooCommerce plugin follows this directory layout:

```
my-woo-plugin/
├── my-woo-plugin.php          # Main plugin file with header
├── uninstall.php              # Cleanup on uninstall
├── composer.json              # Autoloading and dependencies
├── package.json               # JS build tooling (if needed)
├── readme.txt                 # WordPress.org readme
├── assets/
│   ├── css/
│   │   ├── frontend.css
│   │   └── admin.css
│   ├── js/
│   │   ├── frontend.js
│   │   └── admin.js
│   └── images/
│       └── icon.png
├── includes/
│   ├── class-my-plugin.php           # Main plugin class
│   ├── class-my-plugin-install.php   # Activation/migration logic
│   ├── class-my-plugin-admin.php     # Admin-facing functionality
│   ├── class-my-plugin-frontend.php  # Customer-facing functionality
│   ├── class-my-plugin-ajax.php      # AJAX handlers
│   └── gateways/
│       └── class-wc-gateway-example.php
├── templates/
│   ├── checkout/
│   │   └── custom-field.php
│   └── emails/
│       └── custom-notification.php
├── languages/
│   ├── my-woo-plugin.pot
│   └── my-woo-plugin-de_DE.po
└── tests/
    ├── bootstrap.php
    ├── phpunit.xml
    └── unit/
        └── test-main.php
```

### Directory Purposes

- **`includes/`** -- All PHP classes. Organized by domain: gateways, shipping, product types.
- **`assets/`** -- CSS, JavaScript, and images. Separate admin and frontend assets.
- **`templates/`** -- Overridable template files. Customers can override these by copying to their theme under `woocommerce/my-woo-plugin/`.
- **`languages/`** -- Translation files (.pot, .po, .mo). Generate with `wp i18n make-pot`.
- **`tests/`** -- PHPUnit tests with WordPress test bootstrap.

## WordPress Plugin Header

The main plugin file must start with a PHP block comment containing the plugin header. WooCommerce adds specific headers beyond the standard WordPress ones:

```php
<?php
/**
 * Plugin Name: My WooCommerce Plugin
 * Plugin URI: https://example.com/my-woo-plugin
 * Description: Extends WooCommerce with custom functionality.
 * Version: 1.0.0
 * Author: Developer Name
 * Author URI: https://example.com
 * License: GPL-2.0-or-later
 * License URI: https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain: my-woo-plugin
 * Domain Path: /languages
 * Requires at least: 6.0
 * Requires PHP: 7.4
 * WC requires at least: 8.0
 * WC tested up to: 9.4
 * Woo: 12345:abc123def456
 */

defined('ABSPATH') || exit;
```

### Header Fields Explained

| Header | Purpose |
|--------|---------|
| `WC requires at least` | Minimum WooCommerce version. WooCommerce will warn users if their version is too old. |
| `WC tested up to` | Latest WooCommerce version tested against. Update this with each WC release. |
| `Woo` | WooCommerce.com marketplace product ID and hash. Only for plugins sold on WooCommerce.com. |
| `Requires at least` | Minimum WordPress version. |
| `Requires PHP` | Minimum PHP version. WordPress enforces this during activation. |
| `Text Domain` | Must match the plugin slug. Used for translations. |
| `Domain Path` | Relative path to translation files. |

## Class Autoloading

### PSR-4 with Composer

For plugins using Composer, define autoloading in `composer.json`:

```json
{
    "name": "developer/my-woo-plugin",
    "autoload": {
        "psr-4": {
            "MyWooPlugin\\": "includes/"
        }
    },
    "require": {}
}
```

Run `composer dump-autoload` and require the autoloader in the main plugin file:

```php
require_once __DIR__ . '/vendor/autoload.php';
```

Class files follow PSR-4 naming: `MyWooPlugin\Gateways\ExampleGateway` maps to `includes/Gateways/ExampleGateway.php`.

### Custom Autoloader

For plugins that avoid Composer (common for WordPress.org distribution), implement a simple autoloader:

```php
spl_autoload_register(function ($class) {
    $prefix = 'MyWooPlugin\\';
    $base_dir = __DIR__ . '/includes/';

    $len = strlen($prefix);
    if (strncmp($prefix, $class, $len) !== 0) {
        return;
    }

    $relative_class = substr($class, $len);
    $file = $base_dir . str_replace('\\', '/', $relative_class) . '.php';

    if (file_exists($file)) {
        require $file;
    }
});
```

### WordPress-Style File Includes

The traditional WordPress approach uses explicit `require_once` statements. This is the simplest approach and avoids the Composer dependency:

```php
require_once plugin_dir_path(__FILE__) . 'includes/class-my-plugin.php';
require_once plugin_dir_path(__FILE__) . 'includes/class-my-plugin-admin.php';
require_once plugin_dir_path(__FILE__) . 'includes/class-my-plugin-frontend.php';
```

## HPOS Compatibility Declaration

High-Performance Order Storage (HPOS) uses custom database tables instead of the `wp_posts`/`wp_postmeta` tables for orders. Declare compatibility early, before WooCommerce initializes:

```php
add_action('before_woocommerce_init', function () {
    if (class_exists(\Automattic\WooCommerce\Utilities\FeaturesUtil::class)) {
        \Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility(
            'custom_order_tables',
            __FILE__,
            true
        );
    }
});
```

The third parameter (`true`) indicates the plugin is compatible with HPOS. Set to `false` if the plugin uses direct `wp_posts`/`wp_postmeta` queries for order data and has not been updated yet.

### Additional Feature Declarations

WooCommerce introduces features incrementally. Declare compatibility with other features as they become available:

```php
// Declare compatibility with the new product editor (block-based)
\Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility(
    'product_block_editor',
    __FILE__,
    true
);

// Declare compatibility with cart and checkout blocks
\Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility(
    'cart_checkout_blocks',
    __FILE__,
    true
);
```

## Activation, Deactivation, and Uninstall

### Activation Hook

Run setup logic when the plugin is activated -- create database tables, set default options, flush rewrite rules:

```php
register_activation_hook(__FILE__, function () {
    // Check WooCommerce dependency
    if (!class_exists('WooCommerce')) {
        deactivate_plugins(plugin_basename(__FILE__));
        wp_die(
            esc_html__('This plugin requires WooCommerce to be installed and active.', 'my-woo-plugin'),
            'Plugin Activation Error',
            ['back_link' => true]
        );
    }

    // Create custom tables if needed
    My_Plugin_Install::create_tables();

    // Set default options
    add_option('my_woo_plugin_version', '1.0.0');
    add_option('my_woo_plugin_settings', [
        'enabled' => 'yes',
        'debug' => 'no',
    ]);

    // Schedule cron events
    if (!wp_next_scheduled('my_woo_plugin_daily_cleanup')) {
        wp_schedule_event(time(), 'daily', 'my_woo_plugin_daily_cleanup');
    }

    // Flush rewrite rules (if plugin adds custom endpoints)
    flush_rewrite_rules();
});
```

### Deactivation Hook

Clean up temporary data and scheduled events. Do not delete permanent data on deactivation -- save that for uninstall:

```php
register_deactivation_hook(__FILE__, function () {
    // Clear scheduled events
    wp_clear_scheduled_hook('my_woo_plugin_daily_cleanup');

    // Flush rewrite rules to remove custom endpoints
    flush_rewrite_rules();
});
```

### Uninstall Hook

Create an `uninstall.php` file in the plugin root. WordPress calls this when the plugin is deleted (not just deactivated). Remove all plugin data:

```php
<?php
// uninstall.php
defined('WP_UNINSTALL_PLUGIN') || exit;

// Delete plugin options
delete_option('my_woo_plugin_version');
delete_option('my_woo_plugin_settings');

// Drop custom tables
global $wpdb;
$wpdb->query("DROP TABLE IF EXISTS {$wpdb->prefix}my_plugin_table");

// Delete user meta added by the plugin
delete_metadata('user', 0, 'my_woo_plugin_user_preference', '', true);

// Clear any transients
$wpdb->query("DELETE FROM {$wpdb->options} WHERE option_name LIKE '_transient_my_woo_plugin_%'");
$wpdb->query("DELETE FROM {$wpdb->options} WHERE option_name LIKE '_transient_timeout_my_woo_plugin_%'");
```

## Plugin Initialization

Initialize the plugin after WooCommerce has loaded. The `woocommerce_loaded` action fires after WooCommerce core is fully loaded:

```php
add_action('woocommerce_loaded', function () {
    My_Woo_Plugin::instance();
});
```

Alternatively, use `plugins_loaded` with a WooCommerce existence check for broader compatibility:

```php
add_action('plugins_loaded', function () {
    if (!class_exists('WooCommerce')) {
        add_action('admin_notices', function () {
            echo '<div class="error"><p>';
            echo esc_html__('My WooCommerce Plugin requires WooCommerce to be installed and active.', 'my-woo-plugin');
            echo '</p></div>';
        });
        return;
    }

    My_Woo_Plugin::instance();
});
```

### Singleton Pattern

WooCommerce plugins commonly use the singleton pattern for the main plugin class:

```php
class My_Woo_Plugin {
    private static $instance = null;

    public static function instance() {
        if (is_null(self::$instance)) {
            self::$instance = new self();
        }
        return self::$instance;
    }

    private function __construct() {
        $this->define_constants();
        $this->includes();
        $this->init_hooks();
    }

    private function define_constants() {
        define('MY_WOO_PLUGIN_VERSION', '1.0.0');
        define('MY_WOO_PLUGIN_PATH', plugin_dir_path(__FILE__));
        define('MY_WOO_PLUGIN_URL', plugin_dir_url(__FILE__));
    }

    private function includes() {
        require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-admin.php';
        require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-frontend.php';
    }

    private function init_hooks() {
        add_action('init', [$this, 'load_textdomain']);
        add_action('wp_enqueue_scripts', [$this, 'enqueue_frontend_assets']);
        add_action('admin_enqueue_scripts', [$this, 'enqueue_admin_assets']);
    }

    public function load_textdomain() {
        load_plugin_textdomain('my-woo-plugin', false, dirname(plugin_basename(__FILE__)) . '/languages');
    }

    public function enqueue_frontend_assets() {
        if (is_checkout() || is_cart()) {
            wp_enqueue_style('my-woo-plugin', MY_WOO_PLUGIN_URL . 'assets/css/frontend.css', [], MY_WOO_PLUGIN_VERSION);
            wp_enqueue_script('my-woo-plugin', MY_WOO_PLUGIN_URL . 'assets/js/frontend.js', ['jquery'], MY_WOO_PLUGIN_VERSION, true);
        }
    }

    public function enqueue_admin_assets($hook) {
        if ('woocommerce_page_wc-settings' !== $hook) {
            return;
        }
        wp_enqueue_style('my-woo-plugin-admin', MY_WOO_PLUGIN_URL . 'assets/css/admin.css', [], MY_WOO_PLUGIN_VERSION);
    }
}
```

## Settings Page Registration

### Using WC_Integration

Register a settings page under WooCommerce > Settings > Integration:

```php
add_filter('woocommerce_integrations', function ($integrations) {
    $integrations[] = 'My_WC_Integration';
    return $integrations;
});

class My_WC_Integration extends WC_Integration {
    public function __construct() {
        $this->id = 'my-woo-plugin';
        $this->method_title = __('My Plugin', 'my-woo-plugin');
        $this->method_description = __('Configure My WooCommerce Plugin settings.', 'my-woo-plugin');

        $this->init_form_fields();
        $this->init_settings();

        add_action('woocommerce_update_options_integration_' . $this->id, [$this, 'process_admin_options']);
    }

    public function init_form_fields() {
        $this->form_fields = [
            'api_key' => [
                'title'       => __('API Key', 'my-woo-plugin'),
                'type'        => 'text',
                'description' => __('Enter your API key.', 'my-woo-plugin'),
                'default'     => '',
            ],
            'debug' => [
                'title'   => __('Debug Mode', 'my-woo-plugin'),
                'type'    => 'checkbox',
                'label'   => __('Enable debug logging', 'my-woo-plugin'),
                'default' => 'no',
            ],
        ];
    }
}
```

### Using WooCommerce Settings API

Add a custom settings tab directly in WooCommerce > Settings:

```php
add_filter('woocommerce_settings_tabs_array', function ($tabs) {
    $tabs['my_plugin'] = __('My Plugin', 'my-woo-plugin');
    return $tabs;
}, 50);

add_action('woocommerce_settings_tabs_my_plugin', function () {
    woocommerce_admin_fields(my_plugin_get_settings());
});

add_action('woocommerce_update_options_my_plugin', function () {
    woocommerce_update_options(my_plugin_get_settings());
});

function my_plugin_get_settings() {
    return [
        [
            'title' => __('General Settings', 'my-woo-plugin'),
            'type'  => 'title',
            'id'    => 'my_plugin_general',
        ],
        [
            'title'    => __('Enable Feature', 'my-woo-plugin'),
            'id'       => 'my_plugin_enable_feature',
            'type'     => 'checkbox',
            'default'  => 'yes',
        ],
        [
            'title'    => __('API Endpoint', 'my-woo-plugin'),
            'id'       => 'my_plugin_api_endpoint',
            'type'     => 'url',
            'default'  => '',
            'desc_tip' => true,
            'desc'     => __('The API endpoint URL.', 'my-woo-plugin'),
        ],
        [
            'type' => 'sectionend',
            'id'   => 'my_plugin_general',
        ],
    ];
}
```

## Version Migration

Handle database schema changes and option migrations between plugin versions:

```php
class My_Plugin_Install {
    public static function check_version() {
        $current_version = get_option('my_woo_plugin_version', '0.0.0');

        if (version_compare($current_version, MY_WOO_PLUGIN_VERSION, '<')) {
            self::migrate($current_version);
            update_option('my_woo_plugin_version', MY_WOO_PLUGIN_VERSION);
        }
    }

    private static function migrate($from_version) {
        if (version_compare($from_version, '1.1.0', '<')) {
            self::migrate_to_1_1_0();
        }
        if (version_compare($from_version, '1.2.0', '<')) {
            self::migrate_to_1_2_0();
        }
    }

    private static function migrate_to_1_1_0() {
        global $wpdb;
        $charset_collate = $wpdb->get_charset_collate();

        $sql = "CREATE TABLE {$wpdb->prefix}my_plugin_logs (
            id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
            order_id bigint(20) unsigned NOT NULL,
            message text NOT NULL,
            created_at datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (id),
            KEY order_id (order_id)
        ) $charset_collate;";

        require_once ABSPATH . 'wp-admin/includes/upgrade.php';
        dbDelta($sql);
    }

    private static function migrate_to_1_2_0() {
        // Rename an option
        $old_value = get_option('my_plugin_old_setting');
        if ($old_value !== false) {
            update_option('my_plugin_new_setting', $old_value);
            delete_option('my_plugin_old_setting');
        }
    }

    public static function create_tables() {
        self::migrate('0.0.0');
    }
}

add_action('plugins_loaded', ['My_Plugin_Install', 'check_version']);
```

## Conditional Loading

Load plugin components only when needed to minimize performance impact:

```php
private function includes() {
    // Always load
    require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-core.php';

    // Admin only
    if (is_admin()) {
        require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-admin.php';
    }

    // Frontend only
    if (!is_admin() || defined('DOING_AJAX')) {
        require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-frontend.php';
    }

    // AJAX handlers
    if (defined('DOING_AJAX')) {
        require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-ajax.php';
    }

    // REST API
    if (defined('REST_REQUEST') && REST_REQUEST) {
        require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-rest-api.php';
    }

    // CLI commands
    if (defined('WP_CLI') && WP_CLI) {
        require_once MY_WOO_PLUGIN_PATH . 'includes/class-my-plugin-cli.php';
    }
}
```

## Custom Database Tables

For complex data that does not fit into WordPress post/meta tables, create custom tables using `dbDelta()`:

```php
public static function create_tables() {
    global $wpdb;
    $charset_collate = $wpdb->get_charset_collate();

    $sql = "CREATE TABLE {$wpdb->prefix}my_plugin_records (
        id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
        order_id bigint(20) unsigned NOT NULL,
        status varchar(50) NOT NULL DEFAULT 'pending',
        payload longtext,
        created_at datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        PRIMARY KEY (id),
        KEY order_id (order_id),
        KEY status (status)
    ) $charset_collate;";

    require_once ABSPATH . 'wp-admin/includes/upgrade.php';
    dbDelta($sql);
}
```

Rules for `dbDelta()`:

- Each field on its own line.
- Two spaces between the field name and field definition.
- `PRIMARY KEY` on its own line with two spaces before it.
- Use `KEY` instead of `INDEX`.
- No trailing commas after the last field before the closing parenthesis.

## Template System

WooCommerce plugins can provide overridable templates. Place templates in the plugin's `templates/` directory and load them using `wc_get_template()`:

```php
// Load a template from the plugin, allowing theme overrides
wc_get_template(
    'checkout/custom-field.php',
    ['field_value' => $value],          // Variables available in the template
    'my-woo-plugin/',                    // Theme subdirectory for overrides
    MY_WOO_PLUGIN_PATH . 'templates/'   // Default template path
);
```

Theme developers override plugin templates by copying `templates/checkout/custom-field.php` to their theme at `woocommerce/my-woo-plugin/checkout/custom-field.php`.

## WP-CLI Commands

Register custom WP-CLI commands for the plugin:

```php
if (defined('WP_CLI') && WP_CLI) {
    WP_CLI::add_command('my-plugin', 'My_Plugin_CLI');
}

class My_Plugin_CLI {
    /**
     * Sync orders with external service.
     *
     * ## OPTIONS
     *
     * [--limit=<number>]
     * : Number of orders to sync. Default 100.
     *
     * [--dry-run]
     * : Preview changes without syncing.
     *
     * ## EXAMPLES
     *
     *     wp my-plugin sync --limit=50
     *     wp my-plugin sync --dry-run
     *
     * @param array $args       Positional arguments.
     * @param array $assoc_args Named arguments.
     */
    public function sync($args, $assoc_args) {
        $limit = (int) ($assoc_args['limit'] ?? 100);
        $dry_run = isset($assoc_args['dry-run']);

        $orders = wc_get_orders(['limit' => $limit, 'status' => 'processing']);

        foreach ($orders as $order) {
            if ($dry_run) {
                WP_CLI::log("Would sync order #{$order->get_id()}");
            } else {
                // Perform sync
                WP_CLI::log("Synced order #{$order->get_id()}");
            }
        }

        WP_CLI::success("Processed {$limit} orders.");
    }
}
```
