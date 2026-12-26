# osCommerce Add-on Architecture

## Module Directory Structure

osCommerce organizes modules by type in specific directories within the installation. Each module type has a dedicated location for module files and corresponding language definitions.

```
oscommerce/
  includes/
    modules/
      payment/                    # Payment modules
        my_payment.php
        paypal_standard.php
        authorizenet.php
      shipping/                   # Shipping modules
        flat.php
        table.php
        usps.php
        my_shipping.php
      order_total/                # Order total modules
        ot_subtotal.php
        ot_tax.php
        ot_shipping.php
        ot_total.php
        ot_discount.php
      content/                    # Content modules (2.3.4+, 2.4)
        index/                    # Homepage content
          cm_i_text.php
        product_info/             # Product page content
          cm_pi_gallery.php
        account/                  # Account page content
          cm_a_login.php
      header_tags/                # Header tags modules
        ht_canonical.php
        ht_robot_noindex.php
        ht_google_analytics.php
    languages/
      english/
        modules/
          payment/
            my_payment.php        # Language definitions for payment module
          shipping/
            my_shipping.php
          order_total/
            ot_discount.php
          content/
            index/
              cm_i_text.php
      german/
        modules/
          payment/
            my_payment.php        # German language file
    hooks/                        # Hook system (2.4 only)
      shop/                       # Catalog-side hooks
        siteWide/
          my_addon.php
      admin/                      # Admin-side hooks
        siteWide/
          my_addon.php
  admin/
    includes/
      modules/                    # Admin-specific modules (reports, etc.)
```

## Payment Module Structure

Payment modules follow a rigid interface. Every payment module class must implement the following methods and properties for osCommerce to recognize and use it.

### Required Properties

| Property | Type | Description |
|----------|------|-------------|
| `$code` | String | Unique module identifier (matches filename without `.php`) |
| `$title` | String | Display name shown in admin and checkout |
| `$description` | String | Description shown in admin module configuration |
| `$enabled` | Boolean | Whether the module is active |
| `$sort_order` | Integer | Display order relative to other payment modules |

### Constructor

The constructor initializes properties from configuration constants. Always check if constants are defined before reading them (they exist only after `install()` runs):

```php
class my_payment {
  var $code, $title, $description, $enabled, $sort_order;
  var $order_status;

  function __construct() {
    $this->code = 'my_payment';
    $this->title = MODULE_PAYMENT_MY_PAYMENT_TEXT_TITLE;
    $this->description = MODULE_PAYMENT_MY_PAYMENT_TEXT_DESCRIPTION;
    $this->sort_order = defined('MODULE_PAYMENT_MY_PAYMENT_SORT_ORDER')
      ? MODULE_PAYMENT_MY_PAYMENT_SORT_ORDER : 0;
    $this->enabled = defined('MODULE_PAYMENT_MY_PAYMENT_STATUS')
      && MODULE_PAYMENT_MY_PAYMENT_STATUS == 'True';

    if (defined('MODULE_PAYMENT_MY_PAYMENT_ORDER_STATUS_ID')
        && (int)MODULE_PAYMENT_MY_PAYMENT_ORDER_STATUS_ID > 0) {
      $this->order_status = MODULE_PAYMENT_MY_PAYMENT_ORDER_STATUS_ID;
    }
  }
}
```

### Checkout Flow Methods

Each method corresponds to a stage in the checkout process:

**`selection()`** -- Return an array describing the payment option shown to the customer during checkout. Include the module code and display name. Optionally include form fields for credit card input:

```php
function selection() {
  return array(
    'id' => $this->code,
    'module' => $this->title,
    'fields' => array(
      array(
        'title' => 'Card Number',
        'field' => tep_draw_input_field('my_payment_cc_number', '', 'maxlength="19" autocomplete="cc-number"')
      ),
      array(
        'title' => 'Expiry Date',
        'field' => tep_draw_input_field('my_payment_cc_expiry', '', 'maxlength="5" placeholder="MM/YY"')
      )
    )
  );
}
```

