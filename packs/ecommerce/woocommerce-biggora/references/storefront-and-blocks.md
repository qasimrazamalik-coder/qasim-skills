# WooCommerce Storefront and Blocks

## WooCommerce Blocks Architecture

WooCommerce Blocks is a set of Gutenberg blocks for the cart, checkout, product catalog, and other storefront components. The block-based checkout is the default for new WooCommerce installations starting with WooCommerce 8.3+.

The architecture consists of three layers:

1. **PHP server layer** -- Registers blocks, processes checkout, manages data stores, and serves the Store API.
2. **Store API** -- RESTful JSON API (`/wp-json/wc/store/v1/`) purpose-built for the block checkout. Handles cart, checkout, products, and shipping.
3. **React client layer** -- Frontend components using `@wordpress/element` and WooCommerce-specific packages (`@woocommerce/blocks-checkout`, `@woocommerce/block-data`).

### Key Packages

| Package | Purpose |
|---------|---------|
| `@woocommerce/blocks-checkout` | Checkout slot fill system, filters, and components |
| `@woocommerce/block-data` | Redux stores for cart, checkout, and payment data |
| `@woocommerce/blocks-registry` | Block type registration |
| `@woocommerce/settings` | Store settings and currency helpers |
| `@woocommerce/price-format` | Price formatting utilities |

## Extending Checkout with @woocommerce/blocks-checkout

### IntegrationInterface (PHP)

Register a block integration to enqueue scripts and pass data to the block checkout:

```php
use Automattic\WooCommerce\Blocks\Integrations\IntegrationInterface;

class My_Plugin_Blocks_Integration implements IntegrationInterface {

    public function get_name() {
        return 'my-woo-plugin';
    }

    public function initialize() {
        $script_url = plugins_url('assets/js/checkout-blocks.js', MY_WOO_PLUGIN_FILE);
        $asset_file = MY_WOO_PLUGIN_PATH . 'assets/js/checkout-blocks.asset.php';
        $asset = file_exists($asset_file) ? require $asset_file : ['dependencies' => [], 'version' => MY_WOO_PLUGIN_VERSION];

        wp_register_script(
            'my-woo-plugin-checkout-blocks',
            $script_url,
            $asset['dependencies'],
            $asset['version'],
            true
        );

        wp_set_script_translations(
            'my-woo-plugin-checkout-blocks',
            'my-woo-plugin',
            MY_WOO_PLUGIN_PATH . 'languages'
        );
    }

    public function get_script_handles() {
        return ['my-woo-plugin-checkout-blocks'];
    }

    public function get_editor_script_handles() {
        return ['my-woo-plugin-checkout-blocks'];
    }

    public function get_script_data() {
        return [
            'giftWrapEnabled' => get_option('my_plugin_gift_wrap', 'no') === 'yes',
            'giftWrapPrice'   => (float) get_option('my_plugin_gift_wrap_price', '5.00'),
            'customFieldLabel' => __('Custom Field', 'my-woo-plugin'),
        ];
    }
}

// Register the integration
add_action('woocommerce_blocks_loaded', function () {
    if (!class_exists('Automattic\WooCommerce\Blocks\Integrations\IntegrationInterface')) {
        return;
    }

    add_action('woocommerce_blocks_checkout_block_registration', function ($integration_registry) {
        $integration_registry->register(new My_Plugin_Blocks_Integration());
    });

    add_action('woocommerce_blocks_cart_block_registration', function ($integration_registry) {
        $integration_registry->register(new My_Plugin_Blocks_Integration());
    });
});
```

### Checkout Slot Fills (JavaScript)

The block checkout provides named slots where plugins can inject content:

```javascript
import { registerCheckoutBlock } from '@woocommerce/blocks-checkout';
import { __ } from '@wordpress/i18n';
import { useState } from '@wordpress/element';
import { CheckboxControl, TextControl } from '@wordpress/components';

const GiftWrapBlock = ({ checkoutExtensionData }) => {
    const { setExtensionData } = checkoutExtensionData;
    const [giftWrap, setGiftWrap] = useState(false);
    const [giftMessage, setGiftMessage] = useState('');

    const settings = wc.wcSettings.getSetting('my-woo-plugin_data', {});

    if (!settings.giftWrapEnabled) {
        return null;
    }

    const handleGiftWrapChange = (checked) => {
        setGiftWrap(checked);
        setExtensionData('my-woo-plugin', 'gift_wrap', checked);
    };

    const handleMessageChange = (value) => {
        setGiftMessage(value);
        setExtensionData('my-woo-plugin', 'gift_message', value);
    };

    return (
        <div className="my-plugin-gift-wrap">
            <CheckboxControl
                label={__('Add gift wrapping', 'my-woo-plugin') + ` (+$${settings.giftWrapPrice})`}
                checked={giftWrap}
                onChange={handleGiftWrapChange}
            />
            {giftWrap && (
                <TextControl
                    label={__('Gift message (optional)', 'my-woo-plugin')}
                    value={giftMessage}
                    onChange={handleMessageChange}
                    maxLength={200}
                />
            )}
        </div>
    );
};

registerCheckoutBlock({
    metadata: {
        name: 'my-woo-plugin/gift-wrap',
        parent: ['woocommerce/checkout-totals-block'],
    },
    component: GiftWrapBlock,
});
```

### Available Checkout Slots (Parent Blocks)

| Parent Block | Location |
|-------------|----------|
| `woocommerce/checkout-fields-block` | Main checkout form area (billing/shipping) |
| `woocommerce/checkout-totals-block` | Order summary / totals sidebar |
| `woocommerce/checkout-contact-information-block` | Contact/email section |
| `woocommerce/checkout-shipping-address-block` | Shipping address section |
| `woocommerce/checkout-billing-address-block` | Billing address section |
| `woocommerce/checkout-shipping-methods-block` | Shipping method selection |
| `woocommerce/checkout-payment-methods-block` | Payment method selection |
| `woocommerce/checkout-order-note-block` | Order notes section |

### Checkout Filters (JavaScript)

Modify checkout data using filters:

```javascript
import { registerCheckoutFilters } from '@woocommerce/blocks-checkout';

registerCheckoutFilters('my-woo-plugin', {
    // Modify the total label
    totalLabel: (label, extensions, args) => {
        return label;
    },

    // Modify cart item price
    cartItemPrice: (price, extensions, args) => {
        const { cartItem } = args;
        if (cartItem.extensions?.['my-woo-plugin']?.hasDiscount) {
            return `<del>${price}</del> <ins>${cartItem.extensions['my-woo-plugin'].discountedPrice}</ins>`;
        }
        return price;
    },

    // Modify the place order button label
    placeOrderButtonLabel: (label, extensions) => {
        return label;
    },

    // Modify subtotal displayed for each item
    subtotalPriceFormat: (priceFormat, extensions, args) => {
        return priceFormat;
    },
});
```

### Processing Extension Data on the Server

Handle extension data submitted from the block checkout:

```php
add_action('woocommerce_blocks_loaded', function () {
    // Validate and process extension data during checkout
    woocommerce_store_api_register_endpoint_data([
        'endpoint'        => \Automattic\WooCommerce\StoreApi\Schemas\V1\CheckoutSchema::IDENTIFIER,
        'namespace'       => 'my-woo-plugin',
        'schema_callback' => function () {
            return [
                'gift_wrap' => [
                    'description' => 'Whether gift wrapping is requested',
                    'type'        => 'boolean',
                    'context'     => ['view', 'edit'],
                    'arg_options' => [
                        'validate_callback' => function ($value) {
                            return is_bool($value);
                        },
                    ],
                ],
                'gift_message' => [
                    'description' => 'Gift message text',
                    'type'        => 'string',
                    'context'     => ['view', 'edit'],
                    'arg_options' => [
                        'sanitize_callback' => 'sanitize_textarea_field',
                    ],
                ],
            ];
        },
        'schema_type'     => ARRAY_A,
    ]);

    // Save extension data when order is created
    add_action('woocommerce_store_api_checkout_order_processed', function ($order) {
        $request = WC()->session->get('store_api_draft_order');
        // Extension data is available on the order via the checkout process
    });
});

// Hook into checkout to save the data
add_action('woocommerce_checkout_create_order', function ($order, $data) {
    // For block checkout, extension data arrives via the Store API
    // For classic checkout, it arrives via POST
}, 10, 2);
```

