# osCommerce Hook System

## Overview

The hook system in osCommerce Online Merchant 2.4+ provides a mechanism for extending platform functionality without modifying core files. Before hooks, all customizations required editing core PHP files directly -- adding code to checkout pages, modifying admin panels, or injecting content into templates. This created maintenance burdens: every osCommerce update required re-applying all custom modifications, and multiple add-ons editing the same file could conflict.

The hook system solves this by defining named hook points throughout the codebase. Add-ons register PHP classes in designated directories, and osCommerce automatically discovers and executes them at the corresponding hook points. No core file editing is required.

**Important:** The hook system is available only in osCommerce Online Merchant 2.4 and later. osCommerce 2.3 and earlier versions do not support hooks -- customizations in those versions require direct file modification.

## Hook Registration

### Directory-Based Discovery

Hooks are registered by placing PHP files in the hooks directory structure. osCommerce scans these directories at runtime and loads matching hook classes automatically.

**Catalog (storefront) hooks:**

```
includes/hooks/shop/{hookPoint}/{hookFile}.php
```

**Admin hooks:**

```
includes/hooks/admin/{hookPoint}/{hookFile}.php
```

The `{hookPoint}` directory name matches the hook point defined in the core code. The `{hookFile}` name is the add-on identifier -- use a unique, descriptive name to avoid collisions with other add-ons.

### Hook Class Structure

Each hook file defines a class with a specific naming convention. The class name combines the hook point and the file name:

```php
// File: includes/hooks/shop/siteWide/my_addon.php

class hook_shop_siteWide_my_addon {

  function listen_injectSiteStart() {
    // Code executed at the beginning of every catalog page
    return '<div class="my-addon-banner">Welcome to our store!</div>';
  }

  function listen_injectSiteEnd() {
    // Code executed at the end of every catalog page
    return '<script src="my_addon/tracking.js"></script>';
  }
}
```

**Naming convention:** `hook_{area}_{hookPoint}_{fileName}`

- `{area}` -- `shop` for catalog, `admin` for admin panel.
- `{hookPoint}` -- The hook point directory name.
- `{fileName}` -- The PHP file name without extension.

### Method Naming

Hook methods follow the pattern `listen_{actionName}()`. The `{actionName}` corresponds to the specific action within the hook point. A single hook class can implement multiple `listen_` methods to respond to different actions at the same hook point.

## Site Hooks

Site hooks fire at broad lifecycle points on every page. They are the most commonly used hooks for injecting content, loading assets, or executing initialization logic.

### siteWide Hook

The `siteWide` hook fires on every page in the catalog or admin. Use it for global functionality like analytics scripts, header banners, or session initialization.

```php
// File: includes/hooks/shop/siteWide/analytics_tracker.php

class hook_shop_siteWide_analytics_tracker {

  function listen_injectSiteStart() {
    // Inject at the beginning of the page body
    // Return HTML string to be inserted
    return '';
  }

  function listen_injectSiteEnd() {
    // Inject at the end of the page body, before closing body tag
    $tracking_id = defined('MODULE_HEADER_TAGS_ANALYTICS_ID')
      ? MODULE_HEADER_TAGS_ANALYTICS_ID : '';

    if (empty($tracking_id)) return '';

    $safe_id = tep_output_string($tracking_id);
    return '<script src="https://analytics.example.com/track.js?id=' . $safe_id . '" async></script>';
  }
}
```

**Available siteWide actions:**

| Action | Fires At | Use Case |
|--------|----------|----------|
| `injectSiteStart` | Beginning of page body | Banners, notifications, modal overlays |
| `injectSiteEnd` | End of page body | Analytics scripts, deferred JavaScript, chat widgets |
| `injectHeaderStart` | Beginning of `<head>` | Early meta tags, preload hints |
| `injectHeaderEnd` | End of `<head>` | CSS stylesheets, meta tags, structured data |

### Page-Specific Hooks

Some pages define their own hook points for targeted injection:

**Checkout hooks:**

```
includes/hooks/shop/checkout/
```

```php
// File: includes/hooks/shop/checkout/my_checkout_addon.php

class hook_shop_checkout_my_checkout_addon {

  function listen_injectFormStart() {
    // Inject content at the beginning of the checkout form
    return '<div class="checkout-notice">Free shipping on orders over $50!</div>';
  }

  function listen_injectFormEnd() {
    // Inject content at the end of the checkout form
    // Add custom client-side validation via external script
    return '<script src="my_checkout_addon/validate.js" defer></script>';
  }
}
```

**Product info hooks:**

```
includes/hooks/shop/product_info/
```

