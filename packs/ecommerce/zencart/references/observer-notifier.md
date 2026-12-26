# Zen Cart Observer/Notifier System

## Overview

The observer/notifier pattern is Zen Cart's primary mechanism for extending core behavior without modifying core files. Introduced in Zen Cart 1.3.0 and refined in subsequent releases, this system follows a publish-subscribe model: core classes publish notifications at strategic points in their execution, and observer classes subscribe to those notifications to execute custom logic.

All core classes that participate in the notification system extend the `base` class, which provides the `notify()` method for publishing and the `attach()` / `detach()` methods for subscription management. This architecture allows multiple independent plugins to hook into the same core event without conflicting with each other or with future core updates.

## The base Class

The `base` class (`includes/classes/class.base.php`) is the foundation of the notification system. Every notifier and observer must extend this class (directly or indirectly).

### Key Methods

```php
class base {
    /**
     * Fire a notification event.
     * 
     * @param string $eventID  The notification constant name
     * @param mixed  $param1   Optional data passed to observers (by value)
     * @param mixed  &$param2  Optional data passed by reference (modifiable)
     * @param mixed  &$param3  Optional additional reference parameter
     * ...up to &$param9
     */
    function notify($eventID, $param1 = array(), &$param2 = null, 
                     &$param3 = null, &$param4 = null, &$param5 = null,
                     &$param6 = null, &$param7 = null, &$param8 = null, 
                     &$param9 = null)

    /**
     * Register an observer for specific events.
     * 
     * @param object $observer   The observer object instance
     * @param array  $eventIDArray  Array of notification event names
     */
    function attach(&$observer, $eventIDArray)

    /**
     * Unregister an observer from specific events.
     * 
     * @param object $observer   The observer object instance
     * @param array  $eventIDArray  Array of notification event names
     */
    function detach(&$observer, $eventIDArray)
}
```

### How notify() Works

When `$this->notify('NOTIFY_EVENT_NAME', $data, &$modifiable)` is called:

1. The system checks the global observer registry for any observers attached to `NOTIFY_EVENT_NAME`.
2. For each registered observer, it calls the observer's handler method, passing the notifier object (`$this`), the event ID, and all parameters.
3. Parameters passed by reference (positions 2-9) can be modified by the observer, affecting the notifier's subsequent execution.
4. Multiple observers can handle the same event -- they execute in the order they were attached.

## Creating an Observer Class

Observer classes extend `base` and register their event subscriptions in the constructor. Zen Cart supports two naming conventions for handler methods:

### Method Naming Convention 1: update()

The generic `update()` method receives all notifications the observer subscribes to. Use a switch/case or if/else to distinguish events:

```php
<?php
class MyPluginObserver extends base {
    
    function __construct() {
        $this->attach($this, array(
            'NOTIFY_ORDER_AFTER_SEND_ORDER_EMAIL',
            'NOTIFY_CART_ADD_CART_END'
        ));
    }

    function update(&$class, $eventID, $paramsArray, &$param1, &$param2) {
        switch ($eventID) {
            case 'NOTIFY_ORDER_AFTER_SEND_ORDER_EMAIL':
                $this->handleOrderEmail($class, $paramsArray);
                break;
            case 'NOTIFY_CART_ADD_CART_END':
                $this->handleCartAdd($class, $paramsArray);
                break;
        }
    }

    private function handleOrderEmail(&$class, $paramsArray) {
        // Custom logic after order email is sent
        // $class is the order object that fired the notification
        global $db;
        $order_id = $paramsArray;
        // ... process order data
    }

    private function handleCartAdd(&$class, $paramsArray) {
        // Custom logic after product added to cart
    }
}
```

### Method Naming Convention 2: Named Methods (Preferred)

Zen Cart also checks for a method named after the event with a specific naming pattern. Convert the `NOTIFY_` prefix and event name to camelCase prefixed with `update`:

For `NOTIFY_ORDER_AFTER_SEND_ORDER_EMAIL`, the named method is `updateNotifyOrderAfterSendOrderEmail()`:

```php
<?php
class MyPluginObserver extends base {
    
    function __construct() {
        $this->attach($this, array(
            'NOTIFY_ORDER_AFTER_SEND_ORDER_EMAIL',
            'NOTIFY_CART_ADD_CART_END'
        ));
    }

    function updateNotifyOrderAfterSendOrderEmail(&$class, $eventID, $order_id) {
        // Handle order email notification
        // $class is the order object
        // $order_id is passed as the first parameter from notify()
    }

    function updateNotifyCartAddCartEnd(&$class, $eventID, $paramsArray) {
        // Handle cart addition
    }
}
```

The named method approach is preferred because it eliminates the switch/case boilerplate and makes the observer's purpose immediately clear from the method names.

### Alternative Naming: Simplified Form

Zen Cart 1.5.7+ also supports a simplified naming convention where the method name drops the `Notify` portion. For `NOTIFY_ORDER_AFTER_SEND_ORDER_EMAIL`, the method can be named `updateOrderAfterSendOrderEmail()`. The system checks for all three naming forms in order: simplified, full camelCase, and generic `update()`.

## Registering Observers in the Auto-Loader

Observer classes do not self-instantiate. They must be loaded and instantiated through the auto-loader system. Create an auto-loader configuration file:

### Storefront Observer Registration

```php
<?php
// includes/auto_loaders/config.my_plugin_observer.php

// Load the observer class file
$autoLoadConfig[190][] = array(
    'autoType' => 'class',
    'loadFile' => 'observers/class.my_plugin_observer.php'
);

// Instantiate the observer
$autoLoadConfig[190][] = array(
    'autoType' => 'classInstantiate',
    'className' => 'MyPluginObserver',
    'objectName' => 'myPluginObserver'
);
```

### Admin Observer Registration

```php
<?php
// admin/includes/auto_loaders/config.my_plugin_admin_observer.php

$autoLoadConfig[190][] = array(
    'autoType' => 'class',
    'loadFile' => 'observers/class.my_plugin_admin_observer.php'
);

$autoLoadConfig[190][] = array(
    'autoType' => 'classInstantiate',
    'className' => 'MyPluginAdminObserver',
    'objectName' => 'myPluginAdminObserver'
);
```

### Load Point Selection

Choose the auto-loader point number based on dependencies:

- **Point 160-179** -- Safe for most observers. All core classes, database, session, and configuration are available.
- **Point 180-199** -- Late loading. Use when the observer depends on template initialization or other late-loading components.
- **Point 200+** -- Very late loading. Rarely needed.

Avoid points below 160 unless the observer needs to hook into early initialization events. Loading too early causes errors if the observer accesses services that have not initialized yet.

## Event Catalog

Zen Cart fires notifications throughout the application lifecycle. Below is a catalog of the most commonly used events, organized by subsystem.

### Order Processing Events

| Event Name | Fired From | Parameters | Purpose |
|---|---|---|---|
| `NOTIFY_ORDER_AFTER_SEND_ORDER_EMAIL` | order class | order_id | After order confirmation email is sent |
| `NOTIFY_ORDER_DURING_CREATE_ADDED_ORDER_HEADER` | order class | order_id, &$sql_data_array | After order header record is inserted |
| `NOTIFY_ORDER_DURING_CREATE_ADDED_PRODUCT_LINE_ITEM` | order class | order_id, line_item_index | After each product line item is inserted |
| `NOTIFY_ORDER_DURING_CREATE_ADDED_ORDER_TOTAL` | order class | order_total_data | After each order total line is inserted |
| `NOTIFY_ORDER_PROCESSING_STOCK_DECREMENT_BEGIN` | order class | product_data | Before stock is decremented for a product |
| `NOTIFY_ORDER_PROCESSING_STOCK_DECREMENT_END` | order class | product_data | After stock decrement completes |
| `NOTIFY_ORDER_AFTER_ORDER_CREATE_ADD_PRODUCTS` | order class | order_id | After all products are added to the order |
| `NOTIFY_ORDER_INVOICE` | order class | order_id | When order invoice is generated |

### Checkout Events