**`pre_confirmation_check()`** -- Validate payment data before showing the confirmation page. Access submitted form data through `$_POST`. Redirect back to the payment page with an error message if validation fails:

```php
function pre_confirmation_check() {
  global $messageStack;
  if (empty($_POST['my_payment_cc_number'])) {
    $messageStack->add_session('checkout_payment', 'Please enter a card number.', 'error');
    tep_redirect(tep_href_link('checkout_payment.php', '', 'SSL'));
  }
}
```

**`confirmation()`** -- Return data to display on the order confirmation page. Show masked payment details for the customer to verify:

```php
function confirmation() {
  $cc_number = $_POST['my_payment_cc_number'];
  return array(
    'title' => $this->title,
    'fields' => array(
      array(
        'title' => 'Card Number',
        'field' => '****-****-****-' . substr($cc_number, -4)
      )
    )
  );
}
```

**`process_button()`** -- Return hidden form fields to pass payment data from the confirmation page to the processing step:

```php
function process_button() {
  return tep_draw_hidden_field('my_payment_cc_number', $_POST['my_payment_cc_number']) .
         tep_draw_hidden_field('my_payment_cc_expiry', $_POST['my_payment_cc_expiry']);
}
```

**`before_process()`** -- Execute the payment transaction before the order is saved. Call the payment gateway API here. If the payment fails, redirect back to the checkout with an error:

```php
function before_process() {
  global $order, $messageStack;

  $response = $this->callGatewayAPI(array(
    'amount' => $order->info['total'],
    'currency' => $order->info['currency'],
    'card_number' => $_POST['my_payment_cc_number'],
    'expiry' => $_POST['my_payment_cc_expiry']
  ));

  if ($response['status'] !== 'approved') {
    $messageStack->add_session('checkout_payment', 'Payment failed: ' . $response['message'], 'error');
    tep_redirect(tep_href_link('checkout_payment.php', '', 'SSL'));
  }

  $this->transaction_id = $response['transaction_id'];
}
```

**`after_process()`** -- Execute logic after the order is saved. Store the transaction ID, send notifications, or update external systems:

```php
function after_process() {
  global $order_id;

  // Store the transaction reference
  tep_db_query("INSERT INTO my_payment_transactions (order_id, transaction_id, date_added)
    VALUES (" . (int)$order_id . ", '" . tep_db_input($this->transaction_id) . "', now())");

  // Set the order status
  if ($this->order_status) {
    tep_db_query("UPDATE orders SET orders_status = " . (int)$this->order_status .
      " WHERE orders_id = " . (int)$order_id);
  }
}
```

### install() and remove() Methods

**`install()`** -- Insert configuration rows into the `configuration` table. Each setting becomes a PHP constant loaded at startup:

```php
function install() {
  tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, set_function, date_added) VALUES
    ('Enable Module', 'MODULE_PAYMENT_MY_PAYMENT_STATUS', 'True', 'Enable this payment module?', 6, 0, 'tep_cfg_select_option(array(\'True\', \'False\'), ', now())");

  tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, date_added) VALUES
    ('API Key', 'MODULE_PAYMENT_MY_PAYMENT_API_KEY', '', 'Enter the API key from the payment provider.', 6, 1, now())");

  tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, date_added) VALUES
    ('Transaction Mode', 'MODULE_PAYMENT_MY_PAYMENT_MODE', 'Test', 'Transaction mode.', 6, 2, 'tep_cfg_select_option(array(\'Live\', \'Test\'), ', now())");

  tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, date_added) VALUES
    ('Sort Order', 'MODULE_PAYMENT_MY_PAYMENT_SORT_ORDER', '0', 'Display sort order.', 6, 3, now())");

  tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, use_function, set_function, date_added) VALUES
    ('Set Order Status', 'MODULE_PAYMENT_MY_PAYMENT_ORDER_STATUS_ID', '0', 'Set the status of orders paid with this module.', 6, 4, 'tep_get_order_status_name', 'tep_cfg_pull_down_order_statuses(', now())");

  // Create custom database tables if needed
  tep_db_query("CREATE TABLE IF NOT EXISTS my_payment_transactions (
    id INT NOT NULL AUTO_INCREMENT,
    order_id INT NOT NULL,
    transaction_id VARCHAR(64) NOT NULL,
    date_added DATETIME NOT NULL,
    PRIMARY KEY (id),
    KEY idx_order_id (order_id)
  )");
}
```

