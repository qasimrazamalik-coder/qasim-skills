# Plugin Architecture

## Plugin Skeleton

The official `sylius/plugin-skeleton` is the starting point for all Sylius plugin development. It provides a complete development environment including a test Sylius application, Behat configuration, PHPSpec setup, code quality tools, and CI configuration.

### Creating a Plugin

```bash
composer create-project sylius/plugin-skeleton MyPlugin
cd MyPlugin
```

The skeleton generates this structure:

```
MyPlugin/
  src/
    MyPlugin.php
    DependencyInjection/
      Configuration.php
      MyPluginExtension.php
  tests/
    Application/
      bin/console
      config/
        bundles.php        # Registers the plugin bundle
        packages/           # Symfony package configs
        routes.yml          # Imports plugin routes
      public/
        index.php
      Kernel.php
    Behat/
      Context/
      Resources/
        suites.yml
    PHPSpec/
  features/                 # Behat .feature files
  composer.json
  Makefile
  phpspec.yml
  phpunit.xml.dist
  behat.yml.dist
```

The `tests/Application/` directory contains a minimal Sylius application that loads the plugin. Run `bin/console sylius:install --no-interaction` inside it to set up the database, fixtures, and assets.

### Plugin Naming Conventions

Follow Sylius naming conventions for discoverability:

- **Composer package:** `vendor/sylius-plugin-name` (e.g., `acme/sylius-bonus-points-plugin`)
- **Bundle class:** `AcmeSyliusBonusPointsPlugin` (ending in `Plugin`, not `Bundle`)
- **Service prefix:** `acme_sylius_bonus_points`
- **Entity prefix:** `acme_bonus_points_`
- **Configuration key:** `acme_sylius_bonus_points`

## Bundle Structure

### Bundle Class

The plugin bundle class serves as the entry point. For plugins that register their own Doctrine entities as Sylius resources, extend `AbstractResourceBundle`:

```php
namespace Acme\SyliusBonusPointsPlugin;

use Sylius\Bundle\ResourceBundle\AbstractResourceBundle;
use Sylius\Bundle\ResourceBundle\SyliusResourceBundle;

final class AcmeSyliusBonusPointsPlugin extends AbstractResourceBundle
{
    public function getSupportedDrivers(): array
    {
        return [SyliusResourceBundle::DRIVER_DOCTRINE_ORM];
    }

    protected function getModelNamespace(): ?string
    {
        return 'Acme\SyliusBonusPointsPlugin\Entity';
    }
}
```

For plugins that do not define their own resources (only decorate services or add templates), extend the standard Symfony `Bundle` class:

```php
namespace Acme\SyliusBonusPointsPlugin;

use Symfony\Component\HttpKernel\Bundle\Bundle;

final class AcmeSyliusBonusPointsPlugin extends Bundle
{
}
```

### DependencyInjection Extension

The extension class loads service definitions and merges bundle configuration:

```php
namespace Acme\SyliusBonusPointsPlugin\DependencyInjection;

use Symfony\Component\Config\FileLocator;
use Symfony\Component\DependencyInjection\ContainerBuilder;
use Symfony\Component\DependencyInjection\Extension\Extension;
use Symfony\Component\DependencyInjection\Loader\XmlFileLoader;

final class AcmeSyliusBonusPointsPluginExtension extends Extension
{
    public function load(array $configs, ContainerBuilder $container): void
    {
        $config = $this->processConfiguration(
            $this->getConfiguration([], $container),
            $configs
        );

        $loader = new XmlFileLoader(
            $container,
            new FileLocator(__DIR__ . '/../Resources/config')
        );
        $loader->load('services.xml');
    }
}
```

### Configuration Class

Define the bundle's configuration tree. This allows shop owners to configure plugin behavior through `config/packages/acme_sylius_bonus_points.yaml`:

```php
namespace Acme\SyliusBonusPointsPlugin\DependencyInjection;

use Symfony\Component\Config\Definition\Builder\TreeBuilder;
use Symfony\Component\Config\Definition\ConfigurationInterface;

final class Configuration implements ConfigurationInterface
{
    public function getConfigTreeBuilder(): TreeBuilder
    {
        $treeBuilder = new TreeBuilder('acme_sylius_bonus_points');
        $rootNode = $treeBuilder->getRootNode();

        $rootNode
            ->children()
                ->integerNode('points_per_dollar')
                    ->defaultValue(10)
                ->end()
                ->booleanNode('enabled')
                    ->defaultTrue()
                ->end()
            ->end();

        return $treeBuilder;
    }
}
```

## Composer Package Configuration

### Package Type and Autoloading

The `composer.json` must declare the package type and autoloading:

```json
{
    "name": "acme/sylius-bonus-points-plugin",
    "type": "sylius-plugin",
    "description": "Bonus points loyalty system for Sylius",
    "license": "MIT",
    "require": {
        "php": "^8.1",
        "sylius/sylius": "^1.13 || ^2.0"
    },
    "require-dev": {
        "behat/behat": "^3.12",
        "behat/mink-selenium2-driver": "^1.6",
        "friends-of-behat/mink-extension": "^2.7",
        "friends-of-behat/symfony-extension": "^2.4",
        "phpspec/phpspec": "^7.0",
        "phpunit/phpunit": "^10.0",
        "phpstan/phpstan": "^1.10"
    },
    "autoload": {
        "psr-4": {
            "Acme\\SyliusBonusPointsPlugin\\": "src/"
        }
    },
    "autoload-dev": {
        "psr-4": {
            "Tests\\Acme\\SyliusBonusPointsPlugin\\": "tests/"
        }
    },
    "extra": {
        "symfony": {
            "bundles": {
                "Acme\\SyliusBonusPointsPlugin\\AcmeSyliusBonusPointsPlugin": ["all"]
            }
        }
    }
}
```

### Dependencies

Declare the minimum required Sylius version. Avoid requiring the full `sylius/sylius` meta-package when only specific Sylius components are needed:

```json
{
    "require": {
        "sylius/resource-bundle": "^1.10",
        "sylius/grid-bundle": "^1.12",
        "sylius/ui-bundle": "^2.0",
        "sylius/core-bundle": "^1.13"
    }
}
```

This reduces the dependency footprint and avoids pulling unnecessary packages. However, for plugins that deeply integrate with multiple Sylius subsystems, requiring `sylius/sylius` is acceptable and simpler to maintain.

## Entity Design

### Entity Interface Pattern

Every plugin entity must implement an interface. This enables Doctrine's ResolveTargetEntityListener to swap implementations and allows the project to override entity classes:

```php
namespace Acme\SyliusBonusPointsPlugin\Entity;

use Sylius\Component\Resource\Model\ResourceInterface;
use Sylius\Component\Resource\Model\TimestampableInterface;

interface BonusPointsInterface extends ResourceInterface, TimestampableInterface
{
    public function getPoints(): int;
    public function setPoints(int $points): void;
    public function getCustomer(): ?CustomerInterface;
    public function setCustomer(?CustomerInterface $customer): void;
    public function getChannel(): ?ChannelInterface;
    public function setChannel(?ChannelInterface $channel): void;
}
```

### Entity Implementation

```php
namespace Acme\SyliusBonusPointsPlugin\Entity;

use Sylius\Component\Resource\Model\TimestampableTrait;

class BonusPoints implements BonusPointsInterface
{
    use TimestampableTrait;

    protected ?int $id = null;
    protected int $points = 0;
    protected ?CustomerInterface $customer = null;
    protected ?ChannelInterface $channel = null;

    public function getId(): ?int
    {
        return $this->id;
    }

    public function getPoints(): int
    {
        return $this->points;
    }

    public function setPoints(int $points): void
    {
        $this->points = $points;
    }

    public function getCustomer(): ?CustomerInterface
    {
        return $this->customer;
    }

    public function setCustomer(?CustomerInterface $customer): void
    {
        $this->customer = $customer;
    }

    public function getChannel(): ?ChannelInterface
    {
        return $this->channel;
    }

    public function setChannel(?ChannelInterface $channel): void
    {
        $this->channel = $channel;
    }
}
```

### Doctrine XML Mapping

Use XML mapping files for all plugin entities. Place them in `src/Resources/config/doctrine/`:

