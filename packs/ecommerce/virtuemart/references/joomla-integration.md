# VirtueMart Joomla Integration

## Joomla Component/Plugin Architecture

VirtueMart runs as a Joomla component (`com_virtuemart`), which is Joomla's primary extension type for full-page applications. Components own the main content area of the page and implement MVC patterns with controllers, models, and views. VirtueMart registers its own MVC stack under `components/com_virtuemart/` (frontend) and `administrator/components/com_virtuemart/` (backend).

### Joomla Extension Types

Joomla supports five extension types, and VirtueMart interacts with all of them:

- **Components** -- Full applications with their own MVC. VirtueMart itself is a component. Third-party components can interact with VirtueMart's API.
- **Plugins** -- Event-driven extensions organized into groups. VirtueMart uses custom plugin groups (`vmpayment`, `vmshipment`, `vmcustom`, `vmshopper`) for e-commerce extensions.
- **Modules** -- Small content blocks displayed in template positions (sidebar, header, footer). Modules can display VirtueMart data (product lists, cart summary, category menu).
- **Templates** -- Page layouts and visual themes. Joomla templates can include VirtueMart-specific overrides for storefront views.
- **Libraries** -- Shared code packages. VirtueMart installs its own library for helper functions and base classes.

### Joomla Plugin Lifecycle

Every Joomla plugin follows a standard lifecycle:

1. **Discovery/Installation** -- Joomla reads the XML manifest and registers the plugin in `#__extensions`.
2. **Enabling** -- An administrator enables the plugin in Extensions > Plugins. Disabled plugins are never loaded.
3. **Loading** -- When Joomla dispatches events, it loads all enabled plugins in the relevant group, ordered by the `ordering` field.
4. **Event Dispatch** -- Joomla's event dispatcher calls the trigger method on each loaded plugin. Plugins return results that the calling code collects.
5. **Uninstallation** -- Joomla runs the plugin's uninstall script, removes files, and deletes the `#__extensions` record.

### Event Dispatching

Joomla dispatches events through `JEventDispatcher` (Joomla 3) or `Joomla\Event\DispatcherInterface` (Joomla 4+). VirtueMart uses Joomla's dispatcher to fire its plugin triggers:

```php
// VirtueMart core fires plugin events like this:
JPluginHelper::importPlugin('vmpayment');
$dispatcher = JEventDispatcher::getInstance();
$results = $dispatcher->trigger('plgVmConfirmedOrder', array($cart, $order));
```

In Joomla 4+, the event system uses named event classes, but VirtueMart maintains backward compatibility by supporting both dispatching styles.

## VirtueMart as a Joomla Component

### Frontend MVC Structure

```
components/com_virtuemart/
  virtuemart.php                  # Entry point
  controller.php                  # Main controller
  controllers/
    cart.php                      # Cart controller
    orders.php                    # Order history controller
    productdetails.php            # Product detail controller
  models/
    cart.php                      # Cart model
    orders.php                    # Orders model
    product.php                   # Product model
    category.php                  # Category model
    paymentmethod.php             # Payment method model
    shipmentmethod.php            # Shipment method model
  views/
    productdetails/
      tmpl/
        default.php               # Product detail template
    cart/
      tmpl/
        default.php               # Cart template
    orders/
      tmpl/
        list.php                  # Order list template
        details.php               # Order detail template
    category/
      tmpl/
        default.php               # Category listing template
  helpers/
    vmcontroller.php              # Base controller helper
    vmpsplugin.php                # Payment/Shipment plugin base
```

### Backend Admin Structure

```
administrator/components/com_virtuemart/
  virtuemart.php                  # Admin entry point
  controllers/
    product.php                   # Product management controller
    orders.php                    # Order management controller
    paymentmethod.php             # Payment method controller
    shipmentmethod.php            # Shipment method controller
    config.php                    # Configuration controller
  models/
    product.php                   # Product admin model
    orders.php                    # Orders admin model
  views/
    product/
      tmpl/
        default.php               # Product list view
        product_edit.php          # Product editor
    orders/
      tmpl/
        orders.php                # Order list
        order.php                 # Order detail view
  tables/
    products.php                  # Product table class
    orders.php                    # Order table class
```

### URL Routing

VirtueMart uses Joomla's SEF (Search Engine Friendly) URL routing. URLs map to component views:

