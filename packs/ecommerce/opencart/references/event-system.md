# OpenCart Event System

## Overview

The event system (introduced in OpenCart 2.2, significantly expanded in OpenCart 3.x, and refined in OpenCart 4.x) provides a hook-based mechanism for extending platform behavior without modifying core files. Extensions register event handlers (listeners) that fire before or after specific controller, model, or view operations. Events are the preferred extension mechanism in modern OpenCart because they are version-resilient, composable, and debuggable.

## How Events Work

OpenCart's core framework fires events at defined lifecycle points. Each event has a trigger name that identifies the operation, a timing indicator (before/after), and the arguments passed to or returned from the operation.

### Event Lifecycle

1. A request enters a controller method (e.g., `catalog/controller/checkout/confirm`).
2. Before the method executes, OpenCart checks for registered `before` event handlers for that trigger.
3. `before` handlers execute in priority order. A `before` handler can modify input arguments or short-circuit execution by returning a value.
4. The original controller method executes.
5. After the method completes, OpenCart checks for registered `after` event handlers.
6. `after` handlers execute in priority order. An `after` handler can modify the return value.

The same lifecycle applies to model methods and view rendering.

## Event Trigger Format

Event triggers follow a consistent naming pattern:

```
{application}/{type}/{path}/{method}/{timing}
```

- **application**: `catalog` or `admin`
- **type**: `controller`, `model`, or `view`
- **path**: The route path of the controller/model/view
- **method**: The specific method being called (for model events)
- **timing**: `before` or `after`

### Controller Event Triggers

```
catalog/controller/checkout/confirm/before
catalog/controller/checkout/confirm/after
catalog/controller/product/product/before
catalog/controller/product/product/after
admin/controller/sale/order.info/before
admin/controller/sale/order.info/after
```

Controller events fire around the entire controller method. The `before` handler receives the route as an argument. The `after` handler receives the route and the controller's output.

### Model Event Triggers

```
catalog/model/checkout/order/addOrder/before
catalog/model/checkout/order/addOrder/after
catalog/model/catalog/product/getProduct/before
catalog/model/catalog/product/getProduct/after
admin/model/sale/order/getOrder/before
admin/model/sale/order/getOrder/after
```

Model events fire around specific model methods. The `before` handler receives the method arguments (e.g., order data array for `addOrder`). The `after` handler receives the method arguments and the return value, which can be modified.

### View Event Triggers

```
catalog/view/common/header/before
catalog/view/common/header/after
catalog/view/checkout/checkout/before
catalog/view/product/product/before
admin/view/sale/order_info/before
admin/view/sale/order_info/after
```

View events fire around template rendering. The `before` handler receives the template path and the `$data` array, allowing injection of additional template variables. The `after` handler receives the rendered output string, allowing modification of the HTML.

## Common Event Triggers Reference

### Catalog Controller Events

| Trigger | Purpose |
|---------|---------|
| `catalog/controller/checkout/confirm/before` | Intercept checkout before order placement |
| `catalog/controller/checkout/success/before` | Run logic before the success page renders |
| `catalog/controller/product/product/before` | Modify product page behavior |
| `catalog/controller/common/header/before` | Inject data into the header |
| `catalog/controller/common/cart.info/after` | Modify mini-cart output |
| `catalog/controller/account/register/before` | Add custom registration validation |

### Catalog Model Events

| Trigger | Purpose |
|---------|---------|
| `catalog/model/checkout/order/addOrder/before` | Validate or modify order data before saving |
| `catalog/model/checkout/order/addOrder/after` | Execute post-order actions (send to ERP, notify, etc.) |
| `catalog/model/catalog/product/getProduct/after` | Modify product data after retrieval |
| `catalog/model/catalog/product/getProducts/after` | Filter or sort product listings |
| `catalog/model/account/customer/addCustomer/after` | Post-registration actions |
| `catalog/model/checkout/order/addHistory/after` | React to order status changes |

### Admin Model Events

