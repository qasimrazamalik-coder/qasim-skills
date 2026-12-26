# Magento 2 Storefront Layout XML

## Layout XML System

Magento's layout XML system defines the structure of every page in both the storefront and admin panel. Layout files control which blocks (PHP classes) render which templates (.phtml files) and where they appear on the page. The system uses a cascading merge approach -- multiple layout files from different modules combine to produce the final page structure.

### Core Concepts

- **Page layout** -- Defines the overall page structure (1-column, 2-columns-left, 2-columns-right, 3-columns, empty). Set via `<page layout="1column">`.
- **Container** -- An HTML wrapper element (div, header, footer) that holds blocks. Containers have no associated PHP class; they only provide structure.
- **Block** -- A PHP class that renders a template. Blocks contain the logic for preparing data that templates display.
- **Reference** -- A pointer to a named container or block defined elsewhere, used to add children, modify attributes, or remove elements.
- **Move** -- Relocate a block or container from one parent to another.
- **Remove** -- Suppress a block or container so it does not render.

## Layout Handles and Updates

Layout handles are identifiers that map to specific pages or conditions. Magento loads all matching layout files and merges them.

### Default Handle

`default.xml` applies to every page. Use it for elements that appear site-wide (header, footer, global scripts):

```xml
<?xml version="1.0"?>
<page xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:noNamespaceSchemaLocation="urn:magento:framework:View/Layout/etc/page_configuration.xsd">
    <body>
        <referenceContainer name="header.container">
            <block class="VendorName\ModuleName\Block\Header\Banner"
                   name="vendorname.header.banner"
                   template="VendorName_ModuleName::header/banner.phtml"/>
        </referenceContainer>
    </body>
</page>
```

### Route-Based Handles

Handle format: `<routeId>_<controllerName>_<actionName>`. Examples:

| Handle | Page |
|---|---|
| `catalog_product_view` | Product detail page |
| `catalog_category_view` | Category listing page |
| `checkout_index_index` | Checkout page |
| `checkout_cart_index` | Cart page |
| `cms_index_index` | CMS home page |
| `customer_account_login` | Customer login page |
| `customer_account_index` | Customer account dashboard |

### Custom Layout Handle

Create a layout file matching the controller route. For a controller at `VendorName/ModuleName/Controller/Custom/Page.php` with route `vendorname_module`:

File: `view/frontend/layout/vendorname_module_custom_page.xml`

```xml
<?xml version="1.0"?>
<page xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      layout="1column"
      xsi:noNamespaceSchemaLocation="urn:magento:framework:View/Layout/etc/page_configuration.xsd">
    <head>
        <title>Custom Page Title</title>
        <css src="VendorName_ModuleName::css/custom-page.css"/>
    </head>
    <body>
        <referenceContainer name="content">
            <block class="VendorName\ModuleName\Block\Custom\Page"
                   name="vendorname.custom.page"
                   template="VendorName_ModuleName::custom/page.phtml">
                <arguments>
                    <argument name="view_model" xsi:type="object">
                        VendorName\ModuleName\ViewModel\CustomPageViewModel
                    </argument>
                </arguments>
            </block>
        </referenceContainer>
    </body>
</page>
```

## Layout Instructions

### Adding Blocks

```xml
<referenceContainer name="content">
    <block class="VendorName\ModuleName\Block\Widget"
           name="vendorname.widget"
           template="VendorName_ModuleName::widget.phtml"
           before="-"
           cacheable="true">
        <arguments>
            <argument name="title" xsi:type="string" translate="true">Widget Title</argument>
            <argument name="max_items" xsi:type="number">5</argument>
        </arguments>
    </block>
</referenceContainer>
```

Attributes:
- `class` -- Block PHP class (optional; defaults to `Magento\Framework\View\Element\Template`).
- `name` -- Unique block name.
- `template` -- Template file in `Module::path/to/template.phtml` format.
- `before` -- Place before this sibling block. Use `-` for first position.
- `after` -- Place after this sibling block. Use `-` for last position.
- `cacheable` -- Whether the block output can be cached (default `true`). Set to `false` only for dynamic blocks like cart or customer-specific content.

### Moving Blocks

```xml
<move element="vendorname.widget"
      destination="sidebar.main"
      before="catalog.leftnav"
      after="-"/>
```

### Removing Blocks

```xml
<referenceBlock name="catalog.compare.sidebar" remove="true"/>
<referenceContainer name="sidebar.additional" remove="true"/>
```

### Adding CSS and JavaScript

```xml
<head>
    <css src="VendorName_ModuleName::css/styles.css"/>
    <script src="VendorName_ModuleName::js/custom.js"/>
    <link src="https://fonts.googleapis.com/css?family=Open+Sans" rel="stylesheet" src_type="url"/>
</head>
```

### Removing CSS and JavaScript