- `index.php?option=com_virtuemart&view=productdetails&virtuemart_product_id=123` -- Product detail page.
- `index.php?option=com_virtuemart&view=cart` -- Shopping cart.
- `index.php?option=com_virtuemart&view=category&virtuemart_category_id=5` -- Category listing.
- `index.php?option=com_virtuemart&view=orders` -- Customer order history.
- `index.php?option=com_virtuemart&view=pluginresponse&task=pluginresponsereceived` -- Payment plugin response handler.
- `index.php?option=com_virtuemart&view=pluginresponse&task=pluginnotification` -- Payment plugin IPN/notification handler.

VirtueMart registers a Joomla router plugin (`plg_system_vmrouter`) for SEF URL generation and parsing.

## Overriding VirtueMart Views and Templates

### Joomla Template Overrides

Joomla's template override system allows replacing any component view template without modifying core files. VirtueMart views can be overridden by placing files in the active Joomla template's `html` directory:

```
templates/my_joomla_template/
  html/
    com_virtuemart/
      productdetails/
        default.php               # Overrides product detail view
      cart/
        default.php               # Overrides cart view
      category/
        default.php               # Overrides category listing
      sublayouts/
        prices.php                # Overrides price display sublayout
        addtocart.php             # Overrides add-to-cart button
        customfields.php          # Overrides custom field display
```

### Override Resolution Order

When VirtueMart renders a view, it checks these locations in order:

1. Active Joomla template override: `templates/<template>/html/com_virtuemart/<view>/`
2. VirtueMart template override: `components/com_virtuemart/views/<view>/tmpl/` with the active VirtueMart template configured in VirtueMart > Configuration > Templates.
3. Default template: `components/com_virtuemart/views/<view>/tmpl/default.php`

### Sublayout Overrides

VirtueMart uses sublayouts for reusable template fragments (price display, add-to-cart buttons, custom fields, product images). Override sublayouts by placing files in:

```
templates/my_joomla_template/html/com_virtuemart/sublayouts/
  prices.php
  addtocart.php
  stockhandle.php
  customfields.php
  images.php
```

Sublayouts are called from view templates using `shopFunctionsF::renderVmSubLayout()`:

```php
// In a view template
echo shopFunctionsF::renderVmSubLayout('prices', array(
    'product' => $product,
    'currency' => $currency
));
```

### Creating Custom Sublayouts

Plugins and modules can define custom sublayouts:

```php
// Render a custom sublayout from a plugin
echo shopFunctionsF::renderVmSubLayout('my_custom_layout', array(
    'data' => $my_data,
    'config' => $this->params
));
```

Place the sublayout file in the VirtueMart sublayouts directory or in the Joomla template override directory.

## Creating Joomla Modules for VirtueMart Data

Joomla modules display content blocks in template positions. Creating custom modules that pull VirtueMart data is a common integration pattern for displaying product carousels, featured items, category navigation, or mini-carts in sidebars and other page positions.

### Module Structure

```
modules/mod_vm_featured/
  mod_vm_featured.php             # Module entry point
  mod_vm_featured.xml             # Module manifest
  tmpl/
    default.php                   # Module template
  helper.php                      # Data helper class
  language/
    en-GB/
      en-GB.mod_vm_featured.ini
      en-GB.mod_vm_featured.sys.ini
```

### Accessing VirtueMart Data from a Module

```php
<?php
// modules/mod_vm_featured/helper.php
defined('_JEXEC') or die;

// Load VirtueMart framework
if (!class_exists('VmConfig')) {
    require(JPATH_ROOT . '/administrator/components/com_virtuemart/helpers/config.php');
}
VmConfig::loadConfig();

class ModVmFeaturedHelper
{
    public static function getProducts($params)
    {
        $productModel = VmModel::getModel('product');
        $productModel->_noLimit = true;

        // Get featured products
        $products = $productModel->getProductListing(
            'featured',           // type
            $params->get('limit', 6),  // limit
            true,                 // show prices
            true,                 // only published
            false                 // group by category
        );

        // Load full product data including images and prices
        $productModel->addImages($products);
        
        // Load currency for price formatting
        if (!class_exists('CurrencyDisplay')) {
            require(VMPATH_ADMIN . '/helpers/currencydisplay.php');
        }
        $currency = CurrencyDisplay::getInstance();

        foreach ($products as &$product) {
            $product->formatted_price = $currency->createPriceDiv(
                'salesPrice', '', $product->prices
            );
        }

        return $products;
    }
}
```

