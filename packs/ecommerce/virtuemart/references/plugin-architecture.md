# VirtueMart Plugin Architecture

## Plugin Type Overview

VirtueMart extends through Joomla plugins organized into dedicated plugin groups. Each group corresponds to a functional domain within the e-commerce system. All VirtueMart plugin types follow the Joomla plugin convention: a directory under `plugins/<group>/<plugin_name>/` containing a PHP class file, XML manifest, and supporting files.

The four primary plugin types share a common foundation -- the `vmPSPlugin` base class (for payment and shipment) or VirtueMart-specific trigger interfaces (for custom fields and shopper plugins). Each type implements a specific set of trigger methods that VirtueMart's core calls at the appropriate lifecycle points.

## Payment Plugins (vmpayment)

Payment plugins are the most complex VirtueMart plugin type. They handle the full payment lifecycle: displaying payment options at checkout, processing transactions, handling gateway callbacks, updating order statuses, and managing refunds.

### Base Class: vmPSPlugin

All payment plugins extend `vmPSPlugin`, which provides:

- Configuration parameter management (reading XML manifest parameters).
- Per-payment-method database table creation and access.
- Logging and debug output helpers.
- Standard response handling for payment gateway interactions.
- Currency conversion and formatting utilities.

### Directory Structure

```
plugins/vmpayment/my_payment/
  my_payment.php                    # Main plugin class
  my_payment.xml                    # XML manifest
  my_payment/
    helpers/
      gateway_api.php               # Gateway API client class
    tmpl/
      payment_form.php              # Payment form template (displayed at checkout)
      response.php                  # Payment response page template
    assets/
      css/
        my_payment.css              # Payment form styles
      js/
        my_payment.js               # Client-side payment logic
      images/
        my_payment_logo.png         # Payment method logo
  language/
    en-GB/
      en-GB.plg_vmpayment_my_payment.ini      # Language strings
      en-GB.plg_vmpayment_my_payment.sys.ini  # System language strings
  sql/
    install.sql                     # Custom table creation SQL
    uninstall.sql                   # Table removal SQL
```

### Payment Plugin Trigger Events

VirtueMart calls these trigger methods on payment plugins at specific checkout and order processing stages:

| Trigger Method | When Called | Purpose |
|---|---|---|
| `plgVmConfirmedOrder()` | Customer confirms the order | Process payment, redirect to gateway, or capture card |
| `plgVmOnPaymentResponseReceived()` | Customer returns from external gateway | Handle success/cancel/error redirect |
| `plgVmOnPaymentNotification()` | Gateway sends server-to-server callback (IPN/webhook) | Verify and finalize payment status |
| `plgVmOnShowOrderBEPayment()` | Admin views order in back office | Display payment details on admin order page |
| `plgVmOnStoreInstallPaymentPluginTable()` | Plugin is installed | Create the payment method database table |
| `plgVmDisplayListFEPayment()` | Checkout displays payment method list | Show payment option with logo and description |
| `plgVmOnSelectCheckPayment()` | Customer selects payment method | Validate payment method selection |
| `plgVmOnCheckAuthorized()` | Order authorization check | Verify payment authorization status |
| `plgVmOnShowOrderPrintPayment()` | Order print/invoice generation | Include payment info in printed order |
| `plgVmDeclarePluginParamsPaymentVM3()` | VirtueMart loads plugin parameters | Declare configurable parameters for VM3 |
| `plgVmSetOnTablePluginParamsPayment()` | Payment method settings saved | Store plugin-specific parameters |
| `plgVmOnUpdateOrderPayment()` | Order status is updated | React to order status changes |
| `plgVmOnUpdateOrderLine()` | Order line item updated | React to line item changes |
| `plgVmOnRefund()` | Admin initiates refund | Process refund through the gateway |

### Implementation Pattern

