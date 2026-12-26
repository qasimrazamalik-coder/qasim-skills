# Hooks Reference

## Hook System Overview

Hooks are the central extension mechanism in PrestaShop. Every module interacts with the platform through hooks -- named integration points scattered throughout the core code, templates, and business logic. There are two fundamental categories:

- **Display hooks** -- Insert HTML content at specific locations in the front office or back office. The hook callback returns an HTML string that PrestaShop renders in place.
- **Action hooks** -- React to system events (order placed, product saved, cart updated). The hook callback receives event data in the `$params` array and may modify behavior but does not return HTML.

PrestaShop 8.x defines over 500 hooks. This reference covers the most commonly used hooks and the patterns for working with them.

## Display Hooks -- Front Office

### displayHeader

Fires inside the `<head>` tag on every front office page. Use to add CSS stylesheets, JavaScript files, meta tags, or inline styles.

```php
public function hookDisplayHeader($params)
{
    $this->context->controller->addCSS($this->_path . 'views/css/mymodule.css');
    $this->context->controller->addJS($this->_path . 'views/js/mymodule.js');

    // Add custom meta tags
    Media::addJsDef([
        'mymodule_ajax_url' => $this->context->link->getModuleLink($this->name, 'ajax'),
        'mymodule_token' => Tools::getToken(false),
    ]);
}
```

### displayHome

Fires on the homepage below the slider/banner area. Return HTML content to display on the homepage.

```php
public function hookDisplayHome($params)
{
    $products = $this->getFeaturedProducts();
    $this->context->smarty->assign([
        'products' => $products,
        'module_dir' => $this->_path,
    ]);
    return $this->display(__FILE__, 'views/templates/hook/home.tpl');
}
```

### displayProductExtraContent

Fires on the product detail page. Return one or more `PrestaShop\PrestaShop\Core\Product\ProductExtraContent` objects to add tabs or content sections below the product description.

```php
public function hookDisplayProductExtraContent($params)
{
    $productId = (int) $params['product']['id_product'];
    $extraData = $this->getExtraProductData($productId);

    $content = new PrestaShop\PrestaShop\Core\Product\ProductExtraContent();
    $content->setTitle($this->l('Custom Tab'))
            ->setContent($this->renderProductTab($extraData));

    return [$content];
}
```

### displayProductAdditionalInfo

Fires on the product page near the add-to-cart button. Use for badges, stock indicators, or delivery estimates.

```php
public function hookDisplayProductAdditionalInfo($params)
{
    $product = $params['product'];
    $this->context->smarty->assign([
        'delivery_date' => $this->calculateDeliveryDate($product),
    ]);
    return $this->display(__FILE__, 'views/templates/hook/product_info.tpl');
}
```

### displayShoppingCartFooter

Fires below the shopping cart summary on the cart page. Use for cross-sell recommendations, promotional messages, or cart-level custom fields.

### displayOrderConfirmation

Fires on the order confirmation page after successful checkout. Receives the order object in `$params['order']`. Use for conversion tracking, thank-you messages, or post-purchase upsells.

```php
public function hookDisplayOrderConfirmation($params)
{
    $order = $params['order'];
    $this->context->smarty->assign([
        'order_reference' => $order->reference,
        'order_total' => $order->total_paid,
    ]);
    return $this->display(__FILE__, 'views/templates/hook/order_confirmation.tpl');
}
```

### displayNavFullWidth

Fires as a full-width container below the navigation bar. Use for announcement bars, promotional banners, or site-wide notifications.

### displayFooterBefore

Fires just above the footer. Use for newsletter signups, social media links, or trust badges.

### displayFooter

Fires inside the footer area. Use for supplementary content rendered within the footer container.

### displayLeftColumn / displayRightColumn

Fire in the left and right sidebar columns (when the theme supports columns). Use for category filters, promotional widgets, or navigation aids.

### displaySearch

Fires on the search results page. Use to modify search presentation or add sponsored results.

### displayCustomerAccount

Fires on the customer account dashboard. Add custom links or sections to the "My Account" page.

```php
public function hookDisplayCustomerAccount($params)
{
    return $this->display(__FILE__, 'views/templates/hook/customer_account.tpl');
}
```

### displayMaintenance

Fires on the maintenance page when the shop is in maintenance mode. Use for custom maintenance messages.

## Display Hooks -- Back Office

### displayBackOfficeHeader

Fires in the `<head>` of every back office page. Add admin CSS/JS assets.

```php
public function hookDisplayBackOfficeHeader($params)
{
    if ($this->isModuleAdminPage()) {
        $this->context->controller->addCSS($this->_path . 'views/css/admin.css');
        $this->context->controller->addJS($this->_path . 'views/js/admin.js');
    }
}
```

### displayBackOfficeTop

Fires at the top of the back office page content area. Use for admin-wide notifications or alerts.

### displayAdminOrderMain

Fires on the order detail page in the admin panel (PS 8.x). Add custom panels or information sections to the order view.

