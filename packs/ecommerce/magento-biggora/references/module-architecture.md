# Magento 2 Module Architecture

## Module Directory Structure

A Magento 2 module follows a strict directory convention. Each directory has a specific purpose, and Magento discovers functionality based on the presence of files in these directories.

```
app/code/VendorName/ModuleName/
├── Api/                          # Service contract interfaces
│   └── Data/                     # Data interfaces (DTOs)
├── Block/                        # View-layer block classes
│   └── Adminhtml/                # Admin-specific blocks
├── Console/                      # CLI commands
│   └── Command/
├── Controller/                   # HTTP request handlers
│   ├── Adminhtml/                # Admin controllers
│   └── Index/                    # Frontend controllers
├── Cron/                         # Cron job classes
├── etc/                          # Configuration XML files
│   ├── adminhtml/                # Admin-scoped config
│   │   ├── di.xml
│   │   ├── routes.xml
│   │   ├── menu.xml
│   │   └── system.xml
│   ├── frontend/                 # Frontend-scoped config
│   │   ├── di.xml
│   │   ├── routes.xml
│   │   └── events.xml
│   ├── webapi_rest/              # REST API-scoped config
│   │   └── di.xml
│   ├── graphql/                  # GraphQL-scoped config
│   │   └── di.xml
│   ├── acl.xml                   # Access control list
│   ├── config.xml                # Default config values
│   ├── crontab.xml               # Cron schedule definitions
│   ├── db_schema.xml             # Declarative database schema
│   ├── db_schema_whitelist.json  # Schema whitelist for upgrades
│   ├── di.xml                    # Global dependency injection
│   ├── events.xml                # Global event observers
│   ├── module.xml                # Module declaration
│   ├── webapi.xml                # REST/SOAP API routes
│   └── widget.xml                # Widget declarations
├── Helper/                       # Helper classes (use sparingly)
├── Model/                        # Business logic and data models
│   ├── ResourceModel/            # Database interaction
│   │   └── ModelName/
│   │       └── Collection.php    # Collection class
│   └── Config/
│       └── Source/               # Config source models
├── Observer/                     # Event observer classes
├── Plugin/                       # Plugin (interceptor) classes
├── Setup/                        # Legacy setup scripts
│   ├── InstallSchema.php
│   ├── UpgradeSchema.php
│   ├── InstallData.php
│   ├── UpgradeData.php
│   └── Patch/
│       ├── Data/                 # Data patch classes
│       └── Schema/               # Schema patch classes
├── Test/                         # Tests
│   ├── Unit/
│   ├── Integration/
│   └── Mftf/                    # Magento Functional Testing Framework
├── Ui/                           # UI component data providers and modifiers
│   └── Component/
│       └── Listing/
│           └── Column/
├── view/                         # View layer assets
│   ├── adminhtml/                # Admin view files
│   │   ├── layout/              # Admin layout XML
│   │   ├── templates/           # Admin .phtml templates
│   │   ├── ui_component/        # Admin UI component XML
│   │   └── web/                 # Admin JS, CSS, images
│   ├── base/                    # Shared between areas
│   │   └── web/
│   └── frontend/                # Storefront view files
│       ├── layout/              # Frontend layout XML
│       ├── templates/           # Frontend .phtml templates
│       └── web/                 # Frontend JS, CSS, images
├── ViewModel/                    # View models (preferred over helpers)
├── composer.json                 # Composer package definition
└── registration.php              # Module registration
```

## registration.php

This file registers the module with the Magento component registrar. It must exist at the module root and is autoloaded by Composer.

```php
<?php
declare(strict_types=1);

use Magento\Framework\Component\ComponentRegistrar;

ComponentRegistrar::register(
    ComponentRegistrar::MODULE,
    'VendorName_ModuleName',
    __DIR__
);
```

The first argument specifies the component type (MODULE, THEME, LANGUAGE, LIBRARY). The second argument is the module name in `VendorName_ModuleName` format. The third argument is the filesystem path to the module root.

## etc/module.xml

Declares the module name and optional load-order dependencies.

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:framework:Module/etc/module.xsd">
    <module name="VendorName_ModuleName">
        <sequence>
            <module name="Magento_Store"/>
            <module name="Magento_Catalog"/>
        </sequence>
    </module>