### Module Entry Point

```php
<?php
// modules/mod_vm_featured/mod_vm_featured.php
defined('_JEXEC') or die;

require_once __DIR__ . '/helper.php';

$products = ModVmFeaturedHelper::getProducts($params);

require JModuleHelper::getLayoutPath('mod_vm_featured', $params->get('layout', 'default'));
```

### Module Template

```php
<?php
// modules/mod_vm_featured/tmpl/default.php
defined('_JEXEC') or die;
?>
<div class="vm-featured-products">
    <?php foreach ($products as $product) : ?>
        <div class="vm-product-card">
            <?php if (!empty($product->images[0])) : ?>
                <a href="<?php echo $product->link; ?>">
                    <?php echo $product->images[0]->displayMediaThumb('class="vm-product-image"', false); ?>
                </a>
            <?php endif; ?>
            <h3><a href="<?php echo $product->link; ?>"><?php echo $product->product_name; ?></a></h3>
            <div class="vm-price"><?php echo $product->formatted_price; ?></div>
        </div>
    <?php endforeach; ?>
</div>
```

## Joomla ACL Integration

VirtueMart integrates with Joomla's Access Control List (ACL) system for permission management. Understanding ACL integration is important for plugins that add admin functionality or restrict storefront features.

### Joomla ACL Basics

Joomla ACL uses three concepts:

- **Actions** -- Operations that can be allowed or denied (e.g., `core.admin`, `core.manage`, `core.create`, `core.delete`).
- **Assets** -- Resources that actions apply to (components, categories, individual items).
- **Access Levels** -- Groups of user groups that define view access (Public, Registered, Special, etc.).

### VirtueMart ACL

VirtueMart defines its own ACL actions beyond Joomla's defaults:

```php
// Check VirtueMart admin access
if (!VmConfig::get('vm_category_edit_access', true)) {
    JFactory::getApplication()->enqueueMessage('Access denied', 'error');
    return;
}

// Check if user is a VirtueMart admin
$user = JFactory::getUser();
if ($user->authorise('core.admin', 'com_virtuemart')) {
    // Full VirtueMart admin access
}

// Check specific VirtueMart permission
if ($user->authorise('vm.manage', 'com_virtuemart')) {
    // Can manage VirtueMart
}
```

### Shopper Groups

VirtueMart extends Joomla's user groups with its own shopper group system. Shopper groups control pricing tiers, available payment/shipment methods, and product visibility:

```php
// Get current user's shopper groups
$userModel = VmModel::getModel('user');
$shoppergroups = $userModel->getShopperGroups($user_id);

// Check if payment method is available for user's shopper group
$method = $this->getVmPluginMethod($method_id);
if (!empty($method->virtuemart_shoppergroup_ids)) {
    $allowed = array_intersect($shoppergroups, $method->virtuemart_shoppergroup_ids);
    if (empty($allowed)) return false;
}
```

## Database Access

### JDatabase (Joomla 3) / DatabaseDriver (Joomla 4+)

Access the Joomla database layer from VirtueMart plugins:

```php
// Get database object
$db = JFactory::getDbo(); // Joomla 3
// $db = Factory::getContainer()->get(DatabaseInterface::class); // Joomla 4+

// Query builder
$query = $db->getQuery(true);
$query->select('*')
      ->from($db->quoteName('#__virtuemart_orders'))
      ->where($db->quoteName('order_number') . ' = ' . $db->quote($order_number))
      ->where($db->quoteName('virtuemart_paymentmethod_id') . ' = ' . (int) $method_id);

$db->setQuery($query);
$result = $db->loadObject();
```

### VirtueMart Table Classes

VirtueMart extends Joomla's `JTable` with its own table classes for data persistence:

```php
// Load a VirtueMart table class
$orderTable = VmTable::getInstance('orders', 'Table');
$orderTable->load($order_id);

// Access table data
$order_number = $orderTable->order_number;
$order_status = $orderTable->order_status;

// Update via table
$orderTable->order_status = 'C';
$orderTable->store();
```

### Best Practices for Database Access

