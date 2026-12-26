# Magento 2 Payment Method Development

## Payment Method Module Structure

A payment method module integrates a payment gateway into Magento's checkout flow. Magento provides two approaches: the legacy `AbstractMethod` base class and the modern Payment Gateway framework (`Magento\Payment\Gateway`). New payment methods should use the Gateway framework.

### Module Directory Structure

```
VendorName/CustomPayment/
├── etc/
│   ├── adminhtml/
│   │   └── system.xml              # Admin configuration fields
│   ├── config.xml                   # Default configuration values
│   ├── di.xml                       # DI configuration and gateway commands
│   ├── module.xml                   # Module declaration
│   └── payment.xml                  # Payment method info rendering (optional)
├── Gateway/
│   ├── Command/
│   │   └── AuthorizeCommand.php     # Custom command (optional)
│   ├── Config/
│   │   └── Config.php               # Payment configuration reader
│   ├── Http/
│   │   └── Client.php               # HTTP client for gateway communication
│   ├── Request/
│   │   ├── AuthorizationRequest.php # Builds authorization request
│   │   ├── CaptureRequest.php       # Builds capture request
│   │   ├── RefundRequest.php        # Builds refund request
│   │   └── VoidRequest.php          # Builds void request
│   ├── Response/
│   │   ├── TransactionHandler.php   # Processes gateway response
│   │   └── FraudHandler.php         # Handles fraud detection response
│   └── Validator/
│       ├── ResponseValidator.php    # Validates gateway response
│       └── CountryValidator.php     # Validates allowed countries
├── Model/
│   └── Ui/
│       └── ConfigProvider.php       # Provides config to checkout JS
├── Observer/
│   └── DataAssignObserver.php       # Assigns additional data from JS
├── view/
│   └── frontend/
│       ├── layout/
│       │   └── checkout_index_index.xml
│       ├── web/
│       │   ├── js/
│       │   │   └── view/
│       │   │       └── payment/
│       │   │           ├── custom-payment.js
│       │   │           └── method-renderer/
│       │   │               └── custom-method.js
│       │   └── template/
│       │       └── payment/
│       │           └── custom-method.html
│       └── requirejs-config.js
├── composer.json
└── registration.php
```

## config.xml -- Payment Configuration Defaults

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Store:etc/config.xsd">
    <default>
        <payment>
            <vendorname_custompayment>
                <active>0</active>
                <title>Custom Payment Gateway</title>
                <model>VendornameCustomPaymentGatewayFacade</model>
                <order_status>processing</order_status>
                <payment_action>authorize</payment_action>
                <currency>USD</currency>
                <can_authorize>1</can_authorize>
                <can_capture>1</can_capture>
                <can_capture_partial>1</can_capture_partial>
                <can_refund>1</can_refund>
                <can_refund_partial_per_invoice>1</can_refund_partial_per_invoice>
                <can_void>1</can_void>
                <can_use_checkout>1</can_use_checkout>
                <can_use_internal>1</can_use_internal>
                <is_gateway>1</is_gateway>
                <debug>0</debug>
                <sort_order>10</sort_order>
                <min_order_total>1.00</min_order_total>
            </vendorname_custompayment>
        </payment>
    </default>