```php
public function hookDisplayAdminOrderMain($params)
{
    $orderId = (int) $params['id_order'];
    $customData = $this->getOrderCustomData($orderId);

    return $this->render('@Modules/mymodule/views/templates/admin/order_panel.html.twig', [
        'custom_data' => $customData,
    ]);
}
```

### displayAdminOrderSide

Fires in the sidebar of the order detail page. Add supplementary order information panels.

### displayAdminProductsExtra

Fires on the product edit page in the admin panel. Add custom tabs or fields to the product editor.

### displayDashboardTop

Fires at the top of the admin dashboard. Add summary widgets or quick-action buttons.

## Action Hooks

### actionProductSave

Fires after a product is saved (created or updated) in the back office. Receives the product ID and the product object.

```php
public function hookActionProductSave($params)
{
    $productId = (int) $params['id_product'];
    $product = $params['product'];

    // Sync product data to external service
    $this->syncProductToExternalService($productId, $product);
}
```

### actionProductDelete

Fires after a product is deleted. Perform cleanup of associated module data.

### actionProductAdd

Fires after a new product is created (before the first save). Use for initializing module-specific product data.

### actionOrderStatusUpdate

Fires when an order's status changes. Receives the new status ID and the order object.

```php
public function hookActionOrderStatusUpdate($params)
{
    $newStatus = $params['newOrderStatus'];
    $orderId = (int) $params['id_order'];

    if ($newStatus->id == Configuration::get('PS_OS_SHIPPING')) {
        // Order has been marked as shipped
        $this->notifyShippingProvider($orderId);
    }
}
```

### actionValidateOrder

Fires during order validation, after payment but before the order is finalized. Receives the full order context including cart, customer, currency, and order status.

```php
public function hookActionValidateOrder($params)
{
    $order = $params['order'];
    $cart = $params['cart'];
    $customer = $params['customer'];
    $currency = $params['currency'];
    $orderStatus = $params['orderStatus'];

    // Record order in external system
    $this->recordOrderInCRM($order, $customer);
}
```

### actionCartSave

Fires every time the shopping cart is modified (product added, removed, quantity changed). Use for cart-level validation, real-time inventory checks, or analytics.

```php
public function hookActionCartSave($params)
{
    $cart = $params['cart'];
    if (!Validate::isLoadedObject($cart)) {
        return;
    }

    // Validate cart against business rules
    $this->validateCartRules($cart);
}
```

### actionCustomerAccountAdd

Fires when a new customer account is created. Use for CRM integration, welcome email customization, or loyalty program enrollment.

### actionCustomerAccountUpdate

Fires when a customer updates their account information.

### actionAuthentication

Fires after a customer successfully logs in. Use for session tracking, login analytics, or last-login recording.

### actionObjectAddAfter / actionObjectUpdateAfter / actionObjectDeleteAfter

Generic hooks that fire after any ObjectModel entity is created, updated, or deleted. The `$params` array contains the `object` key with the affected entity. Filter by class name to handle specific entity types:

```php
public function hookActionObjectAddAfter($params)
{
    $object = $params['object'];

    if ($object instanceof Address) {
        $this->onAddressCreated($object);
    }
}
```

### actionDispatcher

Fires at the beginning of every request dispatch. Use for request logging, authentication checks, or conditional redirects. Available in both front and back office contexts.

### actionFrontControllerSetMedia

Fires when the front controller sets media (CSS/JS) assets. Use as an alternative to `displayHeader` for adding assets conditionally:

```php
public function hookActionFrontControllerSetMedia($params)
{
    if ($this->context->controller instanceof ProductController) {
        $this->context->controller->registerStylesheet(
            'mymodule-product',
            'modules/' . $this->name . '/views/css/product.css',
            ['media' => 'all', 'priority' => 150]
        );
    }
}
```

### actionEmailSendBefore

Fires before PrestaShop sends an email. Modify email content, recipients, or suppress sending entirely.

```php
public function hookActionEmailSendBefore($params)
{
    // Add custom variable to all order confirmation emails
    if ($params['template'] === 'order_conf') {
        $params['templateVars']['{custom_message}'] = $this->getCustomMessage();
    }
}
```

### actionAdminControllerSetMedia

Fires when the admin controller sets media assets. Add CSS/JS only on specific admin pages.

## Payment Hooks

### paymentOptions

The primary hook for payment modules in PrestaShop 1.7+/8.x. Return an array of `PaymentOption` objects:

```php
public function hookPaymentOptions($params)
{
    if (!$this->active) {
        return [];
    }

    $cart = $params['cart'];
    if (!$this->checkCurrency($cart)) {
        return [];
    }

    $option = new PrestaShop\PrestaShop\Core\Payment\PaymentOption();
    $option->setModuleName($this->name)
           ->setCallToActionText($this->l('Pay with Credit Card'))
           ->setAction($this->context->link->getModuleLink($this->name, 'validation', [], true))
           ->setAdditionalInformation($this->renderPaymentForm())
           ->setLogo(Media::getMediaPath($this->_path . 'views/img/card.png'));

    return [$option];
}
```

### displayPaymentReturn

