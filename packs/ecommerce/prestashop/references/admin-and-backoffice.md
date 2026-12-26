# Admin and Back Office

## Overview

PrestaShop provides two approaches for building back office pages: the legacy system using `ModuleAdminController` with `HelperForm`/`HelperList`, and the modern Symfony-based system using controllers, Twig templates, and the Grid component. PrestaShop 8.x encourages Symfony controllers for all new development, but legacy controllers remain supported and widely used.

Understanding both systems is necessary because:

- Many existing modules use legacy controllers exclusively.
- PrestaShop 8.x migrated most core admin pages to Symfony, but the module ecosystem is mixed.
- Some functionality (like inline module configuration via `getContent()`) still uses the legacy helper system.

## Legacy Admin Controllers

### Controller Registration

Legacy admin controllers extend `ModuleAdminController` and are stored in `controllers/admin/`. Register them as admin tabs during module installation:

```php
// In module install()
private function installTab()
{
    $tab = new Tab();
    $tab->active = 1;
    $tab->class_name = 'AdminMyModuleItems';
    $tab->name = [];
    foreach (Language::getLanguages(true) as $lang) {
        $tab->name[$lang['id_lang']] = 'My Module Items';
    }
    $tab->id_parent = (int) Tab::getIdFromClassName('AdminCatalog');
    $tab->module = $this->name;

    return $tab->add();
}
```

Common parent tab class names for menu placement:

- `AdminDashboard` -- Dashboard section
- `AdminCatalog` -- Catalog menu (Products, Categories)
- `AdminParentOrders` -- Orders menu
- `AdminParentCustomer` -- Customers menu
- `AdminParentShipping` -- Shipping menu
- `AdminParentModulesSf` -- Modules menu
- `AdminAdvancedParameters` -- Advanced Parameters menu

### Controller Structure

```php
// File: controllers/admin/AdminMyModuleItemsController.php
class AdminMyModuleItemsController extends ModuleAdminController
{
    public function __construct()
    {
        $this->table = 'mymodule_item';
        $this->identifier = 'id_mymodule_item';
        $this->className = 'MyModuleItem';
        $this->lang = true;
        $this->bootstrap = true;
        $this->allow_export = true;

        parent::__construct();

        $this->bulk_actions = [
            'delete' => [
                'text' => $this->l('Delete selected'),
                'confirm' => $this->l('Delete selected items?'),
                'icon' => 'icon-trash',
            ],
        ];

        $this->fields_list = $this->getFieldsList();
    }

    private function getFieldsList()
    {
        return [
            'id_mymodule_item' => [
                'title' => $this->l('ID'),
                'align' => 'center',
                'class' => 'fixed-width-xs',
            ],
            'name' => [
                'title' => $this->l('Name'),
                'filter_key' => 'b!name',
            ],
            'active' => [
                'title' => $this->l('Status'),
                'active' => 'status',
                'type' => 'bool',
                'class' => 'fixed-width-xs',
                'align' => 'center',
                'orderby' => false,
                'filter_key' => 'a!active',
            ],
            'date_add' => [
                'title' => $this->l('Created'),
                'type' => 'datetime',
            ],
        ];
    }
}
```

## HelperList

`HelperList` renders paginated, sortable, filterable data tables in the back office. When using a `ModuleAdminController` with `$this->fields_list` defined, the list is rendered automatically. For custom list rendering outside a controller:

```php
private function renderList()
{
    $helper = new HelperList();
    $helper->shopLinkType = '';
    $helper->simple_header = false;
    $helper->identifier = 'id_mymodule_item';
    $helper->title = $this->l('Items');
    $helper->table = 'mymodule_item';
    $helper->token = Tools::getAdminTokenLite('AdminModules');
    $helper->currentIndex = AdminController::$currentIndex . '&configure=' . $this->name;

    $fields_list = [
        'id_mymodule_item' => [
            'title' => $this->l('ID'),
            'width' => 50,
            'type' => 'text',
        ],
        'name' => [
            'title' => $this->l('Name'),
            'width' => 200,
            'type' => 'text',
        ],
        'active' => [
            'title' => $this->l('Active'),
            'width' => 50,
            'type' => 'bool',
            'active' => 'status',
        ],
    ];

    $items = $this->getItems();
    $helper->listTotal = count($items);

    return $helper->generateList($items, $fields_list);
}
```

### List Column Types

