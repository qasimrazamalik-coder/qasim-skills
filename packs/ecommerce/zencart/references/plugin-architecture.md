# Zen Cart Plugin Architecture

## Encapsulated Plugins (Zen Cart 1.5.7+)

Zen Cart 1.5.7 introduced encapsulated plugins -- a structured, self-contained packaging format that keeps all plugin files within a single directory under `zc_plugins/`. Encapsulated plugins avoid scattering files across the Zen Cart installation directory, making installation, upgrades, and removal clean and predictable. This is the recommended approach for all new Zen Cart plugin development.

### Directory Structure

Every encapsulated plugin resides in `zc_plugins/` and follows a strict directory convention:

```
zc_plugins/
  MyPlugin/
    v1.0.0/
      manifest.php
      Installer/
        ScriptedInstaller.php
      admin/
        includes/
          auto_loaders/
            config.my_plugin.php
          classes/
            observers/
              MyPluginAdminObserver.php
          extra_datafiles/
          init_includes/
          languages/
            english/
              extra_definitions/
                my_plugin.php
        my_plugin_page.php
      catalog/
        includes/
          auto_loaders/
            config.my_plugin.php
          classes/
            observers/
              MyPluginObserver.php
          extra_datafiles/
          languages/
            english/
              extra_definitions/
                my_plugin.php
          modules/
            payment/
              my_payment.php
            shipping/
              my_shipping.php
            order_total/
              ot_my_total.php
          templates/
            default/
              templates/
                tpl_my_plugin_default.php
      zc_install/
        sql/
          install.sql
          uninstall.sql
    v1.1.0/
      manifest.php
      Installer/
        ScriptedInstaller.php
      ...
```

### Key Structural Rules

- The top-level directory name under `zc_plugins/` is the plugin's unique identifier. Use PascalCase or a descriptive name.
- Each version has its own subdirectory (`v1.0.0/`, `v1.1.0/`). Version directories follow semantic versioning.
- The `admin/` subdirectory mirrors the Zen Cart admin structure. Files placed here map to corresponding locations in the admin directory.
- The `catalog/` subdirectory mirrors the Zen Cart storefront `includes/` structure. Files placed here map to corresponding storefront locations.
- The `Installer/` directory contains the scripted installer class for database schema changes and configuration key installation.
- The `zc_install/sql/` directory contains raw SQL files for install and uninstall operations (alternative to the scripted installer).

### File Mapping

When an encapsulated plugin is installed via the admin Plugin Manager, Zen Cart does not copy files to core directories. Instead, the auto-loading system is aware of the `zc_plugins/` directory and loads files from it at the appropriate points. This means:

- Auto-loader config files in `catalog/includes/auto_loaders/` are detected and merged into the storefront auto-load sequence.
- Observer classes in `catalog/includes/classes/observers/` are instantiated according to their auto-loader entries.
- Language files in `catalog/includes/languages/` are loaded alongside core language files.
- Admin pages defined directly in `admin/` are accessible through the admin menu system.
- Template files follow the standard override cascade but resolve from the plugin directory.

Payment, shipping, and order total modules placed in the `catalog/includes/modules/` subdirectories become available in the admin Modules interface for installation, just as if they resided in the core directories.

## manifest.php

Every encapsulated plugin version directory must contain a `manifest.php` file. This file returns an array of metadata that the Plugin Manager reads to display plugin information, check compatibility, and manage installation state.

### Manifest Structure

```php
<?php
return [
    'pluginVersion' => 'v1.0.0',
    'pluginName' => 'My Plugin',
    'pluginDescription' => 'Adds custom functionality to the storefront.',
    'pluginAuthor' => 'Developer Name',
    'pluginId' => 0, // Zen Cart plugin library ID (0 for unpublished)
    'zcVersions' => ['v158a'],  // Compatible Zen Cart versions
    'changelog' => '',  // URL or inline changelog text
    'github_repo' => '', // Optional GitHub repository URL
    'pluginGroups' => [], // Grouping tags for the Plugin Manager
];
```

### Field Reference

