# Magento 2 Dependency Injection

## Overview

Magento 2 uses constructor-based dependency injection managed by the ObjectManager. All configuration for the DI container lives in `di.xml` files, which are merged across modules and scoped by application area. Understanding DI is fundamental to Magento module development -- every service, model, block, controller, and plugin relies on the DI system for instantiation.

## di.xml Configuration

The `di.xml` file is the central configuration for the dependency injection container. It supports several node types:

### Type Configuration

Configure constructor arguments for a specific class:

```xml
<?xml version="1.0"?>
<config xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:framework:ObjectManager/etc/config.xsd">
    <type name="VendorName\ModuleName\Model\CustomService">
        <arguments>
            <argument name="cacheLifetime" xsi:type="number">3600</argument>
            <argument name="debugMode" xsi:type="boolean">false</argument>
            <argument name="allowedTypes" xsi:type="array">
                <item name="simple" xsi:type="string">simple</item>
                <item name="configurable" xsi:type="string">configurable</item>
            </argument>
            <argument name="logger" xsi:type="object">VendorName\ModuleName\Logger\CustomLogger</argument>
        </arguments>
    </type>
</config>
```

Argument types:
- `xsi:type="string"` -- String literal
- `xsi:type="number"` -- Numeric value
- `xsi:type="boolean"` -- `true` or `false`
- `xsi:type="null"` -- Null value
- `xsi:type="object"` -- Reference to another class (injected via ObjectManager)
- `xsi:type="array"` -- Associative array with nested items
- `xsi:type="const"` -- PHP constant reference (e.g., `VendorName\ModuleName\Model\Source\Status::ENABLED`)
- `xsi:type="init_parameter"` -- Deployment configuration parameter

## Constructor Injection

All dependencies are injected through the constructor. The ObjectManager reads constructor type hints and `di.xml` configuration to resolve dependencies:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model;

use Magento\Framework\App\Config\ScopeConfigInterface;
use Magento\Store\Model\StoreManagerInterface;
use Psr\Log\LoggerInterface;

class CustomService
{
    public function __construct(
        private readonly ScopeConfigInterface $scopeConfig,
        private readonly StoreManagerInterface $storeManager,
        private readonly LoggerInterface $logger,
        private readonly int $cacheLifetime = 3600,
        private readonly bool $debugMode = false,
        private readonly array $allowedTypes = []
    ) {
    }

    public function isEnabled(): bool
    {
        return $this->scopeConfig->isSetFlag(
            'vendorname_module/general/enabled',
            \Magento\Store\Model\ScopeInterface::SCOPE_STORE
        );
    }
}
```

Rules for constructor injection:
- Type-hint interfaces, not concrete classes, whenever possible.
- Place required dependencies before optional ones.
- Use `readonly` promoted properties (PHP 8.1+) for cleaner code.
- Do not call methods in the constructor. Constructors should only assign dependencies.
- Do not inject the ObjectManager. If the ObjectManager is needed, the design is wrong.

## Type Preferences (Interface to Implementation)

Preferences tell the ObjectManager which concrete class to use when an interface is requested:

```xml
<preference for="VendorName\ModuleName\Api\CustomServiceInterface"
            type="VendorName\ModuleName\Model\CustomService"/>
```

When any class type-hints `CustomServiceInterface` in its constructor, the ObjectManager injects an instance of `CustomService`.

### Overriding Core Preferences

Modules can override core preferences to replace Magento's default implementation:

```xml
<preference for="Magento\Catalog\Api\ProductRepositoryInterface"
            type="VendorName\ModuleName\Model\CustomProductRepository"/>
```

The custom class must implement the full interface. This approach is powerful but dangerous -- only one preference can be active per interface. If two modules set different preferences for the same interface, the last one loaded wins (based on module sequence). Prefer plugins over preferences when possible to avoid this conflict.

## Virtual Types

Virtual types create a named variant of an existing class with different constructor arguments without writing a new PHP class:

```xml
<virtualType name="VendorName\ModuleName\Model\VirtualCustomLogger"
             type="Magento\Framework\Logger\Monolog">
    <arguments>
        <argument name="name" xsi:type="string">vendorname_module</argument>
        <argument name="handlers" xsi:type="array">
            <item name="system" xsi:type="object">VendorName\ModuleName\Logger\Handler</item>
        </argument>
    </arguments>
</virtualType>

<!-- Inject the virtual type into a class -->
<type name="VendorName\ModuleName\Model\CustomService">
    <arguments>
        <argument name="logger" xsi:type="object">VendorName\ModuleName\Model\VirtualCustomLogger</argument>
    </arguments>
</type>
```

Virtual types are especially useful for:
- Creating module-specific logger instances with custom handlers
- Configuring different cache backends for different modules
- Creating variants of collection classes with different filters

Virtual types cannot be used in PHP code directly (they have no real class file). They can only be referenced in `di.xml` as argument values or plugin targets.

## Plugin Configuration in di.xml

Plugins (interceptors) are declared in `di.xml`:

```xml
<type name="Magento\Catalog\Api\ProductRepositoryInterface">
    <plugin name="vendorname_module_product_save_plugin"
            type="VendorName\ModuleName\Plugin\ProductRepositorySavePlugin"
            sortOrder="10"
            disabled="false"/>
</type>
```

Attributes:
- `name` -- Unique identifier for the plugin. Must be globally unique across all modules. Use a vendor-prefixed name.
- `type` -- The PHP class implementing the plugin methods.
- `sortOrder` -- Integer controlling execution order. Lower values execute first. Default is 0.
- `disabled` -- Set to `true` to disable a plugin declared by another module.

### Disabling Another Module's Plugin

```xml
<type name="Magento\Catalog\Api\ProductRepositoryInterface">
    <plugin name="other_vendor_plugin_name" disabled="true"/>