</config>
```

## Gateway Command Pattern (Magento\Payment\Gateway)

The Gateway framework organizes payment processing into commands. Each command (authorize, capture, refund, void) consists of:

1. **Request Builder** -- Transforms order/payment data into a gateway API request.
2. **Transfer Factory** -- Creates an HTTP transfer object (URL, method, headers, body).
3. **Client** -- Sends the request to the payment gateway.
4. **Response Validator** -- Checks if the gateway response indicates success or failure.
5. **Response Handler** -- Processes the successful response (stores transaction ID, updates payment).

### di.xml -- Gateway Facade Configuration

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:framework:ObjectManager/etc/config.xsd">

    <!-- Gateway Facade (virtual type) -->
    <virtualType name="VendornameCustomPaymentGatewayFacade"
                 type="Magento\Payment\Model\Method\Adapter">
        <arguments>
            <argument name="code" xsi:type="const">
                VendorName\CustomPayment\Gateway\Config\Config::CODE
            </argument>
            <argument name="formBlockType" xsi:type="string">
                Magento\Payment\Block\Form
            </argument>
            <argument name="infoBlockType" xsi:type="string">
                Magento\Payment\Block\Info
            </argument>
            <argument name="valueHandlerPool" xsi:type="object">
                VendornameCustomPaymentValueHandlerPool
            </argument>
            <argument name="commandPool" xsi:type="object">
                VendornameCustomPaymentCommandPool
            </argument>
        </arguments>
    </virtualType>

    <!-- Command Pool -->
    <virtualType name="VendornameCustomPaymentCommandPool"
                 type="Magento\Payment\Gateway\Command\CommandPool">
        <arguments>
            <argument name="commands" xsi:type="array">
                <item name="authorize" xsi:type="string">
                    VendornameCustomPaymentAuthorizeCommand
                </item>
                <item name="capture" xsi:type="string">
                    VendornameCustomPaymentCaptureCommand
                </item>
                <item name="refund" xsi:type="string">
                    VendornameCustomPaymentRefundCommand
                </item>
                <item name="void" xsi:type="string">
                    VendornameCustomPaymentVoidCommand
                </item>
            </argument>
        </arguments>
    </virtualType>

    <!-- Authorize Command -->
    <virtualType name="VendornameCustomPaymentAuthorizeCommand"
                 type="Magento\Payment\Gateway\Command\GatewayCommand">
        <arguments>
            <argument name="requestBuilder" xsi:type="object">
                VendornameCustomPaymentAuthorizationRequest
            </argument>
            <argument name="transferFactory" xsi:type="object">
                VendorName\CustomPayment\Gateway\Http\TransferFactory
            </argument>
            <argument name="client" xsi:type="object">
                VendorName\CustomPayment\Gateway\Http\Client
            </argument>
            <argument name="validator" xsi:type="object">
                VendorName\CustomPayment\Gateway\Validator\ResponseValidator
            </argument>
            <argument name="handler" xsi:type="object">
                VendornameCustomPaymentAuthorizationHandler
            </argument>
        </arguments>
    </virtualType>

    <!-- Authorization Request Builder (composite) -->
    <virtualType name="VendornameCustomPaymentAuthorizationRequest"
                 type="Magento\Payment\Gateway\Request\BuilderComposite">
        <arguments>
            <argument name="builders" xsi:type="array">
                <item name="payment" xsi:type="string">
                    VendorName\CustomPayment\Gateway\Request\AuthorizationRequest
                </item>
            </argument>
        </arguments>
    </virtualType>

    <!-- Authorization Response Handler (composite) -->
    <virtualType name="VendornameCustomPaymentAuthorizationHandler"
                 type="Magento\Payment\Gateway\Response\HandlerChain">
        <arguments>
            <argument name="handlers" xsi:type="array">
                <item name="transaction" xsi:type="string">
                    VendorName\CustomPayment\Gateway\Response\TransactionHandler
                </item>
                <item name="fraud" xsi:type="string">
                    VendorName\CustomPayment\Gateway\Response\FraudHandler
                </item>
            </argument>
        </arguments>
    </virtualType>

    <!-- Value Handler Pool -->
    <virtualType name="VendornameCustomPaymentValueHandlerPool"
                 type="Magento\Payment\Gateway\Config\ValueHandlerPool">
        <arguments>
            <argument name="handlers" xsi:type="array">
                <item name="default" xsi:type="string">
                    VendornameCustomPaymentConfigValueHandler
                </item>
            </argument>
        </arguments>
    </virtualType>

    <virtualType name="VendornameCustomPaymentConfigValueHandler"
                 type="Magento\Payment\Gateway\Config\ConfigValueHandler">
        <arguments>
            <argument name="configInterface" xsi:type="object">
                VendorName\CustomPayment\Gateway\Config\Config
            </argument>
        </arguments>
    </virtualType>

    <!-- Config -->
    <type name="VendorName\CustomPayment\Gateway\Config\Config">
        <arguments>
            <argument name="methodCode" xsi:type="const">
                VendorName\CustomPayment\Gateway\Config\Config::CODE
            </argument>
        </arguments>
    </type>
</config>
```

## Request Builders

### Authorization Request

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Gateway\Request;

use Magento\Payment\Gateway\Helper\SubjectReader;
use Magento\Payment\Gateway\Request\BuilderInterface;