```xml
<head>
    <remove src="css/print.css"/>
    <remove src="Magento_Swatches::css/swatches.css"/>
</head>
```

## Block Classes and Templates

### Block Class

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Block\Custom;

use Magento\Framework\View\Element\Template;
use Magento\Framework\View\Element\Template\Context;
use VendorName\ModuleName\Api\CustomEntityRepositoryInterface;
use Magento\Framework\Api\SearchCriteriaBuilder;

class Page extends Template
{
    public function __construct(
        Context $context,
        private readonly CustomEntityRepositoryInterface $repository,
        private readonly SearchCriteriaBuilder $searchCriteriaBuilder,
        array $data = []
    ) {
        parent::__construct($context, $data);
    }

    public function getEntities(): array
    {
        $searchCriteria = $this->searchCriteriaBuilder
            ->addFilter('status', 1)
            ->setPageSize($this->getData('max_items') ?: 10)
            ->create();

        return $this->repository->getList($searchCriteria)->getItems();
    }

    public function getFormAction(): string
    {
        return $this->getUrl('vendorname_module/custom/submit');
    }
}
```

### Template File (.phtml)

Create `view/frontend/templates/custom/page.phtml`:

```php
<?php
/** @var \VendorName\ModuleName\Block\Custom\Page $block */
/** @var \Magento\Framework\Escaper $escaper */
?>
<div class="vendorname-custom-page">
    <h2><?= $escaper->escapeHtml(__('Custom Entities')) ?></h2>

    <?php $entities = $block->getEntities(); ?>
    <?php if (!empty($entities)): ?>
        <ul class="entity-list">
            <?php foreach ($entities as $entity): ?>
                <li class="entity-item">
                    <span class="entity-name">
                        <?= $escaper->escapeHtml($entity->getName()) ?>
                    </span>
                    <?php if ($entity->getEmail()): ?>
                        <span class="entity-email">
                            <?= $escaper->escapeHtml($entity->getEmail()) ?>
                        </span>
                    <?php endif; ?>
                </li>
            <?php endforeach; ?>
        </ul>
    <?php else: ?>
        <p><?= $escaper->escapeHtml(__('No entities found.')) ?></p>
    <?php endif; ?>
</div>
```

### ViewModel Pattern (Preferred)

ViewModels decouple data logic from blocks. Inject a ViewModel via layout XML arguments instead of adding methods to the block class:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\ViewModel;

use Magento\Framework\View\Element\Block\ArgumentInterface;
use VendorName\ModuleName\Api\CustomEntityRepositoryInterface;
use Magento\Framework\Api\SearchCriteriaBuilder;

class CustomPageViewModel implements ArgumentInterface
{
    public function __construct(
        private readonly CustomEntityRepositoryInterface $repository,
        private readonly SearchCriteriaBuilder $searchCriteriaBuilder
    ) {
    }

    public function getActiveEntities(int $limit = 10): array
    {
        $searchCriteria = $this->searchCriteriaBuilder
            ->addFilter('status', 1)
            ->setPageSize($limit)
            ->create();

        return $this->repository->getList($searchCriteria)->getItems();
    }
}
```

Use in template:

```php
<?php
/** @var \Magento\Framework\View\Element\Template $block */
/** @var \VendorName\ModuleName\ViewModel\CustomPageViewModel $viewModel */
/** @var \Magento\Framework\Escaper $escaper */
$viewModel = $block->getData('view_model');
?>
<?php foreach ($viewModel->getActiveEntities(5) as $entity): ?>
    <div><?= $escaper->escapeHtml($entity->getName()) ?></div>
<?php endforeach; ?>
```

## Frontend Themes and Inheritance

Magento themes inherit from parent themes. Custom themes typically extend `Magento/blank` or `Magento/luma`.

### Theme Registration

`app/design/frontend/VendorName/themename/theme.xml`:

```xml
<theme xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
       xsi:noNamespaceSchemaLocation="urn:magento:framework:Config/etc/theme.xsd">
    <title>Vendor Theme Name</title>
    <parent>Magento/blank</parent>
</theme>
```

`app/design/frontend/VendorName/themename/registration.php`:

```php
<?php
use Magento\Framework\Component\ComponentRegistrar;

ComponentRegistrar::register(
    ComponentRegistrar::THEME,
    'frontend/VendorName/themename',
    __DIR__
);
```

### Template Overrides

Override a module's template by placing a file in the theme at the same relative path:

```
app/design/frontend/VendorName/themename/
  VendorName_ModuleName/
    templates/
      custom/
        page.phtml          # Overrides module's view/frontend/templates/custom/page.phtml
  Magento_Catalog/
    templates/
      product/
        view.phtml          # Overrides core product view template
```

### Layout Overrides

Override module layout XML by placing files in the theme:

```
app/design/frontend/VendorName/themename/
  VendorName_ModuleName/
    layout/
      vendorname_module_custom_page.xml
  Magento_Catalog/
    layout/
      catalog_product_view.xml
```

## JavaScript Components

### RequireJS Configuration

Define RequireJS mappings in `view/frontend/requirejs-config.js`:

```javascript
var config = {
    map: {
        '*': {
            'vendornameCustomWidget': 'VendorName_ModuleName/js/custom-widget'
        }
    },
    paths: {
        'vendornameLib': 'VendorName_ModuleName/js/lib/vendor-lib'
    },
    shim: {
        'vendornameLib': {
            deps: ['jquery'],
            exports: 'VendorLib'
        }
    }
};
```

### jQuery UI Widget

Magento uses jQuery UI widgets as a standard component pattern:

```javascript
// view/frontend/web/js/custom-widget.js
define([
    'jquery',
    'jquery-ui-modules/widget',
    'mage/translate'
], function ($, widget, $t) {
    'use strict';

    $.widget('vendorname.customWidget', {
        options: {
            maxItems: 10,
            ajaxUrl: '',
            loadingText: $t('Loading...')
        },

        _create: function () {
            this._bind();
            this._loadData();
        },

        _bind: function () {
            this._on({
                'click [data-action="load-more"]': '_loadMore'
            });
        },

        _loadData: function () {
            var self = this;

            $.ajax({
                url: this.options.ajaxUrl,
                type: 'GET',
                dataType: 'json',
                beforeSend: function () {
                    self.element.trigger('processStart');
                },
                success: function (response) {
                    self._renderItems(response.items);
                },
                complete: function () {
                    self.element.trigger('processStop');
                }
            });
        },

        _loadMore: function (event) {
            event.preventDefault();
            this._loadData();
        },

        _renderItems: function (items) {
            // Render items to DOM
        }
    });

    return $.vendorname.customWidget;
});
```

### KnockoutJS Components

Magento's frontend heavily uses KnockoutJS for dynamic UI components, especially in checkout:

```javascript
// view/frontend/web/js/view/custom-component.js
define([
    'uiComponent',
    'ko',
    'mage/storage',
    'mage/url'
], function (Component, ko, storage, urlBuilder) {
    'use strict';

    return Component.extend({
        defaults: {
            template: 'VendorName_ModuleName/custom-component',
            items: ko.observableArray([]),
            isLoading: ko.observable(false)
        },

        initialize: function () {
            this._super();
            this.loadItems();

            return this;
        },

        loadItems: function () {
            var self = this;
            this.isLoading(true);

            storage.get(
                urlBuilder.build('rest/V1/vendorname-module/entities')
            ).done(function (response) {
                self.items(response.items);
            }).always(function () {
                self.isLoading(false);
            });
        }
    });
});
```

KnockoutJS template `view/frontend/web/template/custom-component.html`:

```html
<div class="vendorname-custom-component" data-bind="visible: items().length > 0">
    <h3 data-bind="i18n: 'Custom Items'"></h3>
    <!-- ko if: isLoading() -->
    <div class="loading-indicator" data-bind="i18n: 'Loading...'"></div>
    <!-- /ko -->
    <ul data-bind="foreach: items">
        <li>
            <span data-bind="text: name"></span>
        </li>
    </ul>
</div>
```

## CSS Preprocessing with Less

Magento uses Less for CSS preprocessing on the blank and luma themes.

### Module CSS

Place Less/CSS files in `view/frontend/web/css/`:

```less
// view/frontend/web/css/source/_module.less
.vendorname-custom-page {
    .entity-list {
        list-style: none;
        padding: 0;
        margin: @indent__base 0;

        .entity-item {
            padding: @indent__s;
            border-bottom: 1px solid @color-gray-light5;

            &:last-child {
                border-bottom: none;
            }

            .entity-name {
                .lib-font-size(16);
                font-weight: @font-weight__bold;
            }

            .entity-email {
                color: @color-gray60;
                .lib-font-size(14);
            }
        }
    }
}
```

### Including CSS in Layout

```xml
<head>
    <css src="VendorName_ModuleName::css/styles.css"/>
</head>
```

For Less files that use Magento's library mixins, include via `_module.less` which is auto-loaded, or reference directly in layout XML.

## Page Configuration vs Page Layout vs Generic Layout

Magento has three types of layout XML files:

- **Page configuration** (`<page>`) -- Used for pages with a full HTML structure (head, body). Most layout files use this.
- **Page layout** (`<layout>`) -- Defines page structure templates (1column, 2columns-left). Located in `page_layout/` directory.
- **Generic layout** (`<layout>`) -- Used for AJAX responses, email templates, and non-page content that does not need a full HTML document.

Use page configuration for all standard storefront and admin pages. Use generic layout for AJAX endpoints that return HTML fragments.
