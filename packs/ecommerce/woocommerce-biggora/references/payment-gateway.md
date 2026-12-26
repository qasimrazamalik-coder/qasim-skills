# WooCommerce Payment Gateway Development

## WC_Payment_Gateway Class Extension

Payment gateways extend the `WC_Payment_Gateway` class and register with WooCommerce via the `woocommerce_payment_gateways` filter:

```php
add_filter('woocommerce_payment_gateways', function ($gateways) {
    $gateways[] = 'WC_Gateway_My_Payment';
    return $gateways;
});
```

### Class Structure

```php
class WC_Gateway_My_Payment extends WC_Payment_Gateway {

    public function __construct() {
        // Gateway ID (unique identifier)
        $this->id = 'my_payment';

        // Gateway icon displayed on checkout
        $this->icon = apply_filters('wc_my_payment_icon', plugins_url('assets/images/icon.png', MY_WOO_PLUGIN_FILE));

        // Show/hide payment fields on checkout
        $this->has_fields = true;

        // Gateway title in admin
        $this->method_title = __('My Payment Gateway', 'my-woo-plugin');

        // Gateway description in admin
        $this->method_description = __('Accept payments via My Payment service.', 'my-woo-plugin');

        // Supported features
        $this->supports = [
            'products',
            'refunds',
            'tokenization',
            'add_payment_method',
            'subscriptions',                        // WooCommerce Subscriptions
            'subscription_cancellation',
            'subscription_suspension',
            'subscription_reactivation',
            'subscription_amount_changes',
            'subscription_date_changes',
            'subscription_payment_method_change',
            'subscription_payment_method_change_customer',
            'subscription_payment_method_change_admin',
            'multiple_subscriptions',
        ];

        // Load settings fields
        $this->init_form_fields();
        $this->init_settings();

        // Get settings values
        $this->title       = $this->get_option('title');
        $this->description = $this->get_option('description');
        $this->enabled     = $this->get_option('enabled');
        $this->testmode    = 'yes' === $this->get_option('testmode');
        $this->api_key     = $this->testmode
            ? $this->get_option('test_api_key')
            : $this->get_option('live_api_key');
        $this->api_secret  = $this->testmode
            ? $this->get_option('test_api_secret')
            : $this->get_option('live_api_secret');

        // Save settings hook
        add_action('woocommerce_update_options_payment_gateways_' . $this->id, [$this, 'process_admin_options']);

        // Webhook handler
        add_action('woocommerce_api_' . $this->id, [$this, 'webhook_handler']);

        // Custom scripts for payment fields
        add_action('wp_enqueue_scripts', [$this, 'payment_scripts']);
    }
}
```

## init_form_fields()

Define the settings fields displayed in WooCommerce > Settings > Payments > [Gateway]:

```php
public function init_form_fields() {
    $this->form_fields = [
        'enabled' => [
            'title'   => __('Enable/Disable', 'my-woo-plugin'),
            'type'    => 'checkbox',
            'label'   => __('Enable My Payment Gateway', 'my-woo-plugin'),
            'default' => 'no',
        ],
        'title' => [
            'title'       => __('Title', 'my-woo-plugin'),
            'type'        => 'text',
            'description' => __('Payment method title shown to the customer.', 'my-woo-plugin'),
            'default'     => __('Credit Card (My Payment)', 'my-woo-plugin'),
            'desc_tip'    => true,
        ],
        'description' => [
            'title'       => __('Description', 'my-woo-plugin'),
            'type'        => 'textarea',
            'description' => __('Payment method description shown to the customer.', 'my-woo-plugin'),
            'default'     => __('Pay securely using your credit card.', 'my-woo-plugin'),
        ],
        'testmode' => [
            'title'       => __('Test Mode', 'my-woo-plugin'),
            'type'        => 'checkbox',
            'label'       => __('Enable test/sandbox mode', 'my-woo-plugin'),
            'default'     => 'yes',
            'description' => __('Use test API keys for sandbox transactions.', 'my-woo-plugin'),
        ],
        'test_api_key' => [
            'title'       => __('Test API Key', 'my-woo-plugin'),
            'type'        => 'text',
            'description' => __('API key for the test/sandbox environment.', 'my-woo-plugin'),
            'default'     => '',
        ],
        'test_api_secret' => [
            'title'       => __('Test API Secret', 'my-woo-plugin'),
            'type'        => 'password',
            'description' => __('API secret for the test/sandbox environment.', 'my-woo-plugin'),
            'default'     => '',
        ],
        'live_api_key' => [
            'title'       => __('Live API Key', 'my-woo-plugin'),
            'type'        => 'text',
            'description' => __('API key for the live/production environment.', 'my-woo-plugin'),
            'default'     => '',
        ],
        'live_api_secret' => [
            'title'       => __('Live API Secret', 'my-woo-plugin'),
            'type'        => 'password',
            'description' => __('API secret for the live/production environment.', 'my-woo-plugin'),
            'default'     => '',
        ],
        'capture' => [
            'title'       => __('Capture Mode', 'my-woo-plugin'),
            'type'        => 'select',
            'description' => __('Choose whether to capture payments immediately or authorize only.', 'my-woo-plugin'),
            'default'     => 'capture',
            'options'     => [
                'capture'   => __('Capture immediately', 'my-woo-plugin'),
                'authorize' => __('Authorize only (capture later)', 'my-woo-plugin'),
            ],
        ],
        'webhook_secret' => [
            'title'       => __('Webhook Secret', 'my-woo-plugin'),
            'type'        => 'password',
            'description' => sprintf(
                // translators: %s is the webhook URL
                __('Webhook endpoint: %s', 'my-woo-plugin'),
                home_url('/wc-api/my_payment/')
            ),
            'default'     => '',
        ],
        'debug' => [
            'title'   => __('Debug Log', 'my-woo-plugin'),
            'type'    => 'checkbox',
            'label'   => __('Enable logging', 'my-woo-plugin'),
            'default' => 'no',
            'description' => sprintf(
                // translators: %s is the log file path
                __('Log events to %s', 'my-woo-plugin'),
                '<code>' . WC_Log_Handler_File::get_log_file_path('my_payment') . '</code>'
            ),
        ],
    ];
}
```

## Payment Processing Lifecycle

### process_payment()

The core method called when the customer clicks "Place Order":