Fires on the payment confirmation page after the order is created. Display payment-specific confirmation details:

```php
public function hookDisplayPaymentReturn($params)
{
    if (!$this->active) {
        return '';
    }

    $order = $params['order'];
    $this->context->smarty->assign([
        'status' => 'ok',
        'transaction_id' => $this->getTransactionId($order->id),
    ]);

    return $this->display(__FILE__, 'views/templates/hook/payment_return.tpl');
}
```

## Custom Hooks

### Registering Custom Hooks

Modules can define and trigger custom hooks for inter-module communication:

```php
// Register the hook during install
public function install()
{
    return parent::install()
        && $this->registerHook('actionMyModuleCustomEvent');
}

// Trigger the hook from module code
Hook::exec('actionMyModuleCustomEvent', [
    'entity_id' => $entityId,
    'data' => $eventData,
]);
```

### Naming Conventions for Custom Hooks

- **Display hooks:** Prefix with `display` followed by the module name and location: `displayMyModuleProductTab`.
- **Action hooks:** Prefix with `action` followed by the module name and event: `actionMyModuleOrderSync`.
- Use camelCase. Avoid generic names that may collide with other modules.

## Widget Hooks

PrestaShop 1.7+ introduced the `WidgetInterface` for modules that display content. Implementing `WidgetInterface` allows the module content to be placed in any hook position through the theme:

```php
class MyModule extends Module implements WidgetInterface
{
    public function renderWidget($hookName, array $configuration)
    {
        $this->smarty->assign($this->getWidgetVariables($hookName, $configuration));
        return $this->fetch('module:mymodule/views/templates/widget/display.tpl');
    }

    public function getWidgetVariables($hookName, array $configuration)
    {
        return [
            'items' => $this->getDisplayItems(),
            'hook_name' => $hookName,
        ];
    }
}
```

The widget can then be placed in any hook position using the theme's layout configuration:

```smarty
{widget name="mymodule"}
```

## Hook Registration Patterns

### Conditional Hook Registration

Register hooks based on module configuration or PrestaShop version:

```php
public function install()
{
    $result = parent::install()
        && $this->registerHook('displayHome')
        && $this->registerHook('displayHeader');

    // Register PS 8.x specific hooks
    if (version_compare(_PS_VERSION_, '8.0.0', '>=')) {
        $result &= $this->registerHook('displayAdminOrderMain');
    }

    return $result;
}
```

### Dynamic Hook Names

Some hooks include dynamic segments. For example, `displayAdminProductsExtra` fires for all products, but `actionObject{ClassName}AddAfter` fires for a specific ObjectModel class. Handle dynamic hooks by checking the parameters:

```php
// Register the generic hook
$this->registerHook('actionObjectAddAfter');

// The callback receives the specific object
public function hookActionObjectAddAfter($params)
{
    if (!($params['object'] instanceof Customer)) {
        return;
    }
    // Handle new customer
}
```

### Hook Priority

Control the order in which modules run for a given hook by adjusting the hook position in the back office (Design > Positions). Modules with lower position numbers run first. Set initial position during install:

```php
public function install()
{
    if (!parent::install() || !$this->registerHook('displayHome')) {
        return false;
    }

    // Move this module to position 1 for displayHome
    $this->updatePosition(Hook::getIdByName('displayHome'), false, 1);
    return true;
}
```

### Hook Exceptions

Exclude a hook from firing on specific pages through the back office (Design > Positions > Exceptions) or programmatically:

```php
public function hookDisplayHeader($params)
{
    // Only load assets on product and category pages
    $controller = $this->context->controller;
    if (!($controller instanceof ProductController)
        && !($controller instanceof CategoryController)) {
        return '';
    }

    $this->context->controller->addCSS($this->_path . 'views/css/mymodule.css');
}
```

## Hook Debugging

### Listing Registered Hooks

Query the database to see which modules are registered for a specific hook:

```sql
SELECT m.name, hm.position
FROM ps_hook_module hm
JOIN ps_hook h ON h.id_hook = hm.id_hook
JOIN ps_module m ON m.id_module = hm.id_module
WHERE h.name = 'displayHome'
ORDER BY hm.position;
```

### Debug Mode Hook Tracing

In debug mode, PrestaShop logs hook runs. Enable `_PS_MODE_DEV_` in `config/defines.inc.php` and check the Symfony debug toolbar for hook call details, run times, and parameters.

### Common Hook Pitfalls

- **Returning non-string from display hooks** -- Display hook callbacks must return a string (or empty string). Returning `null`, `true`, or an array causes rendering errors.
- **Heavy processing in frequently-fired hooks** -- Hooks like `actionCartSave` and `displayHeader` fire on every page load. Cache expensive computations and avoid API calls in these hooks.
- **Missing hook registration** -- Implementing a `hookDisplayHome()` method without calling `$this->registerHook('displayHome')` in `install()` results in the hook never firing. Always register hooks during installation.
- **Case sensitivity** -- Hook names are case-insensitive in registration but the callback method name must use camelCase: `hookDisplayHome`, `hookActionProductSave`.