- Use `$db->quote()` for string values and `(int)` casting for integers -- never concatenate raw user input.
- Use `$db->quoteName()` for column and table names to handle reserved word conflicts.
- Use VirtueMart models (`VmModel::getModel()`) for complex data operations. Direct database queries bypass VirtueMart's business logic, multi-vendor filtering, and access control.
- Use the `#__` prefix for all table names. Joomla replaces `#__` with the configured table prefix at query time.
- Always use the query builder (`$db->getQuery(true)`) rather than raw SQL strings for portability and readability.

## Joomla Events for VirtueMart

Beyond VirtueMart's own plugin triggers, standard Joomla system events can interact with VirtueMart operations.

### System Plugin Events

System plugins (plugin group `system`) fire on every page request. Use system plugins to modify VirtueMart behavior globally:

| Event | Purpose for VirtueMart |
|---|---|
| `onAfterInitialise` | Load VirtueMart configuration early in the request |
| `onAfterRoute` | Modify VirtueMart routing or redirect based on conditions |
| `onBeforeRender` | Inject CSS/JS for VirtueMart pages |
| `onAfterRender` | Modify rendered HTML output (post-processing) |

### Content Plugin Events

Content plugins can modify VirtueMart's output when VirtueMart triggers content preparation:

| Event | Purpose for VirtueMart |
|---|---|
| `onContentPrepare` | Process shortcodes or modify product descriptions |
| `onContentBeforeDisplay` | Add content before product display |
| `onContentAfterDisplay` | Add content after product display |

### User Plugin Events

User plugins interact with VirtueMart's customer management:

| Event | Purpose for VirtueMart |
|---|---|
| `onUserAfterSave` | Sync user data to VirtueMart shopper profile |
| `onUserAfterDelete` | Clean up VirtueMart shopper data |
| `onUserLogin` | Load VirtueMart cart from session or database |
| `onUserLogout` | Save VirtueMart cart state |

### Example: System Plugin for VirtueMart

```php
<?php
defined('_JEXEC') or die;

use Joomla\CMS\Plugin\CMSPlugin;

class PlgSystemMyVmPlugin extends CMSPlugin
{
    public function onAfterRoute()
    {
        $app = JFactory::getApplication();
        
        // Only act on VirtueMart frontend pages
        if ($app->isClient('site') 
            && $app->input->get('option') === 'com_virtuemart') 
        {
            // Load custom CSS for all VirtueMart pages
            $doc = JFactory::getDocument();
            $doc->addStyleSheet('/media/plg_system_myvm/css/custom.css');

            // Modify behavior based on view
            $view = $app->input->get('view');
            if ($view === 'cart') {
                // Custom cart page logic
            }
        }
    }
}
```

## Multi-Language Support

VirtueMart integrates with Joomla's multi-language system. Product data, category names, and custom field labels support multiple languages through VirtueMart's own localization tables (e.g., `#__virtuemart_products_en_gb`, `#__virtuemart_products_de_de`).

### Language Handling in Plugins

```php
// Load plugin language file
$this->loadLanguage('plg_vmpayment_my_payment', JPATH_ADMINISTRATOR);

// Use Joomla's translation function
$label = JText::_('PLG_VMPAYMENT_MY_PAYMENT_LABEL');

// VirtueMart's translation helper (alias)
$label = vmText::_('PLG_VMPAYMENT_MY_PAYMENT_LABEL');

// Sprintf-style translation
$message = vmText::sprintf('PLG_VMPAYMENT_MY_PAYMENT_ORDER_CONFIRMED', $order_number);
```

### Language File Format

VirtueMart plugins use Joomla's INI language file format. Provide both a regular language file and a `.sys.ini` file (used during installation and in the Plugin Manager listing):

```ini
; en-GB.plg_vmpayment_my_payment.ini
PLG_VMPAYMENT_MY_PAYMENT="My Payment"
PLG_VMPAYMENT_MY_PAYMENT_LABEL="Pay with My Payment"
PLG_VMPAYMENT_MY_PAYMENT_ORDER_CONFIRMED="Order %s confirmed."

; en-GB.plg_vmpayment_my_payment.sys.ini
PLG_VMPAYMENT_MY_PAYMENT="My Payment"
PLG_VMPAYMENT_MY_PAYMENT_DESC="Accept payments via My Payment service."
```
