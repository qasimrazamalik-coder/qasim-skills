# Magento 2 Admin UI Components

## Admin Routes and Controllers

Admin controllers handle HTTP requests in the Magento admin panel. They follow the same MVC pattern as frontend controllers but with additional ACL checks.

### Route Declaration

Declare admin routes in `etc/adminhtml/routes.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:framework:App/etc/routes.xsd">
    <router id="admin">
        <route id="vendorname_module" frontName="vendorname_module">
            <module name="VendorName_ModuleName"/>
        </route>
    </router>
</config>
```

The admin URL becomes: `admin/vendorname_module/controller/action`.

### Admin Controller Class

Admin controllers extend `\Magento\Backend\App\Action` and must define the `ADMIN_RESOURCE` constant for ACL:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Controller\Adminhtml\Entity;

use Magento\Backend\App\Action;
use Magento\Backend\App\Action\Context;
use Magento\Framework\View\Result\PageFactory;

class Index extends Action
{
    public const ADMIN_RESOURCE = 'VendorName_ModuleName::entity_view';

    public function __construct(
        Context $context,
        private readonly PageFactory $resultPageFactory
    ) {
        parent::__construct($context);
    }

    public function execute(): \Magento\Framework\View\Result\Page
    {
        $resultPage = $this->resultPageFactory->create();
        $resultPage->setActiveMenu('VendorName_ModuleName::entity');
        $resultPage->getConfig()->getTitle()->prepend(__('Custom Entities'));

        return $resultPage;
    }
}
```

### Common Admin Controller Actions

| Action | Purpose | Return type |
|---|---|---|
| Index | List page (grid) | `Page` |
| Edit | Edit/create form | `Page` |
| Save | Process form submission | `Redirect` |
| Delete | Delete entity | `Redirect` |
| MassDelete | Delete multiple entities | `Redirect` |
| NewAction | Redirect to edit with no ID | `Forward` or `Redirect` |
| InlineEdit | AJAX inline edit from grid | `Json` |

### Save Controller Example

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Controller\Adminhtml\Entity;

use Magento\Backend\App\Action;
use Magento\Backend\App\Action\Context;
use VendorName\ModuleName\Api\CustomEntityRepositoryInterface;
use VendorName\ModuleName\Api\Data\CustomEntityInterfaceFactory;
use Magento\Framework\Exception\LocalizedException;

class Save extends Action
{
    public const ADMIN_RESOURCE = 'VendorName_ModuleName::entity_manage';

    public function __construct(
        Context $context,
        private readonly CustomEntityRepositoryInterface $repository,
        private readonly CustomEntityInterfaceFactory $entityFactory
    ) {
        parent::__construct($context);
    }

    public function execute(): \Magento\Framework\Controller\ResultInterface
    {
        $data = $this->getRequest()->getPostValue();
        $resultRedirect = $this->resultRedirectFactory->create();

        if (!$data) {
            return $resultRedirect->setPath('*/*/');
        }

        try {
            $entityId = (int) ($data['entity_id'] ?? 0);

            if ($entityId) {
                $entity = $this->repository->getById($entityId);
            } else {
                $entity = $this->entityFactory->create();
            }

            $entity->setName($data['name']);
            $entity->setEmail($data['email'] ?? null);
            $entity->setStatus((int) ($data['status'] ?? 1));

            $this->repository->save($entity);
            $this->messageManager->addSuccessMessage(__('Entity saved successfully.'));

            if ($this->getRequest()->getParam('back') === 'edit') {
                return $resultRedirect->setPath('*/*/edit', ['entity_id' => $entity->getEntityId()]);
            }

            return $resultRedirect->setPath('*/*/');
        } catch (LocalizedException $e) {
            $this->messageManager->addErrorMessage($e->getMessage());
        } catch (\Exception $e) {
            $this->messageManager->addExceptionMessage($e, __('Something went wrong while saving.'));
        }

        return $resultRedirect->setPath('*/*/edit', ['entity_id' => $entityId]);
    }
}
```

## UI Components: Listings (Grids)

Admin grids use UI component XML to define columns, filters, mass actions, and data sources.