</config>
```

The `<sequence>` node lists modules that must load before this module. Use sequence to ensure DI preferences, schema changes, and event observers from dependency modules are available. Only list direct dependencies; transitive dependencies are resolved automatically.

Do not confuse module sequence with Composer dependencies. Sequence controls the order in which Magento processes module configuration files. Composer dependencies control which packages must be installed. Both are needed: Composer ensures the code is present, and sequence ensures configuration loads in the correct order.

## composer.json for Modules

Every distributable module must have a `composer.json` at its root:

```json
{
    "name": "vendorname/module-modulename",
    "description": "Module description",
    "type": "magento2-module",
    "version": "1.0.0",
    "license": ["OSL-3.0"],
    "require": {
        "php": "~8.1|~8.2|~8.3",
        "magento/framework": ">=103.0",
        "magento/module-store": ">=101.0",
        "magento/module-catalog": ">=104.0"
    },
    "autoload": {
        "files": [
            "registration.php"
        ],
        "psr-4": {
            "VendorName\\ModuleName\\": ""
        }
    }
}
```

Key fields:

- `type` must be `magento2-module`. Magento's Composer installer uses this to place the module in the correct directory.
- `require` lists Composer-level dependencies. Use `magento/framework` for framework classes and `magento/module-*` for specific module dependencies.
- `autoload.files` ensures `registration.php` runs during Composer autoload.
- `autoload.psr-4` maps the module namespace to the module root directory.

## Module Dependencies and Sequence

Magento distinguishes between hard and soft dependencies:

**Hard dependencies** -- The module cannot function without the dependency. Declare hard dependencies in both `composer.json` (require section) and `module.xml` (sequence). Example: a payment module depends on `Magento_Payment` and `Magento_Sales`.

**Soft dependencies** -- The module provides enhanced functionality when the dependency is present but works without it. Declare soft dependencies only in `module.xml` sequence (to control load order when both are present) and in `composer.json` under `suggest`. Example: a module that optionally integrates with `Magento_Wishlist`.

Test modules with soft dependencies disabled to verify graceful degradation. Use `class_exists()` or interface checks to detect the presence of optional modules at runtime.

## Setup Scripts (Legacy)

Magento 2 originally used versioned setup scripts to manage database schema and data. These classes reside in the `Setup/` directory:

### InstallSchema

Runs once when the module is first installed. Creates database tables using `SchemaSetupInterface`:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Setup;

use Magento\Framework\Setup\InstallSchemaInterface;
use Magento\Framework\Setup\ModuleContextInterface;
use Magento\Framework\Setup\SchemaSetupInterface;
use Magento\Framework\DB\Ddl\Table;

class InstallSchema implements InstallSchemaInterface
{
    public function install(SchemaSetupInterface $setup, ModuleContextInterface $context): void
    {
        $setup->startSetup();

        $table = $setup->getConnection()->newTable(
            $setup->getTable('vendorname_custom_entity')
        )->addColumn(
            'entity_id',
            Table::TYPE_INTEGER,
            null,
            ['identity' => true, 'unsigned' => true, 'nullable' => false, 'primary' => true],
            'Entity ID'
        )->addColumn(
            'name',
            Table::TYPE_TEXT,
            255,
            ['nullable' => false],
            'Name'
        )->addColumn(
            'created_at',
            Table::TYPE_TIMESTAMP,
            null,
            ['nullable' => false, 'default' => Table::TIMESTAMP_INIT],
            'Created At'
        )->setComment('Custom Entity Table');

        $setup->getConnection()->createTable($table);
        $setup->endSetup();
    }
}
```

### UpgradeSchema

Runs when the module version in `module.xml` is higher than the version in the database. Check the version to apply incremental changes:

```php
public function upgrade(SchemaSetupInterface $setup, ModuleContextInterface $context): void
{
    $setup->startSetup();

    if (version_compare($context->getVersion(), '1.1.0', '<')) {
        $setup->getConnection()->addColumn(
            $setup->getTable('vendorname_custom_entity'),
            'status',
            [
                'type' => Table::TYPE_SMALLINT,
                'nullable' => false,
                'default' => 1,
                'comment' => 'Status'
            ]
        );
    }

    $setup->endSetup();
}
```

### InstallData and UpgradeData

Work identically to InstallSchema/UpgradeSchema but use `ModuleDataSetupInterface` to insert or modify data rather than schema.