class AuthorizationRequest implements BuilderInterface
{
    public function build(array $buildSubject): array
    {
        $paymentDO = SubjectReader::readPayment($buildSubject);
        $amount = SubjectReader::readAmount($buildSubject);

        $order = $paymentDO->getOrder();
        $payment = $paymentDO->getPayment();
        $billingAddress = $order->getBillingAddress();

        return [
            'TRANSACTION_TYPE' => 'AUTH',
            'AMOUNT' => number_format($amount, 2, '.', ''),
            'CURRENCY' => $order->getCurrencyCode(),
            'ORDER_ID' => $order->getOrderIncrementId(),
            'CUSTOMER_EMAIL' => $billingAddress->getEmail(),
            'CUSTOMER_NAME' => $billingAddress->getFirstname() . ' ' . $billingAddress->getLastname(),
            'CARD_TOKEN' => $payment->getAdditionalInformation('card_token'),
        ];
    }
}
```

### Capture Request

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Gateway\Request;

use Magento\Payment\Gateway\Helper\SubjectReader;
use Magento\Payment\Gateway\Request\BuilderInterface;

class CaptureRequest implements BuilderInterface
{
    public function build(array $buildSubject): array
    {
        $paymentDO = SubjectReader::readPayment($buildSubject);
        $amount = SubjectReader::readAmount($buildSubject);
        $payment = $paymentDO->getPayment();

        return [
            'TRANSACTION_TYPE' => 'CAPTURE',
            'TRANSACTION_ID' => $payment->getLastTransId(),
            'AMOUNT' => number_format($amount, 2, '.', ''),
        ];
    }
}
```

### Refund Request

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Gateway\Request;

use Magento\Payment\Gateway\Helper\SubjectReader;
use Magento\Payment\Gateway\Request\BuilderInterface;

class RefundRequest implements BuilderInterface
{
    public function build(array $buildSubject): array
    {
        $paymentDO = SubjectReader::readPayment($buildSubject);
        $amount = SubjectReader::readAmount($buildSubject);
        $payment = $paymentDO->getPayment();

        return [
            'TRANSACTION_TYPE' => 'REFUND',
            'TRANSACTION_ID' => $payment->getParentTransactionId()
                ?: $payment->getLastTransId(),
            'AMOUNT' => number_format($amount, 2, '.', ''),
        ];
    }
}
```

## Response Handlers

### Transaction Handler

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Gateway\Response;

use Magento\Payment\Gateway\Helper\SubjectReader;
use Magento\Payment\Gateway\Response\HandlerInterface;
use Magento\Sales\Api\Data\OrderPaymentInterface;

class TransactionHandler implements HandlerInterface
{
    public function handle(array $handlingSubject, array $response): void
    {
        $paymentDO = SubjectReader::readPayment($handlingSubject);

        /** @var OrderPaymentInterface $payment */
        $payment = $paymentDO->getPayment();

        $payment->setTransactionId($response['TRANSACTION_ID']);
        $payment->setIsTransactionClosed(false);

        $payment->setAdditionalInformation('gateway_response_code', $response['RESPONSE_CODE'] ?? '');
        $payment->setAdditionalInformation('gateway_message', $response['MESSAGE'] ?? '');
    }
}
```

### Fraud Handler

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Gateway\Response;

use Magento\Payment\Gateway\Helper\SubjectReader;
use Magento\Payment\Gateway\Response\HandlerInterface;
use Magento\Sales\Model\Order\Payment;

class FraudHandler implements HandlerInterface
{
    public function handle(array $handlingSubject, array $response): void
    {
        $paymentDO = SubjectReader::readPayment($handlingSubject);

        /** @var Payment $payment */
        $payment = $paymentDO->getPayment();

        $fraudScore = $response['FRAUD_SCORE'] ?? 0;

        if ($fraudScore > 80) {
            $payment->setIsFraudDetected(true);
            $payment->setIsTransactionPending(true);
        }
    }
}
```

## Response Validator

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Gateway\Validator;

use Magento\Payment\Gateway\Validator\AbstractValidator;
use Magento\Payment\Gateway\Validator\ResultInterfaceFactory;

class ResponseValidator extends AbstractValidator
{
    public function validate(array $validationSubject): \Magento\Payment\Gateway\Validator\ResultInterface
    {
        $response = $validationSubject['response'];

        $isValid = isset($response['RESULT']) && $response['RESULT'] === 'SUCCESS';
        $errorMessages = [];
        $errorCodes = [];

        if (!$isValid) {
            $errorMessages[] = $response['MESSAGE'] ?? __('Transaction declined.');
            $errorCodes[] = $response['ERROR_CODE'] ?? 'UNKNOWN';
        }

        return $this->createResult($isValid, $errorMessages, $errorCodes);
    }
}
```

