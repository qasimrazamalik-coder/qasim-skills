# Module Architecture

## Directory Structure

A well-organized PrestaShop module follows a standardized directory layout. The module directory name must exactly match the module's internal name (the `$this->name` property) and use only lowercase letters, numbers, and underscores. The maximum length is 64 characters.

```
mymodule/
├── mymodule.php                    # Main module class file
├── config.xml                      # Module metadata descriptor
├── composer.json                   # Autoloading and dependencies
├── logo.png                        # Module icon (32x32 px)
├── config/
│   ├── routes.yml                  # Symfony routes (PS 8.x)
│   └── services.yml                # Symfony service definitions
├── controllers/
│   ├── front/                      # Front office controllers
│   │   └── validation.php          # Example: payment validation
│   └── admin/                      # Legacy admin controllers
│       └── AdminMyModuleController.php
├── classes/                        # ObjectModel classes
│   └── MyModuleEntity.php
├── src/                            # PSR-4 namespaced classes (modern)
│   ├── Controller/
│   │   └── Admin/
│   │       └── SettingsController.php
│   ├── Entity/                     # Doctrine entities (PS 8.x)
│   │   └── MyEntity.php
│   ├── Repository/                 # Doctrine repositories
│   │   └── MyEntityRepository.php
│   ├── Service/                    # Business logic services
│   │   └── MyService.php
│   ├── Form/                       # Symfony form types
│   │   └── SettingsType.php
│   └── Install/                    # Install/uninstall logic
│       └── Installer.php
├── sql/                            # SQL install/uninstall scripts
│   ├── install.sql
│   └── uninstall.sql
├── translations/                   # Translation files
│   └── en.php
├── upgrade/                        # Upgrade scripts
│   └── upgrade-1.1.0.php
├── views/
│   ├── templates/
│   │   ├── front/                  # Smarty templates (storefront)
│   │   │   └── display.tpl
│   │   ├── admin/                  # Twig templates (back office)
│   │   │   └── settings.html.twig
│   │   └── hook/                   # Hook display templates
│   │       └── home.tpl
│   ├── css/
│   │   └── mymodule.css
│   └── js/
│       └── mymodule.js
└── tests/                          # PHPUnit tests
    └── MyModuleTest.php
```

### File Naming Conventions

- The main PHP file must share the exact name of the module directory: `mymodule/mymodule.php`.
- Front controllers use lowercase filenames matching the controller class name without the prefix: `validation.php` for `MyModuleValidationModuleFrontController`.
- Legacy admin controllers follow the pattern `AdminMyModuleXxxController.php`.
- Smarty templates use `.tpl` extension. Twig templates use `.html.twig` extension.
- SQL files should be plain `.sql` files with semicolon-separated statements.

## Main Module Class

The main module class is the entry point for all module functionality. It extends `Module` (or `PaymentModule` for payment modules, `CarrierModule` for carrier modules) and defines the module lifecycle.

### Constructor

The constructor sets all module metadata before calling `parent::__construct()`:

```php
class MyModule extends Module
{
    public function __construct()
    {
        $this->name = 'mymodule';
        $this->tab = 'front_office_features';
        $this->version = '1.0.0';
        $this->author = 'Author Name';
        $this->need_instance = 0;
        $this->ps_versions_compliancy = ['min' => '1.7.0.0', 'max' => '8.99.99'];
        $this->bootstrap = true;

        parent::__construct();

        $this->displayName = $this->l('My Module');
        $this->description = $this->l('Short description of the module.');
        $this->confirmUninstall = $this->l('Are you sure you want to uninstall?');
    }
}
```

Key properties:

- `$this->tab` -- The category tab in the module manager. Values: `administration`, `analytics_stats`, `billing_invoicing`, `checkout`, `content_management`, `dashboard`, `emailing`, `export`, `front_office_features`, `i18n_localization`, `market_place`, `merchandizing`, `migration_tools`, `mobile`, `others`, `payments_gateways`, `pricing_promotion`, `quick_bulk_update`, `search_filter`, `seo`, `shipping_logistics`, `slideshows`, `smart_shopping`, `social_networks`.
- `$this->need_instance` -- Set to `0` to prevent instantiation on the module list page (performance optimization).
- `$this->bootstrap` -- Set to `true` to use Bootstrap-based styling in the back office.
- `$this->ps_versions_compliancy` -- Define the supported PrestaShop version range.