## Block-Based Cart

The cart block provides similar extension points:

```javascript
import { registerCheckoutBlock } from '@woocommerce/blocks-checkout';

const CartUpsellBlock = ({ cart }) => {
    const { cartItems } = cart;
    // Display upsell suggestions based on cart contents
    return (
        <div className="my-plugin-cart-upsell">
            <h3>{__('You might also like', 'my-woo-plugin')}</h3>
            {/* Upsell product cards */}
        </div>
    );
};

registerCheckoutBlock({
    metadata: {
        name: 'my-woo-plugin/cart-upsell',
        parent: ['woocommerce/cart-totals-block'],
    },
    component: CartUpsellBlock,
});
```

## Store API Custom Endpoints for Blocks

Extend the Store API with custom routes:

```php
use Automattic\WooCommerce\StoreApi\Schemas\V1\CartSchema;
use Automattic\WooCommerce\StoreApi\StoreApi;
use Automattic\WooCommerce\StoreApi\Schemas\ExtendSchema;

add_action('woocommerce_blocks_loaded', function () {
    $extend = StoreApi::container()->get(ExtendSchema::class);

    // Add custom data to cart items
    $extend->register_endpoint_data([
        'endpoint'        => \Automattic\WooCommerce\StoreApi\Schemas\V1\CartItemSchema::IDENTIFIER,
        'namespace'       => 'my-woo-plugin',
        'data_callback'   => function ($cart_item) {
            $product = $cart_item['data'];
            return [
                'custom_badge'  => $product->get_meta('_my_plugin_badge') ?: null,
                'estimated_delivery' => my_plugin_estimate_delivery($product->get_id()),
            ];
        },
        'schema_callback' => function () {
            return [
                'custom_badge' => [
                    'type'        => ['string', 'null'],
                    'description' => 'Custom product badge text',
                    'readonly'    => true,
                ],
                'estimated_delivery' => [
                    'type'        => 'string',
                    'description' => 'Estimated delivery date',
                    'readonly'    => true,
                ],
            ];
        },
        'schema_type'     => ARRAY_A,
    ]);
});
```

## Template Overrides

### Classic Templates

WooCommerce loads templates from its `templates/` directory. Themes and plugins override them:

**Override priority (highest wins):**
1. Child theme: `wp-content/themes/child-theme/woocommerce/`
2. Parent theme: `wp-content/themes/parent-theme/woocommerce/`
3. WooCommerce default: `wp-content/plugins/woocommerce/templates/`

### Plugin Template Overrides

Override WooCommerce core templates from a plugin:

```php
add_filter('woocommerce_locate_template', function ($template, $template_name, $template_path) {
    $plugin_template = MY_WOO_PLUGIN_PATH . 'templates/woocommerce/' . $template_name;

    if (file_exists($plugin_template)) {
        return $plugin_template;
    }

    return $template;
}, 10, 3);
```

### Loading Plugin Templates

Provide templates that themes can override:

```php
function my_plugin_get_template($template_name, $args = []) {
    wc_get_template(
        $template_name,
        $args,
        'my-woo-plugin/',                    // Theme subdirectory
        MY_WOO_PLUGIN_PATH . 'templates/'    // Plugin default path
    );
}

// Usage
my_plugin_get_template('checkout/gift-wrap-field.php', [
    'enabled' => true,
    'price'   => '5.00',
]);
```