## HTTP Client

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Gateway\Http;

use Magento\Payment\Gateway\Http\ClientInterface;
use Magento\Payment\Gateway\Http\TransferInterface;
use Psr\Log\LoggerInterface;

class Client implements ClientInterface
{
    public function __construct(
        private readonly LoggerInterface $logger,
        private readonly \Magento\Framework\HTTP\Client\Curl $curl
    ) {
    }

    public function placeRequest(TransferInterface $transferObject): array
    {
        $requestBody = $transferObject->getBody();
        $uri = $transferObject->getUri();

        $this->logger->debug('Payment Gateway Request', ['uri' => $uri, 'body' => $requestBody]);

        try {
            $this->curl->setHeaders($transferObject->getHeaders());
            $this->curl->post($uri, json_encode($requestBody));

            $response = json_decode($this->curl->getBody(), true);

            $this->logger->debug('Payment Gateway Response', ['response' => $response]);

            return $response ?: ['RESULT' => 'ERROR', 'MESSAGE' => 'Empty gateway response'];
        } catch (\Exception $e) {
            $this->logger->error('Payment Gateway Error: ' . $e->getMessage());
            throw new \Magento\Payment\Gateway\Http\ClientException(__($e->getMessage()));
        }
    }
}
```

## Checkout Config Provider

Provide payment method configuration to the checkout JavaScript:

```php
<?php
declare(strict_types=1);

namespace VendorName\CustomPayment\Model\Ui;

use Magento\Checkout\Model\ConfigProviderInterface;
use VendorName\CustomPayment\Gateway\Config\Config;

class ConfigProvider implements ConfigProviderInterface
{
    public function __construct(
        private readonly Config $config
    ) {
    }

    public function getConfig(): array
    {
        $isActive = $this->config->isActive();

        return [
            'payment' => [
                Config::CODE => [
                    'isActive' => $isActive,
                    'title' => $this->config->getTitle(),
                    'instructions' => $this->config->getInstructions(),
                    'clientKey' => $isActive ? $this->config->getClientKey() : '',
                ],
            ],
        ];
    }
}
```

Register in `etc/frontend/di.xml`:

```xml
<type name="Magento\Checkout\Model\CompositeConfigProvider">
    <arguments>
        <argument name="configProviders" xsi:type="array">
            <item name="vendorname_custompayment" xsi:type="object">
                VendorName\CustomPayment\Model\Ui\ConfigProvider
            </item>
        </argument>
    </arguments>
</type>
```

## Vault (Tokenization) Integration

Vault allows storing payment tokens for repeat purchases. Extend the gateway configuration:

```xml
<!-- In di.xml -->
<virtualType name="VendornameCustomPaymentGatewayFacade" type="Magento\Payment\Model\Method\Adapter">
    <arguments>
        <!-- ... existing arguments ... -->
        <argument name="commandPool" xsi:type="object">VendornameCustomPaymentCommandPool</argument>
    </arguments>
</virtualType>

<!-- Vault adapter -->
<virtualType name="VendornameCustomPaymentVaultFacade" type="Magento\Vault\Model\Method\Vault">
    <arguments>
        <argument name="config" xsi:type="object">
            VendornameCustomPaymentVaultConfig
        </argument>
        <argument name="vaultProvider" xsi:type="object">
            VendornameCustomPaymentGatewayFacade
        </argument>
        <argument name="code" xsi:type="const">
            VendorName\CustomPayment\Gateway\Config\Config::VAULT_CODE
        </argument>
    </arguments>
</virtualType>
```

## Offline vs Online Payment Methods

**Offline methods** (check/money order, bank transfer, purchase order) do not communicate with an external gateway. They use `Magento\OfflinePayments` as a reference. Offline methods typically set the order status to "pending" and await manual confirmation.

**Online methods** communicate with external payment gateways in real-time. They handle authorization, capture, and refund via API calls. Use the Gateway Command pattern for all online methods.

### Key Differences

| Aspect | Offline | Online |
|---|---|---|
| Gateway API calls | None | Required |
| `is_gateway` config | `0` | `1` |
| `payment_action` | `order` (or manual) | `authorize` or `authorize_capture` |
| Typical commands | None or simple status update | Authorize, Capture, Refund, Void |
| Transaction records | Optional | Required |
| Error handling | Minimal | Comprehensive (gateway errors, timeouts, retries) |