| Event Name | Fired From | Parameters | Purpose |
|---|---|---|---|
| `NOTIFY_CHECKOUT_PROCESS_BEFORE_CART` | checkout_process | none | Before cart processing in checkout |
| `NOTIFY_CHECKOUT_PROCESS_AFTER_PAYMENT_MODULES_BEFOREPROCESS` | checkout_process | &$order_id | After payment module's before_process(), before order creation |
| `NOTIFY_CHECKOUT_PROCESS_AFTER_ORDER_CREATE_ADD_PRODUCTS` | checkout_process | order_id | After order and products are created |
| `NOTIFY_CHECKOUT_PROCESS_AFTER_PAYMENT_MODULES_AFTER_ORDER_CREATE` | checkout_process | order_id | After payment module's after_order_create() |
| `NOTIFY_CHECKOUT_PROCESS_AFTER_SEND_ORDER_EMAIL` | checkout_process | order_id | After confirmation email is dispatched |
| `NOTIFY_CHECKOUT_SLAMMING_ALERT` | checkout_process | ip_address, session_data | When checkout slamming (rapid repeated attempts) is detected |
| `NOTIFY_CHECKOUT_PROCESS_HANDLE_AFFILIATES` | checkout_process | order_id | Hook for affiliate tracking integration |

### Cart Events

| Event Name | Fired From | Parameters | Purpose |
|---|---|---|---|
| `NOTIFY_CART_ADD_CART_END` | shopping_cart | products_id | After a product is added to the cart |
| `NOTIFY_CART_REMOVE_CART_END` | shopping_cart | products_id | After a product is removed from the cart |
| `NOTIFY_CART_UPDATE_QUANTITY_END` | shopping_cart | products_id, quantity | After cart quantity is updated |
| `NOTIFY_CART_CALCULATE_CONTENT_TAX` | shopping_cart | &$tax_data | During cart tax calculation (modifiable) |
| `NOTIFY_CART_RESTORE_CONTENTS_END` | shopping_cart | none | After saved cart is restored from database |

### Customer Events

| Event Name | Fired From | Parameters | Purpose |
|---|---|---|---|
| `NOTIFY_LOGIN_SUCCESS` | login page | customer_id | After successful customer login |
| `NOTIFY_LOGIN_FAILURE` | login page | login_email | After failed login attempt |
| `NOTIFY_CREATE_ACCOUNT_SUCCESS` | create_account | customer_id | After new customer account creation |
| `NOTIFY_ADDRESS_BOOK_PROCESS_CONFIRMED` | address_book | address_id | After address book entry is saved |

### Product/Catalog Events

| Event Name | Fired From | Parameters | Purpose |
|---|---|---|---|
| `NOTIFY_PRODUCT_INFO_PRODUCT_DISPLAY` | product_info | product_id | When product detail page renders |
| `NOTIFY_PRODUCT_LISTING_RESULTS` | product_listing | &$listing_data | When product listing results are prepared (modifiable) |
| `NOTIFY_SEARCH_RESULTS_DISPLAY` | advanced_search_result | &$search_results | When search results are displayed |

### Admin Events

| Event Name | Fired From | Parameters | Purpose |
|---|---|---|---|
| `NOTIFY_ADMIN_ORDERS_MENU_BUTTONS` | orders page | order_id, &$extra_buttons | Add buttons to admin order detail page |
| `NOTIFY_ADMIN_ORDERS_MENU_BUTTONS_END` | orders page | order_id, &$extra_buttons | Final hook for admin order buttons |
| `NOTIFY_ADMIN_ORDERS_EDIT_BEGIN` | orders page | order_id | When admin order edit page loads |
| `NOTIFY_ADMIN_ORDERS_UPDATE_ORDER_START` | orders page | order_id | Before admin order update is processed |
| `NOTIFY_ADMIN_PRODUCT_COLLECT_INFO_EXTRA` | product edit | product_id, &$extra_data | Add fields to admin product edit form |

### Email Events

| Event Name | Fired From | Parameters | Purpose |
|---|---|---|---|
| `NOTIFY_EMAIL_BEFORE_SEND` | zen_mail | &$email_data | Before email is dispatched (modifiable) |
| `NOTIFY_EMAIL_AFTER_SEND` | zen_mail | email_data | After email is sent |
| `NOTIFY_EMAIL_ADDRESS_VALIDATION` | email functions | &$email, &$valid | Validate email address (modifiable result) |

## Creating Custom Notifications

Plugins can define and fire custom notifications, allowing other plugins to extend the plugin's functionality through the same observer mechanism.