### install() Method

The `install()` method runs when the module is installed through the back office or CLI. It must register hooks, create database tables, add configuration values, and register admin tabs:

```php
public function install()
{
    // Create database tables
    $sql = file_get_contents($this->getLocalPath() . 'sql/install.sql');
    $sql = str_replace('PREFIX_', _DB_PREFIX_, $sql);
    $statements = explode(';', $sql);
    foreach ($statements as $statement) {
        $statement = trim($statement);
        if (!empty($statement)) {
            Db::getInstance()->execute($statement);
        }
    }

    // Install module
    return parent::install()
        && $this->registerHook('displayHome')
        && $this->registerHook('displayHeader')
        && $this->registerHook('actionOrderStatusUpdate')
        && Configuration::updateValue('MYMODULE_ENABLED', 1)
        && Configuration::updateValue('MYMODULE_API_KEY', '')
        && $this->installTab();
}

private function installTab()
{
    $tab = new Tab();
    $tab->active = 1;
    $tab->class_name = 'AdminMyModule';
    $tab->route_name = 'mymodule_admin_settings'; // Symfony route
    $tab->name = [];
    foreach (Language::getLanguages(true) as $lang) {
        $tab->name[$lang['id_lang']] = 'My Module';
    }
    $tab->id_parent = (int) Tab::getIdFromClassName('AdminParentModulesSf');
    $tab->module = $this->name;

    return $tab->add();
}
```

### uninstall() Method

The `uninstall()` method must clean up everything created during installation:

```php
public function uninstall()
{
    // Remove database tables
    $sql = file_get_contents($this->getLocalPath() . 'sql/uninstall.sql');
    $sql = str_replace('PREFIX_', _DB_PREFIX_, $sql);
    Db::getInstance()->execute($sql);

    // Remove configuration values
    Configuration::deleteByName('MYMODULE_ENABLED');
    Configuration::deleteByName('MYMODULE_API_KEY');

    // Remove admin tab
    $tabId = (int) Tab::getIdFromClassName('AdminMyModule');
    if ($tabId) {
        $tab = new Tab($tabId);
        $tab->delete();
    }

    return parent::uninstall();
}
```

### reset() Method

Implement `reset()` to allow merchants to reset the module without full uninstall/reinstall. Clear caches and reset configuration to defaults without dropping database tables:

```php
public function reset()
{
    Configuration::updateValue('MYMODULE_ENABLED', 1);
    $this->_clearCache('*');
    return true;
}
```

## Configuration Management

PrestaShop stores module configuration in the `ps_configuration` table using key-value pairs. The `Configuration` class provides static methods for reading and writing values.

### Basic Configuration

```php
// Write a value
Configuration::updateValue('MYMODULE_SETTING', 'value');

// Read a value
$value = Configuration::get('MYMODULE_SETTING');

// Delete a value
Configuration::deleteByName('MYMODULE_SETTING');

// Check if a key exists
$exists = Configuration::hasKey('MYMODULE_SETTING');
```

### Multishop Configuration

In a multishop environment, configuration values can be scoped to a specific shop or shop group:

```php
// Set value for the current shop context
Configuration::updateValue('MYMODULE_SETTING', 'value');

// Set value for a specific shop
Configuration::updateValue('MYMODULE_SETTING', 'value', false, null, $shopId);

// Get value for the current shop context
$value = Configuration::get('MYMODULE_SETTING');

// Get value for a specific shop
$value = Configuration::get('MYMODULE_SETTING', null, null, $shopId);
```

### Serialized Configuration

For complex values (arrays, objects), use `Configuration::updateValue()` with the `$html` parameter set to `true` to prevent sanitization, and serialize manually:

```php
// Store an array
Configuration::updateValue('MYMODULE_OPTIONS', json_encode($options));

// Retrieve an array
$options = json_decode(Configuration::get('MYMODULE_OPTIONS'), true);
```

### Module Configuration Page

Implement `getContent()` in the main module class to provide a configuration page accessible from the module manager:

```php
public function getContent()
{
    $output = '';

    if (Tools::isSubmit('submitMyModuleSettings')) {
        $apiKey = Tools::getValue('MYMODULE_API_KEY');
        Configuration::updateValue('MYMODULE_API_KEY', $apiKey);
        $output .= $this->displayConfirmation($this->l('Settings saved.'));
    }

    return $output . $this->renderForm();
}

private function renderForm()
{
    $form = [
        'form' => [
            'legend' => [
                'title' => $this->l('Settings'),
                'icon' => 'icon-cogs',
            ],
            'input' => [
                [
                    'type' => 'text',
                    'label' => $this->l('API Key'),
                    'name' => 'MYMODULE_API_KEY',
                    'required' => true,
                ],
            ],
            'submit' => [
                'title' => $this->l('Save'),
            ],
        ],
    ];

    $helper = new HelperForm();
    $helper->submit_action = 'submitMyModuleSettings';
    $helper->currentIndex = $this->context->link->getAdminLink('AdminModules', false)
        . '&configure=' . $this->name . '&tab_module=' . $this->tab . '&module_name=' . $this->name;
    $helper->token = Tools::getAdminTokenLite('AdminModules');
    $helper->fields_value = [
        'MYMODULE_API_KEY' => Configuration::get('MYMODULE_API_KEY'),
    ];

    return $helper->generateForm([$form]);
}
```

## ObjectModel (Legacy ORM)

ObjectModel is PrestaShop's built-in ORM for database entity management. Define a class that extends `ObjectModel` with a `$definition` array describing the table structure:

```php
class MyModuleEntity extends ObjectModel
{
    public $id;
    public $name;
    public $description;
    public $active;
    public $date_add;
    public $date_upd;

    public static $definition = [
        'table' => 'mymodule_entity',
        'primary' => 'id_mymodule_entity',
        'multilang' => true,
        'fields' => [
            'active' => [
                'type' => self::TYPE_BOOL,
                'validate' => 'isBool',
                'required' => true,
            ],
            'date_add' => [
                'type' => self::TYPE_DATE,
                'validate' => 'isDate',
            ],
            'date_upd' => [
                'type' => self::TYPE_DATE,
                'validate' => 'isDate',
            ],
            // Multilang fields
            'name' => [
                'type' => self::TYPE_STRING,
                'lang' => true,
                'validate' => 'isGenericName',
                'required' => true,
                'size' => 255,
            ],
            'description' => [
                'type' => self::TYPE_HTML,
                'lang' => true,
                'validate' => 'isCleanHtml',
            ],
        ],
    ];
}
```

### Multilang Support

Set `'multilang' => true` in the definition and mark individual fields with `'lang' => true`. PrestaShop automatically creates a companion `_lang` table (e.g., `ps_mymodule_entity_lang`) with `id_lang` and the translatable columns.

### CRUD Operations

```php
// Create
$entity = new MyModuleEntity();
$entity->name = ['1' => 'English Name', '2' => 'French Name'];
$entity->active = true;
$entity->add();

// Read
$entity = new MyModuleEntity($id);

// Update
$entity->name = ['1' => 'Updated Name'];
$entity->update();

// Delete
$entity->delete();

// List with filtering
$entities = MyModuleEntity::getAll($idLang, $active = true);
```

### Multishop Support

Add `'multishop' => true` to the definition. PrestaShop creates a `_shop` companion table linking entities to shops.

## Doctrine Entities (PrestaShop 8.x)

PrestaShop 8.x supports Doctrine ORM for modern entity management. Define entities with PHP annotations or attributes and register them in the module's service configuration.

```php
namespace MyModule\Entity;

use Doctrine\ORM\Mapping as ORM;

/**
 * @ORM\Table(name="ps_mymodule_entity")
 * @ORM\Entity(repositoryClass="MyModule\Repository\MyEntityRepository")
 */
class MyEntity
{
    /**
     * @ORM\Id
     * @ORM\GeneratedValue
     * @ORM\Column(type="integer")
     */
    private $id;

    /**
     * @ORM\Column(type="string", length=255)
     */
    private $name;

    /**
     * @ORM\Column(type="boolean")
     */
    private $active;

    /**
     * @ORM\Column(type="datetime")
     */
    private $createdAt;

    // Getters and setters...
}
```

Register the entity mapping in `config/services.yml`:

```yaml
services:
  _defaults:
    autowire: true
    autoconfigure: true

  MyModule\Repository\MyEntityRepository:
    arguments:
      - '@doctrine.orm.entity_manager'
```

