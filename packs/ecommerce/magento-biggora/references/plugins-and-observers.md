# Magento 2 Plugins and Observers

## Plugin (Interceptor) System

Plugins are the primary extension mechanism in Magento 2. They intercept public method calls on any class instantiated through the ObjectManager, allowing modules to modify input arguments, return values, or wrap the entire method execution without modifying the original class.

### Plugin Declaration

Plugins are declared in `di.xml`:

```xml
<type name="Magento\Catalog\Model\Product">
    <plugin name="vendorname_module_product_plugin"
            type="VendorName\ModuleName\Plugin\ProductPlugin"
            sortOrder="10"
            disabled="false"/>
</type>
```

The plugin class does not implement any interface. Method names follow a naming convention based on the interception type and the target method name.

### Before Plugins

Before plugins execute before the original method. They receive the same arguments as the original method (plus the `$subject` parameter -- the object being intercepted). Return a modified argument array to change the input, or return `null` to leave arguments unchanged.

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Plugin;

use Magento\Catalog\Model\Product;

class ProductPlugin
{
    /**
     * Intercepts Product::setName()
     * Method naming: before + OriginalMethodName (PascalCase)
     *
     * @param Product $subject The intercepted object
     * @param string $name Original argument
     * @return array Modified arguments (must match original method signature)
     */
    public function beforeSetName(Product $subject, string $name): array
    {
        // Sanitize the product name
        $name = trim(strip_tags($name));

        // Return all arguments as an array
        return [$name];
    }
}
```

For methods with multiple arguments:

```php
public function beforeSave(
    \Magento\Catalog\Api\ProductRepositoryInterface $subject,
    \Magento\Catalog\Api\Data\ProductInterface $product,
    bool $saveOptions = false
): array {
    // Modify arguments
    $product->setCustomAttribute('last_modified_by', 'api');

    // Return all arguments as an array
    return [$product, $saveOptions];
}
```

Return `null` from a before plugin to pass the original arguments unchanged. This is more efficient than returning the same arguments:

```php
public function beforeSetName(Product $subject, string $name): ?array
{
    if (strlen($name) <= 255) {
        return null; // No modification needed
    }

    return [substr($name, 0, 255)];
}
```

### After Plugins

After plugins execute after the original method. They receive the return value of the original method (plus `$subject`). Return the original or a modified value.

```php
/**
 * Intercepts Product::getName()
 * Method naming: after + OriginalMethodName (PascalCase)
 *
 * @param Product $subject The intercepted object
 * @param string $result The original return value
 * @return string Modified return value
 */
public function afterGetName(Product $subject, string $result): string
{
    // Append a badge to the product name
    if ($subject->getData('is_featured')) {
        return $result . ' [Featured]';
    }

    return $result;
}
```

After plugins can also receive the original method arguments (available since Magento 2.2). List them after `$result`:

```php
public function afterSave(
    \Magento\Catalog\Api\ProductRepositoryInterface $subject,
    \Magento\Catalog\Api\Data\ProductInterface $result,
    \Magento\Catalog\Api\Data\ProductInterface $product,
    bool $saveOptions = false
): \Magento\Catalog\Api\Data\ProductInterface {
    // Log the save operation
    $this->logger->info('Product saved: ' . $result->getSku());

    return $result;
}
```

### Around Plugins

Around plugins wrap the entire method execution. They receive a `callable` parameter (`$proceed`) that invokes the next plugin in the chain or the original method. The around plugin controls whether and when the original method executes.

```php
/**
 * Intercepts Product::getName()
 * Method naming: around + OriginalMethodName (PascalCase)
 *
 * @param Product $subject The intercepted object
 * @param callable $proceed Calls the next plugin or original method
 * @return string
 */
public function aroundGetName(Product $subject, callable $proceed): string
{
    // Code before the original method
    $this->logger->debug('Getting product name for ID: ' . $subject->getId());

    // Call the original method (or next plugin)
    $result = $proceed();

    // Code after the original method
    return strtoupper($result);
}
```

Around plugins with method arguments -- pass arguments to `$proceed()`:

```php
public function aroundSave(
    \Magento\Catalog\Api\ProductRepositoryInterface $subject,
    callable $proceed,
    \Magento\Catalog\Api\Data\ProductInterface $product,
    bool $saveOptions = false
): \Magento\Catalog\Api\Data\ProductInterface {
    // Pre-processing
    $this->validateProduct($product);

    // Call original with potentially modified arguments
    $result = $proceed($product, $saveOptions);

    // Post-processing
    $this->indexProduct($result);

    return $result;
}
```

### Around Plugin Warnings

Around plugins are the most powerful but most dangerous interception type:

- **Always call `$proceed()`** unless intentionally skipping the original method. Forgetting `$proceed()` silently breaks all plugins with higher sort order and the original method itself.
- **Do not call `$proceed()` more than once.** Multiple calls cause duplicate execution.
- **Pass all arguments to `$proceed()`.** Omitting arguments causes method signature mismatches.
- **Prefer before + after over around.** Use around only when the method must be conditionally skipped, wrapped in a transaction, or its entire execution needs to be controlled.

### Plugin Sort Order and Execution Sequence

When multiple plugins target the same method, execution follows this order:

1. **Before plugins** execute in ascending `sortOrder` (lowest first).
2. **Around plugins** nest from the lowest `sortOrder` outward. The around plugin with the lowest sortOrder wraps all others.
3. **After plugins** execute in ascending `sortOrder` (lowest first).

Example with two plugins (sortOrder 10 and 20):

```
Plugin 10 before → Plugin 20 before →
  Plugin 10 around (before $proceed) →
    Plugin 20 around (before $proceed) →
      Original method
    Plugin 20 around (after $proceed) →
  Plugin 10 around (after $proceed) →