- **pluginVersion** -- Must match the directory name exactly (e.g., `v1.0.0` in the directory means `'pluginVersion' => 'v1.0.0'`).
- **pluginName** -- Human-readable name displayed in the Plugin Manager.
- **pluginDescription** -- Brief description of the plugin's functionality.
- **pluginAuthor** -- Developer or organization name.
- **pluginId** -- Numeric ID from the Zen Cart Plugin Library. Use `0` for plugins not published to the library.
- **zcVersions** -- Array of compatible Zen Cart version identifiers. The Plugin Manager checks this before allowing installation. Version identifiers follow Zen Cart's internal format (e.g., `v157`, `v158a`).
- **changelog** -- Release notes for this version. Can be a URL to an external changelog or inline text.
- **github_repo** -- Optional link to the source repository for reference.
- **pluginGroups** -- Optional array of group identifiers for organizing plugins in the Plugin Manager interface.

## Installer Classes

The scripted installer provides programmatic control over database schema changes, configuration key installation, admin page registration, and data migration. This approach is preferred over raw SQL files because it supports conditional logic, error handling, and version-aware upgrades.

### ScriptedInstaller.php

Create `Installer/ScriptedInstaller.php` in the version directory. The class extends `\Zencart\PluginManager\V1\ScriptedInstaller`:

```php
<?php
namespace Zencart\Plugins\Admin\MyPlugin;

use Zencart\PluginManager\V1\ScriptedInstaller as BaseInstaller;

class ScriptedInstaller extends BaseInstaller
{
    protected function executeInstall()
    {
        // Create configuration keys
        $sql = "INSERT INTO " . TABLE_CONFIGURATION . " 
                (configuration_title, configuration_key, configuration_value, 
                 configuration_description, configuration_group_id, sort_order, 
                 date_added, set_function)
                VALUES 
                ('Enable My Plugin', 'MY_PLUGIN_ENABLED', 'true',
                 'Enable or disable My Plugin', 6, 1,
                 now(), 'zen_cfg_select_option(array(\"true\", \"false\"),')";
        $this->executeInstallerSql($sql);

        // Create custom database tables
        $sql = "CREATE TABLE IF NOT EXISTS " . DB_PREFIX . "my_plugin_data (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    order_id INT NOT NULL,
                    custom_field VARCHAR(255) DEFAULT '',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_order_id (order_id)
                ) ENGINE=InnoDB";
        $this->executeInstallerSql($sql);

        // Register admin pages
        zen_register_admin_page(
            'myPluginAdmin',
            'BOX_MY_PLUGIN',
            'FILENAME_MY_PLUGIN',
            '',
            'configuration',
            'Y'
        );
    }

    protected function executeUninstall()
    {
        // Remove configuration keys
        $sql = "DELETE FROM " . TABLE_CONFIGURATION . " 
                WHERE configuration_key LIKE 'MY_PLUGIN_%'";
        $this->executeInstallerSql($sql);

        // Remove admin page registration
        zen_deregister_admin_pages('myPluginAdmin');

        // Drop custom tables (optional -- some plugins leave data intact)
        $sql = "DROP TABLE IF EXISTS " . DB_PREFIX . "my_plugin_data";
        $this->executeInstallerSql($sql);
    }
}
```

### Key Installer Methods

- **executeInstall()** -- Called when the plugin is installed via the Plugin Manager. Handle all schema creation, configuration key insertion, and admin page registration here.
- **executeUninstall()** -- Called when the plugin is removed. Clean up all database changes. Decide whether to drop custom data tables or preserve order-related data.
- **executeInstallerSql($sql)** -- Helper method that executes a single SQL statement. Handles error reporting through the Plugin Manager interface.

### Version Upgrade Path

When a new version directory is added (e.g., `v1.1.0/`), the Plugin Manager detects the upgrade. The new version's `ScriptedInstaller::executeInstall()` runs, so design install scripts to be idempotent -- use `CREATE TABLE IF NOT EXISTS`, `INSERT IGNORE`, or check for existing configuration keys before inserting. Alternatively, detect the current installed version and apply incremental migrations.