**`remove()`** -- Delete configuration rows and drop custom tables:

```php
function remove() {
  tep_db_query("DELETE FROM configuration WHERE configuration_key IN ('" . implode("', '", $this->keys()) . "')");
  tep_db_query("DROP TABLE IF EXISTS my_payment_transactions");
}
```

**`keys()`** -- Return an array of all configuration keys belonging to this module. The admin uses this list to display the configuration form and `remove()` uses it for cleanup:

```php
function keys() {
  return array(
    'MODULE_PAYMENT_MY_PAYMENT_STATUS',
    'MODULE_PAYMENT_MY_PAYMENT_API_KEY',
    'MODULE_PAYMENT_MY_PAYMENT_MODE',
    'MODULE_PAYMENT_MY_PAYMENT_SORT_ORDER',
    'MODULE_PAYMENT_MY_PAYMENT_ORDER_STATUS_ID'
  );
}
```

## Shipping Module Structure

Shipping modules follow a similar pattern to payment modules but implement a `quote()` method instead of the checkout flow methods.

### quote() Method

Return available shipping options with calculated rates:

```php
class my_shipping {
  var $code, $title, $description, $enabled, $sort_order;

  function __construct() {
    $this->code = 'my_shipping';
    $this->title = MODULE_SHIPPING_MY_SHIPPING_TEXT_TITLE;
    $this->description = MODULE_SHIPPING_MY_SHIPPING_TEXT_DESCRIPTION;
    $this->sort_order = defined('MODULE_SHIPPING_MY_SHIPPING_SORT_ORDER')
      ? MODULE_SHIPPING_MY_SHIPPING_SORT_ORDER : 0;
    $this->enabled = defined('MODULE_SHIPPING_MY_SHIPPING_STATUS')
      && MODULE_SHIPPING_MY_SHIPPING_STATUS == 'True';
  }

  function quote($method = '') {
    global $order, $shipping_weight, $shipping_num_boxes;

    $dest_country = $order->delivery['country']['iso_code_2'];
    $dest_zip = $order->delivery['postcode'];

    // Calculate shipping cost (example: flat rate per kg)
    $rate_per_kg = (float)MODULE_SHIPPING_MY_SHIPPING_RATE;
    $cost = $shipping_weight * $rate_per_kg * $shipping_num_boxes;

    $methods = array();
    $methods[] = array(
      'id' => 'standard',
      'title' => 'Standard Delivery (5-7 days)',
      'cost' => $cost
    );
    $methods[] = array(
      'id' => 'express',
      'title' => 'Express Delivery (1-2 days)',
      'cost' => $cost * 2.5
    );

    // If a specific method was requested, filter to just that one
    if (!empty($method)) {
      foreach ($methods as $key => $val) {
        if ($val['id'] != $method) {
          unset($methods[$key]);
        }
      }
    }

    return array(
      'id' => $this->code,
      'module' => $this->title,
      'methods' => $methods
    );
  }

  function install() {
    tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, set_function, date_added) VALUES
      ('Enable Module', 'MODULE_SHIPPING_MY_SHIPPING_STATUS', 'True', 'Enable this shipping module?', 6, 0, 'tep_cfg_select_option(array(\'True\', \'False\'), ', now())");
    tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, date_added) VALUES
      ('Rate per KG', 'MODULE_SHIPPING_MY_SHIPPING_RATE', '2.50', 'Shipping rate per kilogram.', 6, 1, now())");
    tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, date_added) VALUES
      ('Sort Order', 'MODULE_SHIPPING_MY_SHIPPING_SORT_ORDER', '0', 'Display sort order.', 6, 2, now())");
  }

  function remove() {
    tep_db_query("DELETE FROM configuration WHERE configuration_key IN ('" . implode("', '", $this->keys()) . "')");
  }

  function keys() {
    return array(
      'MODULE_SHIPPING_MY_SHIPPING_STATUS',
      'MODULE_SHIPPING_MY_SHIPPING_RATE',
      'MODULE_SHIPPING_MY_SHIPPING_SORT_ORDER'
    );
  }
}
```