### Defining Custom Notifications

Fire notifications from any class that extends `base`:

```php
class MyPluginProcessor extends base {

    function processData($data) {
        // Fire a "before" notification allowing observers to modify input
        $this->notify('NOTIFY_MY_PLUGIN_BEFORE_PROCESS', array(), $data);

        // Core processing logic
        $result = $this->doProcessing($data);

        // Fire an "after" notification with the result
        $this->notify('NOTIFY_MY_PLUGIN_AFTER_PROCESS', $result);

        return $result;
    }
}
```

### Naming Conventions for Custom Notifications

Follow the core naming pattern:

- Prefix all custom notifications with `NOTIFY_`.
- Use the plugin name or module name after the prefix: `NOTIFY_MY_PLUGIN_`.
- Add a descriptive action suffix: `BEFORE_PROCESS`, `AFTER_SAVE`, `VALIDATION_COMPLETE`.
- Use `BEFORE_` / `AFTER_` prefixes to indicate timing relative to the action.
- Pass modifiable data by reference when observers should be able to alter behavior.

### Notification Best Practices

- Fire notifications at every meaningful decision point, not just before/after the main action. Allow observers to modify intermediate results.
- Document all custom notifications in the plugin's README -- list the event name, when it fires, and what parameters are available.
- Avoid firing notifications inside tight loops. Batch data and fire once if possible.
- Use descriptive parameter names in the `notify()` call. Even though PHP does not enforce parameter names in `notify()`, observers rely on positional parameters matching the documentation.

## Modifying Core Behavior Through Observers

Observers can modify core behavior by changing reference parameters passed through `notify()`. This is the primary mechanism for altering order processing, pricing calculations, and template output without modifying core files.

### Example: Modifying Order Data

```php
class OrderModifierObserver extends base {

    function __construct() {
        $this->attach($this, array(
            'NOTIFY_ORDER_DURING_CREATE_ADDED_ORDER_HEADER'
        ));
    }

    function updateNotifyOrderDuringCreateAddedOrderHeader(
        &$class, $eventID, $order_id, &$sql_data_array
    ) {
        // Add custom data to the order record
        global $db;
        $db->Execute("INSERT INTO " . TABLE_ORDERS_STATUS_HISTORY . "
                      (orders_id, orders_status_id, date_added, comments)
                      VALUES (" . (int)$order_id . ", 1, now(), 
                      'Custom processing note from MyPlugin')");
    }
}
```

### Example: Modifying Cart Tax Calculation

```php
class TaxModifierObserver extends base {

    function __construct() {
        $this->attach($this, array(
            'NOTIFY_CART_CALCULATE_CONTENT_TAX'
        ));
    }

    function updateNotifyCartCalculateContentTax(&$class, $eventID, &$tax_data) {
        // Apply custom tax logic
        if ($this->qualifiesForExemption()) {
            $tax_data['tax_rate'] = 0;
        }
    }

    private function qualifiesForExemption() {
        // Check exemption criteria
        return false;
    }
}
```

## Debugging Observer/Notifier Issues

### Common Problems

- **Observer not firing** -- Verify the auto-loader file is named correctly (`config.*.php`), the load point is appropriate, and the class name matches exactly between the auto-loader and the class file.
- **Method not called** -- Check the method naming convention. The camelCase conversion must match exactly. Enable PHP error logging to catch case-sensitivity issues.
- **Parameters not modifiable** -- Only parameters at positions 2-9 in `notify()` are passed by reference. The first data parameter (position 1) is passed by value and cannot be modified by observers.
- **Multiple observers conflicting** -- Observers execute in attachment order. If two observers modify the same reference parameter, the last one wins. Coordinate through shared configuration or priority conventions.

### Debugging Technique

Add temporary logging to verify observer execution:

```php
function updateNotifyOrderAfterSendOrderEmail(&$class, $eventID, $order_id) {
    error_log("MyPluginObserver: NOTIFY_ORDER_AFTER_SEND_ORDER_EMAIL fired, order_id=$order_id");
    // ... actual logic
}
```

Check `logs/myDEBUG-*.log` files for output. Enable `SHOW_NOTICES` in admin configuration for additional diagnostic information.
