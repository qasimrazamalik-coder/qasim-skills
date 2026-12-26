# VirtueMart Payment Plugin Lifecycle

## Overview

VirtueMart payment plugins handle the complete payment lifecycle within the Joomla plugin framework. The lifecycle spans from checkout initiation through payment processing, gateway communication, order finalization, and post-payment management (refunds, status updates). Every payment plugin extends `vmPSPlugin` and implements trigger methods that VirtueMart's core calls at specific stages.

The payment flow supports two primary patterns: redirect-based flows (customer is sent to an external gateway page) and server-to-server API flows (payment is processed via backend API calls without leaving the site). Most modern gateways support both patterns, and many combine them (e.g., 3D Secure redirect within an API-based flow).

## Payment Lifecycle Stages

### Stage 1: Display Payment Option -- plgVmDisplayListFEPayment()

Called when the checkout page renders available payment methods. Return payment method information including name, logo, description, and any cost surcharge.

```php
function plgVmDisplayListFEPayment(VirtueMartCart $cart, $selected = 0, &$htmlIn)
{
    if ($this->getPluginMethods($cart->vendorId) === 0) {
        return false;
    }

    $htmla = array();
    foreach ($this->methods as $method) {
        // Check country, amount, and shopper group restrictions
        if ($this->checkConditions($cart, $method, $cart->cartPrices)) {
            $methodSalesPrice = $this->calculateSalesPrice($cart, $method, $cart->cartPrices);
            $method->payment_name = $this->renderPluginName($method);
            $htmla[] = $this->getPluginHtml($method, $selected, $methodSalesPrice);
        }
    }

    $htmlIn[] = $htmla;
    return true;
}
```

### Stage 2: Validate Selection -- plgVmOnSelectCheckPayment()

Called when the customer selects a payment method. Validate the selection and check any prerequisites.

```php
function plgVmOnSelectCheckPayment(VirtueMartCart $cart, &$msg)
{
    return $this->OnSelectCheck($cart);
}
```

### Stage 3: Confirm Order -- plgVmConfirmedOrder()

The primary payment processing trigger. Called when the customer confirms the order. This is where the plugin processes the payment, communicates with the gateway, and determines the order outcome.

```php
function plgVmConfirmedOrder($cart, $order)
{
    // 1. Verify this is the correct payment method
    if (!($method = $this->getVmPluginMethod(
        $order['details']['BT']->virtuemart_paymentmethod_id
    ))) {
        return null;
    }
    if (!$this->selectedThisElement($method->payment_element)) {
        return false;
    }

    // 2. Prepare payment data
    $this->getPaymentCurrency($method, true);
    $currency_code = shopFunctions::getCurrencyByID(
        $method->payment_currency, 'currency_code_3'
    );
    $totalInPaymentCurrency = vmPSPlugin::getAmountInCurrency(
        $order['details']['BT']->order_total,
        $method->payment_currency
    );

    // 3. Store initial payment record
    $dbValues = $this->buildPaymentRecord($order, $method, $totalInPaymentCurrency);
    $this->storePSPluginInternalData($dbValues);

    // 4. Choose flow: redirect or API
    if ($this->isRedirectFlow($method)) {
        return $this->processRedirectPayment($cart, $order, $method, $totalInPaymentCurrency, $currency_code);
    } else {
        return $this->processApiPayment($cart, $order, $method, $totalInPaymentCurrency, $currency_code);
    }
}
```

#### Redirect Flow Implementation

For gateways that require the customer to leave the site (PayPal, bank redirects, 3D Secure):

```php
private function processRedirectPayment($cart, $order, $method, $amount, $currency)
{
    $order_number = $order['details']['BT']->order_number;
    $order_id = $order['details']['BT']->virtuemart_order_id;

    // Build return URLs
    $return_url = JURI::root() . 
        'index.php?option=com_virtuemart&view=pluginresponse' .
        '&task=pluginresponsereceived' .
        '&pm=' . $order['details']['BT']->virtuemart_paymentmethod_id .
        '&on=' . $order_number;

    $cancel_url = JURI::root() . 
        'index.php?option=com_virtuemart&view=pluginresponse' .
        '&task=pluginUserPaymentCancel' .
        '&on=' . $order_number;

    $notify_url = JURI::root() . 
        'index.php?option=com_virtuemart&view=pluginresponse' .
        '&task=pluginnotification' .
        '&tmpl=component';

    // Build gateway request
    $gateway_params = array(
        'merchant_id'  => $method->merchant_id,
        'order_id'     => $order_number,
        'amount'       => $amount['value'],
        'currency'     => $currency,
        'return_url'   => $return_url,
        'cancel_url'   => $cancel_url,
        'notify_url'   => $notify_url,
        'customer_email' => $order['details']['BT']->email,
        'description'  => 'Order ' . $order_number,
    );

    // Add signature/hash
    $gateway_params['signature'] = $this->generateSignature($gateway_params, $method->secret_key);

    // Set order to pending
    $this->updateOrderStatus($order_id, $method->status_pending);

    // Render redirect form
    $html = $this->renderByLayout('redirect_form', array(
        'gateway_url' => $this->getGatewayUrl($method),
        'params' => $gateway_params,
    ));

    // Clear cart confirmation state
    $cart->_confirmDone = false;
    $cart->_dataValidated = false;
    $cart->setCartIntoSession();

    vRequest::setVar('html', $html);
    return true;
}
```