```php
class plgVmpaymentMy_Payment extends vmPSPlugin
{
    function plgVmConfirmedOrder($cart, $order)
    {
        // 1. Verify this plugin handles the selected payment method
        if (!($method = $this->getVmPluginMethod($order['details']['BT']->virtuemart_paymentmethod_id))) {
            return null;  // Not this plugin's payment method
        }
        if (!$this->selectedThisElement($method->payment_element)) {
            return false;
        }

        // 2. Load plugin parameters
        $this->getPaymentCurrency($method);
        $currency_code = shopFunctions::getCurrencyByID(
            $method->payment_currency, 'currency_code_3'
        );

        // 3. Build payment data
        $totalInPaymentCurrency = vmPSPlugin::getAmountInCurrency(
            $order['details']['BT']->order_total,
            $method->payment_currency
        );

        // 4. Store payment record
        $dbValues = array();
        $dbValues['order_number'] = $order['details']['BT']->order_number;
        $dbValues['payment_name'] = $this->renderPluginName($method);
        $dbValues['virtuemart_paymentmethod_id'] = $order['details']['BT']->virtuemart_paymentmethod_id;
        $dbValues['payment_order_total'] = $totalInPaymentCurrency['value'];
        $dbValues['payment_currency'] = $method->payment_currency;
        $this->storePSPluginInternalData($dbValues);

        // 5. Process payment (redirect or API call)
        $gateway_url = $method->sandbox ? 'https://sandbox.example.com/pay' : 'https://api.example.com/pay';

        // For redirect flow:
        $html = $this->renderByLayout('payment_form', array(
            'gateway_url' => $gateway_url,
            'order_number' => $order['details']['BT']->order_number,
            'amount' => $totalInPaymentCurrency['value'],
            'currency' => $currency_code,
            'return_url' => JROUTE::_(JURI::root() . 'index.php?option=com_virtuemart&view=pluginresponse&task=pluginresponsereceived&pm=' . $order['details']['BT']->virtuemart_paymentmethod_id),
            'notify_url' => JROUTE::_(JURI::root() . 'index.php?option=com_virtuemart&view=pluginresponse&task=pluginnotification&tmpl=component'),
        ));

        // 6. Set pending order status
        $modelOrder = VmModel::getModel('orders');
        $order['order_status'] = $this->getConfigValue('status_pending', $method);
        $order['customer_notified'] = 0;
        $order['comments'] = '';
        $modelOrder->updateStatusForOneOrder(
            $order['details']['BT']->virtuemart_order_id,
            $order, true
        );

        // 7. Redirect to gateway or display form
        $cart->_confirmDone = false;
        $cart->_dataValidated = false;
        $cart->setCartIntoSession();

        vRequest::setVar('html', $html);
        return true;
    }
}
```

## Shipment Plugins (vmshipment)

Shipment plugins calculate shipping rates and determine method availability based on order parameters.

### Directory Structure

```
plugins/vmshipment/my_shipping/
  my_shipping.php
  my_shipping.xml
  my_shipping/
    helpers/
      rate_calculator.php
  language/
    en-GB/
      en-GB.plg_vmshipment_my_shipping.ini
      en-GB.plg_vmshipment_my_shipping.sys.ini
```

### Shipment Trigger Events

| Trigger Method | When Called | Purpose |
|---|---|---|
| `plgVmOnSelectCheckShipment()` | Customer selects shipping method | Validate selection, check availability |
| `plgVmOnSelectedCalculatePriceShipment()` | Price calculation for selected method | Return shipping cost |
| `plgVmOnShowOrderBEShipment()` | Admin views order | Display shipping details |
| `plgVmOnStoreInstallShipmentPluginTable()` | Plugin installed | Create shipment table |
| `plgVmDisplayListFEShipment()` | Checkout displays shipping options | Show shipping method with price |
| `plgVmDeclarePluginParamsShipmentVM3()` | Parameter loading | Declare configurable parameters |
| `plgVmSetOnTablePluginParamsShipment()` | Settings saved | Store plugin parameters |

### Shipment Implementation Pattern

```php
class plgVmshipmentMy_Shipping extends vmPSPlugin
{
    function plgVmOnSelectedCalculatePriceShipment(
        VirtueMartCart $cart, array &$cart_prices, &$shipment_name
    ) {
        if (!($method = $this->selectedThisMethodByMethodId(
            $cart->virtuemart_shipmentmethod_id
        ))) {
            return null;
        }

        $cart_prices['shipmentValue'] = $this->calculateRate($cart, $method);
        $cart_prices['shipmentTax'] = $this->calculateTax($cart_prices['shipmentValue'], $method);
        $shipment_name = $this->renderPluginName($method);

        return true;
    }

    private function calculateRate($cart, $method)
    {
        $weight = $this->getOrderWeight($cart, $method->weight_unit);
        
        // Flat rate plus per-kg surcharge
        $base_rate = (float) $method->base_rate;
        $per_kg = (float) $method->per_kg_rate;
        
        return $base_rate + ($weight * $per_kg);
    }
}
```

## Custom Field Plugins (vmcustom)

Custom field plugins extend the product data model with additional fields and behaviors. They render input widgets in the admin product editor and display values on the storefront product page.

### Directory Structure

```
plugins/vmcustom/my_custom_field/
  my_custom_field.php
  my_custom_field.xml
  my_custom_field/
    tmpl/
      default.php                   # Storefront display template
      admin.php                     # Admin input template
  language/
    en-GB/
      en-GB.plg_vmcustom_my_custom_field.ini
      en-GB.plg_vmcustom_my_custom_field.sys.ini
```

### Custom Field Trigger Events