| Trigger | Purpose |
|---------|---------|
| `admin/model/sale/order/getOrder/after` | Modify order data displayed in admin |
| `admin/model/catalog/product/addProduct/after` | Post-product-creation actions |
| `admin/model/catalog/product/editProduct/after` | Post-product-edit actions |
| `admin/model/catalog/product/deleteProduct/before` | Prevent deletion or run cleanup |
| `admin/model/setting/setting/editSetting/after` | React to settings changes |

### View Events

| Trigger | Purpose |
|---------|---------|
| `catalog/view/common/header/before` | Add CSS/JS to the page head |
| `catalog/view/common/footer/before` | Add scripts before closing body tag |
| `catalog/view/product/product/before` | Inject custom data into product template |
| `catalog/view/checkout/checkout/before` | Inject custom checkout step data |
| `admin/view/sale/order_info/before` | Add custom tabs or panels to the order view |
| `admin/view/common/column_left/before` | Add menu items to admin sidebar |

## Registering Events

Register events in the extension's `install()` method on the admin controller. Use `$this->model_setting_event->addEvent()` (OC3) or the OC4 equivalent.

### OC3 Event Registration

```php
public function install(): void {
    $this->load->model('setting/event');

    // Register a catalog model event
    $this->model_setting_event->addEvent(
        'myextension',                                           // code
        'catalog/model/checkout/order/addOrder/after',           // trigger
        'extension/module/mymodule/eventOrderCreated'            // action (handler route)
    );

    // Register a catalog view event
    $this->model_setting_event->addEvent(
        'myextension',
        'catalog/view/common/header/before',
        'extension/module/mymodule/eventHeaderBefore'
    );

    // Register an admin model event
    $this->model_setting_event->addEvent(
        'myextension',
        'admin/model/sale/order/getOrder/after',
        'extension/module/mymodule/eventAdminGetOrder'
    );
}
```

### OC4 Event Registration

OC4 uses an array-based syntax with additional fields:

```php
public function install(): void {
    $this->load->model('setting/event');

    $this->model_setting_event->addEvent([
        'code'        => 'myextension',
        'description' => 'Process order after creation',
        'trigger'     => 'catalog/model/checkout/order/addOrder/after',
        'action'      => 'extension/myextension/module/mymodule.eventOrderCreated',
        'status'      => 1,
        'sort_order'  => 0,
    ]);

    $this->model_setting_event->addEvent([
        'code'        => 'myextension',
        'description' => 'Inject header assets',
        'trigger'     => 'catalog/view/common/header/before',
        'action'      => 'extension/myextension/module/mymodule.eventHeaderBefore',
        'status'      => 1,
        'sort_order'  => 0,
    ]);
}
```

### Unregistering Events

Always clean up events in `uninstall()`:

```php
public function uninstall(): void {
    $this->load->model('setting/event');
    $this->model_setting_event->deleteEventByCode('myextension');
}
```

## Implementing Event Handlers

Event handler methods live in the extension's controller. The method signature depends on the event type and timing.

### Before Controller Handler

```php
// Fires before catalog/controller/checkout/confirm
public function eventCheckoutConfirmBefore(string &$route, array &$args): void {
    // $route contains the controller route
    // Modify $args to change controller behavior
    // Return a string to short-circuit the controller (the returned
    // string replaces the controller's output)

    if (!$this->isOrderValid()) {
        // Redirect instead of allowing checkout to proceed
        $this->response->redirect(
            $this->url->link('checkout/checkout')
        );
        return;
    }
}
```

### After Controller Handler

```php
// Fires after catalog/controller/product/product
public function eventProductPageAfter(string &$route, array &$args, mixed &$output): void {
    // $output contains the rendered HTML
    // Modify $output to inject content into the rendered page

    $custom_html = '<div class="my-widget">Custom Content</div>';
    $output = str_replace('</div><!-- .product-info -->', $custom_html . '</div>', $output);
}
```

### Before Model Handler

```php
// Fires before catalog/model/checkout/order/addOrder
public function eventBeforeAddOrder(string &$route, array &$args): void {
    // $args[0] contains the first argument (order data array)
    // Modify the order data before it is saved

    $args[0]['custom_field'] = $this->session->data['custom_field'] ?? '';
}
```

### After Model Handler