- `text` -- Plain text with optional search filter.
- `bool` -- Toggle switch for boolean values. Set `'active' => 'status'` to enable inline toggling.
- `date` -- Date display with date picker filter.
- `datetime` -- Date and time display.
- `price` -- Currency-formatted amount.
- `float` -- Decimal number.
- `select` -- Dropdown filter with predefined options.
- `editable` -- Inline editable text field.
- `color` -- Color swatch display.
- `image` -- Thumbnail image.

### Row Actions

Add action buttons (edit, delete, view) to each row:

```php
$helper->actions = ['edit', 'delete', 'view'];
```

Custom row actions:

```php
$this->addRowAction('export');

public function displayExportLink($token, $id, $name = null)
{
    $tpl = $this->createTemplate('helpers/list/list_action_export.tpl');
    $tpl->assign([
        'href' => self::$currentIndex . '&' . $this->identifier . '=' . $id
            . '&export' . $this->table . '&token=' . ($token != null ? $token : $this->token),
        'action' => $this->l('Export'),
    ]);
    return $tpl->fetch();
}
```

## HelperForm

`HelperForm` generates configuration forms with validation, field grouping, and multi-language support.

### Basic Form

```php
private function renderForm()
{
    $fields_form = [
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
                    'desc' => $this->l('Enter your API key.'),
                    'required' => true,
                    'class' => 'fixed-width-xxl',
                ],
                [
                    'type' => 'switch',
                    'label' => $this->l('Enable Feature'),
                    'name' => 'MYMODULE_ENABLED',
                    'is_bool' => true,
                    'values' => [
                        ['id' => 'active_on', 'value' => 1, 'label' => $this->l('Yes')],
                        ['id' => 'active_off', 'value' => 0, 'label' => $this->l('No')],
                    ],
                ],
                [
                    'type' => 'select',
                    'label' => $this->l('Mode'),
                    'name' => 'MYMODULE_MODE',
                    'options' => [
                        'query' => [
                            ['id' => 'test', 'name' => $this->l('Test')],
                            ['id' => 'live', 'name' => $this->l('Live')],
                        ],
                        'id' => 'id',
                        'name' => 'name',
                    ],
                ],
                [
                    'type' => 'textarea',
                    'label' => $this->l('Custom CSS'),
                    'name' => 'MYMODULE_CUSTOM_CSS',
                    'cols' => 60,
                    'rows' => 10,
                ],
            ],
            'submit' => [
                'title' => $this->l('Save'),
            ],
        ],
    ];

    $helper = new HelperForm();
    $helper->module = $this;
    $helper->name_controller = $this->name;
    $helper->token = Tools::getAdminTokenLite('AdminModules');
    $helper->currentIndex = AdminController::$currentIndex . '&configure=' . $this->name;
    $helper->default_form_language = (int) Configuration::get('PS_LANG_DEFAULT');
    $helper->allow_employee_form_lang = Configuration::get('PS_BO_ALLOW_EMPLOYEE_FORM_LANG')
        ? Configuration::get('PS_BO_ALLOW_EMPLOYEE_FORM_LANG')
        : 0;
    $helper->submit_action = 'submitMyModuleSettings';

    $helper->fields_value = [
        'MYMODULE_API_KEY' => Configuration::get('MYMODULE_API_KEY'),
        'MYMODULE_ENABLED' => Configuration::get('MYMODULE_ENABLED'),
        'MYMODULE_MODE' => Configuration::get('MYMODULE_MODE'),
        'MYMODULE_CUSTOM_CSS' => Configuration::get('MYMODULE_CUSTOM_CSS'),
    ];

    return $helper->generateForm([$fields_form]);
}
```

### Input Field Types

- `text` -- Single-line text input. Add `'lang' => true` for multilingual support.
- `textarea` -- Multi-line text area. Add `'autoload_rte' => true` for TinyMCE rich text editor.
- `switch` -- Boolean toggle (on/off).
- `select` -- Dropdown selector.
- `radio` -- Radio button group.
- `checkbox` -- Checkbox group.
- `file` -- File upload field.
- `color` -- Color picker.
- `date` -- Date picker.
- `password` -- Password input (masked).
- `html` -- Raw HTML insertion (for custom UI elements).
- `free` -- Free-form template content.

### Multi-Tab Forms

Group related settings into tabs:

```php
$fields_form = [
    [
        'form' => [
            'legend' => ['title' => $this->l('General')],
            'tab' => 'general',
            'input' => [/* general fields */],
            'submit' => ['title' => $this->l('Save')],
        ],
    ],
    [
        'form' => [
            'legend' => ['title' => $this->l('Advanced')],
            'tab' => 'advanced',
            'input' => [/* advanced fields */],
            'submit' => ['title' => $this->l('Save')],
        ],
    ],
];
```

## Symfony Controllers (PrestaShop 8.x)

### Controller Structure

Modern admin controllers extend `FrameworkBundleAdminController` and use Twig for rendering:

```php
// File: src/Controller/Admin/SettingsController.php
namespace MyModule\Controller\Admin;

use PrestaShopBundle\Controller\Admin\FrameworkBundleAdminController;
use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\HttpFoundation\Response;

class SettingsController extends FrameworkBundleAdminController
{
    public function indexAction(Request $request): Response
    {
        $form = $this->get('mymodule.settings_form_handler')->getForm();
        $form->handleRequest($request);

        if ($form->isSubmitted() && $form->isValid()) {
            $this->get('mymodule.settings_form_handler')->save($form->getData());
            $this->addFlash('success', $this->trans('Settings saved.', 'Modules.Mymodule.Admin'));

            return $this->redirectToRoute('mymodule_admin_settings');
        }

        return $this->render('@Modules/mymodule/views/templates/admin/settings.html.twig', [
            'layoutTitle' => $this->trans('My Module Settings', 'Modules.Mymodule.Admin'),
            'settingsForm' => $form->createView(),
        ]);
    }
}
```

### Route Registration

Define routes in `config/routes.yml`:

```yaml
mymodule_admin_settings:
  path: /mymodule/settings
  methods: [GET, POST]
  defaults:
    _controller: 'MyModule\Controller\Admin\SettingsController::indexAction'
    _legacy_controller: AdminMyModuleSettings
    _legacy_link: AdminMyModuleSettings

mymodule_admin_items_list:
  path: /mymodule/items
  methods: [GET]
  defaults:
    _controller: 'MyModule\Controller\Admin\ItemsController::listAction'
    _legacy_controller: AdminMyModuleItems
    _legacy_link: AdminMyModuleItems

mymodule_admin_items_create:
  path: /mymodule/items/create
  methods: [GET, POST]
  defaults:
    _controller: 'MyModule\Controller\Admin\ItemsController::createAction'
    _legacy_controller: AdminMyModuleItems
    _legacy_link: AdminMyModuleItems:create

mymodule_admin_items_edit:
  path: /mymodule/items/{itemId}/edit
  methods: [GET, POST]
  defaults:
    _controller: 'MyModule\Controller\Admin\ItemsController::editAction'
    _legacy_controller: AdminMyModuleItems
    _legacy_link: AdminMyModuleItems:edit
  requirements:
    itemId: \d+

mymodule_admin_items_delete:
  path: /mymodule/items/{itemId}/delete
  methods: [POST]
  defaults:
    _controller: 'MyModule\Controller\Admin\ItemsController::deleteAction'
    _legacy_controller: AdminMyModuleItems
    _legacy_link: AdminMyModuleItems:delete
  requirements:
    itemId: \d+
```

The `_legacy_controller` and `_legacy_link` keys maintain backward compatibility with PrestaShop's permission system and navigation.

### Tab Registration with Symfony Routes

When installing an admin tab that points to a Symfony route:

```php
$tab = new Tab();
$tab->class_name = 'AdminMyModuleSettings';
$tab->route_name = 'mymodule_admin_settings';
$tab->module = $this->name;
```

### Twig Templates

Admin Twig templates extend the PrestaShop admin layout:

```twig
{# views/templates/admin/settings.html.twig #}
{% extends '@PrestaShop/Admin/layout.html.twig' %}

{% block content %}
  <div class="card">
    <div class="card-header">
      {{ 'Settings'|trans({}, 'Modules.Mymodule.Admin') }}
    </div>
    <div class="card-body">
      {{ form_start(settingsForm) }}
      <div class="form-group row">
        <label class="form-control-label col-lg-3">
          {{ 'API Key'|trans({}, 'Modules.Mymodule.Admin') }}
        </label>
        <div class="col-lg-6">
          {{ form_widget(settingsForm.api_key) }}
          {{ form_errors(settingsForm.api_key) }}
        </div>
      </div>
      <div class="form-group row">
        <label class="form-control-label col-lg-3">
          {{ 'Enable Feature'|trans({}, 'Modules.Mymodule.Admin') }}
        </label>
        <div class="col-lg-6">
          {{ form_widget(settingsForm.enabled) }}
        </div>
      </div>
      <button type="submit" class="btn btn-primary">
        {{ 'Save'|trans({}, 'Admin.Actions') }}
      </button>
      {{ form_end(settingsForm) }}
    </div>
  </div>
{% endblock %}
```