## Declarative Schema (db_schema.xml)

Starting with Magento 2.3, declarative schema replaces InstallSchema/UpgradeSchema. Declare the desired database state in `etc/db_schema.xml`, and Magento computes and applies the diff:

```xml
<?xml version="1.0"?>
<schema xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:framework:Setup/Declaration/Schema/etc/schema.xsd">
    <table name="vendorname_custom_entity" resource="default" engine="innodb" comment="Custom Entity Table">
        <column xsi:type="int" name="entity_id" unsigned="true" nullable="false" identity="true"
                comment="Entity ID"/>
        <column xsi:type="varchar" name="name" nullable="false" length="255" comment="Name"/>
        <column xsi:type="varchar" name="email" nullable="true" length="255" comment="Email"/>
        <column xsi:type="smallint" name="status" unsigned="true" nullable="false" default="1"
                comment="Status"/>
        <column xsi:type="decimal" name="price" precision="12" scale="4" nullable="true"
                comment="Price"/>
        <column xsi:type="timestamp" name="created_at" nullable="false" default="CURRENT_TIMESTAMP"
                comment="Created At"/>
        <column xsi:type="timestamp" name="updated_at" nullable="false" default="CURRENT_TIMESTAMP"
                on_update="true" comment="Updated At"/>
        <constraint xsi:type="primary" referenceId="PRIMARY">
            <column name="entity_id"/>
        </constraint>
        <index referenceId="VENDORNAME_CUSTOM_ENTITY_EMAIL" indexType="btree">
            <column name="email"/>
        </index>
        <index referenceId="VENDORNAME_CUSTOM_ENTITY_STATUS" indexType="btree">
            <column name="status"/>
        </index>
    </table>
</schema>
```

### Foreign Keys in Declarative Schema

```xml
<constraint xsi:type="foreign"
            referenceId="VENDORNAME_CUSTOM_ENTITY_STORE_ID_STORE_STORE_ID"
            table="vendorname_custom_entity"
            column="store_id"
            referenceTable="store"
            referenceColumn="store_id"
            onDelete="CASCADE"/>
```

### Whitelist Generation

After modifying `db_schema.xml`, generate the whitelist file that tracks safe-to-apply changes:

```bash
bin/magento setup:db-declaration:generate-whitelist --module-name=VendorName_ModuleName
```

This creates or updates `etc/db_schema_whitelist.json`. Commit this file to version control. Without it, Magento refuses to drop columns or tables to prevent accidental data loss.

## Data Patches

Data patches replace `InstallData` and `UpgradeData` scripts. They run once and are tracked by class name:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Setup\Patch\Data;

use Magento\Framework\Setup\ModuleDataSetupInterface;
use Magento\Framework\Setup\Patch\DataPatchInterface;
use Magento\Framework\Setup\Patch\PatchRevertableInterface;

class AddDefaultConfiguration implements DataPatchInterface, PatchRevertableInterface
{
    public function __construct(
        private readonly ModuleDataSetupInterface $moduleDataSetup
    ) {
    }

    public function apply(): self
    {
        $this->moduleDataSetup->startSetup();

        $this->moduleDataSetup->getConnection()->insert(
            $this->moduleDataSetup->getTable('core_config_data'),
            [
                'scope' => 'default',
                'scope_id' => 0,
                'path' => 'vendorname_module/general/enabled',
                'value' => '1'
            ]
        );

        $this->moduleDataSetup->endSetup();

        return $this;
    }

    public function revert(): void
    {
        $this->moduleDataSetup->startSetup();

        $this->moduleDataSetup->getConnection()->delete(
            $this->moduleDataSetup->getTable('core_config_data'),
            ['path = ?' => 'vendorname_module/general/enabled']
        );

        $this->moduleDataSetup->endSetup();
    }

    public static function getDependencies(): array
    {
        return [];
    }