```php
// Fires after catalog/model/checkout/order/addOrder
public function eventAfterAddOrder(string &$route, array &$args, mixed &$output): void {
    // $args[0] contains the order data that was saved
    // $output contains the return value (order_id for addOrder)

    $order_id = $output;

    // Send order to external ERP
    $this->load->model('extension/myextension/module/mymodule');
    $this->model_extension_myextension_module_mymodule->sendToErp($order_id);
}
```

### Before View Handler

```php
// Fires before catalog/view/product/product
public function eventProductViewBefore(string &$route, array &$data): void {
    // $data is the template data array passed to the view
    // Add or modify template variables

    $this->load->model('extension/myextension/module/mymodule');
    $data['custom_reviews'] = $this->model_extension_myextension_module_mymodule
        ->getCustomReviews($data['product_id']);
    $data['show_custom_widget'] = (bool)$this->config->get('module_mymodule_status');
}
```

### After View Handler

```php
// Fires after catalog/view/common/header
public function eventHeaderAfter(string &$route, array &$data, string &$output): void {
    // $output is the rendered HTML string
    // Inject CSS/JS before the closing </head> tag

    $css = '<link rel="stylesheet" href="catalog/view/javascript/myextension/style.css">';
    $output = str_replace('</head>', $css . "\n</head>", $output);
}
```

## Priority System

When multiple event handlers are registered for the same trigger, they execute in order of their `sort_order` value (ascending). Lower values execute first.

### Sort Order Guidelines

- `0` -- Default priority. Most extensions should use this.
- Negative values -- Execute before default-priority handlers. Use for validation or pre-processing that must run first.
- Positive values -- Execute after default-priority handlers. Use for post-processing or logging.

```php
// High priority -- runs first
$this->model_setting_event->addEvent([
    'code'        => 'myextension_validator',
    'trigger'     => 'catalog/model/checkout/order/addOrder/before',
    'action'      => 'extension/myextension/module/mymodule.validateOrder',
    'sort_order'  => -10,
    // ...
]);

// Default priority
$this->model_setting_event->addEvent([
    'code'        => 'myextension_processor',
    'trigger'     => 'catalog/model/checkout/order/addOrder/after',
    'action'      => 'extension/myextension/module/mymodule.processOrder',
    'sort_order'  => 0,
    // ...
]);

// Low priority -- runs last
$this->model_setting_event->addEvent([
    'code'        => 'myextension_logger',
    'trigger'     => 'catalog/model/checkout/order/addOrder/after',
    'action'      => 'extension/myextension/module/mymodule.logOrder',
    'sort_order'  => 100,
    // ...
]);
```

### Conflict Resolution

If two extensions register handlers at the same priority for the same trigger, execution order is undefined (depends on database insertion order). When order matters, coordinate priority values or document the expected sort order in the extension's installation instructions.

## OC4 Event System Changes

### Namespace-Aware Action Routes

OC4 event actions use the namespaced extension path and dot notation for method names:

```
OC3: extension/module/mymodule/eventHandler
OC4: extension/myextension/module/mymodule.eventHandler
```

### Array-Based Registration

OC4 uses an associative array instead of positional parameters:

```php
// OC3
$this->model_setting_event->addEvent(
    'myextension',                                     // code
    'catalog/model/checkout/order/addOrder/after',     // trigger
    'extension/module/mymodule/eventHandler'           // action
);

// OC4
$this->model_setting_event->addEvent([
    'code'        => 'myextension',
    'description' => 'Handle order creation',
    'trigger'     => 'catalog/model/checkout/order/addOrder/after',
    'action'      => 'extension/myextension/module/mymodule.eventHandler',
    'status'      => 1,
    'sort_order'  => 0,
]);
```

### Status Field

OC4 adds a `status` field that allows enabling/disabling individual events without deleting them. Set `status` to `1` (enabled) or `0` (disabled).

### Description Field

OC4 adds a `description` field for documenting the event's purpose. This appears in the admin event management interface.

### Event Management in Admin

OC4 provides an admin interface at Extensions > Events where administrators can:

- View all registered events with their triggers, actions, and status.
- Enable or disable individual events.
- View the sort order and description.
- Delete events.

This interface is useful for debugging extension conflicts -- temporarily disabling events isolates which handler causes a problem.

## Event System Best Practices