#### Server-to-Server API Flow

For gateways with direct API integration (tokenized cards, stored credentials):

```php
private function processApiPayment($cart, $order, $method, $amount, $currency)
{
    $order_id = $order['details']['BT']->virtuemart_order_id;
    $order_number = $order['details']['BT']->order_number;

    // Build API request
    $request = array(
        'amount'   => intval($amount['value'] * 100),  // Amount in cents
        'currency' => strtolower($currency),
        'description' => 'Order ' . $order_number,
        'metadata' => array('order_number' => $order_number),
    );

    // Call payment gateway API
    $response = $this->callGatewayApi('/charges', $request, $method);

    if ($response && $response->status === 'succeeded') {
        // Payment successful
        $this->updatePaymentRecord($order_number, array(
            'my_transaction_id' => $response->id,
            'my_response_code'  => $response->status,
        ));

        $this->updateOrderStatus($order_id, $method->status_success, 
            'Payment captured: ' . $response->id);

        // Empty the cart
        $cart->emptyCart('', false);

        // Display confirmation
        $html = $this->renderByLayout('confirmation', array(
            'order_number' => $order_number,
            'transaction_id' => $response->id,
        ));
        vRequest::setVar('html', $html);
        return true;
    } else {
        // Payment failed
        $error_msg = $response ? $response->error->message : 'Gateway communication error';
        
        $this->updatePaymentRecord($order_number, array(
            'my_response_code' => 'failed',
            'my_response_message' => $error_msg,
        ));

        $this->updateOrderStatus($order_id, $method->status_canceled, 
            'Payment failed: ' . $error_msg);

        vmError(vmText::sprintf('PLG_VMPAYMENT_MY_PAYMENT_ERROR', $error_msg));
        return false;
    }
}
```

### Stage 4: Handle Customer Return -- plgVmOnPaymentResponseReceived()

Called when the customer returns from an external payment gateway. Verify the payment outcome and display the appropriate result page.

```php
function plgVmOnPaymentResponseReceived(&$html)
{
    // Get response data from gateway redirect
    $order_number = vRequest::getVar('on', '');
    $payment_status = vRequest::getVar('status', '');
    $transaction_id = vRequest::getVar('transaction_id', '');

    if (empty($order_number)) return null;

    // Load order and payment method
    $virtuemart_order_id = VirtueMartModelOrders::getOrderIdByOrderNumber($order_number);
    if (!$virtuemart_order_id) return null;

    $orderModel = VmModel::getModel('orders');
    $order = $orderModel->getOrder($virtuemart_order_id);

    if (!($method = $this->getVmPluginMethod(
        $order['details']['BT']->virtuemart_paymentmethod_id
    ))) {
        return null;
    }
    if (!$this->selectedThisElement($method->payment_element)) return false;

    // Verify response signature
    $response_data = vRequest::getRequest();
    if (!$this->verifySignature($response_data, $method->secret_key)) {
        $this->logInfo('Invalid signature for order ' . $order_number, 'ERROR');
        vmError('Payment verification failed');
        return false;
    }

    // Update payment record
    $this->updatePaymentRecord($order_number, array(
        'my_transaction_id' => $transaction_id,
        'my_response_code' => $payment_status,
    ));

    // Display result to customer
    if ($payment_status === 'success') {
        $html = $this->renderByLayout('response_success', array(
            'order_number' => $order_number,
            'transaction_id' => $transaction_id,
        ));
    } else {
        $html = $this->renderByLayout('response_failure', array(
            'order_number' => $order_number,
            'message' => vRequest::getVar('message', 'Payment was not completed'),
        ));
    }

    return true;
}
```