    public function getAliases(): array
    {
        return [];
    }
}
```

`getDependencies()` returns an array of other data patch class names that must run before this patch. `getAliases()` returns previous class names if the patch was renamed.

## Schema Patches

Schema patches work the same as data patches but implement `SchemaPatchInterface` and use `SchemaSetupInterface`:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Setup\Patch\Schema;

use Magento\Framework\Setup\SchemaSetupInterface;
use Magento\Framework\Setup\Patch\SchemaPatchInterface;

class AddIndexToCustomTable implements SchemaPatchInterface
{
    public function __construct(
        private readonly SchemaSetupInterface $schemaSetup
    ) {
    }

    public function apply(): self
    {
        $this->schemaSetup->startSetup();

        $this->schemaSetup->getConnection()->addIndex(
            $this->schemaSetup->getTable('vendorname_custom_entity'),
            $this->schemaSetup->getIdxName('vendorname_custom_entity', ['name']),
            ['name']
        );

        $this->schemaSetup->endSetup();

        return $this;
    }

    public static function getDependencies(): array
    {
        return [];
    }

    public function getAliases(): array
    {
        return [];
    }
}
```

## Service Contracts (API Interfaces)

Service contracts provide a stable, versioned API for module functionality. They consist of two layers:

### Data Interfaces (DTOs)

Define the data structure exposed by the module. Place in `Api/Data/`:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Api\Data;

interface CustomEntityInterface
{
    public const ENTITY_ID = 'entity_id';
    public const NAME = 'name';
    public const EMAIL = 'email';
    public const STATUS = 'status';
    public const CREATED_AT = 'created_at';

    public function getEntityId(): ?int;
    public function setEntityId(int $entityId): self;
    public function getName(): string;
    public function setName(string $name): self;
    public function getEmail(): ?string;
    public function setEmail(?string $email): self;
    public function getStatus(): int;
    public function setStatus(int $status): self;
    public function getCreatedAt(): ?string;
}
```

### Search Results Interface

For list operations, define a search results interface:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Api\Data;

use Magento\Framework\Api\SearchResultsInterface;

interface CustomEntitySearchResultsInterface extends SearchResultsInterface
{
    /**
     * @return \VendorName\ModuleName\Api\Data\CustomEntityInterface[]
     */
    public function getItems(): array;

    /**
     * @param \VendorName\ModuleName\Api\Data\CustomEntityInterface[] $items
     * @return $this
     */
    public function setItems(array $items): self;
}
```

### Repository Interface

Define CRUD operations in a repository interface in `Api/`:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Api;

use VendorName\ModuleName\Api\Data\CustomEntityInterface;
use VendorName\ModuleName\Api\Data\CustomEntitySearchResultsInterface;
use Magento\Framework\Api\SearchCriteriaInterface;
use Magento\Framework\Exception\LocalizedException;
use Magento\Framework\Exception\NoSuchEntityException;

interface CustomEntityRepositoryInterface
{
    /**
     * @throws NoSuchEntityException
     */
    public function getById(int $entityId): CustomEntityInterface;

    /**
     * @throws LocalizedException
     */
    public function save(CustomEntityInterface $entity): CustomEntityInterface;

    /**
     * @throws LocalizedException
     */
    public function delete(CustomEntityInterface $entity): bool;

    public function deleteById(int $entityId): bool;