| Trigger Method | When Called | Purpose |
|---|---|---|
| `plgVmOnDisplayProductFECustom()` | Product page renders | Display custom field on storefront |
| `plgVmOnDisplayProductBECustom()` | Admin product editor | Show custom field input in admin |
| `plgVmOnStoreProduct()` | Product saved in admin | Store custom field values |
| `plgVmOnAddToCart()` | Product added to cart | Process custom field data for cart |
| `plgVmOnViewCart()` | Cart page renders | Display custom field in cart |
| `plgVmOnDisplayOrder()` | Order viewed | Display custom field data on order |

### Custom Field Implementation

```php
class plgVmcustomMy_Custom_Field extends vmCustomPlugin
{
    function plgVmOnDisplayProductFECustom(
        $product, $group, $row, $virtuemart_custom_id
    ) {
        if ($group->custom_element != $this->_name) return false;

        $html = '<div class="my-custom-field">';
        $html .= '<label>' . vmText::_('PLG_VMCUSTOM_MY_FIELD_LABEL') . '</label>';
        $html .= '<input type="text" name="customPlugin[' . $row . '][my_value]" />';
        $html .= '</div>';

        return $html;
    }

    function plgVmOnAddToCart($product)
    {
        // Validate and process custom field data before adding to cart
        $customPlugin = vRequest::getVar('customPlugin', array());
        // Validation logic...
        return true;
    }
}
```

## Shopper Plugins (vmshopper)

Shopper plugins extend user registration, profile, and checkout address forms with custom fields and validation.

### Shopper Trigger Events

| Trigger Method | When Called | Purpose |
|---|---|---|
| `plgVmOnUserStore()` | User data saved | Process custom shopper data |
| `plgVmOnUserDisplay()` | User profile displayed | Show custom fields on profile |
| `plgVmOnCheckoutAdvertise()` | Checkout address form | Add fields to checkout |
| `plgVmOnUserOrder()` | User views order history | Display custom data on orders |

## XML Manifest Reference

The XML manifest controls installation, configuration, and metadata for all VirtueMart plugin types.

### Complete Manifest Structure

```xml
<?xml version="1.0" encoding="utf-8"?>
<extension version="3.0" type="plugin" group="vmpayment" method="upgrade">
    <!-- Metadata -->
    <name>plg_vmpayment_my_payment</name>
    <author>Developer Name</author>
    <authorEmail>dev@example.com</authorEmail>
    <authorUrl>https://example.com</authorUrl>
    <creationDate>2025-01-01</creationDate>
    <copyright>Copyright (C) 2025 Developer Name</copyright>
    <license>GNU GPL v3</license>
    <version>1.0.0</version>
    <description>PLG_VMPAYMENT_MY_PAYMENT_DESC</description>

    <!-- File declarations -->
    <files>
        <filename plugin="my_payment">my_payment.php</filename>
        <folder>my_payment</folder>
    </files>

    <!-- Language files -->
    <languages folder="language">
        <language tag="en-GB">en-GB/en-GB.plg_vmpayment_my_payment.ini</language>
        <language tag="en-GB">en-GB/en-GB.plg_vmpayment_my_payment.sys.ini</language>
    </languages>

    <!-- SQL scripts (optional) -->
    <install>
        <sql><file charset="utf8" driver="mysql">sql/install.sql</file></sql>
    </install>
    <uninstall>
        <sql><file charset="utf8" driver="mysql">sql/uninstall.sql</file></sql>
    </uninstall>

    <!-- Configuration parameters -->
    <config>
        <fields name="params">
            <fieldset name="basic" label="PLG_VMPAYMENT_MY_PAYMENT_BASIC_SETTINGS">
                <field name="api_key" type="text" 
                       label="PLG_VMPAYMENT_MY_PAYMENT_API_KEY" 
                       description="PLG_VMPAYMENT_MY_PAYMENT_API_KEY_DESC" />

                <field name="secret_key" type="password"
                       label="PLG_VMPAYMENT_MY_PAYMENT_SECRET_KEY" />

                <field name="sandbox" type="list" default="1"
                       label="PLG_VMPAYMENT_MY_PAYMENT_SANDBOX">
                    <option value="0">COM_VIRTUEMART_NO</option>
                    <option value="1">COM_VIRTUEMART_YES</option>
                </field>

                <field name="payment_logos" type="vmfiles"
                       label="VMPAYMENT_LOGOS" 
                       description="VMPAYMENT_LOGOS_DESC"
                       directory="images/stories/virtuemart/payment" />

                <field name="status_pending" type="vmorderstate"
                       label="VMPAYMENT_STATUS_PENDING"
                       default="P" />

                <field name="status_success" type="vmorderstate"
                       label="VMPAYMENT_STATUS_SUCCESS"
                       default="C" />

                <field name="status_canceled" type="vmorderstate"
                       label="VMPAYMENT_STATUS_CANCELED"
                       default="X" />

                <field name="countries" type="vmcountries"
                       label="VMPAYMENT_COUNTRIES"
                       multiple="true" />

                <field name="min_amount" type="text"
                       label="VMPAYMENT_MIN_AMOUNT" default="0" />

                <field name="max_amount" type="text"
                       label="VMPAYMENT_MAX_AMOUNT" default="0" />

                <field name="cost_per_transaction" type="text"
                       label="VMPAYMENT_COST_PER_TRANSACTION" default="0" />

                <field name="cost_percent_total" type="text"
                       label="VMPAYMENT_COST_PERCENT_TOTAL" default="0" />

                <field name="tax_id" type="vmtaxes"
                       label="VMPAYMENT_TAX" default="0" />
            </fieldset>
        </fields>
    </config>
</extension>
```