The template file (`templates/checkout/gift-wrap-field.php`):

```php
<?php
defined('ABSPATH') || exit;
?>
<div class="my-plugin-gift-wrap-field">
    <label>
        <input type="checkbox" name="gift_wrap" value="1" />
        <?php echo esc_html(sprintf(
            __('Add gift wrapping (+%s)', 'my-woo-plugin'),
            wc_price($price)
        )); ?>
    </label>
</div>
```

### Block Theme Templates

Block themes (Full Site Editing) use HTML template files. WooCommerce provides block-based templates for:

- `archive-product.html` -- Product archive / shop page
- `single-product.html` -- Single product page
- `taxonomy-product_cat.html` -- Product category page
- `taxonomy-product_tag.html` -- Product tag page

Plugins can register custom block templates:

```php
add_filter('get_block_templates', function ($query_result, $query, $template_type) {
    // Add custom block templates
    return $query_result;
}, 10, 3);
```

## Product Page Customization

### Adding Content to Product Pages

```php
// Add content after the add-to-cart button
add_action('woocommerce_after_add_to_cart_button', function () {
    global $product;
    $guarantee = $product->get_meta('_my_plugin_guarantee');
    if ($guarantee) {
        echo '<div class="my-plugin-guarantee">';
        echo '<span class="dashicons dashicons-shield"></span> ';
        echo esc_html($guarantee);
        echo '</div>';
    }
});

// Add a custom product tab
add_filter('woocommerce_product_tabs', function ($tabs) {
    global $product;

    $specs = $product->get_meta('_my_plugin_specifications');
    if ($specs) {
        $tabs['my_plugin_specs'] = [
            'title'    => __('Specifications', 'my-woo-plugin'),
            'priority' => 15,
            'callback' => function () {
                global $product;
                $specs = $product->get_meta('_my_plugin_specifications');
                echo '<h2>' . esc_html__('Product Specifications', 'my-woo-plugin') . '</h2>';
                echo wp_kses_post($specs);
            },
        ];
    }

    return $tabs;
});

// Modify product thumbnails
add_filter('woocommerce_single_product_image_thumbnail_html', function ($html, $attachment_id) {
    // Add lazy loading or custom attributes
    return str_replace('<img ', '<img loading="lazy" ', $html);
}, 10, 2);
```

### Product Archive Customization

```php
// Add badge to product loop items
add_action('woocommerce_before_shop_loop_item_title', function () {
    global $product;
    $badge = $product->get_meta('_my_plugin_badge');
    if ($badge) {
        echo '<span class="my-plugin-badge">' . esc_html($badge) . '</span>';
    }
}, 9);

// Change products per page
add_filter('loop_shop_per_page', function ($cols) {
    return 24;
});

// Change product columns
add_filter('loop_shop_columns', function ($cols) {
    return 4;
});

// Custom sorting options
add_filter('woocommerce_catalog_orderby', function ($options) {
    $options['my_plugin_popular'] = __('Most Popular', 'my-woo-plugin');
    return $options;
});

add_action('woocommerce_product_query', function ($query) {
    if (isset($_GET['orderby']) && $_GET['orderby'] === 'my_plugin_popular') {
        $query->set('meta_key', '_my_plugin_popularity_score');
        $query->set('orderby', 'meta_value_num');
        $query->set('order', 'DESC');
    }
});
```

## Mini Cart Customization