### Listing Layout XML

Create `view/adminhtml/layout/vendorname_module_entity_index.xml`:

```xml
<?xml version="1.0"?>
<page xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:noNamespaceSchemaLocation="urn:magento:framework:View/Layout/etc/page_configuration.xsd">
    <body>
        <referenceContainer name="content">
            <uiComponent name="vendorname_module_entity_listing"/>
        </referenceContainer>
    </body>
</page>
```

### Listing UI Component XML

Create `view/adminhtml/ui_component/vendorname_module_entity_listing.xml`:

```xml
<?xml version="1.0"?>
<listing xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Ui:etc/ui_configuration.xsd">
    <argument name="data" xsi:type="array">
        <item name="js_config" xsi:type="array">
            <item name="provider" xsi:type="string">
                vendorname_module_entity_listing.vendorname_module_entity_listing_data_source
            </item>
        </item>
    </argument>

    <settings>
        <spinner>vendorname_module_entity_columns</spinner>
        <deps>
            <dep>vendorname_module_entity_listing.vendorname_module_entity_listing_data_source</dep>
        </deps>
        <buttons>
            <button name="add" class="VendorName\ModuleName\Block\Adminhtml\Entity\AddButton"/>
        </buttons>
    </settings>

    <dataSource name="vendorname_module_entity_listing_data_source" component="Magento_Ui/js/grid/provider">
        <settings>
            <updateUrl path="mui/index/render"/>
            <storageConfig>
                <param name="indexField" xsi:type="string">entity_id</param>
            </storageConfig>
        </settings>
        <aclResource>VendorName_ModuleName::entity_view</aclResource>
        <dataProvider class="Magento\Framework\View\Element\UiComponent\DataProvider\DataProvider"
                      name="vendorname_module_entity_listing_data_source">
            <settings>
                <requestFieldName>id</requestFieldName>
                <primaryFieldName>entity_id</primaryFieldName>
            </settings>
        </dataProvider>
    </dataSource>

    <listingToolbar name="listing_top">
        <settings>
            <sticky>true</sticky>
        </settings>
        <bookmark name="bookmarks"/>
        <columnsControls name="columns_controls"/>
        <filterSearch name="fulltext"/>
        <filters name="listing_filters"/>
        <massaction name="listing_massaction">
            <action name="delete">
                <settings>
                    <url path="vendorname_module/entity/massDelete"/>
                    <type>delete</type>
                    <label translate="true">Delete</label>
                    <confirm>
                        <message translate="true">Are you sure to delete selected entities?</message>
                        <title translate="true">Delete Entities</title>
                    </confirm>
                </settings>
            </action>
            <action name="status">
                <settings>
                    <type>status</type>
                    <label translate="true">Change Status</label>
                    <actions>
                        <action name="0">
                            <type>enable</type>
                            <label translate="true">Enable</label>
                            <url path="vendorname_module/entity/massStatus">
                                <param name="status">1</param>
                            </url>
                        </action>
                        <action name="1">
                            <type>disable</type>
                            <label translate="true">Disable</label>
                            <url path="vendorname_module/entity/massStatus">
                                <param name="status">0</param>
                            </url>
                        </action>
                    </actions>
                </settings>
            </action>
        </massaction>
        <paging name="listing_paging"/>
    </listingToolbar>

    <columns name="vendorname_module_entity_columns">
        <selectionsColumn name="ids">
            <settings>
                <indexField>entity_id</indexField>
            </settings>
        </selectionsColumn>
        <column name="entity_id">
            <settings>
                <filter>textRange</filter>
                <label translate="true">ID</label>
                <sorting>asc</sorting>
            </settings>
        </column>
        <column name="name">
            <settings>
                <filter>text</filter>
                <label translate="true">Name</label>
                <editor>
                    <editorType>text</editorType>
                    <validation>
                        <rule name="required-entry" xsi:type="boolean">true</rule>
                    </validation>
                </editor>
            </settings>
        </column>
        <column name="email">
            <settings>
                <filter>text</filter>
                <label translate="true">Email</label>
            </settings>
        </column>
        <column name="status" component="Magento_Ui/js/grid/columns/select">
            <settings>
                <filter>select</filter>
                <label translate="true">Status</label>
                <options class="VendorName\ModuleName\Model\Config\Source\Status"/>
                <dataType>select</dataType>
            </settings>
        </column>
        <column name="created_at" class="Magento\Ui\Component\Listing\Columns\Date"
                component="Magento_Ui/js/grid/columns/date">
            <settings>
                <filter>dateRange</filter>
                <label translate="true">Created At</label>
                <dataType>date</dataType>
            </settings>
        </column>
        <actionsColumn name="actions" class="VendorName\ModuleName\Ui\Component\Listing\Column\Actions">
            <settings>
                <indexField>entity_id</indexField>
            </settings>
        </actionsColumn>
    </columns>
</listing>
```