```php
// File: includes/hooks/shop/product_info/warranty_info.php

class hook_shop_product_info_warranty_info {

  function listen_injectProductInfoStart() {
    return '';
  }

  function listen_injectProductInfoEnd() {
    global $product_info;
    $product_id = (int)$product_info['products_id'];

    // Look up warranty information for this product
    $warranty_query = tep_db_query(
      "SELECT warranty_months FROM products_warranty WHERE products_id = " . $product_id
    );

    if (tep_db_num_rows($warranty_query) > 0) {
      $warranty = tep_db_fetch_array($warranty_query);
      return '<div class="product-warranty"><strong>Warranty:</strong> ' .
        (int)$warranty['warranty_months'] . ' months</div>';
    }

    return '';
  }
}
```

## Action Hooks

Action hooks fire during specific business operations rather than page rendering. They allow add-ons to execute logic at critical points in the order processing, customer management, or product management workflows.

### beforeProcess and afterProcess

These action hooks fire before and after form processing operations:

```php
// File: includes/hooks/shop/checkout_process/fraud_check.php

class hook_shop_checkout_process_fraud_check {

  private $last_risk_score = 0;

  function listen_beforeProcess() {
    global $order, $messageStack;

    // Perform fraud check before order is processed
    $risk_score = $this->calculateRiskScore($order);

    if ($risk_score > 80) {
      // High risk -- block the order
      $messageStack->add_session('checkout_payment',
        'Unable to process this order. Please contact support.', 'error');
      tep_redirect(tep_href_link('checkout_payment.php', '', 'SSL'));
    }

    if ($risk_score > 50) {
      // Medium risk -- flag for manual review
      $order->info['comments'] .= "\n[FRAUD CHECK] Risk score: " . $risk_score . " - Manual review required.";
    }
  }

  function listen_afterProcess() {
    global $order_id;

    // Log the transaction for audit purposes
    tep_db_query(
      "INSERT INTO fraud_check_log (order_id, risk_score, check_date) VALUES (" .
      (int)$order_id . ", " . (int)$this->last_risk_score . ", now())"
    );
  }

  private function calculateRiskScore($order) {
    $score = 0;

    // Check if billing and shipping addresses differ
    if ($order->billing['street_address'] !== $order->delivery['street_address']) {
      $score += 20;
    }

    // Check for high-value orders
    if ($order->info['total'] > 500) {
      $score += 15;
    }

    // Check for free email providers
    $free_domains = array('gmail.com', 'yahoo.com', 'hotmail.com');
    $email_domain = substr(
      $order->customer['email_address'],
      strpos($order->customer['email_address'], '@') + 1
    );
    if (in_array($email_domain, $free_domains)) {
      $score += 5;
    }

    $this->last_risk_score = $score;
    return $score;
  }
}
```

### Customer Account Hooks

```php
// File: includes/hooks/shop/create_account/newsletter_subscribe.php

class hook_shop_create_account_newsletter_subscribe {

  function listen_afterProcess() {
    global $customer_id;

    // Get the newly created customer's email
    $customer_query = tep_db_query(
      "SELECT customers_email_address, customers_firstname FROM customers WHERE customers_id = " .
      (int)$customer_id
    );
    $customer = tep_db_fetch_array($customer_query);

    if ($customer) {
      // Subscribe to external newsletter service
      $this->subscribeToNewsletter(
        $customer['customers_email_address'],
        $customer['customers_firstname']
      );
    }
  }

  private function subscribeToNewsletter($email, $name) {
    // Call external newsletter API
    $ch = curl_init('https://newsletter.example.com/api/subscribe');
    curl_setopt($ch, CURLOPT_POST, true);
    curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode(array(
      'email' => $email,
      'name' => $name,
      'list' => 'new_customers'
    )));
    curl_setopt($ch, CURLOPT_HTTPHEADER, array('Content-Type: application/json'));
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_TIMEOUT, 10);
    $result = curl_exec($ch);
    curl_close($ch);
  }
}
```

## Admin Hooks

Admin hooks allow add-ons to extend the osCommerce admin panel without editing admin PHP files. They follow the same directory and naming conventions as catalog hooks but use the `admin` subdirectory.

```php
// File: includes/hooks/admin/siteWide/admin_notifications.php

class hook_admin_siteWide_admin_notifications {

  function listen_injectSiteStart() {
    // Show a notification banner in the admin panel
    $pending_orders = $this->countPendingOrders();

    if ($pending_orders > 0) {
      return '<div class="alert alert-info">' .
        '<strong>' . (int)$pending_orders . ' orders</strong> are awaiting processing. ' .
        '<a href="' . tep_href_link('orders.php', 'status=1') . '">View orders</a>' .
        '</div>';
    }

    return '';
  }

  function listen_injectSiteEnd() {
    return '';
  }

  private function countPendingOrders() {
    $query = tep_db_query("SELECT COUNT(*) as total FROM orders WHERE orders_status = 1");
    $result = tep_db_fetch_array($query);
    return (int)$result['total'];
  }
}
```