### Custom Field Types

VirtueMart provides custom Joomla form field types for use in plugin manifests:

- `vmorderstate` -- Dropdown of VirtueMart order statuses (Pending, Confirmed, Cancelled, etc.).
- `vmcountries` -- Multi-select list of countries configured in VirtueMart.
- `vmcurrencies` -- Currency selector.
- `vmfiles` -- File/image selector from VirtueMart media directories.
- `vmtaxes` -- Tax rule selector.
- `vmshoppergroups` -- Shopper group selector.

### Per-Method Configuration

VirtueMart stores plugin parameters per payment/shipment method instance, not globally. A store can have multiple instances of the same payment plugin (e.g., "Credit Card - USD" and "Credit Card - EUR") with different configurations. Access per-method parameters through `$this->getVmPluginMethod($method_id)`.

## Plugin Installation

### Installation Methods

1. **Joomla Extension Manager** -- Navigate to Extensions > Manage > Install. Upload the plugin ZIP file or install from a URL. After installation, enable the plugin in Extensions > Plugins.

2. **Manual installation** -- Extract the plugin archive to `plugins/<group>/<plugin_name>/`. Run the plugin's discovery install through Extensions > Manage > Discover.

3. **Programmatic installation** -- Use Joomla's installer API for automated deployment:

```php
$installer = JInstaller::getInstance();
$installer->install('/path/to/extracted/plugin');
```

### Post-Installation Setup

After installing and enabling the plugin in Joomla:

1. Navigate to VirtueMart admin (Components > VirtueMart).
2. Go to Payment Methods (or Shipment Methods).
3. Create a new method and select the installed plugin from the "Payment Method" dropdown.
4. Configure plugin-specific parameters in the method configuration tab.
5. Set shopper group restrictions, country restrictions, and ordering.
6. Publish the method to make it available in the storefront checkout.

## Table Creation Pattern

VirtueMart payment and shipment plugins create per-method tables to store transaction data. The `vmPSPlugin` base class provides the `createTableSQL()` helper:

```php
function getTableSQLFields()
{
    return array(
        'id'                          => 'INT(11) UNSIGNED NOT NULL AUTO_INCREMENT',
        'virtuemart_order_id'         => 'INT(11) UNSIGNED',
        'order_number'                => 'CHAR(64)',
        'virtuemart_paymentmethod_id' => 'MEDIUMINT(1) UNSIGNED',
        'payment_name'                => 'VARCHAR(5000)',
        'payment_order_total'         => 'DECIMAL(15,5) NOT NULL DEFAULT \'0.00000\'',
        'payment_currency'            => 'SMALLINT(1)',
        'cost_per_transaction'        => 'DECIMAL(10,2)',
        'cost_percent_total'          => 'DECIMAL(10,2)',
        'tax_id'                      => 'SMALLINT(1)',
        'my_transaction_id'           => 'VARCHAR(255)',
        'my_response_code'            => 'VARCHAR(10)',
        'my_response_message'         => 'TEXT',
    );
}

public function getVmPluginCreateTableSQL()
{
    return $this->createTableSQL('Payment MyPayment Table');
}
```

The table name is automatically derived from the plugin name: `#__virtuemart_payment_plg_my_payment`. The `createTableSQL()` method generates `CREATE TABLE IF NOT EXISTS` SQL from the field definitions, ensuring idempotent installation.

## Logging and Debugging

### VirtueMart Logging

Use `vmPSPlugin`'s built-in logging:

```php
// Enable logging in the constructor
$this->_loggable = true;

// Log messages in trigger methods
$this->logInfo('Payment processed', 'message', 'debug');
$this->logInfo($response_data, 'Payment response', 'debug');
```

Log files are written to Joomla's log directory (`administrator/logs/` or the configured log path).

### Debug Mode

Enable VirtueMart debug mode in VirtueMart > Configuration > Debug to display additional diagnostic information. Enable Joomla's System Debug plugin for query logging and profiling.