```php
// Add content below mini cart items
add_action('woocommerce_mini_cart_contents', function () {
    $free_shipping_threshold = 50;
    $cart_total = WC()->cart->get_subtotal();
    $remaining = $free_shipping_threshold - $cart_total;

    if ($remaining > 0) {
        echo '<li class="my-plugin-free-shipping-notice">';
        echo '<p>' . esc_html(sprintf(
            __('Add %s more for free shipping!', 'my-woo-plugin'),
            wc_price($remaining)
        )) . '</p>';
        echo '</li>';
    }
});

// Modify mini cart item display
add_filter('woocommerce_widget_cart_item_quantity', function ($quantity_html, $cart_item, $cart_item_key) {
    // Add remove link
    return $quantity_html . ' <a href="' . esc_url(wc_get_cart_remove_url($cart_item_key)) . '" class="remove">&times;</a>';
}, 10, 3);
```

## Payment Method Integration for Block Checkout

Payment gateways must register a block-based payment method component to appear in the block checkout. Without this registration, the gateway is only available on the classic checkout.

### PHP Registration

```php
use Automattic\WooCommerce\Blocks\Payments\Integrations\AbstractPaymentMethodType;

class My_Gateway_Blocks extends AbstractPaymentMethodType {
    protected $name = 'my_payment';

    public function initialize() {
        $this->settings = get_option('woocommerce_my_payment_settings', []);
    }

    public function is_active() {
        return !empty($this->settings['enabled']) && 'yes' === $this->settings['enabled'];
    }

    public function get_payment_method_script_handles() {
        wp_register_script(
            'my-payment-blocks',
            plugins_url('assets/js/payment-blocks.js', MY_WOO_PLUGIN_FILE),
            ['wc-blocks-registry', 'wc-settings', 'wp-element', 'wp-html-entities', 'wp-i18n'],
            MY_WOO_PLUGIN_VERSION,
            true
        );
        return ['my-payment-blocks'];
    }

    public function get_payment_method_data() {
        return [
            'title'       => $this->settings['title'] ?? '',
            'description' => $this->settings['description'] ?? '',
            'supports'    => ['products', 'refunds'],
        ];
    }
}

add_action('woocommerce_blocks_loaded', function () {
    add_action('woocommerce_blocks_payment_method_type_registration', function ($registry) {
        $registry->register(new My_Gateway_Blocks());
    });
});
```

### JavaScript Component

```javascript
const { registerPaymentMethod } = window.wc.wcBlocksRegistry;
const { decodeEntities } = window.wp.htmlEntities;
const { getSetting } = window.wc.wcSettings;

const settings = getSetting('my_payment_data', {});

registerPaymentMethod({
    name: 'my_payment',
    label: decodeEntities(settings.title) || 'My Payment',
    content: decodeEntities(settings.description || ''),
    edit: decodeEntities(settings.description || ''),
    canMakePayment: () => true,
    ariaLabel: decodeEntities(settings.title) || 'My Payment',
    supports: {
        features: settings.supports || ['products'],
    },
});
```

## Handling Both Classic and Block Checkout

Many stores still use the classic shortcode-based checkout. Design plugins to support both:

```php
function my_plugin_is_block_checkout() {
    // Check if the checkout page uses the block-based checkout
    $checkout_page_id = wc_get_page_id('checkout');
    if ($checkout_page_id <= 0) {
        return false;
    }

    $checkout_page = get_post($checkout_page_id);
    if (!$checkout_page) {
        return false;
    }

    return has_block('woocommerce/checkout', $checkout_page);
}
```

For classic checkout, register hooks on `woocommerce_checkout_fields`, `woocommerce_checkout_process`, and `woocommerce_checkout_create_order`. For block checkout, implement `IntegrationInterface` and use `registerCheckoutBlock()` on the JavaScript side. Both paths must save the same data to order meta so that admin views and email templates work consistently regardless of which checkout was used.

## Woo Express and Block-Only Stores

WooCommerce-powered hosted stores on WordPress.com (Woo Express) use block checkout exclusively. Plugins targeting these stores must have full block checkout compatibility with no fallback to classic checkout templates. Test plugins against Woo Express environments using a WordPress.com development site.
