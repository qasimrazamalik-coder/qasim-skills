# OpenCart MVC Architecture

## Routing and Request Lifecycle

Every OpenCart request begins with `index.php`, which bootstraps the framework, initializes the registry (a dependency injection container), and resolves the `route` query parameter to a controller file. The route format is `path/controller/method`, where:

- `path/controller` maps to a file in the `controller/` directory tree.
- `method` is the method name on the controller class (defaults to `index()` if omitted).

Example: `route=extension/payment/stripe/confirm` maps to `controller/extension/payment/stripe.php`, class method `confirm()`.

OpenCart resolves routes in this order:

1. Check the modification cache (`system/storage/modification/`) for a modified version of the controller file.
2. Fall back to the original file if no modification exists.
3. Instantiate the controller class and call the specified method.
4. The method sets `$this->response->setOutput()` with rendered content or JSON.

### Pre-Action and Post-Action

OpenCart supports pre-actions that execute before the routed controller. The `pre.action` events fire for authentication checks, maintenance mode enforcement, and SEO URL resolution. In OC4, these are registered as middleware-like handlers through the startup controllers.

### Error Routing

If the requested route does not resolve to a valid controller, OpenCart falls back to `error/not_found`. Override this controller in extensions to provide custom 404 pages.

## Admin vs Catalog Separation

OpenCart maintains a strict separation between the admin (back-office) and catalog (storefront) applications. They share the same database but have independent directory trees, configuration files, routing, and session handling.

### Catalog Side (`/catalog/`)

```
catalog/
  controller/
    common/         # Header, footer, menu, home page
    product/        # Product pages, category, search
    checkout/       # Cart, checkout, payment, shipping
    account/        # Customer account management
    extension/      # Extension controllers
      module/       # Module extension controllers
      payment/      # Payment extension controllers (frontend)
      shipping/     # Shipping extension controllers
  model/
    catalog/        # Product, category, information queries
    checkout/       # Order, cart, coupon queries
    account/        # Customer, address, wishlist queries
    extension/      # Extension models
  view/
    template/       # Twig templates (OC4) or .tpl files (OC3)
      default/      # Default theme
        extension/  # Extension templates
    javascript/     # Frontend JS assets
    stylesheet/     # Frontend CSS assets
  language/
    en-gb/          # English language files
      extension/    # Extension language strings
```

### Admin Side (`/admin/`)

```
admin/
  controller/
    common/         # Dashboard, login, header, footer
    catalog/        # Product, category, attribute management
    sale/           # Order, return, voucher management
    extension/      # Extension admin controllers
      module/       # Module settings pages
      payment/      # Payment extension settings
  model/
    catalog/        # Product CRUD operations
    sale/           # Order management queries
    setting/        # Settings, extensions, events, modifications
    extension/      # Extension models
  view/
    template/       # Admin templates
      extension/    # Extension admin templates
  language/
    en-gb/          # Admin language files
      extension/    # Extension admin language strings
```

### Key Differences Between Admin and Catalog

- Admin routes require authentication. The `user/login` pre-action checks session tokens and user group permissions before every admin controller executes.
- Admin controllers access `$this->user` for the logged-in admin user. Catalog controllers access `$this->customer` for the logged-in customer.
- Admin templates use a different base layout (Bootstrap-based admin theme) than catalog templates (storefront theme).
- Permission checks in admin use User Groups. Each user group has explicit allow/deny lists for `access` (can view the page) and `modify` (can save changes).

## Controller Structure

### OC3 Controller (No Namespace)

```php
class ControllerExtensionPaymentMyGateway extends Controller {
    public function index() {
        $this->load->language('extension/payment/mygateway');
        $this->load->model('extension/payment/mygateway');

        $data['heading_title'] = $this->language->get('heading_title');
        $data['action'] = $this->url->link('extension/payment/mygateway/confirm');

        $this->response->setOutput(
            $this->load->view('extension/payment/mygateway', $data)
        );
    }

    public function confirm() {
        $json = [];
        // Process payment...
        $this->response->addHeader('Content-Type: application/json');
        $this->response->setOutput(json_encode($json));
    }
}
```