</type>
```

## Proxy Classes

Proxies defer the instantiation of a dependency until it is actually used. This is critical for performance when a dependency is expensive to create but not always needed:

```xml
<type name="VendorName\ModuleName\Console\Command\HeavyCommand">
    <arguments>
        <argument name="productRepository"
                  xsi:type="object">Magento\Catalog\Api\ProductRepositoryInterface\Proxy</argument>
    </arguments>
</type>
```

Magento auto-generates proxy classes. Append `\Proxy` to any class or interface name. The proxy implements the same interface but delays calling the real constructor until the first method call.

Use proxies for:
- CLI commands (dependencies should not be created when listing available commands)
- Observer or plugin classes that inject heavy services used only in specific conditions
- Cron job classes that inject services not needed during every execution

Do not use proxies for:
- Lightweight services (the proxy overhead adds unnecessary complexity)
- Dependencies used in every method call (the proxy provides no benefit)

## Factory Classes

Factories create new instances of a class. Magento auto-generates factory classes -- append `Factory` to any class name:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model;

use VendorName\ModuleName\Api\Data\CustomEntityInterfaceFactory;

class CustomEntityManager
{
    public function __construct(
        private readonly CustomEntityInterfaceFactory $entityFactory
    ) {
    }

    public function createEntity(string $name, string $email): CustomEntityInterface
    {
        $entity = $this->entityFactory->create();
        $entity->setName($name);
        $entity->setEmail($email);

        return $entity;
    }
}
```

The generated factory class has a `create(array $data = [])` method that calls `ObjectManager::create()` to return a new instance every time (not a shared singleton).

Use factories when:
- Creating new model instances (e.g., creating a new order, product, or custom entity)
- Creating multiple instances of the same class in a loop
- The dependency must be a new instance, not a shared singleton

The difference between injection and factory:
- Constructor injection gives a **shared** instance (singleton by default for non-model types).
- Factory `create()` gives a **new** instance every time.

## Scoping (Area-Specific Configuration)

Magento processes `di.xml` files in order, merging them by area. Place `di.xml` in subdirectories of `etc/` to scope configuration:

### Global Scope (etc/di.xml)

Applies to all areas. Use for:
- Interface preferences that apply everywhere
- Repository mappings
- Service contract implementations

### Frontend Scope (etc/frontend/di.xml)

Applies only to storefront HTTP requests. Use for:
- Plugins that modify storefront behavior only
- Frontend-specific view model configuration

### Adminhtml Scope (etc/adminhtml/di.xml)

Applies only to admin panel requests. Use for:
- Admin controller plugins
- Admin-specific data providers
- Admin grid modifications

### Webapi REST Scope (etc/webapi_rest/di.xml)

Applies only to REST API requests. Use for:
- API-specific input/output processors
- REST-specific authentication modifications

### Webapi SOAP Scope (etc/webapi_soap/di.xml)

Applies only to SOAP API requests.

### Crontab Scope (etc/crontab/di.xml)

Applies only during cron execution. Use for:
- Cron-specific service configuration
- Heavy services that should use proxies only in cron context

### GraphQL Scope (etc/graphql/di.xml)

Applies only during GraphQL query resolution. Use for:
- GraphQL resolver configuration
- GraphQL-specific data providers

## Configuration Merge Order

Magento merges DI configuration in this order:

1. Global `di.xml` from all modules (in module sequence order)
2. Area-specific `di.xml` from all modules (in module sequence order)

Later entries override earlier ones. A preference in `etc/frontend/di.xml` overrides the same preference in `etc/di.xml` for frontend requests.

## Sensitive Configuration Pattern

For services that need API keys or secrets, inject `ScopeConfigInterface` and read from the encrypted config:

```php
public function __construct(
    private readonly ScopeConfigInterface $scopeConfig,
    private readonly EncryptorInterface $encryptor
) {
}

public function getApiKey(): string
{
    $encrypted = $this->scopeConfig->getValue(
        'vendorname_module/api/key',
        ScopeInterface::SCOPE_STORE
    );

    return $this->encryptor->decrypt($encrypted);
}
```

Declare the field as `<field ... type="obscure">` in `system.xml` so the admin panel masks the value and Magento encrypts it before storing in `core_config_data`.

## Shared vs Non-Shared Instances

By default, the ObjectManager returns the same instance (singleton) for each class. To force a new instance on every injection:

```xml
<type name="VendorName\ModuleName\Model\TransientService" shared="false"/>
```

This is rarely needed. Use factories instead of non-shared types for creating multiple instances.

## Common DI Mistakes

- **Injecting ObjectManager directly** -- The ObjectManager is an internal framework class. Never inject it. Use factories or proper interface injection instead.
- **Circular dependencies** -- Class A depends on Class B, which depends on Class A. Resolve by introducing an intermediary service, using a proxy for one direction, or restructuring the dependency graph.
- **Constructor side effects** -- Do not call methods, dispatch events, or perform I/O in constructors. The DI container creates objects during compilation; side effects in constructors cause compilation failures.
- **Injecting concrete classes** -- Always type-hint interfaces when available. Concrete class injection prevents other modules from substituting implementations via preferences.
- **Scope leakage** -- Placing a plugin in global `di.xml` when it should only apply to `frontend` or `adminhtml` causes unnecessary interception overhead in other areas.