## Order Total Module Structure

Order total modules calculate additional line items in the order summary. They implement a `process()` method that appends to the global `$order_total` array.

```php
class ot_my_discount {
  var $code, $title, $description, $enabled, $sort_order, $output;

  function __construct() {
    $this->code = 'ot_my_discount';
    $this->title = MODULE_ORDER_TOTAL_MY_DISCOUNT_TITLE;
    $this->description = MODULE_ORDER_TOTAL_MY_DISCOUNT_DESCRIPTION;
    $this->sort_order = defined('MODULE_ORDER_TOTAL_MY_DISCOUNT_SORT_ORDER')
      ? MODULE_ORDER_TOTAL_MY_DISCOUNT_SORT_ORDER : 0;
    $this->enabled = defined('MODULE_ORDER_TOTAL_MY_DISCOUNT_STATUS')
      && MODULE_ORDER_TOTAL_MY_DISCOUNT_STATUS == 'True';
    $this->output = array();
  }

  function process() {
    global $order, $currencies;

    $discount_percent = (float)MODULE_ORDER_TOTAL_MY_DISCOUNT_PERCENT;
    $discount_amount = $order->info['subtotal'] * ($discount_percent / 100);

    $order->info['total'] -= $discount_amount;

    $this->output[] = array(
      'title' => $this->title . ' (-' . $discount_percent . '%):',
      'text' => '-' . $currencies->format($discount_amount),
      'value' => -$discount_amount
    );
  }

  function install() {
    tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, set_function, date_added) VALUES
      ('Enable Discount', 'MODULE_ORDER_TOTAL_MY_DISCOUNT_STATUS', 'True', 'Enable this discount module?', 6, 0, 'tep_cfg_select_option(array(\'True\', \'False\'), ', now())");
    tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, date_added) VALUES
      ('Discount Percentage', 'MODULE_ORDER_TOTAL_MY_DISCOUNT_PERCENT', '10', 'Percentage discount to apply.', 6, 1, now())");
    tep_db_query("INSERT INTO configuration (configuration_title, configuration_key, configuration_value, configuration_description, configuration_group_id, sort_order, date_added) VALUES
      ('Sort Order', 'MODULE_ORDER_TOTAL_MY_DISCOUNT_SORT_ORDER', '400', 'Display sort order.', 6, 2, now())");
  }

  function remove() {
    tep_db_query("DELETE FROM configuration WHERE configuration_key IN ('" . implode("', '", $this->keys()) . "')");
  }

  function keys() {
    return array(
      'MODULE_ORDER_TOTAL_MY_DISCOUNT_STATUS',
      'MODULE_ORDER_TOTAL_MY_DISCOUNT_PERCENT',
      'MODULE_ORDER_TOTAL_MY_DISCOUNT_SORT_ORDER'
    );
  }
}
```

**Sort order convention for order total modules:** The `sort_order` value determines the calculation order. Standard modules use: `ot_subtotal` (100), `ot_shipping` (200), `ot_tax` (300), `ot_total` (999). Place custom discount modules between 100 and 300 to apply before tax, or between 300 and 999 to apply after tax.

## Language Files

Every module requires a corresponding language file that defines text constants. Language files are plain PHP files with `define()` calls:

```php
// includes/languages/english/modules/payment/my_payment.php

define('MODULE_PAYMENT_MY_PAYMENT_TEXT_TITLE', 'My Payment Gateway');
define('MODULE_PAYMENT_MY_PAYMENT_TEXT_DESCRIPTION', 'Accept payments through My Payment Gateway. <a href="https://mypayment.example.com" target="_blank">Sign up here</a>.');
```