### OC4 Controller (Namespaced)

```php
namespace Opencart\Catalog\Controller\Extension\MyExtensionName\Payment;

class MyGateway extends \Opencart\System\Engine\Controller {
    public function index(): string {
        $this->load->language('extension/myextensionname/payment/mygateway');
        $this->load->model('extension/myextensionname/payment/mygateway');

        $data['heading_title'] = $this->language->get('heading_title');
        $data['action'] = $this->url->link(
            'extension/myextensionname/payment/mygateway.confirm'
        );

        return $this->load->view(
            'extension/myextensionname/payment/mygateway', $data
        );
    }

    public function confirm(): void {
        $json = [];
        // Process payment...
        $this->response->addHeader('Content-Type: application/json');
        $this->response->setOutput(json_encode($json));
    }
}
```

### Key OC3 to OC4 Migration Differences

- **Namespaces**: OC4 uses PSR-4 namespaces. Class names are short (`MyGateway`) instead of the concatenated `ControllerExtensionPaymentMyGateway`.
- **Return types**: OC4 controllers return `string` for rendered output instead of calling `$this->response->setOutput()` in view-rendering methods.
- **Route format**: OC4 uses dots for method separation (`payment/mygateway.confirm`) instead of slashes (`payment/mygateway/confirm`).
- **Extension directory**: OC4 extensions live under `extension/{extension_code}/` rather than directly in the main directory tree. This isolates extension files from core code.
- **Template engine**: OC4 uses Twig exclusively. OC3 used `.tpl` PHP template files.

## Model Structure

Models encapsulate all database interactions. Each model class extends `\Opencart\System\Engine\Model` (OC4) or `Model` (OC3).

### Database Access

OpenCart provides a database abstraction through `$this->db`:

```php
// SELECT query
$query = $this->db->query("
    SELECT * FROM `" . DB_PREFIX . "product`
    WHERE product_id = '" . (int)$product_id . "'
");
$product = $query->row;      // Single row as associative array
$products = $query->rows;    // All rows as array of associative arrays
$count = $query->num_rows;   // Row count

// INSERT
$this->db->query("
    INSERT INTO `" . DB_PREFIX . "my_table`
    SET `name` = '" . $this->db->escape($name) . "',
        `value` = '" . (int)$value . "'
");
$insert_id = $this->db->getLastId();

// UPDATE
$this->db->query("
    UPDATE `" . DB_PREFIX . "my_table`
    SET `name` = '" . $this->db->escape($name) . "'
    WHERE `id` = '" . (int)$id . "'
");

// DELETE
$this->db->query("
    DELETE FROM `" . DB_PREFIX . "my_table`
    WHERE `id` = '" . (int)$id . "'
");
```

### Important Database Conventions

- Always use `DB_PREFIX` (typically `oc_`) before table names.
- Cast integer parameters with `(int)` -- do not rely on `$this->db->escape()` for integers.
- Escape string parameters with `$this->db->escape()` to prevent SQL injection.
- OpenCart does not use an ORM or query builder. All SQL is written manually.
- Use transactions for multi-table operations: `$this->db->query("START TRANSACTION")`, `$this->db->query("COMMIT")`, `$this->db->query("ROLLBACK")`.

### Model Loading

Load models explicitly before use:

```php
// In a controller:
$this->load->model('catalog/product');
$product = $this->model_catalog_product->getProduct($product_id);

// OC4 with namespaced extensions:
$this->load->model('extension/myextensionname/payment/mygateway');
$result = $this->model_extension_myextensionname_payment_mygateway->getOrder($order_id);
```

The model variable name is derived from the model path by replacing slashes with underscores and prepending `model_`.

## View Layer

### Twig Templates (OC4)

OC4 uses Twig as its exclusive template engine. Templates use `.twig` extension and support Twig's full feature set:

```twig
{% extends 'default/template/common/layout.twig' %}

{% block content %}
<div class="container">
  <h1>{{ heading_title }}</h1>

  {% for product in products %}
    <div class="product-card">
      <img src="{{ product.thumb }}" alt="{{ product.name }}">
      <h3>{{ product.name }}</h3>
      <span class="price">{{ product.price }}</span>
      {% if product.special %}
        <span class="special">{{ product.special }}</span>
      {% endif %}
    </div>
  {% endfor %}
</div>
{% endblock %}
```

### PHP Templates (OC3 .tpl)

OC3 used PHP-based `.tpl` files:

```php
<?php echo $header; ?>
<div class="container">
  <h1><?php echo $heading_title; ?></h1>
  <?php foreach ($products as $product) { ?>
    <div class="product-card">
      <img src="<?php echo $product['thumb']; ?>">
      <h3><?php echo $product['name']; ?></h3>
    </div>
  <?php } ?>
</div>
<?php echo $footer; ?>
```

### Template Resolution

When a controller calls `$this->load->view('extension/module/mymodule', $data)`, OpenCart resolves the template file in this order:

1. Active theme directory: `view/template/extension/module/mymodule.twig`.
2. Default theme directory: `view/theme/default/template/extension/module/mymodule.twig`.
3. Modification cache: checks for OCMOD-modified template files.

This allows themes to override any extension template by placing a file at the matching path within the theme directory.

## Language Files

Language files provide key-value pairs for all user-facing text. Each supported locale has its own directory.

### Language File Format

```php
// language/en-gb/extension/module/mymodule.php

// Heading
$_['heading_title']    = 'My Module';

// Text
$_['text_success']     = 'Module settings saved.';
$_['text_edit']        = 'Edit My Module';
$_['text_enabled']     = 'Enabled';
$_['text_disabled']    = 'Disabled';

// Entry (form labels)
$_['entry_status']     = 'Status';
$_['entry_sort_order'] = 'Sort Order';

// Error
$_['error_permission'] = 'You do not have permission to modify this module.';
```

### Language Loading

```php
// In controller:
$this->load->language('extension/module/mymodule');
$data['heading_title'] = $this->language->get('heading_title');

// In Twig template, all loaded language keys are available as variables:
{{ heading_title }}
{{ text_success }}
```

### Naming Conventions for Language Keys

- `heading_title` -- Page title
- `text_*` -- General text content
- `entry_*` -- Form field labels
- `error_*` -- Validation error messages
- `button_*` -- Button labels
- `tab_*` -- Tab labels
- `column_*` -- Table column headers
- `help_*` -- Help text / tooltips

## Library System

OpenCart provides core libraries through the registry, accessible in controllers and models via `$this->`:

- `$this->config` -- System and extension settings.
- `$this->db` -- Database access.
- `$this->request` -- GET, POST, COOKIE, FILES, SERVER data.
- `$this->response` -- Set HTTP headers and output.
- `$this->session` -- Session data.
- `$this->url` -- URL generation with SEO support.
- `$this->cache` -- File-based caching.
- `$this->log` -- Write to the OpenCart log file.
- `$this->language` -- Language string access.
- `$this->document` -- Set page title, meta tags, scripts, stylesheets.
- `$this->cart` -- Cart operations (catalog side only).
- `$this->customer` -- Customer data (catalog side only).
- `$this->user` -- Admin user data (admin side only).
- `$this->currency` -- Currency formatting and conversion.
- `$this->tax` -- Tax calculation.
- `$this->weight` -- Weight conversion.
- `$this->length` -- Length/dimension conversion.
- `$this->image` -- Image resize and caching.

### Adding Custom Libraries

Register custom libraries by placing the class file in `system/library/` and loading it via `$this->load->library('mylibrary')`. The library becomes accessible as `$this->mylibrary`. In OC4, use namespaced classes under `system/library/` with proper PSR-4 autoloading.

## OC4 Extension Directory Structure

OC4 organizes each extension into a self-contained directory under `extension/{extension_code}/`:

```
extension/
  myextension/
    admin/
      controller/
        module/
          mymodule.php
      model/
        module/
          mymodule.php
      view/
        template/
          module/
            mymodule.twig
      language/
        en-gb/
          module/
            mymodule.php
    catalog/
      controller/
        module/
          mymodule.php
      model/
        module/
          mymodule.php
      view/
        template/
          module/
            mymodule.twig
      language/
        en-gb/
          module/
            mymodule.php
    install.json
```

### install.json

The `install.json` file declares extension metadata:

```json
{
    "name": "My Extension",
    "version": "1.0.0",
    "author": "Developer Name",
    "link": "https://example.com"
}
```

### Key OC4 Directory Rules

- All extension files reside within `extension/{extension_code}/`. No files outside this directory.
- The `admin/` and `catalog/` subdirectories mirror the main application structure.
- Routes include the extension code: `extension/myextension/module/mymodule`.
- Model variable names include the extension code: `$this->model_extension_myextension_module_mymodule`.
- Language file paths include the extension code: `extension/myextension/module/mymodule`.

## Admin Extension Settings Pattern

Most extensions require an admin settings page. The standard implementation pattern:

### Admin Controller

```php
namespace Opencart\Admin\Controller\Extension\MyExtension\Module;

class MyModule extends \Opencart\System\Engine\Controller {
    private string $error = '';

    public function index(): void {
        $this->load->language('extension/myextension/module/mymodule');
        $this->document->setTitle($this->language->get('heading_title'));
        $this->load->model('setting/setting');

        if ($this->request->server['REQUEST_METHOD'] == 'POST'
            && $this->validate()) {
            $this->model_setting_setting->editSetting(
                'module_mymodule',
                $this->request->post
            );
            $this->session->data['success'] = $this->language->get('text_success');
            $this->response->redirect(
                $this->url->link('marketplace/extension',
                    'user_token=' . $this->session->data['user_token']
                    . '&type=module')
            );
        }

        // Prepare data for the view
        $data['module_mymodule_status'] =
            $this->request->post['module_mymodule_status']
            ?? $this->config->get('module_mymodule_status');

        // Breadcrumbs, action URLs, cancel URL...
        $data['header'] = $this->load->controller('common/header');
        $data['column_left'] = $this->load->controller('common/column_left');
        $data['footer'] = $this->load->controller('common/footer');

        $this->response->setOutput(
            $this->load->view('extension/myextension/module/mymodule', $data)
        );
    }

    protected function validate(): bool {
        if (!$this->user->hasPermission('modify',
            'extension/myextension/module/mymodule')) {
            $this->error = $this->language->get('error_permission');
            return false;
        }
        return true;
    }
}
```

### Settings Storage

OpenCart stores extension settings as key-value pairs in the `oc_setting` table. The `$this->model_setting_setting->editSetting('module_mymodule', $data)` method saves all POST data fields prefixed with `module_mymodule_` to this table. Retrieve settings anywhere via `$this->config->get('module_mymodule_status')`.

### install() and uninstall() Methods

Extensions that create database tables, register events, or set up initial data implement `install()` and `uninstall()` methods on the admin controller. The Extension Installer calls these methods during installation and removal.

```php
public function install(): void {
    $this->load->model('setting/event');

    // Create extension tables
    $this->db->query("
        CREATE TABLE IF NOT EXISTS `" . DB_PREFIX . "mymodule_data` (
            `id` INT(11) NOT NULL AUTO_INCREMENT,
            `order_id` INT(11) NOT NULL,
            `data` TEXT NOT NULL,
            PRIMARY KEY (`id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    ");

    // Register events
    $this->model_setting_event->addEvent([
        'code'        => 'myextension_mymodule',
        'description' => 'My Module Event Handler',
        'trigger'     => 'catalog/model/checkout/order/addOrder/after',
        'action'      => 'extension/myextension/module/mymodule.eventOrderAdd',
        'status'      => 1,
        'sort_order'  => 0,
    ]);
}