### Service Registration

Define services in `config/services.yml`:

```yaml
services:
  _defaults:
    public: true
    autowire: true
    autoconfigure: true

  MyModule\Controller\Admin\SettingsController:
    arguments:
      - '@mymodule.settings_form_handler'

  mymodule.settings_form_handler:
    class: MyModule\Form\SettingsFormHandler
    arguments:
      - '@form.factory'
      - '@prestashop.adapter.legacy.configuration'

  mymodule.settings_form_type:
    class: MyModule\Form\SettingsType
    tags:
      - { name: form.type }
```

## Grid Component (PrestaShop 8.x)

The Grid component is the modern replacement for `HelperList`. It provides sortable, filterable, paginated data tables with action columns.

### Grid Definition

```php
namespace MyModule\Grid\Definition;

use PrestaShop\PrestaShop\Core\Grid\Definition\Factory\AbstractGridDefinitionFactory;
use PrestaShop\PrestaShop\Core\Grid\Column\ColumnCollection;
use PrestaShop\PrestaShop\Core\Grid\Column\Type\Common\ActionColumn;
use PrestaShop\PrestaShop\Core\Grid\Column\Type\Common\ToggleColumn;
use PrestaShop\PrestaShop\Core\Grid\Column\Type\DataColumn;
use PrestaShop\PrestaShop\Core\Grid\Action\Row\Type\LinkRowAction;

class ItemGridDefinitionFactory extends AbstractGridDefinitionFactory
{
    protected function getId()
    {
        return 'mymodule_items';
    }

    protected function getName()
    {
        return $this->trans('Items', [], 'Modules.Mymodule.Admin');
    }

    protected function getColumns()
    {
        return (new ColumnCollection())
            ->add((new DataColumn('id_mymodule_item'))
                ->setName($this->trans('ID', [], 'Admin.Global'))
                ->setOptions(['field' => 'id_mymodule_item']))
            ->add((new DataColumn('name'))
                ->setName($this->trans('Name', [], 'Admin.Global'))
                ->setOptions(['field' => 'name']))
            ->add((new ToggleColumn('active'))
                ->setName($this->trans('Status', [], 'Admin.Global'))
                ->setOptions([
                    'field' => 'active',
                    'primary_field' => 'id_mymodule_item',
                    'route' => 'mymodule_admin_items_toggle',
                    'route_param_name' => 'itemId',
                ]))
            ->add((new ActionColumn('actions'))
                ->setName($this->trans('Actions', [], 'Admin.Global'))
                ->setOptions([
                    'actions' => $this->getRowActions(),
                ]));
    }

    private function getRowActions()
    {
        return (new RowActionCollection())
            ->add((new LinkRowAction('edit'))
                ->setName($this->trans('Edit', [], 'Admin.Actions'))
                ->setIcon('edit')
                ->setOptions([
                    'route' => 'mymodule_admin_items_edit',
                    'route_param_name' => 'itemId',
                    'route_param_field' => 'id_mymodule_item',
                ]));
    }
}
```

### Grid Data Provider

Implement a `GridDataFactoryInterface` to supply data to the grid from the database using Doctrine DBAL `QueryBuilder`:

```php
namespace MyModule\Grid\Data;

use PrestaShop\PrestaShop\Core\Grid\Data\Factory\GridDataFactoryInterface;
use PrestaShop\PrestaShop\Core\Grid\Data\GridData;
use PrestaShop\PrestaShop\Core\Grid\Record\RecordCollection;
use PrestaShop\PrestaShop\Core\Grid\Search\SearchCriteriaInterface;

class ItemGridDataFactory implements GridDataFactoryInterface
{
    private $connection;
    private $dbPrefix;

    public function __construct($connection, $dbPrefix)
    {
        $this->connection = $connection;
        $this->dbPrefix = $dbPrefix;
    }

    public function getData(SearchCriteriaInterface $searchCriteria)
    {
        $qb = $this->connection->createQueryBuilder();
        $qb->select('a.*')
           ->from($this->dbPrefix . 'mymodule_item', 'a');

        // Apply search criteria (sorting, pagination, filters)
        if ($searchCriteria->getOrderBy()) {
            $qb->orderBy(
                'a.' . $searchCriteria->getOrderBy(),
                $searchCriteria->getOrderWay()
            );
        }

        $qb->setFirstResult($searchCriteria->getOffset())
           ->setMaxResults($searchCriteria->getLimit());

        $records = $qb->execute()->fetchAllAssociative();
        $total = $this->getTotal();

        return new GridData(new RecordCollection($records), $total);
    }

    private function getTotal()
    {
        $qb = $this->connection->createQueryBuilder();
        $qb->select('COUNT(*)')->from($this->dbPrefix . 'mymodule_item');
        return (int) $qb->execute()->fetchOne();
    }
}
```

## JavaScript Integration

### Legacy Admin Pages

Load JavaScript in legacy admin controllers:

```php
public function setMedia($isNewTheme = false)
{
    parent::setMedia($isNewTheme);
    $this->addJS($this->module->getPathUri() . 'views/js/admin.js');
    $this->addCSS($this->module->getPathUri() . 'views/css/admin.css');

    Media::addJsDef([
        'mymodule_ajax_url' => $this->context->link->getAdminLink('AdminMyModuleAjax'),
        'mymodule_token' => $this->token,
    ]);
}
```

### Symfony Admin Pages

Load JavaScript in Twig templates or register via the `actionAdminControllerSetMedia` hook:

```twig
{% block javascripts %}
  {{ parent() }}
  <script src="{{ asset('../modules/mymodule/views/js/admin.js') }}"></script>
{% endblock %}
```

### AJAX in Admin Context

Handle AJAX requests in admin controllers with CSRF token validation:

```php
// Legacy admin AJAX
public function ajaxProcessUpdateItem()
{
    $id = (int) Tools::getValue('id');
    $value = Tools::getValue('value');

    $item = new MyModuleItem($id);
    $item->value = $value;
    $result = $item->update();

    die(json_encode(['success' => $result]));
}
```

```php
// Symfony admin AJAX
public function updateAction(Request $request): JsonResponse
{
    $id = $request->request->getInt('id');
    $value = $request->request->get('value');

    $item = new MyModuleItem($id);
    $item->value = $value;
    $result = $item->update();

    return new JsonResponse(['success' => $result]);
}
```

## Module Configuration Page

The simplest back office integration is the inline configuration page rendered by `getContent()`. This does not require a separate admin controller -- the configuration page appears when clicking "Configure" on the module in the module manager.

Use `getContent()` for simple key-value settings. Use a dedicated admin controller or Symfony controller for complex entity management (CRUD lists, relational data, multi-step workflows).

### Multi-Section Configuration

Organize complex configuration pages into sections:

```php
public function getContent()
{
    $output = '';

    if (Tools::isSubmit('submitGeneralSettings')) {
        $output .= $this->processGeneralSettings();
    }

    if (Tools::isSubmit('submitAdvancedSettings')) {
        $output .= $this->processAdvancedSettings();
    }

    return $output
        . $this->renderGeneralForm()
        . $this->renderAdvancedForm();
}
```

### Configuration Page with Tabs

Render a tabbed interface using Bootstrap:

```php
public function getContent()
{
    $output = $this->processFormSubmission();

    $this->context->smarty->assign([
        'general_form' => $this->renderGeneralForm(),
        'advanced_form' => $this->renderAdvancedForm(),
        'about_html' => $this->renderAboutSection(),
    ]);

    return $output . $this->display(__FILE__, 'views/templates/admin/configure.tpl');
}
```

```smarty
{* views/templates/admin/configure.tpl *}
<ul class="nav nav-tabs" role="tablist">
  <li class="nav-item">
    <a class="nav-link active" data-toggle="tab" href="#general">{l s='General' mod='mymodule'}</a>
  </li>
  <li class="nav-item">
    <a class="nav-link" data-toggle="tab" href="#advanced">{l s='Advanced' mod='mymodule'}</a>
  </li>
</ul>
<div class="tab-content">
  <div class="tab-pane active" id="general">{$general_form nofilter}</div>
  <div class="tab-pane" id="advanced">{$advanced_form nofilter}</div>
</div>
```