## Legacy Plugin Conventions

Before encapsulated plugins (Zen Cart versions prior to 1.5.7), plugins were distributed as file archives with instructions to place files in specific directories throughout the Zen Cart installation. Understanding legacy conventions is necessary for maintaining older plugins and for stores that have not upgraded.

### Legacy File Placement

Legacy plugins distribute files that map directly to Zen Cart's directory structure:

```
# Payment module files
includes/modules/payment/my_payment.php
includes/languages/english/modules/payment/my_payment.php

# Observer class files
includes/classes/observers/class.my_observer.php
includes/auto_loaders/config.my_observer.php

# Template override files
includes/templates/my_template/common/tpl_header.php
includes/templates/my_template/templates/tpl_product_info_display.php

# Admin files
admin/my_admin_page.php
admin/includes/languages/english/my_admin_page.php
admin/includes/extra_datafiles/my_plugin.php

# SQL install scripts
docs/my_plugin_install.sql
docs/my_plugin_uninstall.sql
```

### Legacy SQL Install Scripts

Legacy plugins provide SQL scripts that store owners run manually through phpMyAdmin or the Zen Cart SQL patch tool (admin > Tools > Install SQL Patches). These scripts create tables, insert configuration keys, and register admin pages:

```sql
-- Install script for My Legacy Plugin
INSERT INTO configuration 
  (configuration_title, configuration_key, configuration_value, 
   configuration_description, configuration_group_id, sort_order, date_added)
VALUES 
  ('Enable My Legacy Plugin', 'MY_LEGACY_PLUGIN_ENABLED', 'true',
   'Enable or disable the plugin', 6, 1, NOW());

INSERT INTO admin_pages 
  (page_key, language_key, main_page, page_params, menu_key, display_on_menu)
VALUES 
  ('myLegacyPlugin', 'BOX_MY_LEGACY_PLUGIN', 'FILENAME_MY_LEGACY_PLUGIN', 
   '', 'configuration', 'Y');
```

### Migration from Legacy to Encapsulated

To migrate a legacy plugin to the encapsulated format:

1. Create the `zc_plugins/PluginName/v1.0.0/` directory structure.
2. Move storefront files from `includes/` into `catalog/includes/` under the version directory.
3. Move admin files from `admin/` into `admin/` under the version directory.
4. Convert SQL install scripts into a `ScriptedInstaller.php` class.
5. Create `manifest.php` with plugin metadata.
6. Test installation through the Plugin Manager.
7. Remove the old files from core directories and provide upgrade instructions for existing users.

## Auto-Loader System

The auto-loader controls the initialization sequence for both the storefront and admin. Auto-loader configuration files reside in `includes/auto_loaders/` (storefront) and `admin/includes/auto_loaders/` (admin). Each file defines an array of load points keyed by numeric priority.

### Auto-Loader Entry Format

```php
<?php
// includes/auto_loaders/config.my_plugin.php
$autoLoadConfig[999][] = array(
    'autoType' => 'class',
    'loadFile' => 'observers/class.my_plugin_observer.php'
);
$autoLoadConfig[999][] = array(
    'autoType' => 'classInstantiate',
    'className' => 'MyPluginObserver',
    'objectName' => 'myPluginObserver'
);
```

### Load Point Numbers

The numeric keys determine load order. Lower numbers load first. Standard ranges:

- **0-39** -- Core system initialization (database, sessions, configuration).
- **40-79** -- Core classes and services.
- **80-119** -- Core modules and template initialization.
- **120-159** -- Extended system components.
- **160-179** -- Plugin/observer loading (recommended range for custom observers).
- **180+** -- Late initialization, cleanup, and final hooks.

Choose a load point that ensures all dependencies are available. Observer classes that need database access must load after point 40 (database init). Observer classes that need session data must load after point 80 (session init).

### autoType Values

- **`require`** -- Require a PHP file. Use for procedural includes.
- **`class`** -- Load a class file without instantiation.
- **`classInstantiate`** -- Instantiate a previously loaded class. Requires `className` and `objectName`.
- **`init_script`** -- Execute an initialization script from `includes/init_includes/`.