public function uninstall(): void {
    $this->load->model('setting/event');

    // Drop extension tables
    $this->db->query("DROP TABLE IF EXISTS `" . DB_PREFIX . "mymodule_data`");

    // Remove events
    $this->model_setting_event->deleteEventByCode('myextension_mymodule');
}
```

## URL Generation

### Admin URLs

Generate admin URLs with the user token for CSRF protection:

```php
$url = $this->url->link(
    'extension/myextension/module/mymodule',
    'user_token=' . $this->session->data['user_token']
);
```

Every admin URL must include `user_token`. Omitting it results in a "Permission Denied" error because the token validation pre-action rejects the request.

### Catalog URLs

Generate storefront URLs using the `url` library:

```php
$url = $this->url->link(
    'extension/myextension/module/mymodule',
    'product_id=' . $product_id
);
```

If SEO URLs are enabled, `$this->url->link()` generates clean URLs automatically based on the configured SEO URL patterns. Extensions that add new public routes should provide SEO URL mappings through the `oc_seo_url` database table.

### AJAX Endpoints

Extensions frequently expose AJAX endpoints for dynamic frontend behavior. Define a controller method and generate its URL in the template:

```php
// In the controller:
$data['ajax_url'] = $this->url->link(
    'extension/myextension/module/mymodule.getdata'
);

// In the Twig template:
// <script>
//   fetch('{{ ajax_url }}').then(r => r.json()).then(data => { ... });
// </script>
```

The AJAX handler method returns JSON:

```php
public function getdata(): void {
    $json = [];
    // Populate $json...
    $this->response->addHeader('Content-Type: application/json');
    $this->response->setOutput(json_encode($json));
}
```

## Permission System

### User Groups

OpenCart admin permissions are managed through User Groups (admin > System > Users > User Groups). Each group defines two permission arrays:

- **access**: Routes the user can view (load the controller page).
- **modify**: Routes the user can save data for.

When an extension is installed, its routes must be added to the appropriate user group's permission arrays. The Extension Installer handles this automatically for the Administrator group, but custom user groups may need manual updates.

### Permission Checks

Always validate permissions in admin controllers:

```php
if (!$this->user->hasPermission('modify', 'extension/myextension/module/mymodule')) {
    $this->error['warning'] = $this->language->get('error_permission');
    return false;
}
```

### Catalog-Side Access Control

Catalog controllers do not use the admin permission system. Instead, protect customer-specific routes by checking login status:

```php
if (!$this->customer->isLogged()) {
    $this->session->data['redirect'] = $this->url->link('extension/myextension/module/mymodule');
    $this->response->redirect($this->url->link('account/login'));
}
```

## Caching

### File Cache

OpenCart provides a file-based cache through `$this->cache`:

```php
// Write to cache (TTL in seconds)
$this->cache->set('myextension.products.' . $category_id, $products);

// Read from cache
$products = $this->cache->get('myextension.products.' . $category_id);
if (!$products) {
    // Cache miss -- query database
    $products = $this->model_extension_myextension_module_mymodule->getProducts($category_id);
    $this->cache->set('myextension.products.' . $category_id, $products);
}

// Delete from cache
$this->cache->delete('myextension.products');
```

### Template Cache

OC4 caches compiled Twig templates. Clear the template cache when modifying `.twig` files during development. The cache resides in `system/storage/cache/` and can be cleared from the admin dashboard.

### When to Cache

Cache expensive database queries, API responses from external services, and computed values that change infrequently. Invalidate the cache when the underlying data changes (product update, setting change, order placement). Prefix cache keys with the extension code to avoid collisions with other extensions.

## Helper Patterns

### Loading Child Controllers

Controllers can render other controllers as components:

```php
$data['custom_widget'] = $this->load->controller(
    'extension/myextension/module/mywidget'
);
```

This calls the `index()` method of the child controller and returns its rendered output. Use this pattern to compose complex pages from reusable components.

### Sharing Data Between Controllers

Use `$this->session->data` for temporary cross-request data and `$this->config` for persistent settings. Avoid global variables or static properties -- they break the OpenCart registry pattern and cause issues with unit testing and multi-store configurations.