    public function getList(SearchCriteriaInterface $searchCriteria): CustomEntitySearchResultsInterface;
}
```

### Repository Implementation

The repository implementation uses the resource model and collection factory to interact with the database:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model;

use VendorName\ModuleName\Api\CustomEntityRepositoryInterface;
use VendorName\ModuleName\Api\Data\CustomEntityInterface;
use VendorName\ModuleName\Api\Data\CustomEntitySearchResultsInterface;
use VendorName\ModuleName\Api\Data\CustomEntitySearchResultsInterfaceFactory;
use VendorName\ModuleName\Model\ResourceModel\CustomEntity as ResourceCustomEntity;
use VendorName\ModuleName\Model\ResourceModel\CustomEntity\CollectionFactory;
use Magento\Framework\Api\SearchCriteria\CollectionProcessorInterface;
use Magento\Framework\Api\SearchCriteriaInterface;
use Magento\Framework\Exception\CouldNotDeleteException;
use Magento\Framework\Exception\CouldNotSaveException;
use Magento\Framework\Exception\NoSuchEntityException;

class CustomEntityRepository implements CustomEntityRepositoryInterface
{
    public function __construct(
        private readonly ResourceCustomEntity $resource,
        private readonly CustomEntityFactory $entityFactory,
        private readonly CollectionFactory $collectionFactory,
        private readonly CustomEntitySearchResultsInterfaceFactory $searchResultsFactory,
        private readonly CollectionProcessorInterface $collectionProcessor
    ) {
    }

    public function getById(int $entityId): CustomEntityInterface
    {
        $entity = $this->entityFactory->create();
        $this->resource->load($entity, $entityId);

        if (!$entity->getEntityId()) {
            throw new NoSuchEntityException(
                __('The entity with ID "%1" does not exist.', $entityId)
            );
        }

        return $entity;
    }

    public function save(CustomEntityInterface $entity): CustomEntityInterface
    {
        try {
            $this->resource->save($entity);
        } catch (\Exception $exception) {
            throw new CouldNotSaveException(
                __('Could not save the entity: %1', $exception->getMessage())
            );
        }

        return $entity;
    }

    public function delete(CustomEntityInterface $entity): bool
    {
        try {
            $this->resource->delete($entity);
        } catch (\Exception $exception) {
            throw new CouldNotDeleteException(
                __('Could not delete the entity: %1', $exception->getMessage())
            );
        }

        return true;
    }

    public function deleteById(int $entityId): bool
    {
        return $this->delete($this->getById($entityId));
    }

    public function getList(SearchCriteriaInterface $searchCriteria): CustomEntitySearchResultsInterface
    {
        $collection = $this->collectionFactory->create();
        $this->collectionProcessor->process($searchCriteria, $collection);

        $searchResults = $this->searchResultsFactory->create();
        $searchResults->setSearchCriteria($searchCriteria);
        $searchResults->setItems($collection->getItems());
        $searchResults->setTotalCount($collection->getSize());

        return $searchResults;
    }
}
```

### Model, Resource Model, and Collection

**Model** (domain entity):

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model;

use VendorName\ModuleName\Api\Data\CustomEntityInterface;
use Magento\Framework\Model\AbstractModel;

class CustomEntity extends AbstractModel implements CustomEntityInterface
{
    protected function _construct(): void
    {
        $this->_init(\VendorName\ModuleName\Model\ResourceModel\CustomEntity::class);
    }

    public function getEntityId(): ?int
    {
        return $this->getData(self::ENTITY_ID) ? (int) $this->getData(self::ENTITY_ID) : null;
    }

    public function setEntityId($entityId): self
    {
        return $this->setData(self::ENTITY_ID, $entityId);
    }

    public function getName(): string
    {
        return (string) $this->getData(self::NAME);
    }

    public function setName(string $name): self
    {
        return $this->setData(self::NAME, $name);
    }

    public function getEmail(): ?string
    {
        return $this->getData(self::EMAIL);
    }

    public function setEmail(?string $email): self
    {
        return $this->setData(self::EMAIL, $email);
    }

    public function getStatus(): int
    {
        return (int) $this->getData(self::STATUS);
    }

    public function setStatus(int $status): self
    {
        return $this->setData(self::STATUS, $status);
    }

    public function getCreatedAt(): ?string
    {
        return $this->getData(self::CREATED_AT);
    }
}
```

**Resource Model** (database interaction):

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model\ResourceModel;

use Magento\Framework\Model\ResourceModel\Db\AbstractDb;

class CustomEntity extends AbstractDb
{
    protected function _construct(): void
    {
        $this->_init('vendorname_custom_entity', 'entity_id');
    }
}
```

**Collection** (query builder):

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model\ResourceModel\CustomEntity;

use VendorName\ModuleName\Model\CustomEntity as Model;
use VendorName\ModuleName\Model\ResourceModel\CustomEntity as ResourceModel;
use Magento\Framework\Model\ResourceModel\Db\Collection\AbstractCollection;

class Collection extends AbstractCollection
{
    protected function _construct(): void
    {
        $this->_init(Model::class, ResourceModel::class);
    }
}
```

Register the repository in `etc/di.xml`:

```xml
<preference for="VendorName\ModuleName\Api\CustomEntityRepositoryInterface"
            type="VendorName\ModuleName\Model\CustomEntityRepository"/>
<preference for="VendorName\ModuleName\Api\Data\CustomEntityInterface"
            type="VendorName\ModuleName\Model\CustomEntity"/>
<preference for="VendorName\ModuleName\Api\Data\CustomEntitySearchResultsInterface"
            type="Magento\Framework\Api\SearchResults"/>
```