Plugin 10 after → Plugin 20 after
```

### Plugin Limitations

Plugins **cannot** intercept:
- `final` classes
- `final` methods
- Non-public methods (`private`, `protected`)
- Static methods
- `__construct()` (constructor)
- Virtual types (use the underlying real type instead)
- Classes not instantiated through the ObjectManager (classes created with `new`)

## Observer Pattern

Observers respond to events dispatched by the Magento framework and custom modules. The observer pattern is looser-coupled than plugins -- observers do not modify method behavior directly but react to system events.

### events.xml Configuration

Declare observers in `events.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:framework:Event/etc/events.xsd">
    <event name="sales_order_place_after">
        <observer name="vendorname_module_order_placed"
                  instance="VendorName\ModuleName\Observer\OrderPlacedObserver"/>
    </event>
    <event name="catalog_product_save_after">
        <observer name="vendorname_module_product_saved"
                  instance="VendorName\ModuleName\Observer\ProductSavedObserver"
                  disabled="false"
                  shared="false"/>
    </event>
</config>
```

Attributes:
- `name` -- Unique observer name (globally unique across modules).
- `instance` -- Observer class implementing `ObserverInterface`.
- `disabled` -- Set to `true` to disable an observer from another module.
- `shared` -- If `false`, a new observer instance is created for each event dispatch (default is `true` -- singleton).

### Observer Class

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Observer;

use Magento\Framework\Event\Observer;
use Magento\Framework\Event\ObserverInterface;
use Psr\Log\LoggerInterface;

class OrderPlacedObserver implements ObserverInterface
{
    public function __construct(
        private readonly LoggerInterface $logger
    ) {
    }

    public function execute(Observer $observer): void
    {
        /** @var \Magento\Sales\Model\Order $order */
        $order = $observer->getEvent()->getData('order');

        $this->logger->info(
            'Order placed',
            [
                'order_id' => $order->getIncrementId(),
                'customer_email' => $order->getCustomerEmail(),
                'grand_total' => $order->getGrandTotal()
            ]
        );
    }
}
```

### Area-Scoped Events

Place `events.xml` in area directories to limit observer execution:

- `etc/events.xml` -- Global (all areas)
- `etc/frontend/events.xml` -- Storefront only
- `etc/adminhtml/events.xml` -- Admin panel only
- `etc/webapi_rest/events.xml` -- REST API only

### Dispatching Custom Events

Modules can dispatch their own events using `EventManager`:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model;

use Magento\Framework\Event\ManagerInterface as EventManager;

class CustomService
{
    public function __construct(
        private readonly EventManager $eventManager
    ) {
    }