```xml
<!-- src/Resources/config/doctrine/BonusPoints.orm.xml -->
<doctrine-mapping xmlns="http://doctrine-project.org/schemas/orm/doctrine-mapping"
                  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                  xsi:schemaLocation="http://doctrine-project.org/schemas/orm/doctrine-mapping
                  http://doctrine-project.org/schemas/orm/doctrine-mapping.xsd">

    <entity name="Acme\SyliusBonusPointsPlugin\Entity\BonusPoints"
            table="acme_bonus_points">
        <id name="id" type="integer" column="id">
            <generator strategy="AUTO"/>
        </id>
        <field name="points" type="integer" column="points"/>
        <field name="createdAt" type="datetime_immutable" column="created_at"/>
        <field name="updatedAt" type="datetime_immutable" column="updated_at" nullable="true"/>

        <many-to-one field="customer" target-entity="Sylius\Component\Customer\Model\CustomerInterface">
            <join-column name="customer_id" referenced-column-name="id" nullable="false" on-delete="CASCADE"/>
        </many-to-one>

        <many-to-one field="channel" target-entity="Sylius\Component\Channel\Model\ChannelInterface">
            <join-column name="channel_id" referenced-column-name="id" nullable="false"/>
        </many-to-one>
    </entity>
</doctrine-mapping>
```

Note the use of Sylius interfaces (`CustomerInterface`, `ChannelInterface`) rather than concrete classes in the mapping. Doctrine's ResolveTargetEntityListener replaces these with the project's concrete entity classes at runtime.

## Resource Registration

### Registering Plugin Entities as Resources

Define resources in `src/Resources/config/resources.yml` (or XML):

```yaml
sylius_resource:
    resources:
        acme_bonus_points.bonus_points:
            driver: doctrine/orm
            classes:
                model: Acme\SyliusBonusPointsPlugin\Entity\BonusPoints
                interface: Acme\SyliusBonusPointsPlugin\Entity\BonusPointsInterface
                controller: Sylius\Bundle\ResourceBundle\Controller\ResourceController
                repository: Acme\SyliusBonusPointsPlugin\Repository\BonusPointsRepository
                factory: Sylius\Component\Resource\Factory\Factory
                form:
                    default: Acme\SyliusBonusPointsPlugin\Form\Type\BonusPointsType
```

Import this file from the bundle extension or prepend it using `PrependExtensionInterface`:

```php
final class AcmeSyliusBonusPointsPluginExtension extends Extension
    implements PrependExtensionInterface
{
    public function prepend(ContainerBuilder $container): void
    {
        $loader = new YamlFileLoader(
            $container,
            new FileLocator(__DIR__ . '/../Resources/config')
        );
        $loader->load('resources.yml');
    }
}
```

### Auto-Generated Services

Once registered, the ResourceBundle creates these services automatically:

| Service ID | Type | Purpose |
|---|---|---|
| `acme_bonus_points.repository.bonus_points` | Repository | Doctrine repository for queries |
| `acme_bonus_points.factory.bonus_points` | Factory | Creates new entity instances |
| `acme_bonus_points.controller.bonus_points` | Controller | CRUD controller with REST support |
| `acme_bonus_points.manager.bonus_points` | Entity Manager | Doctrine entity manager |

### Routing for Resources

Generate admin routes for the resource:

```yaml
# src/Resources/config/admin_routing.yml
acme_bonus_points_admin_bonus_points:
    resource: |
        alias: acme_bonus_points.bonus_points
        section: admin
        templates: "@SyliusAdmin\\Crud"
        redirect: update
        grid: acme_bonus_points_admin_bonus_points
        vars:
            all:
                subheader: acme_bonus_points.ui.manage_bonus_points
            index:
                icon: star
    type: sylius.resource
```

## Entity Extension

### Extending Core Entities with Traits

Sylius core entities (Product, Order, Customer, Channel) are designed for extension. The standard approach uses traits applied to the project-level entity class.

Create a trait with the additional properties:

```php
namespace Acme\SyliusBonusPointsPlugin\Entity;

trait BonusPointsAwareTrait
{
    /** @ORM\Column(type="integer", options={"default": 0}) */
    private int $bonusPoints = 0;

    public function getBonusPoints(): int
    {
        return $this->bonusPoints;
    }

    public function setBonusPoints(int $bonusPoints): void
    {
        $this->bonusPoints = $bonusPoints;
    }
}
```

Define the corresponding interface:

```php
namespace Acme\SyliusBonusPointsPlugin\Entity;

interface BonusPointsAwareInterface
{
    public function getBonusPoints(): int;
    public function setBonusPoints(int $bonusPoints): void;
}
```

### Doctrine Mapping for Extended Entities

Provide Doctrine XML mapping for the trait fields. The mapping file goes in `src/Resources/config/doctrine/`:

```xml
<!-- src/Resources/config/doctrine/BonusPointsAwareTrait.orm.xml -->
<doctrine-mapping xmlns="http://doctrine-project.org/schemas/orm/doctrine-mapping">
    <mapped-superclass name="Acme\SyliusBonusPointsPlugin\Entity\BonusPointsAwareTrait">
        <field name="bonusPoints" type="integer" column="bonus_points">
            <options>
                <option name="default">0</option>
            </options>
        </field>
    </mapped-superclass>
</doctrine-mapping>
```

### Installation Instructions for Shop Owners

Document that the shop owner must:

1. Apply the trait to their project entity:

```php
// src/Entity/Customer/Customer.php
namespace App\Entity\Customer;

use Acme\SyliusBonusPointsPlugin\Entity\BonusPointsAwareInterface;
use Acme\SyliusBonusPointsPlugin\Entity\BonusPointsAwareTrait;
use Sylius\Component\Core\Model\Customer as BaseCustomer;

class Customer extends BaseCustomer implements BonusPointsAwareInterface
{
    use BonusPointsAwareTrait;
}
```

2. Update the Doctrine mapping for the project entity to include the new fields.
3. Generate and run a migration: `bin/console doctrine:migrations:diff && bin/console doctrine:migrations:migrate`

## Trait-Based Customization

### When to Use Traits vs New Entities

- **Use traits** when adding fields to existing Sylius entities (adding `loyaltyTier` to Customer, `customWeight` to Product).
- **Use new entities** when modeling a separate domain concept that has its own lifecycle (BonusPointsTransaction, WishlistItem, SubscriptionPlan).
- **Use entity relationships** when the new concept has a many-to-one or many-to-many relationship with a Sylius entity.

### Trait Design Rules

- Keep traits focused on a single concern. One trait per feature area.
- Always pair a trait with an interface. Services should depend on the interface, not the trait.
- Use Doctrine XML mapping (not annotations or attributes in the trait) to avoid conflicts with the project's mapping strategy.
- Provide sensible defaults for all new fields to avoid migration issues on existing data.
- Add the interface to the plugin's `getModelInterfaces()` method if using `AbstractResourceBundle`, so Sylius resolves it through the entity resolution system.

## Recipe-Based Installation

### Symfony Flex Recipes

Create a Symfony Flex recipe for automated installation. The recipe lives in the `symfony/recipes-contrib` repository (or a private recipe server) and performs:

1. **Bundle registration** -- Add the plugin bundle to `config/bundles.php`.
2. **Configuration file** -- Copy a default configuration to `config/packages/acme_sylius_bonus_points.yaml`.
3. **Route import** -- Add route imports to `config/routes/acme_sylius_bonus_points.yaml`.
4. **Environment variables** -- Add required environment variables to `.env`.

### Recipe Manifest

```json
{
    "bundles": {
        "Acme\\SyliusBonusPointsPlugin\\AcmeSyliusBonusPointsPlugin": ["all"]
    },
    "copy-from-recipe": {
        "config/": "%CONFIG_DIR%/"
    }
}
```

### Manual Installation Fallback

Always document manual installation steps in the plugin README for projects that do not use Flex:

1. Register the bundle in `config/bundles.php`.
2. Import routes in `config/routes.yaml`.
3. Import configuration in `config/packages/`.
4. Apply entity traits and generate migrations.
5. Run `bin/console cache:clear` and `bin/console assets:install`.

## Migrations

### Plugin Migrations

Store database migrations in the plugin's `src/Migrations/` directory. Use the Doctrine migrations bundle to generate and run migrations:

```bash
bin/console doctrine:migrations:diff \
    --namespace="Acme\\SyliusBonusPointsPlugin\\Migrations"
bin/console doctrine:migrations:migrate
```

Configure the migrations path in the plugin's service configuration:

```yaml
doctrine_migrations:
    migrations_paths:
        'Acme\SyliusBonusPointsPlugin\Migrations': '@AcmeSyliusBonusPointsPlugin/Migrations'
```

### Migration Best Practices

- Never modify Sylius core tables directly. Add columns to project-level entity extensions or create new tables.
- Make migrations reversible (implement both `up()` and `down()`).
- Use `$this->addSql()` with platform-independent SQL or use the schema builder for DDL changes.
- Test migrations against both MySQL/MariaDB and PostgreSQL if the plugin targets multiple database platforms.
- Include data migrations (backfilling new columns with defaults) in separate migration files from schema changes.

## Versioning and Compatibility

### Semantic Versioning

Follow semantic versioning for the plugin package:

- **Major** -- Breaking changes to the plugin's public API, entity structure, or configuration.
- **Minor** -- New features, new configuration options, non-breaking entity additions.
- **Patch** -- Bug fixes, documentation updates, dependency updates.

### Sylius Version Constraints

Declare compatible Sylius versions in `composer.json`:

```json
{
    "require": {
        "sylius/sylius": "^1.13 || ^2.0"
    }
}
```

Test against all supported Sylius versions in CI. Use GitHub Actions matrix builds to run the test suite against each version.

### Deprecation Handling

When Sylius deprecates an API, support both the deprecated and the new API during a transition period. Use `trigger_deprecation()` to warn plugin users about upcoming changes in the plugin's own deprecated features.

## State Machine Integration

### Winzou State Machine (Sylius 1.x)

Sylius 1.x uses the Winzou State Machine for managing order, payment, and shipment lifecycles. Plugins can add custom states, transitions, and callbacks:

```yaml
# src/Resources/config/state_machine.yml
winzou_state_machine:
    sylius_order:
        callbacks:
            after:
                acme_award_bonus_points:
                    on: ["fulfill"]
                    do: ["@acme_bonus_points.callback.award_points", "awardPoints"]
                    args: ["object"]
```

### Symfony Workflow (Sylius 2.0)

Sylius 2.0 migrates to Symfony Workflow. Plugins add transitions and guards through event listeners:

```php
namespace Acme\SyliusBonusPointsPlugin\Workflow;

use Symfony\Component\Workflow\Event\GuardEvent;

final class OrderWorkflowGuard
{
    public function guardFulfill(GuardEvent $event): void
    {
        $order = $event->getSubject();
        if (!$this->hasSufficientBonusPoints($order)) {
            $event->setBlocked(true, 'Insufficient bonus points for this transition.');
        }
    }
}
```

Register the guard listener:

```yaml
services:
    acme_bonus_points.workflow.order_guard:
        class: Acme\SyliusBonusPointsPlugin\Workflow\OrderWorkflowGuard
        tags:
            - { name: kernel.event_listener, event: workflow.sylius_order.guard.fulfill, method: guardFulfill }
```

When building plugins that must support both Sylius 1.x and 2.0, abstract the state machine interaction behind an interface and provide two implementations -- one for Winzou, one for Symfony Workflow. Use a compiler pass to register the correct implementation based on available packages.

## Channel Awareness

### Multi-Channel Architecture

Sylius supports multiple channels (storefronts) from a single installation. Each channel has its own base currency, locales, tax calculation strategy, and theme. Plugins must respect channel boundaries.

### Channel-Scoped Queries

Always scope queries to the current channel in shop context:

```php
namespace Acme\SyliusBonusPointsPlugin\Repository;

use Sylius\Component\Channel\Model\ChannelInterface;

final class BonusPointsRepository extends EntityRepository implements BonusPointsRepositoryInterface
{
    public function findByCustomerAndChannel(
        CustomerInterface $customer,
        ChannelInterface $channel,
    ): array {
        return $this->createQueryBuilder('bp')
            ->andWhere('bp.customer = :customer')
            ->andWhere('bp.channel = :channel')
            ->setParameter('customer', $customer)
            ->setParameter('channel', $channel)
            ->getQuery()
            ->getResult();
    }
}
```