Use `doctrine:schema:update` via the PrestaShop console or execute raw SQL in `install()` to create tables for Doctrine entities.

## Module Auto-Upgrade

PrestaShop supports automatic module upgrades through versioned upgrade scripts in the `upgrade/` directory.

### Upgrade Script Naming

Name upgrade scripts as `upgrade-X.Y.Z.php` where `X.Y.Z` is the version to upgrade TO. PrestaShop executes all upgrade scripts between the installed version and the new version in order:

```
upgrade/
├── upgrade-1.1.0.php
├── upgrade-1.2.0.php
└── upgrade-2.0.0.php
```

### Upgrade Script Structure

Each upgrade script defines a function named `upgrade_module_X_Y_Z()`:

```php
function upgrade_module_1_1_0($module)
{
    // Add a new column
    $sql = 'ALTER TABLE `' . _DB_PREFIX_ . 'mymodule_entity` 
            ADD `new_field` VARCHAR(255) DEFAULT NULL';
    $result = Db::getInstance()->execute($sql);

    // Register a new hook
    $result &= $module->registerHook('displayProductExtraContent');

    // Add new configuration
    $result &= Configuration::updateValue('MYMODULE_NEW_SETTING', 'default');

    return (bool) $result;
}
```

### Upgrade Best Practices

- Always return a boolean indicating success or failure.
- Use `Db::getInstance()->execute()` for DDL statements.
- Register new hooks needed by the updated version.
- Add new configuration values with sensible defaults.
- Never remove data in upgrade scripts -- handle deprecation gracefully.
- Test upgrade paths from every previous version, not just the immediately preceding one.
- Wrap complex upgrades in transactions when possible:

```php
function upgrade_module_2_0_0($module)
{
    $db = Db::getInstance();
    $db->execute('START TRANSACTION');

    try {
        // Multiple schema changes
        $db->execute('ALTER TABLE ...');
        $db->execute('CREATE TABLE ...');
        $db->execute('COMMIT');
        return true;
    } catch (Exception $e) {
        $db->execute('ROLLBACK');
        PrestaShopLogger::addLog('MyModule upgrade failed: ' . $e->getMessage(), 3);
        return false;
    }
}
```

## Front Controllers

Front controllers handle customer-facing HTTP requests. They extend `ModuleFrontController` and follow specific naming conventions:

```php
// File: controllers/front/display.php
class MyModuleDisplayModuleFrontController extends ModuleFrontController
{
    public function initContent()
    {
        parent::initContent();

        $data = $this->getTemplateData();

        $this->context->smarty->assign($data);
        $this->setTemplate('module:mymodule/views/templates/front/display.tpl');
    }

    private function getTemplateData()
    {
        return [
            'items' => MyModuleEntity::getAll($this->context->language->id),
        ];
    }
}
```

The controller URL follows the pattern: `https://shop.com/module/mymodule/display`. Use `$this->context->link->getModuleLink('mymodule', 'display')` to generate the URL.

### AJAX Controllers

Handle AJAX requests by checking for the AJAX parameter and returning JSON:

```php
class MyModuleAjaxModuleFrontController extends ModuleFrontController
{
    public function postProcess()
    {
        if (!$this->isTokenValid()) {
            $this->ajaxRender(json_encode(['error' => 'Invalid token']));
            return;
        }

        $action = Tools::getValue('action');
        $result = $this->processAction($action);

        $this->ajaxRender(json_encode($result));
    }
}
```

## Translation

PrestaShop modules support two translation systems:

### Classic Translation (Pre-8.x)

Use `$this->l('string')` in PHP and `{l s='string' mod='mymodule'}` in Smarty templates. Translation files are generated through the back office translation tool and stored in `translations/`.

### New Translation System (8.x)

Use `$this->trans('string', [], 'Modules.Mymodule.Admin')` in PHP and the `trans` Twig filter in templates. Translation domains follow the pattern `Modules.Modulename.Section`. Export translations as XLIFF files.

```php
// PHP
$this->trans('Settings saved successfully.', [], 'Modules.Mymodule.Admin');

// Twig
{{ 'Settings saved successfully.'|trans({}, 'Modules.Mymodule.Admin') }}
```