    public function processItem(ItemInterface $item): void
    {
        // Process the item
        $result = $this->doProcessing($item);

        // Dispatch event for other modules to react
        $this->eventManager->dispatch(
            'vendorname_module_item_processed',
            ['item' => $item, 'result' => $result]
        );
    }
}
```

## Critical Events Catalog

### Sales Events

| Event | Dispatched when | Key data |
|---|---|---|
| `sales_order_place_after` | Order placed successfully | `order` |
| `sales_order_place_before` | Before order placement | `order` |
| `sales_order_save_after` | Order entity saved | `order` |
| `sales_order_invoice_save_after` | Invoice saved | `invoice` |
| `sales_order_creditmemo_save_after` | Credit memo saved | `creditmemo` |
| `sales_order_shipment_save_after` | Shipment saved | `shipment` |
| `sales_order_payment_pay` | Payment captured | `payment`, `invoice` |
| `order_cancel_after` | Order canceled | `order` |

### Checkout Events

| Event | Dispatched when | Key data |
|---|---|---|
| `checkout_submit_all_after` | Checkout completed (order + quote) | `order`, `quote` |
| `checkout_cart_add_product_complete` | Product added to cart | `product`, `request` |
| `checkout_cart_update_items_after` | Cart items updated | `cart`, `info` |
| `checkout_onepage_controller_success_action` | Success page reached | `order_ids` |
| `sales_quote_collect_totals_after` | Quote totals collected | `quote` |

### Catalog Events

| Event | Dispatched when | Key data |
|---|---|---|
| `catalog_product_save_after` | Product saved | `product`, `data_object` |
| `catalog_product_save_before` | Before product save | `product`, `data_object` |
| `catalog_product_delete_after` | Product deleted | `product` |
| `catalog_category_save_after` | Category saved | `category`, `data_object` |
| `catalog_product_collection_load_after` | Product collection loaded | `collection` |

### Customer Events

| Event | Dispatched when | Key data |
|---|---|---|
| `customer_register_success` | Customer registration completed | `account_controller`, `customer` |
| `customer_login` | Customer logged in | `customer` |
| `customer_logout` | Customer logged out | `customer` |
| `customer_save_after` | Customer entity saved | `customer`, `data_object` |
| `customer_address_save_after` | Customer address saved | `customer_address` |

### General Events

| Event | Dispatched when | Key data |
|---|---|---|
| `controller_action_predispatch` | Before any controller action | `request`, `controller_action` |
| `controller_action_postdispatch` | After any controller action | `request`, `controller_action` |
| `model_save_before` | Before any model save | `object`, `data_object` |
| `model_save_after` | After any model save | `object`, `data_object` |
| `clean_cache_by_tags` | Cache cleaned by tags | `object` |

## When to Use Plugins vs Observers vs Preferences

### Use Plugins When

- Modifying the input arguments of a public method.
- Modifying the return value of a public method.
- Conditionally skipping method execution (around plugin).
- Adding behavior around a specific method without modifying the class.
- The target is a specific method on a specific class/interface.

### Use Observers When

- Reacting to a system event without modifying the triggering method's behavior.
- The action is a side effect (logging, sending notifications, syncing data to external systems).
- Multiple modules need to react to the same event independently.
- The event data is sufficient -- no need to modify method arguments or return values.
- Decoupling is more important than precise control.

### Use Preferences When

- The entire class implementation must be replaced.
- No suitable event exists and the target method is not public (cannot use a plugin).
- The behavior change is fundamental, not just an input/output modification.

### Decision Tree

```
Need to modify method arguments? → Before Plugin
Need to modify method return value? → After Plugin
Need to wrap/skip method execution? → Around Plugin
Need to react to a system event (side effect)? → Observer
Need to replace entire class behavior? → Preference (last resort)
```

### Conflicts and Precedence

- **Multiple plugins** on the same method work cooperatively. They execute in sortOrder sequence, each receiving the output of the previous.
- **Multiple observers** on the same event are all executed. No observer can prevent another from running.
- **Multiple preferences** for the same interface conflict. Only one preference is active per type -- the last module in sequence wins. This is why preferences are the least recommended approach.

## Advanced Plugin Patterns

### Plugin on Interface vs Implementation

Declare plugins on the interface to intercept all implementations:

```xml
<!-- Intercepts ANY class implementing ProductRepositoryInterface -->
<type name="Magento\Catalog\Api\ProductRepositoryInterface">
    <plugin name="vendorname_product_repo_plugin"
            type="VendorName\ModuleName\Plugin\ProductRepositoryPlugin"/>
</type>
```

Declare plugins on the concrete class to intercept only that specific implementation:

```xml
<!-- Intercepts only this specific class -->
<type name="Magento\Catalog\Model\ProductRepository">
    <plugin name="vendorname_product_repo_plugin"
            type="VendorName\ModuleName\Plugin\ProductRepositoryPlugin"/>
</type>
```

Prefer interface-level plugins for service contracts. Use class-level plugins when targeting internal methods not defined in the interface.

### Conditional Plugin Logic

Avoid adding heavy logic to plugins that runs on every method call. Use configuration flags or lazy checks:

```php
public function afterGetPrice(Product $subject, float $result): float
{
    // Quick check to avoid expensive logic
    if (!$this->config->isCustomPricingEnabled()) {
        return $result;
    }

    // Expensive logic only when enabled
    return $this->customPricingService->calculatePrice($subject, $result);
}
```

### Plugin for Controller Actions

Plugins on controllers intercept the `execute()` method:

```xml
<type name="Magento\Checkout\Controller\Cart\Add">
    <plugin name="vendorname_cart_add_plugin"
            type="VendorName\ModuleName\Plugin\CartAddPlugin"/>
</type>
```

```php
public function aroundExecute(
    \Magento\Checkout\Controller\Cart\Add $subject,
    callable $proceed
): \Magento\Framework\Controller\ResultInterface {
    // Validate custom business rules before adding to cart
    $productId = (int) $subject->getRequest()->getParam('product');

    if ($this->restrictionService->isRestricted($productId)) {
        $this->messageManager->addErrorMessage(__('This product cannot be added to cart.'));
        return $this->resultRedirectFactory->create()->setPath('catalog/product/view', ['id' => $productId]);
    }

    return $proceed();
}
```

## Performance Considerations

- Plugins add overhead to every method call on the intercepted class. Magento generates interceptor classes during `setup:di:compile` that wrap the original class.
- Minimize the number of around plugins. Each around plugin adds a function call to the stack.
- Use area-specific `di.xml` to avoid loading plugins in areas where they are not needed.
- Before and after plugins are cheaper than around plugins because they do not require closure creation.
- Observers with `shared="true"` (default) are singletons -- cheaper than `shared="false"` observers that create a new instance per dispatch.