```php
public function process_payment($order_id) {
    $order = wc_get_order($order_id);

    if (!$order) {
        wc_add_notice(__('Order not found.', 'my-woo-plugin'), 'error');
        return ['result' => 'failure'];
    }

    try {
        // Build the API request
        $payment_data = [
            'amount'      => $this->get_order_total_in_cents($order),
            'currency'    => $order->get_currency(),
            'description' => sprintf(
                // translators: %s is the order number
                __('Order %s', 'my-woo-plugin'),
                $order->get_order_number()
            ),
            'metadata'    => [
                'order_id'    => $order->get_id(),
                'order_key'   => $order->get_order_key(),
                'customer_id' => $order->get_customer_id(),
            ],
            'customer'    => [
                'email' => $order->get_billing_email(),
                'name'  => $order->get_formatted_billing_full_name(),
            ],
        ];

        // Get the payment token from the checkout form
        $token = isset($_POST['my_payment_token'])
            ? sanitize_text_field(wp_unslash($_POST['my_payment_token']))
            : '';

        if (empty($token)) {
            throw new Exception(__('Payment token is missing.', 'my-woo-plugin'));
        }

        $payment_data['token'] = $token;

        // Determine capture mode
        $capture = $this->get_option('capture') === 'capture';
        $payment_data['capture'] = $capture;

        // Call the payment API
        $response = $this->api_request('payments', $payment_data);

        if (!$response || isset($response['error'])) {
            $error_message = $response['error']['message'] ?? __('Payment failed.', 'my-woo-plugin');
            throw new Exception($error_message);
        }

        // Store transaction ID on the order
        $order->set_transaction_id($response['id']);
        $order->update_meta_data('_my_payment_charge_id', $response['id']);
        $order->update_meta_data('_my_payment_captured', $capture ? 'yes' : 'no');

        if ($capture) {
            // Payment captured immediately
            $order->payment_complete($response['id']);
            $order->add_order_note(
                sprintf(
                    // translators: %s is the transaction ID
                    __('Payment captured. Transaction ID: %s', 'my-woo-plugin'),
                    $response['id']
                )
            );
        } else {
            // Authorization only
            $order->update_status(
                'on-hold',
                sprintf(
                    // translators: %s is the transaction ID
                    __('Payment authorized. Transaction ID: %s. Capture manually when ready to ship.', 'my-woo-plugin'),
                    $response['id']
                )
            );
        }

        $order->save();

        // Empty the cart
        WC()->cart->empty_cart();

        // Return success with redirect URL
        return [
            'result'   => 'success',
            'redirect' => $this->get_return_url($order),
        ];

    } catch (Exception $e) {
        $this->log('Payment error for order #' . $order_id . ': ' . $e->getMessage());

        wc_add_notice($e->getMessage(), 'error');

        $order->update_status('failed', $e->getMessage());

        return ['result' => 'failure'];
    }
}

private function get_order_total_in_cents($order) {
    $total = $order->get_total();
    $currency = $order->get_currency();

    // Zero-decimal currencies (JPY, KRW, etc.)
    $zero_decimal = ['BIF', 'CLP', 'DJF', 'GNF', 'JPY', 'KMF', 'KRW', 'MGA', 'PYG', 'RWF', 'UGX', 'VND', 'VUV', 'XAF', 'XOF', 'XPF'];

    if (in_array($currency, $zero_decimal, true)) {
        return (int) $total;
    }

    return (int) round($total * 100);
}
```

### Payment Fields on Checkout

Render custom payment fields (card input, hosted fields):

```php
public function payment_fields() {
    // Display description
    if ($this->description) {
        echo '<p>' . wp_kses_post($this->description) . '</p>';
    }

    if ($this->testmode) {
        echo '<p class="my-payment-test-mode">';
        echo esc_html__('TEST MODE: No real charges will be made.', 'my-woo-plugin');
        echo '</p>';
    }

    // Display saved payment methods (tokenization)
    if ($this->supports('tokenization') && is_checkout()) {
        $this->saved_payment_methods();
    }

    // Card input container (for hosted payment fields)
    echo '<fieldset id="wc-' . esc_attr($this->id) . '-cc-form" class="wc-credit-card-form wc-payment-form">';

    echo '<div id="my-payment-card-element"></div>';
    echo '<div id="my-payment-card-errors" role="alert"></div>';
    echo '<input type="hidden" name="my_payment_token" id="my-payment-token" />';

    echo '</fieldset>';

    // Option to save card (when tokenization is supported)
    if ($this->supports('tokenization') && is_checkout() && is_user_logged_in()) {
        $this->save_payment_method_checkbox();
    }
}

public function payment_scripts() {
    if (!is_checkout() && !is_add_payment_method_page()) {
        return;
    }

    if ('no' === $this->enabled) {
        return;
    }

    // Enqueue the payment provider's JS SDK
    wp_enqueue_script(
        'my-payment-sdk',
        'https://js.mypayment.com/v3/',
        [],
        null,
        true
    );

    // Enqueue the plugin's checkout handler
    wp_enqueue_script(
        'my-payment-checkout',
        plugins_url('assets/js/checkout.js', MY_WOO_PLUGIN_FILE),
        ['jquery', 'my-payment-sdk'],
        MY_WOO_PLUGIN_VERSION,
        true
    );

    wp_localize_script('my-payment-checkout', 'myPaymentParams', [
        'publishableKey' => $this->testmode
            ? $this->get_option('test_publishable_key')
            : $this->get_option('live_publishable_key'),
        'ajaxUrl'        => admin_url('admin-ajax.php'),
        'nonce'          => wp_create_nonce('my-payment-checkout'),
    ]);
}
```