### Prefer Events Over OCMOD

For any modification point where an event trigger exists, use the event system instead of OCMOD. Events are:

- **Version-resilient**: They hook into method calls, not source text patterns.
- **Composable**: Multiple handlers for the same trigger coexist without conflict.
- **Debuggable**: Handler code lives in extension files, not in a modification cache.
- **Toggleable**: Enable/disable via the admin interface without cache refresh.

### Keep Handlers Lightweight

Event handlers fire on every matching request. Avoid expensive operations (external API calls, heavy database queries) in handlers that fire on high-traffic triggers like `catalog/controller/common/header/before`. Defer heavy work to background jobs or cache results.

### Guard Against Missing Dependencies

Event handlers may fire before the extension's models or libraries are available (e.g., during installation). Check that dependencies exist before using them:

```php
public function eventHandler(string &$route, array &$args): void {
    if (!$this->config->get('module_mymodule_status')) {
        return; // Extension is disabled
    }

    $this->load->model('extension/myextension/module/mymodule');
    // Proceed with handler logic...
}
```

### Use Unique Event Codes

The event code should be unique to the extension. Use the extension code as the prefix. This ensures `deleteEventByCode()` in `uninstall()` only removes events belonging to this extension.

### Document Event Dependencies

If the extension's events depend on a specific execution order relative to other extensions, document this in the installation instructions. Explain the required sort order values and any known conflicts.

### Test Event Handler Isolation

Test each event handler independently to verify it does not break when other extensions' handlers are disabled. Ensure the handler gracefully handles unexpected argument types or missing data.

### Log Event Errors Gracefully

Catch exceptions in event handlers and log them rather than letting them bubble up and break the entire request:

```php
public function eventHandler(string &$route, array &$args, mixed &$output): void {
    try {
        // Handler logic...
    } catch (\Exception $e) {
        $this->log->write('MyExtension event error: ' . $e->getMessage());
        // Do not re-throw -- allow the request to continue
    }
}
```

### Avoid Modifying Arguments Unnecessarily

`before` handlers receive arguments by reference. Only modify arguments when the extension's logic explicitly requires it. Unintended argument modifications affect all subsequent handlers and the original method, causing difficult-to-trace bugs.

### Combine Events with OCMOD When Necessary

Some extension requirements need both mechanisms. Use events for runtime behavior hooks (data modification, side effects, validation) and OCMOD for changes that events cannot achieve (injecting new template sections into files that lack view events, modifying library initialization). Keep the OCMOD footprint as small as possible and document why events alone were insufficient.

## Practical Examples

### Adding a Custom Field to Checkout

Register a `before` view event to inject the field data and a `before` model event to save it:

```php
public function install(): void {
    $this->load->model('setting/event');

    // Inject field into checkout template data
    $this->model_setting_event->addEvent([
        'code'        => 'myextension_checkout_field',
        'description' => 'Add gift message field to checkout',
        'trigger'     => 'catalog/view/checkout/confirm/before',
        'action'      => 'extension/myextension/module/mymodule.eventAddGiftField',
        'status'      => 1,
        'sort_order'  => 0,
    ]);

    // Save the field value when order is created
    $this->model_setting_event->addEvent([
        'code'        => 'myextension_save_field',
        'description' => 'Save gift message on order',
        'trigger'     => 'catalog/model/checkout/order/addOrder/after',
        'action'      => 'extension/myextension/module/mymodule.eventSaveGiftMessage',
        'status'      => 1,
        'sort_order'  => 0,
    ]);
}
```

### Modifying Product Data for API Consumers

Use an `after` model event to enrich product data returned by the catalog model:

```php
public function eventEnrichProduct(string &$route, array &$args, mixed &$output): void {
    if (!$output || !isset($output['product_id'])) {
        return;
    }

    $this->load->model('extension/myextension/module/mymodule');
    $extra = $this->model_extension_myextension_module_mymodule
        ->getProductExtraData((int)$output['product_id']);

    $output['custom_badge'] = $extra['badge'] ?? '';
    $output['custom_label'] = $extra['label'] ?? '';
}
```

This handler fires every time `getProduct()` is called, enriching the returned data with custom fields without modifying the core product model.