### Data Provider Registration

Register the collection as a data source in `etc/di.xml`:

```xml
<type name="Magento\Framework\View\Element\UiComponent\DataProvider\CollectionFactory">
    <arguments>
        <argument name="collections" xsi:type="array">
            <item name="vendorname_module_entity_listing_data_source" xsi:type="string">
                VendorName\ModuleName\Model\ResourceModel\CustomEntity\Grid\Collection
            </item>
        </argument>
    </arguments>
</type>
```

### Grid Collection

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model\ResourceModel\CustomEntity\Grid;

use Magento\Framework\View\Element\UiComponent\DataProvider\SearchResult;

class Collection extends SearchResult
{
    protected function _initSelect(): self
    {
        parent::_initSelect();
        return $this;
    }
}
```

Register the grid collection in `etc/di.xml`:

```xml
<type name="VendorName\ModuleName\Model\ResourceModel\CustomEntity\Grid\Collection">
    <arguments>
        <argument name="mainTable" xsi:type="string">vendorname_custom_entity</argument>
        <argument name="resourceModel" xsi:type="string">
            VendorName\ModuleName\Model\ResourceModel\CustomEntity
        </argument>
    </arguments>
</type>
```

### Actions Column

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Ui\Component\Listing\Column;

use Magento\Framework\UrlInterface;
use Magento\Framework\View\Element\UiComponent\ContextInterface;
use Magento\Framework\View\Element\UiComponentFactory;
use Magento\Ui\Component\Listing\Columns\Column;

class Actions extends Column
{
    public function __construct(
        ContextInterface $context,
        UiComponentFactory $uiComponentFactory,
        private readonly UrlInterface $urlBuilder,
        array $components = [],
        array $data = []
    ) {
        parent::__construct($context, $uiComponentFactory, $components, $data);
    }

    public function prepareDataSource(array $dataSource): array
    {
        if (isset($dataSource['data']['items'])) {
            foreach ($dataSource['data']['items'] as &$item) {
                if (isset($item['entity_id'])) {
                    $item[$this->getData('name')] = [
                        'edit' => [
                            'href' => $this->urlBuilder->getUrl(
                                'vendorname_module/entity/edit',
                                ['entity_id' => $item['entity_id']]
                            ),
                            'label' => __('Edit'),
                        ],
                        'delete' => [
                            'href' => $this->urlBuilder->getUrl(
                                'vendorname_module/entity/delete',
                                ['entity_id' => $item['entity_id']]
                            ),
                            'label' => __('Delete'),
                            'confirm' => [
                                'title' => __('Delete'),
                                'message' => __('Are you sure you want to delete this entity?'),
                            ],
                        ],
                    ];
                }
            }
        }

        return $dataSource;
    }
}
```

## Admin Forms with UI Components

### Form Layout XML

Create `view/adminhtml/layout/vendorname_module_entity_edit.xml`:

```xml
<?xml version="1.0"?>
<page xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:noNamespaceSchemaLocation="urn:magento:framework:View/Layout/etc/page_configuration.xsd">
    <body>
        <referenceContainer name="content">
            <uiComponent name="vendorname_module_entity_form"/>
        </referenceContainer>
    </body>
</page>
```

### Form UI Component XML

Create `view/adminhtml/ui_component/vendorname_module_entity_form.xml`:

```xml
<?xml version="1.0"?>
<form xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Ui:etc/ui_configuration.xsd">
    <argument name="data" xsi:type="array">
        <item name="js_config" xsi:type="array">
            <item name="provider" xsi:type="string">
                vendorname_module_entity_form.vendorname_module_entity_form_data_source
            </item>
        </item>
        <item name="template" xsi:type="string">templates/form/collapsible</item>
    </argument>

    <settings>
        <buttons>
            <button name="back" class="VendorName\ModuleName\Block\Adminhtml\Entity\BackButton"/>
            <button name="delete" class="VendorName\ModuleName\Block\Adminhtml\Entity\DeleteButton"/>
            <button name="save" class="VendorName\ModuleName\Block\Adminhtml\Entity\SaveButton"/>
            <button name="save_and_continue"
                    class="VendorName\ModuleName\Block\Adminhtml\Entity\SaveAndContinueButton"/>
        </buttons>
        <namespace>vendorname_module_entity_form</namespace>
        <dataScope>data</dataScope>
        <deps>
            <dep>vendorname_module_entity_form.vendorname_module_entity_form_data_source</dep>
        </deps>
    </settings>

    <dataSource name="vendorname_module_entity_form_data_source">
        <argument name="data" xsi:type="array">
            <item name="js_config" xsi:type="array">
                <item name="component" xsi:type="string">Magento_Ui/js/form/provider</item>
            </item>
        </argument>
        <settings>
            <submitUrl path="vendorname_module/entity/save"/>
        </settings>
        <dataProvider class="VendorName\ModuleName\Ui\DataProvider\EntityDataProvider"
                      name="vendorname_module_entity_form_data_source">
            <settings>
                <requestFieldName>entity_id</requestFieldName>
                <primaryFieldName>entity_id</primaryFieldName>
            </settings>
        </dataProvider>
    </dataSource>

    <fieldset name="general">
        <settings>
            <label translate="true">General Information</label>
        </settings>
        <field name="entity_id" formElement="hidden">
            <settings>
                <dataType>text</dataType>
            </settings>
        </field>
        <field name="name" formElement="input">
            <settings>
                <dataType>text</dataType>
                <label translate="true">Name</label>
                <validation>
                    <rule name="required-entry" xsi:type="boolean">true</rule>
                </validation>
            </settings>
        </field>
        <field name="email" formElement="input">
            <settings>
                <dataType>text</dataType>
                <label translate="true">Email</label>
                <validation>
                    <rule name="validate-email" xsi:type="boolean">true</rule>
                </validation>
            </settings>
        </field>
        <field name="status" formElement="select">
            <settings>
                <dataType>int</dataType>
                <label translate="true">Status</label>
            </settings>
            <formElements>
                <select>
                    <settings>
                        <options class="VendorName\ModuleName\Model\Config\Source\Status"/>
                    </settings>
                </select>
            </formElements>
        </field>
    </fieldset>
</form>
```

## Admin Menus (menu.xml)

Declare admin menu items in `etc/adminhtml/menu.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Backend:etc/menu.xsd">
    <menu>
        <!-- Top-level menu item -->
        <add id="VendorName_ModuleName::main_menu"
             title="Vendor Module"
             module="VendorName_ModuleName"
             sortOrder="50"
             resource="VendorName_ModuleName::main_menu"/>

        <!-- Sub-menu item -->
        <add id="VendorName_ModuleName::entity"
             title="Custom Entities"
             module="VendorName_ModuleName"
             sortOrder="10"
             parent="VendorName_ModuleName::main_menu"
             action="vendorname_module/entity/index"
             resource="VendorName_ModuleName::entity_view"/>

        <!-- Add under existing Magento menu -->
        <add id="VendorName_ModuleName::under_catalog"
             title="Custom Feature"
             module="VendorName_ModuleName"
             sortOrder="100"
             parent="Magento_Catalog::catalog"
             action="vendorname_module/feature/index"
             resource="VendorName_ModuleName::feature_view"/>
    </menu>
</config>
```

## ACL (acl.xml)