## Tokenization Support

### WC_Payment_Token

Save and reuse payment methods:

```php
// Save token after successful payment
private function save_token($order, $response) {
    if (!isset($response['card']) || !is_user_logged_in()) {
        return;
    }

    $token = new WC_Payment_Token_CC();
    $token->set_token($response['card']['token']);
    $token->set_gateway_id($this->id);
    $token->set_card_type($response['card']['brand']);    // visa, mastercard, amex
    $token->set_last4($response['card']['last4']);
    $token->set_expiry_month($response['card']['exp_month']);
    $token->set_expiry_year($response['card']['exp_year']);
    $token->set_user_id(get_current_user_id());
    $token->set_default(true);
    $token->save();

    // Associate token with the order
    $order->add_payment_token($token);
}

// Use a saved token for payment
private function process_token_payment($order, $token_id) {
    $token = WC_Payment_Tokens::get($token_id);

    if (!$token || $token->get_user_id() !== get_current_user_id()) {
        throw new Exception(__('Invalid payment method.', 'my-woo-plugin'));
    }

    $payment_data = [
        'amount'         => $this->get_order_total_in_cents($order),
        'currency'       => $order->get_currency(),
        'payment_token'  => $token->get_token(),
        'capture'        => $this->get_option('capture') === 'capture',
    ];

    return $this->api_request('payments', $payment_data);
}
```

## Refund Handling

### process_refund()

Process refunds from the WooCommerce admin:

```php
public function process_refund($order_id, $amount = null, $reason = '') {
    $order = wc_get_order($order_id);

    if (!$order) {
        return new WP_Error('invalid_order', __('Order not found.', 'my-woo-plugin'));
    }

    $charge_id = $order->get_meta('_my_payment_charge_id');

    if (empty($charge_id)) {
        return new WP_Error('no_charge', __('No payment charge found for this order.', 'my-woo-plugin'));
    }

    try {
        $refund_data = [
            'charge'   => $charge_id,
            'amount'   => (int) round($amount * 100), // Convert to cents
            'reason'   => $reason ?: __('Refund from WooCommerce admin.', 'my-woo-plugin'),
            'metadata' => [
                'order_id'     => $order->get_id(),
                'refund_reason' => $reason,
            ],
        ];

        $response = $this->api_request('refunds', $refund_data);

        if (!$response || isset($response['error'])) {
            $error = $response['error']['message'] ?? __('Refund failed.', 'my-woo-plugin');
            return new WP_Error('refund_failed', $error);
        }

        $order->add_order_note(
            sprintf(
                // translators: 1: refund amount, 2: refund ID, 3: reason
                __('Refunded %1$s. Refund ID: %2$s. Reason: %3$s', 'my-woo-plugin'),
                wc_price($amount),
                $response['id'],
                $reason ?: __('N/A', 'my-woo-plugin')
            )
        );

        $this->log('Refund successful for order #' . $order_id . '. Refund ID: ' . $response['id']);

        return true;

    } catch (Exception $e) {
        $this->log('Refund error for order #' . $order_id . ': ' . $e->getMessage());
        return new WP_Error('refund_error', $e->getMessage());
    }
}
```

## 3D Secure and Redirect Flows

Handle payment methods that require customer authentication via a redirect:

```php
public function process_payment($order_id) {
    $order = wc_get_order($order_id);

    // ... build payment data ...

    $response = $this->api_request('payments', $payment_data);

    if (isset($response['status']) && $response['status'] === 'requires_action') {
        // Store the payment intent for later confirmation
        $order->update_meta_data('_my_payment_intent_id', $response['id']);
        $order->update_status('pending', __('Awaiting 3D Secure authentication.', 'my-woo-plugin'));
        $order->save();

        // Redirect to 3D Secure authentication page
        return [
            'result'   => 'success',
            'redirect' => $response['redirect_url'],
        ];
    }

    // Handle immediate success
    if ($response['status'] === 'succeeded') {
        $order->payment_complete($response['id']);
        WC()->cart->empty_cart();
        return [
            'result'   => 'success',
            'redirect' => $this->get_return_url($order),
        ];
    }

    throw new Exception(__('Unexpected payment status.', 'my-woo-plugin'));
}

// Handle the return from 3D Secure redirect
public function handle_3ds_return() {
    if (!isset($_GET['order_id']) || !isset($_GET['order_key'])) {
        wp_redirect(wc_get_checkout_url());
        exit;
    }

    $order_id = absint($_GET['order_id']);
    $order_key = sanitize_text_field(wp_unslash($_GET['order_key']));
    $order = wc_get_order($order_id);

    if (!$order || $order->get_order_key() !== $order_key) {
        wc_add_notice(__('Invalid order.', 'my-woo-plugin'), 'error');
        wp_redirect(wc_get_checkout_url());
        exit;
    }

    $intent_id = $order->get_meta('_my_payment_intent_id');

    // Confirm the payment with the provider
    $response = $this->api_request('payments/' . $intent_id . '/confirm', []);

    if ($response['status'] === 'succeeded') {
        $order->payment_complete($response['id']);
        WC()->cart->empty_cart();
        wp_redirect($this->get_return_url($order));
        exit;
    }

    // Authentication failed
    $order->update_status('failed', __('3D Secure authentication failed.', 'my-woo-plugin'));
    wc_add_notice(__('Payment authentication failed. Please try again.', 'my-woo-plugin'), 'error');
    wp_redirect(wc_get_checkout_url());
    exit;
}
```

Register the 3DS return endpoint:

```php
// In the constructor
add_action('woocommerce_api_my_payment_3ds_return', [$this, 'handle_3ds_return']);
```

The return URL for the 3DS redirect is: `https://store.example.com/wc-api/my_payment_3ds_return/?order_id=123&order_key=wc_order_xxx`

## Webhook Handling

Process asynchronous payment notifications:

```php
public function webhook_handler() {
    $payload = file_get_contents('php://input');
    $sig_header = isset($_SERVER['HTTP_X_MY_PAYMENT_SIGNATURE'])
        ? sanitize_text_field(wp_unslash($_SERVER['HTTP_X_MY_PAYMENT_SIGNATURE']))
        : '';

    // Verify signature
    $webhook_secret = $this->get_option('webhook_secret');
    $expected_sig = hash_hmac('sha256', $payload, $webhook_secret);

    if (!hash_equals($expected_sig, $sig_header)) {
        $this->log('Webhook signature verification failed.');
        status_header(401);
        exit('Invalid signature');
    }

    $event = json_decode($payload, true);

    if (!$event || !isset($event['type'])) {
        status_header(400);
        exit('Invalid payload');
    }

    $this->log('Webhook received: ' . $event['type']);

    switch ($event['type']) {
        case 'payment.succeeded':
            $this->handle_payment_succeeded($event['data']);
            break;

        case 'payment.failed':
            $this->handle_payment_failed($event['data']);
            break;

        case 'refund.completed':
            $this->handle_refund_completed($event['data']);
            break;

        case 'dispute.created':
            $this->handle_dispute_created($event['data']);
            break;

        default:
            $this->log('Unhandled webhook type: ' . $event['type']);
    }

    status_header(200);
    exit('OK');
}

private function handle_payment_succeeded($data) {
    $order_id = $data['metadata']['order_id'] ?? 0;
    $order = wc_get_order($order_id);

    if (!$order) {
        $this->log('Webhook: Order #' . $order_id . ' not found.');
        return;
    }

    // Idempotency: skip if already processed
    if ($order->is_paid()) {
        $this->log('Webhook: Order #' . $order_id . ' already paid. Skipping.');
        return;
    }

    $order->payment_complete($data['id']);
    $order->add_order_note(
        sprintf(
            __('Payment confirmed via webhook. Transaction ID: %s', 'my-woo-plugin'),
            $data['id']
        )
    );
}

private function handle_payment_failed($data) {
    $order_id = $data['metadata']['order_id'] ?? 0;
    $order = wc_get_order($order_id);

    if (!$order) return;

    $reason = $data['failure_reason'] ?? __('Unknown error', 'my-woo-plugin');
    $order->update_status('failed', sprintf(__('Payment failed: %s', 'my-woo-plugin'), $reason));
}

private function handle_refund_completed($data) {
    $order_id = $data['metadata']['order_id'] ?? 0;
    $order = wc_get_order($order_id);

    if (!$order) return;

    $amount = $data['amount'] / 100; // Convert from cents
    $order->add_order_note(
        sprintf(
            __('Refund of %s confirmed via webhook. Refund ID: %s', 'my-woo-plugin'),
            wc_price($amount, ['currency' => $order->get_currency()]),
            $data['id']
        )
    );
}

private function handle_dispute_created($data) {
    $order_id = $data['metadata']['order_id'] ?? 0;
    $order = wc_get_order($order_id);

    if (!$order) return;

    $order->update_status('on-hold', sprintf(
        __('Payment dispute opened. Dispute ID: %s. Respond by %s.', 'my-woo-plugin'),
        $data['id'],
        $data['due_by'] ?? 'N/A'
    ));
}
```

## Test/Sandbox Mode Implementation

```php
private function api_request($endpoint, $data, $method = 'POST') {
    $base_url = $this->testmode
        ? 'https://sandbox.mypayment.com/api/v1/'
        : 'https://api.mypayment.com/v1/';

    $url = $base_url . $endpoint;

    $args = [
        'method'  => $method,
        'headers' => [
            'Content-Type'  => 'application/json',
            'Authorization' => 'Bearer ' . $this->api_key,
            'User-Agent'    => 'WooCommerce/' . WC_VERSION . ' MyPaymentPlugin/' . MY_WOO_PLUGIN_VERSION,
        ],
        'timeout' => 30,
    ];

    if ($method !== 'GET' && !empty($data)) {
        $args['body'] = wp_json_encode($data);
    }

    $this->log('API Request: ' . $method . ' ' . $url);

    $response = wp_remote_request($url, $args);

    if (is_wp_error($response)) {
        $this->log('API Error: ' . $response->get_error_message());
        throw new Exception($response->get_error_message());
    }

    $status_code = wp_remote_retrieve_response_code($response);
    $body = json_decode(wp_remote_retrieve_body($response), true);

    $this->log('API Response (' . $status_code . '): ' . wp_json_encode($body));

    if ($status_code >= 400) {
        $error = $body['error']['message'] ?? __('API request failed.', 'my-woo-plugin');
        throw new Exception($error);
    }

    return $body;
}

private function log($message) {
    if ('yes' === $this->get_option('debug')) {
        $logger = wc_get_logger();
        $logger->debug($message, ['source' => $this->id]);
    }
}
```

## Block Checkout Support for Payment Gateways

Register the gateway with the block checkout:

```php
add_action('woocommerce_blocks_loaded', function () {
    if (!class_exists('Automattic\WooCommerce\Blocks\Payments\Integrations\AbstractPaymentMethodType')) {
        return;
    }

    add_action('woocommerce_blocks_payment_method_type_registration', function ($registry) {
        $registry->register(new My_Payment_Blocks_Support());
    });
});

use Automattic\WooCommerce\Blocks\Payments\Integrations\AbstractPaymentMethodType;

class My_Payment_Blocks_Support extends AbstractPaymentMethodType {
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
            'testmode'    => ($this->settings['testmode'] ?? 'no') === 'yes',
            'publishableKey' => ($this->settings['testmode'] ?? 'no') === 'yes'
                ? ($this->settings['test_publishable_key'] ?? '')
                : ($this->settings['live_publishable_key'] ?? ''),
        ];
    }
}
```

The corresponding JavaScript (`assets/js/payment-blocks.js`):

```javascript
const { registerPaymentMethod } = window.wc.wcBlocksRegistry;
const { decodeEntities } = window.wp.htmlEntities;
const { getSetting } = window.wc.wcSettings;

const settings = getSetting('my_payment_data', {});
const label = decodeEntities(settings.title) || 'My Payment';

const Content = () => {
    return decodeEntities(settings.description || '');
};

const Label = (props) => {
    const { PaymentMethodLabel } = props.components;
    return <PaymentMethodLabel text={label} />;
};

registerPaymentMethod({
    name: 'my_payment',
    label: <Label />,
    content: <Content />,
    edit: <Content />,
    canMakePayment: () => true,
    ariaLabel: label,
    supports: {
        features: settings.supports || ['products'],
    },
});
```

## Subscriptions Support

For WooCommerce Subscriptions compatibility, implement scheduled payment handling:

```php
// Handle subscription renewal payments
add_action('woocommerce_scheduled_subscription_payment_' . $this->id, [$this, 'process_subscription_payment'], 10, 2);

public function process_subscription_payment($amount, $renewal_order) {
    try {
        // Get the saved token from the parent order
        $tokens = $renewal_order->get_payment_tokens();
        if (empty($tokens)) {
            throw new Exception(__('No saved payment method found for subscription renewal.', 'my-woo-plugin'));
        }

        $token = WC_Payment_Tokens::get($tokens[0]);
        if (!$token) {
            throw new Exception(__('Payment token not found.', 'my-woo-plugin'));
        }

        $payment_data = [
            'amount'        => (int) round($amount * 100),
            'currency'      => $renewal_order->get_currency(),
            'payment_token' => $token->get_token(),
            'capture'       => true,
            'metadata'      => [
                'order_id'       => $renewal_order->get_id(),
                'renewal'        => true,
                'subscription_id' => $renewal_order->get_meta('_subscription_renewal'),
            ],
        ];

        $response = $this->api_request('payments', $payment_data);

        if ($response['status'] === 'succeeded') {
            $renewal_order->payment_complete($response['id']);
            $renewal_order->add_order_note(
                sprintf(__('Subscription renewal payment successful. Transaction ID: %s', 'my-woo-plugin'), $response['id'])
            );
        } else {
            throw new Exception(__('Renewal payment was not successful.', 'my-woo-plugin'));
        }

    } catch (Exception $e) {
        $renewal_order->update_status('failed', $e->getMessage());
        $this->log('Subscription renewal failed for order #' . $renewal_order->get_id() . ': ' . $e->getMessage());
    }
}
```

## Gateway Availability Control

Control when the payment gateway is available:

```php
// Filter gateway availability based on conditions
public function is_available() {
    if (!parent::is_available()) {
        return false;
    }

    // Disable for orders below minimum
    $minimum = (float) $this->get_option('minimum_amount', '0');
    if ($minimum > 0 && WC()->cart && WC()->cart->get_total('edit') < $minimum) {
        return false;
    }

    // Disable for specific countries
    $allowed_countries = $this->get_option('allowed_countries', []);
    if (!empty($allowed_countries) && WC()->customer) {
        $billing_country = WC()->customer->get_billing_country();
        if (!in_array($billing_country, $allowed_countries, true)) {
            return false;
        }
    }

    // Disable if API keys are not configured
    if (empty($this->api_key)) {
        return false;
    }

    return true;
}
```