### Channel Context

Inject `Sylius\Component\Channel\Context\ChannelContextInterface` to get the current channel in services. In admin context, the channel is selected explicitly by the administrator. In shop context, the channel is resolved automatically from the request hostname.

### Channel-Specific Configuration

Store plugin configuration per channel by relating configuration entities to channels:

```php
class BonusPointsConfiguration
{
    private ChannelInterface $channel;
    private int $pointsPerDollar = 10;
    private int $minimumRedemption = 100;
    private bool $enabled = true;
}
```

This allows each channel to have independent plugin settings while using a shared codebase and admin panel.

## Custom Factories

### Extending the Default Factory

Decorate the default factory to set custom defaults when creating new resources:

```php
namespace Acme\SyliusBonusPointsPlugin\Factory;

use Sylius\Component\Resource\Factory\FactoryInterface;

final class BonusPointsFactory implements FactoryInterface
{
    public function __construct(
        private FactoryInterface $decoratedFactory,
        private ChannelContextInterface $channelContext,
    ) {}

    public function createNew(): BonusPointsInterface
    {
        $bonusPoints = $this->decoratedFactory->createNew();
        $bonusPoints->setChannel($this->channelContext->getChannel());
        $bonusPoints->setCreatedAt(new \DateTimeImmutable());

        return $bonusPoints;
    }
}
```

Register the factory decoration:

```xml
<service id="acme_bonus_points.factory.bonus_points"
         class="Acme\SyliusBonusPointsPlugin\Factory\BonusPointsFactory"
         decorates="acme_bonus_points.factory.bonus_points.default">
    <argument type="service" id=".inner"/>
    <argument type="service" id="sylius.context.channel"/>
</service>
```

### Named Constructors

Add named constructor methods to factories for creating resources with specific initial states:

```php
interface BonusPointsFactoryInterface extends FactoryInterface
{
    public function createForCustomer(CustomerInterface $customer, int $points): BonusPointsInterface;
    public function createFromOrder(OrderInterface $order): BonusPointsInterface;
}
```

Named constructors encapsulate creation logic and ensure all required fields are populated correctly, reducing errors from incomplete manual construction.

## Repository Patterns

### Custom Repository Methods

Extend the Sylius repository to add domain-specific queries:

```php
namespace Acme\SyliusBonusPointsPlugin\Repository;

use Sylius\Bundle\ResourceBundle\Doctrine\ORM\EntityRepository;

class BonusPointsRepository extends EntityRepository implements BonusPointsRepositoryInterface
{
    public function findTotalPointsByCustomer(CustomerInterface $customer): int
    {
        return (int) $this->createQueryBuilder('bp')
            ->select('SUM(bp.points)')
            ->andWhere('bp.customer = :customer')
            ->andWhere('bp.expiresAt > :now OR bp.expiresAt IS NULL')
            ->setParameter('customer', $customer)
            ->setParameter('now', new \DateTimeImmutable())
            ->getQuery()
            ->getSingleScalarResult();
    }

    public function findExpiredPoints(\DateTimeInterface $before): array
    {
        return $this->createQueryBuilder('bp')
            ->andWhere('bp.expiresAt <= :before')
            ->andWhere('bp.expired = :false')
            ->setParameter('before', $before)
            ->setParameter('false', false)
            ->getQuery()
            ->getResult();
    }
}
```

### Repository Interface

Always define repository interfaces that extend `Sylius\Component\Resource\Repository\RepositoryInterface`. This ensures compatibility with the resource system and allows projects to swap repository implementations:

```php
namespace Acme\SyliusBonusPointsPlugin\Repository;

use Sylius\Component\Resource\Repository\RepositoryInterface;

interface BonusPointsRepositoryInterface extends RepositoryInterface
{
    public function findTotalPointsByCustomer(CustomerInterface $customer): int;
    public function findByCustomerAndChannel(CustomerInterface $customer, ChannelInterface $channel): array;
    public function findExpiredPoints(\DateTimeInterface $before): array;
}
```