### Stage 5: Server Notification -- plgVmOnPaymentNotification()

Called when the payment gateway sends a server-to-server notification (IPN, webhook). This is the most critical trigger for payment finalization because it is not dependent on the customer's browser session.

```php
function plgVmOnPaymentNotification()
{
    // Read raw POST body (most gateways send JSON or form data)
    $raw_post = file_get_contents('php://input');
    $notification = json_decode($raw_post);

    if (!$notification || empty($notification->order_id)) {
        return null;
    }

    // Load the order
    $order_number = $notification->order_id;
    $virtuemart_order_id = VirtueMartModelOrders::getOrderIdByOrderNumber($order_number);
    
    if (!$virtuemart_order_id) {
        $this->logInfo('Notification for unknown order: ' . $order_number, 'ERROR');
        return false;
    }

    $orderModel = VmModel::getModel('orders');
    $order = $orderModel->getOrder($virtuemart_order_id);

    if (!($method = $this->getVmPluginMethod(
        $order['details']['BT']->virtuemart_paymentmethod_id
    ))) {
        return null;
    }
    if (!$this->selectedThisElement($method->payment_element)) return false;

    // Verify notification authenticity
    if (!$this->verifyNotificationSignature($raw_post, $method)) {
        $this->logInfo('Invalid notification signature for ' . $order_number, 'ERROR');
        http_response_code(400);
        echo 'Invalid signature';
        return false;
    }

    // Process based on notification type
    switch ($notification->event_type) {
        case 'payment.captured':
            $this->handlePaymentCaptured($order, $method, $notification);
            break;
        case 'payment.failed':
            $this->handlePaymentFailed($order, $method, $notification);
            break;
        case 'refund.completed':
            $this->handleRefundCompleted($order, $method, $notification);
            break;
        default:
            $this->logInfo('Unhandled event: ' . $notification->event_type, 'DEBUG');
    }

    // Acknowledge receipt
    http_response_code(200);
    echo 'OK';
    jexit();
}

private function handlePaymentCaptured($order, $method, $notification)
{
    $order_id = $order['details']['BT']->virtuemart_order_id;
    $order_number = $order['details']['BT']->order_number;

    // Verify amount matches
    $expected = round($order['details']['BT']->order_total * 100);
    if ($notification->amount != $expected) {
        $this->logInfo("Amount mismatch: expected $expected, got {$notification->amount}", 'ERROR');
        return;
    }

    // Update payment record
    $this->updatePaymentRecord($order_number, array(
        'my_transaction_id' => $notification->transaction_id,
        'my_response_code' => 'captured',
        'my_response_message' => 'Payment confirmed via notification',
    ));

    // Update order status to confirmed
    $this->updateOrderStatus($order_id, $method->status_success, 
        'Payment confirmed: ' . $notification->transaction_id);
}
```

## Configuration Fields

### Test/Live Mode Switching

Support sandbox and production environments through configuration:

```php
private function getGatewayUrl($method)
{
    if ($method->sandbox) {
        return 'https://sandbox.gateway.example.com/api';
    }
    return 'https://api.gateway.example.com/api';
}

private function getApiCredentials($method)
{
    if ($method->sandbox) {
        return array(
            'key' => $method->test_api_key,
            'secret' => $method->test_secret_key,
        );
    }
    return array(
        'key' => $method->api_key,
        'secret' => $method->secret_key,
    );
}
```

### Order Status Configuration

Allow store owners to map gateway outcomes to VirtueMart order statuses:

```xml
<!-- In the XML manifest -->
<field name="status_pending" type="vmorderstate" 
       label="VMPAYMENT_STATUS_PENDING" default="P" />
<field name="status_success" type="vmorderstate" 
       label="VMPAYMENT_STATUS_SUCCESS" default="C" />
<field name="status_canceled" type="vmorderstate" 
       label="VMPAYMENT_STATUS_CANCELED" default="X" />
<field name="status_refunded" type="vmorderstate" 
       label="VMPAYMENT_STATUS_REFUNDED" default="R" />
```

Standard VirtueMart order status codes:

- `P` -- Pending
- `U` -- Confirmed by shopper
- `C` -- Confirmed (payment received)
- `X` -- Cancelled
- `R` -- Refunded
- `S` -- Shipped

## Order Status Updates

Use VirtueMart's order model to update status:

```php
private function updateOrderStatus($order_id, $status, $comment = '')
{
    $modelOrder = VmModel::getModel('orders');
    $order = array(
        'order_status'      => $status,
        'customer_notified' => 1,
        'comments'          => $comment,
    );
    $modelOrder->updateStatusForOneOrder($order_id, $order, true);
}
```

The `updateStatusForOneOrder()` method:

- Updates the order status in `#__virtuemart_orders`.
- Creates a history entry in `#__virtuemart_order_histories`.
- Sends customer notification email if `customer_notified` is `1`.
- Fires VirtueMart events that other plugins can observe.

## Refund Handling

### plgVmOnRefund() Trigger

Called when an administrator initiates a refund from the order management interface:

```php
function plgVmOnRefund($order, $method, $amount, $refund_type)
{
    if (!$this->selectedThisElement($method->payment_element)) {
        return null;
    }

    // Load the original transaction
    $payment_record = $this->getDataByOrderNumber($order['details']['BT']->order_number);
    
    if (empty($payment_record->my_transaction_id)) {
        vmError('No transaction ID found for refund');
        return false;
    }

    // Call gateway refund API
    $refund_request = array(
        'transaction_id' => $payment_record->my_transaction_id,
        'amount' => intval($amount * 100),
        'reason' => 'Refund for order ' . $order['details']['BT']->order_number,
    );

    $response = $this->callGatewayApi('/refunds', $refund_request, $method);

    if ($response && $response->status === 'succeeded') {
        // Update order status
        $this->updateOrderStatus(
            $order['details']['BT']->virtuemart_order_id,
            $method->status_refunded,
            'Refund processed: ' . $response->id . ' Amount: ' . $amount
        );

        vmInfo(vmText::sprintf('PLG_VMPAYMENT_MY_PAYMENT_REFUND_SUCCESS', $amount));
        return true;
    }

    $error = $response ? $response->error->message : 'Gateway error';
    vmError(vmText::sprintf('PLG_VMPAYMENT_MY_PAYMENT_REFUND_FAILED', $error));
    return false;
}
```

### Partial vs Full Refunds

Support both partial and full refunds by checking the `$amount` parameter against the original order total:

```php
$original_total = $order['details']['BT']->order_total;
$is_partial = ($amount < $original_total);

if ($is_partial) {
    // Partial refund -- keep order status as confirmed, add note
    $status = $order['details']['BT']->order_status;
    $comment = 'Partial refund: ' . $amount . ' of ' . $original_total;
} else {
    // Full refund -- change status to refunded
    $status = $method->status_refunded;
    $comment = 'Full refund processed';
}
```

## Admin Order Display -- plgVmOnShowOrderBEPayment()

Display payment transaction details on the admin order detail page:

```php
function plgVmOnShowOrderBEPayment($order_id, $payment_method_id)
{
    if (!$this->selectedThisByMethodId($payment_method_id)) {
        return null;
    }

    $orderModel = VmModel::getModel('orders');
    $order = $orderModel->getOrder($order_id);
    $payment_record = $this->getDataByOrderNumber($order['details']['BT']->order_number);

    if (empty($payment_record)) return '';

    $html = '<table class="adminlist">' . "\n";
    $html .= $this->getHtmlHeaderBE();
    $html .= $this->getHtmlRowBE('PAYMENT_NAME', $payment_record->payment_name);
    $html .= $this->getHtmlRowBE('TRANSACTION_ID', $payment_record->my_transaction_id);
    $html .= $this->getHtmlRowBE('AMOUNT', $payment_record->payment_order_total);
    $html .= $this->getHtmlRowBE('STATUS', $payment_record->my_response_code);
    if (!empty($payment_record->my_response_message)) {
        $html .= $this->getHtmlRowBE('MESSAGE', $payment_record->my_response_message);
    }
    $html .= '</table>' . "\n";

    return $html;
}
```

## Security Considerations

- **Always verify notification signatures.** Gateways sign IPN/webhook payloads with HMAC or similar mechanisms. Never trust notification data without cryptographic verification.
- **Verify payment amounts.** Compare the gateway-reported amount against the order total before confirming. Amount mismatches indicate tampering.
- **Use HTTPS for all gateway communication.** Verify SSL certificates in API client code.
- **Never log full card numbers or CVV.** Log only masked card data and transaction IDs.
- **Implement idempotency.** Notifications may be delivered multiple times. Check if the order is already in the target status before processing again.
- **Validate the return URL origin.** Do not rely solely on customer-side return redirects for payment confirmation. Always wait for server-to-server notification.