Define access control permissions in `etc/acl.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:framework:Acl/etc/acl.xsd">
    <acl>
        <resources>
            <resource id="Magento_Backend::admin">
                <resource id="VendorName_ModuleName::main_menu"
                          title="Vendor Module"
                          sortOrder="50">
                    <resource id="VendorName_ModuleName::entity_view"
                              title="View Entities"
                              sortOrder="10"/>
                    <resource id="VendorName_ModuleName::entity_manage"
                              title="Manage Entities"
                              sortOrder="20"/>
                </resource>
                <resource id="Magento_Backend::stores">
                    <resource id="Magento_Backend::stores_settings">
                        <resource id="Magento_Config::config">
                            <resource id="VendorName_ModuleName::config"
                                      title="Vendor Module Configuration"
                                      sortOrder="100"/>
                        </resource>
                    </resource>
                </resource>
            </resource>
        </resources>
    </acl>
</config>
```

ACL resources appear in System > Permissions > User Roles, where admins can grant or deny access to each resource.

## System Configuration (system.xml)

Define admin configuration fields in `etc/adminhtml/system.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Config:etc/system_file.xsd">
    <system>
        <tab id="vendorname" translate="label" sortOrder="200">
            <label>Vendor Name</label>
        </tab>
        <section id="vendorname_module" translate="label" sortOrder="10"
                 showInDefault="1" showInWebsite="1" showInStore="1">
            <label>Module Settings</label>
            <tab>vendorname</tab>
            <resource>VendorName_ModuleName::config</resource>
            <group id="general" translate="label" sortOrder="10"
                   showInDefault="1" showInWebsite="1" showInStore="1">
                <label>General Settings</label>
                <field id="enabled" translate="label comment" type="select" sortOrder="10"
                       showInDefault="1" showInWebsite="1" showInStore="1">
                    <label>Enabled</label>
                    <source_model>Magento\Config\Model\Config\Source\Yesno</source_model>
                    <comment>Enable or disable the module</comment>
                </field>
                <field id="title" translate="label" type="text" sortOrder="20"
                       showInDefault="1" showInWebsite="1" showInStore="1">
                    <label>Title</label>
                    <validate>required-entry</validate>
                </field>
            </group>
            <group id="api" translate="label" sortOrder="20"
                   showInDefault="1" showInWebsite="0" showInStore="0">
                <label>API Settings</label>
                <field id="key" translate="label" type="obscure" sortOrder="10"
                       showInDefault="1" showInWebsite="0" showInStore="0">
                    <label>API Key</label>
                    <backend_model>Magento\Config\Model\Config\Backend\Encrypted</backend_model>
                </field>
                <field id="mode" translate="label" type="select" sortOrder="20"
                       showInDefault="1" showInWebsite="0" showInStore="0">
                    <label>Mode</label>
                    <source_model>VendorName\ModuleName\Model\Config\Source\Mode</source_model>
                </field>
            </group>
        </section>
    </system>
</config>
```

Set default values in `etc/config.xml`:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Store:etc/config.xsd">
    <default>
        <vendorname_module>
            <general>
                <enabled>1</enabled>
                <title>Default Title</title>
            </general>
            <api>
                <mode>sandbox</mode>
            </api>
        </vendorname_module>
    </default>
</config>
```

## Admin JavaScript and RequireJS

Admin JavaScript follows the same RequireJS patterns as the frontend. Create modules in `view/adminhtml/web/js/`:

```javascript
// view/adminhtml/web/js/custom-component.js
define([
    'jquery',
    'Magento_Ui/js/modal/modal',
    'mage/translate'
], function ($, modal, $t) {
    'use strict';

    return function (config, element) {
        var options = {
            type: 'popup',
            responsive: true,
            title: $t('Custom Dialog'),
            buttons: [{
                text: $t('Confirm'),
                class: 'action primary',
                click: function () {
                    this.closeModal();
                }
            }]
        };

        modal(options, $(element));
    };
});
```

Register RequireJS mappings in `view/adminhtml/requirejs-config.js`:

```javascript
var config = {
    map: {
        '*': {
            vendornameCustomComponent: 'VendorName_ModuleName/js/custom-component'
        }
    }
};
```