**Naming convention:** All constants follow the pattern `MODULE_{TYPE}_{MODULE_CODE}_{KEY}`. This prevents collisions between modules.

For multi-language support, create identical files in each language directory (`includes/languages/german/modules/payment/my_payment.php`, etc.) with translated strings.

## Configuration Key Conventions

Configuration keys follow a strict naming pattern:

- Payment: `MODULE_PAYMENT_{CODE}_{SETTING}`
- Shipping: `MODULE_SHIPPING_{CODE}_{SETTING}`
- Order Total: `MODULE_ORDER_TOTAL_{CODE}_{SETTING}`
- Content: `MODULE_CONTENT_{AREA}_{CODE}_{SETTING}`
- Header Tags: `MODULE_HEADER_TAGS_{CODE}_{SETTING}`

Common setting suffixes:

| Suffix | Purpose |
|--------|---------|
| `_STATUS` | Enable/disable toggle (values: `True` / `False`) |
| `_SORT_ORDER` | Display order (integer) |
| `_ORDER_STATUS_ID` | Order status to set after processing |
| `_ZONE` | Tax zone restriction |
| `_API_KEY` | External service API key |
| `_MODE` | Transaction mode (`Live` / `Test`) |

### set_function Configuration

The `set_function` column in the `configuration` table controls how the setting is rendered in the admin panel:

| set_function | Renders |
|-------------|---------|
| `tep_cfg_select_option(array('True','False'),` | Dropdown with True/False options |
| `tep_cfg_pull_down_order_statuses(` | Dropdown of order statuses |
| `tep_cfg_pull_down_tax_classes(` | Dropdown of tax classes |
| `tep_cfg_pull_down_zone_classes(` | Dropdown of shipping zones |
| `tep_cfg_select_multioption(array('opt1','opt2'),` | Multi-select checkboxes |
| (empty) | Standard text input field |

## osCommerce 2.3 vs 2.4 Differences

### Architecture Changes

| Feature | osCommerce 2.3 | osCommerce 2.4 |
|---------|---------------|---------------|
| Customization | Direct core file editing | Hook system (no core edits needed) |
| Content modules | Limited (2.3.4+ adds basic support) | Full content module framework |
| Admin UI | Legacy HTML tables | Modernized Bootstrap-based layout |
| PHP compatibility | PHP 5.x - 7.x | PHP 7.2+ - 8.x |
| MySQL driver | `mysql_*` / `mysqli_*` | `mysqli_*` only |
| Template engine | None (inline PHP/HTML) | None (inline PHP/HTML) |
| Composer support | None | None |
| Hook system | None | Yes (site hooks and action hooks) |

### Module Compatibility

Modules written for osCommerce 2.3 generally work in 2.4 without modification, provided they:

- Do not use deprecated `mysql_*` functions directly (use `tep_db_*` wrappers).
- Do not rely on PHP features removed in newer PHP versions (`register_globals`, `magic_quotes`).
- Follow the standard module interface (constructor, install, remove, keys).

Modules that modify core files (common in 2.3 add-ons) should be converted to use hooks in 2.4.

## Apps Architecture (osCommerce 2.4)

osCommerce 2.4 introduced an "Apps" framework as a higher-level module system. Apps bundle multiple module types (payment, shipping, content) into a single installable package with a unified configuration interface.

### App Structure

```
includes/
  apps/
    MyApp/
      MyApp.php              # Main app class
      cfg_params/
        credentials.php      # API credentials configuration
        module.php           # Module-specific settings
      Module/
        Payment/
          MyPayment.php      # Payment module class
        Shipping/
          MyShipping.php     # Shipping module class
      languages/
        english.php          # Language definitions
```

### App Class

The main app class extends `OSCOM\OM\Core\Site\Shop\Application` (2.4) and provides centralized credential management, API client initialization, and module registration.

Apps simplify the installation process by bundling related modules and providing a single configuration page in the admin panel. They represent the recommended approach for complex integrations in osCommerce 2.4.