### Admin Page Hooks

Specific admin pages may expose their own hook points:

```php
// File: includes/hooks/admin/orders/order_export.php

class hook_admin_orders_order_export {

  function listen_injectInfoStart() {
    // Add an "Export" button to the order detail page
    $order_id = isset($_GET['oID']) ? (int)$_GET['oID'] : 0;
    if ($order_id > 0) {
      return '<a href="' . tep_href_link('orders.php', 'action=export&oID=' . $order_id) .
        '" class="btn btn-default">Export Order</a>';
    }
    return '';
  }
}
```

## Hook Execution Order

When multiple add-ons register hooks for the same hook point and action, osCommerce executes them in alphabetical order by filename. To control execution order, prefix filenames with a numeric weight:

```
includes/hooks/shop/siteWide/
  01_security_headers.php    # Executes first
  50_analytics.php           # Executes in the middle
  99_footer_scripts.php      # Executes last
```

This convention is not enforced by osCommerce but is a community best practice for managing hook priority.

## Migration from Direct File Editing to Hooks

### Identifying Hook Candidates

When migrating an osCommerce 2.3 add-on to 2.4 hooks:

1. **Catalog page injections** -- Code added to catalog pages (product_info.php, checkout_*.php, index.php) can usually move to the corresponding page hook or `siteWide` hook.
2. **Admin page additions** -- Code added to admin pages can move to admin hooks.
3. **Processing logic** -- Code added to order processing, customer creation, or product management can move to `beforeProcess` / `afterProcess` action hooks.
4. **Header/footer content** -- Code injected into the HTML head or body end moves to `siteWide` hook actions.

### Migration Steps

1. Identify all core file modifications in the 2.3 add-on (search for comment markers like `// BEGIN MyAddon`).
2. For each modification, determine which hook point and action it maps to.
3. Create a hook class that replicates the functionality.
4. Test in a 2.4 environment to verify identical behavior.
5. Remove the core file modifications.
6. Document the hook-based installation as a replacement for the file-edit instructions.

### Example Migration

**Before (osCommerce 2.3 -- direct file edit in `checkout_confirmation.php`):**

```php
// In checkout_confirmation.php, added after line 150:
// BEGIN MyAddon - Show estimated delivery date
$delivery_date = date('Y-m-d', strtotime('+5 business days'));
echo '<div class="delivery-estimate">Estimated delivery: ' .
  tep_output_string($delivery_date) . '</div>';
// END MyAddon
```

**After (osCommerce 2.4 -- hook):**

```php
// File: includes/hooks/shop/checkout_confirmation/delivery_estimate.php

class hook_shop_checkout_confirmation_delivery_estimate {

  function listen_injectFormEnd() {
    $delivery_date = date('Y-m-d', strtotime('+5 weekdays'));
    return '<div class="delivery-estimate">Estimated delivery: ' .
      tep_output_string($delivery_date) . '</div>';
  }
}
```

### Limitations of Hook Migration

Not all 2.3 customizations can be cleanly migrated to hooks:

- **Logic that replaces core behavior** (overriding a calculation, changing a query) rather than adding to it may not have a corresponding hook point. In these cases, request a new hook point from the osCommerce community or maintain the core file edit.
- **Modifications deep inside loops or conditional blocks** may not have granular enough hook points. The 2.4 hook points cover major injection locations but not every possible insertion point.
- **SQL query modifications** (adding JOINs or WHERE clauses to core queries) cannot be done through hooks. These require either direct file editing or a database view/trigger approach.

## Best Practices

- **Use descriptive filenames** -- Name hook files after the add-on and its purpose (`my_addon_shipping_tracker.php`) rather than generic names (`custom.php`).
- **Minimize database queries in hooks** -- Hooks fire on every page load (especially `siteWide`). Cache results or use conditional logic to avoid unnecessary queries.
- **Return empty strings when inactive** -- If the hook has nothing to output, return an empty string rather than `null` or `false`.
- **Check configuration before executing** -- Wrap hook logic in a configuration check so merchants can enable/disable the feature without removing the hook file:

```php
function listen_injectSiteEnd() {
  if (!defined('MY_ADDON_ENABLED') || MY_ADDON_ENABLED !== 'True') {
    return '';
  }
  // ... hook logic
}
```

- **Escape all output** -- Use `tep_output_string()` for any dynamic content inserted into HTML to prevent XSS vulnerabilities.
- **Test with other add-ons** -- Multiple hooks at the same hook point execute together. Ensure the hook's output does not break other add-ons' output (e.g., unclosed HTML tags, JavaScript errors).
- **Document the hook points used** -- In the add-on's README, list all hook files and their locations so merchants know exactly what the add-on installs.