### Encapsulated Plugin Auto-Loading

In encapsulated plugins, auto-loader files placed in `catalog/includes/auto_loaders/` are automatically detected and merged into the storefront load sequence. The same applies to `admin/includes/auto_loaders/` for admin-side loading. No additional registration is needed -- the Plugin Manager handles the integration.

## Payment Module Structure

Payment modules follow a standardized class interface. The class file resides in `includes/modules/payment/` with a corresponding language file in `includes/languages/english/modules/payment/`.

### Required Methods

```php
class my_payment {
    var $code, $title, $description, $enabled, $sort_order;

    function __construct() {
        $this->code = 'my_payment';
        $this->title = MODULE_PAYMENT_MY_PAYMENT_TEXT_TITLE;
        $this->description = MODULE_PAYMENT_MY_PAYMENT_TEXT_DESCRIPTION;
        $this->sort_order = defined('MODULE_PAYMENT_MY_PAYMENT_SORT_ORDER') 
            ? MODULE_PAYMENT_MY_PAYMENT_SORT_ORDER : null;
        $this->enabled = (defined('MODULE_PAYMENT_MY_PAYMENT_STATUS') 
            && MODULE_PAYMENT_MY_PAYMENT_STATUS == 'True');
    }

    function selection() {
        // Return array for checkout payment selection display
        return array(
            'id' => $this->code,
            'module' => $this->title,
            'fields' => array() // Optional: card number fields, etc.
        );
    }

    function pre_confirmation_check() {
        // Validate payment data before confirmation page
    }

    function confirmation() {
        // Return array for confirmation page display
        return array('title' => $this->title);
    }

    function process_button() {
        // Return hidden form fields for payment processing
        return zen_draw_hidden_field('payment_method', $this->code);
    }

    function before_process() {
        // Process the payment (API calls, validation)
        // Redirect or set error on failure
    }

    function after_process() {
        // Post-order-creation tasks (send to gateway, log transaction)
    }

    function after_order_create($order_id) {
        // Called immediately after order record is created
        // Store transaction IDs, update order status
    }

    function check() {
        // Check if module is installed (configuration key exists)
    }

    function install() {
        // Insert configuration keys into the database
    }

    function remove() {
        // Delete configuration keys from the database
    }

    function keys() {
        // Return array of configuration key names
        return array(
            'MODULE_PAYMENT_MY_PAYMENT_STATUS',
            'MODULE_PAYMENT_MY_PAYMENT_SORT_ORDER',
            'MODULE_PAYMENT_MY_PAYMENT_API_KEY',
        );
    }
}
```

### Language File

```php
<?php
// includes/languages/english/modules/payment/my_payment.php
define('MODULE_PAYMENT_MY_PAYMENT_TEXT_TITLE', 'My Payment Gateway');
define('MODULE_PAYMENT_MY_PAYMENT_TEXT_DESCRIPTION', 'Accept payments via My Gateway.');
define('MODULE_PAYMENT_MY_PAYMENT_TEXT_ERROR', 'Payment processing error. Please try again.');
```

## Configuration Management

Zen Cart stores module and plugin configuration in the `configuration` database table. Each setting is a row with a unique `configuration_key`. Access configuration values through PHP constants -- Zen Cart loads all configuration rows as `define()` constants during initialization.

### Accessing Configuration

```php
// Check if a configuration key is defined
if (defined('MY_PLUGIN_ENABLED') && MY_PLUGIN_ENABLED == 'true') {
    // Plugin is enabled
}

// In templates or modules, access directly as constants
echo MY_PLUGIN_SETTING_VALUE;
```

### Admin Configuration UI

Configuration keys with appropriate `configuration_group_id` and `set_function` values automatically appear in the admin configuration interface. The `set_function` column controls the input widget:

- `zen_cfg_select_option(array("true", "false"),` -- Dropdown with true/false.
- `zen_cfg_select_drop_down(array(...)` -- Custom dropdown options.
- `zen_cfg_textarea(` -- Multi-line text area.
- Empty/null -- Standard text input.
