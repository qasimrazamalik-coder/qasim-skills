# Service Container

## Symfony Dependency Injection in Sylius

Sylius is built entirely on Symfony's dependency injection (DI) container. Every Sylius service -- controllers, repositories, factories, calculators, resolvers, form types -- is registered in the container and can be overridden, decorated, or extended by plugins. Understanding Symfony DI is essential for effective Sylius plugin development.

### Service Definition Formats

Sylius core uses XML for service definitions. Plugins may use XML, YAML, or PHP for their own services. XML is recommended for consistency with Sylius core and for explicit type declarations:

```xml
<!-- src/Resources/config/services.xml -->
<container xmlns="http://symfony.com/schema/dic/services">
    <services>
        <service id="acme_bonus_points.calculator.points"
                 class="Acme\SyliusBonusPointsPlugin\Calculator\PointsCalculator">
            <argument type="service" id="acme_bonus_points.repository.bonus_points"/>
            <argument>%acme_bonus_points.points_per_dollar%</argument>
        </service>
    </services>
</container>
```

### Autowiring

Sylius core does not use autowiring for its own services, but plugins may enable it for plugin-specific services. When autowiring is enabled, type-hint constructor arguments against interfaces, and bind Sylius resource services explicitly:

```yaml
services:
    _defaults:
        autowire: true
        autoconfigure: true

    Acme\SyliusBonusPointsPlugin\:
        resource: '../src/'
        exclude: '../src/{Entity,Migrations,DependencyInjection}'

    Acme\SyliusBonusPointsPlugin\Repository\BonusPointsRepositoryInterface:
        alias: 'acme_bonus_points.repository.bonus_points'
```

### Parameter Injection

Inject configuration values as container parameters. Set parameters in the bundle extension based on processed configuration:

```php
public function load(array $configs, ContainerBuilder $container): void
{
    $config = $this->processConfiguration($this->getConfiguration([], $container), $configs);
    $container->setParameter('acme_bonus_points.points_per_dollar', $config['points_per_dollar']);
}
```

## Service Decoration

Service decoration is the primary mechanism for modifying Sylius behavior without replacing entire services. Decoration wraps the original service, preserving its functionality while adding or altering behavior.

### Basic Decoration

```yaml
services:
    acme_bonus_points.calculator.decorated_price:
        class: Acme\SyliusBonusPointsPlugin\Calculator\BonusAwarePriceCalculator
        decorates: sylius.calculator.product_variant_price
        arguments:
            - '@.inner'
            - '@acme_bonus_points.repository.bonus_points'
```

The decorated service class:

```php
namespace Acme\SyliusBonusPointsPlugin\Calculator;

use Sylius\Component\Core\Calculator\ProductVariantPriceCalculatorInterface;

final class BonusAwarePriceCalculator implements ProductVariantPriceCalculatorInterface
{
    public function __construct(
        private ProductVariantPriceCalculatorInterface $inner,
        private BonusPointsRepositoryInterface $bonusPointsRepository,
    ) {}

    public function calculate(ProductVariantInterface $variant, array $context): int
    {
        $basePrice = $this->inner->calculate($variant, $context);
        $discount = $this->bonusPointsRepository->getApplicableDiscount($context);

        return $basePrice - $discount;
    }
}
```

### Decoration Priority

When multiple plugins decorate the same service, the `decoration_priority` attribute controls the order. Higher priority decorators wrap further outside (execute first on entry, last on exit):

```yaml
services:
    acme_bonus_points.decorated_calculator:
        decorates: sylius.calculator.product_variant_price
        decoration_priority: 10
        arguments: ['@.inner']
```

### Common Services to Decorate

| Service | Purpose | Decoration Use Case |
|---|---|---|
| `sylius.calculator.product_variant_price` | Price calculation | Add discounts, surcharges, loyalty pricing |
| `sylius.order_processing.order_prices_recalculator` | Order recalculation | Inject custom fees or adjustments |
| `sylius.resolver.default_shipping_method` | Default shipping selection | Change shipping defaults based on custom logic |
| `sylius.context.channel` | Channel resolution | Add custom channel resolution logic |
| `sylius.factory.cart_item` | Cart item creation | Set default values on new cart items |
| `sylius.taxation.order_items_based_strategy` | Tax strategy | Modify tax calculation rules |

## Compiler Passes

Compiler passes modify the container during the build phase. Use them for operations that cannot be achieved with standard service definitions.

### Registering a Compiler Pass

Register the compiler pass in the bundle class:

```php
use Symfony\Component\DependencyInjection\ContainerBuilder;

final class AcmeSyliusBonusPointsPlugin extends Bundle
{
    public function build(ContainerBuilder $container): void
    {
        parent::build($container);
        $container->addCompilerPass(new RegisterCalculatorsPass());
    }
}
```

### Common Compiler Pass Patterns

**Collecting tagged services:**

```php
namespace Acme\SyliusBonusPointsPlugin\DependencyInjection\Compiler;

use Symfony\Component\DependencyInjection\Compiler\CompilerPassInterface;
use Symfony\Component\DependencyInjection\ContainerBuilder;
use Symfony\Component\DependencyInjection\Reference;

final class RegisterCalculatorsPass implements CompilerPassInterface
{
    public function process(ContainerBuilder $container): void
    {
        if (!$container->has('acme_bonus_points.registry.calculators')) {
            return;
        }

        $registry = $container->findDefinition('acme_bonus_points.registry.calculators');
        $taggedServices = $container->findTaggedServiceIds('acme_bonus_points.calculator');

        foreach ($taggedServices as $id => $tags) {
            foreach ($tags as $attributes) {
                $registry->addMethodCall('register', [
                    $attributes['type'],
                    new Reference($id),
                ]);
            }
        }
    }
}
```

**Replacing a service argument conditionally:**

```php
public function process(ContainerBuilder $container): void
{
    if ($container->hasParameter('acme_bonus_points.use_custom_resolver')
        && $container->getParameter('acme_bonus_points.use_custom_resolver')
    ) {
        $definition = $container->findDefinition('sylius.resolver.some_resolver');
        $definition->replaceArgument(0, new Reference('acme_bonus_points.custom_resolver'));
    }
}
```

### When to Use Compiler Passes vs Decoration

- **Use decoration** for wrapping a single service with additional behavior.
- **Use compiler passes** for collecting tagged services into a registry, conditionally replacing arguments, modifying multiple services based on configuration, or altering third-party bundle service definitions.
- **Avoid compiler passes** for simple service modifications that decoration handles cleanly.

## Tagged Services

Sylius uses service tags extensively to register implementations with registries. Plugins can tag their own services to integrate with Sylius registries.

### Common Sylius Service Tags

| Tag | Purpose | Required Attributes |
|---|---|---|
| `sylius.shipping_calculator` | Register a shipping rate calculator | `calculator` (type name) |
| `sylius.promotion_action` | Register a promotion action | `type`, `label`, `form-type` |
| `sylius.promotion_rule_checker` | Register a promotion rule | `type`, `label`, `form-type` |
| `sylius.taxation.calculation_strategy` | Register a tax strategy | `type`, `label` |
| `form.type_extension` | Extend a form type | `extended_type` |
| `kernel.event_listener` | Listen to events | `event`, `method`, `priority` |
| `twig.extension` | Register a Twig extension | (none) |

### Registering a Custom Shipping Calculator

```xml
<service id="acme_bonus_points.shipping_calculator.weight_based"
         class="Acme\SyliusBonusPointsPlugin\Calculator\WeightBasedCalculator">
    <tag name="sylius.shipping_calculator"
         calculator="weight_based"
         label="Weight-Based Shipping"/>
</service>
```

## Form Extensions

Form type extensions add fields to existing Sylius forms without overriding the form class. This is the standard way to extend admin forms.

### Extending the Product Form

```php
namespace Acme\SyliusBonusPointsPlugin\Form\Extension;

use Sylius\Bundle\ProductBundle\Form\Type\ProductType;
use Symfony\Component\Form\AbstractTypeExtension;
use Symfony\Component\Form\Extension\Core\Type\IntegerType;
use Symfony\Component\Form\FormBuilderInterface;

final class ProductTypeExtension extends AbstractTypeExtension
{
    public static function getExtendedTypes(): iterable
    {
        return [ProductType::class];
    }

    public function buildForm(FormBuilderInterface $builder, array $options): void
    {
        $builder->add('bonusPoints', IntegerType::class, [
            'label' => 'acme_bonus_points.form.bonus_points',
            'required' => false,
        ]);
    }
}
```

Register the extension:

```xml
<service id="acme_bonus_points.form.extension.product_type"
         class="Acme\SyliusBonusPointsPlugin\Form\Extension\ProductTypeExtension">
    <tag name="form.type_extension" extended-type="Sylius\Bundle\ProductBundle\Form\Type\ProductType"/>
</service>
```

### Common Form Types to Extend

| Form Type | Admin Page | Extension Use Case |
|---|---|---|
| `ProductType` | Product edit | Add custom product fields |
| `ChannelType` | Channel settings | Add channel-specific configuration |
| `CustomerType` | Customer edit | Add customer profile fields |
| `ShippingMethodType` | Shipping method edit | Add calculator configuration |
| `PaymentMethodType` | Payment method edit | Add gateway configuration |
| `PromotionType` | Promotion edit | Add custom promotion configuration |

## Grid Configuration

Sylius Grid is a powerful system for rendering data tables in the admin panel. Configure grids to display plugin resources.

### Defining a Grid

```yaml
# src/Resources/config/grids/admin_bonus_points.yml
sylius_grid:
    grids:
        acme_bonus_points_admin_bonus_points:
            driver:
                name: doctrine/orm
                options:
                    class: '%acme_bonus_points.model.bonus_points.class%'
            sorting:
                createdAt: desc
            fields:
                customer:
                    type: twig
                    label: sylius.ui.customer
                    options:
                        template: '@AcmeSyliusBonusPointsPlugin/Admin/Grid/Field/customer.html.twig'
                points:
                    type: string
                    label: acme_bonus_points.ui.points
                    sortable: true
                createdAt:
                    type: datetime
                    label: sylius.ui.created_at
                    sortable: true
            filters:
                customer:
                    type: entity
                    label: sylius.ui.customer
                    form_options:
                        class: '%sylius.model.customer.class%'
            actions:
                main:
                    create:
                        type: create
                item:
                    update:
                        type: update
                    delete:
                        type: delete
```

### Custom Grid Field Types

Create custom field types for rendering complex data:

```php
namespace Acme\SyliusBonusPointsPlugin\Grid\FieldType;

use Sylius\Component\Grid\Definition\Field;
use Sylius\Component\Grid\FieldTypes\FieldTypeInterface;
use Symfony\Component\OptionsResolver\OptionsResolver;

final class BonusPointsFieldType implements FieldTypeInterface
{
    public function render(Field $field, $data, array $options): string
    {
        return sprintf('%d pts', $data);
    }

    public function configureOptions(OptionsResolver $resolver): void
    {
        // Configure field options here
    }

    public function getName(): string
    {
        return 'bonus_points';
    }
}
```

## Menu Builders

Add items to the Sylius admin sidebar by listening to the menu build event.

### Adding an Admin Menu Item

```php
namespace Acme\SyliusBonusPointsPlugin\Menu;

use Sylius\Bundle\UiBundle\Menu\Event\MenuBuilderEvent;

final class AdminMenuListener
{
    public function addAdminMenuItems(MenuBuilderEvent $event): void
    {
        $menu = $event->getMenu();
        $customerSubmenu = $menu->getChild('customers');

        if (null !== $customerSubmenu) {
            $customerSubmenu
                ->addChild('bonus_points', [
                    'route' => 'acme_bonus_points_admin_bonus_points_index',
                ])
                ->setLabel('acme_bonus_points.ui.bonus_points')
                ->setLabelAttribute('icon', 'star');
        }
    }
}
```

Register the listener:

```xml
<service id="acme_bonus_points.menu.admin_menu_listener"
         class="Acme\SyliusBonusPointsPlugin\Menu\AdminMenuListener">
    <tag name="kernel.event_listener"
         event="sylius.menu.admin.main"
         method="addAdminMenuItems"/>
</service>
```

### Menu Sections

The Sylius admin sidebar is organized into sections. Add items to existing sections or create new ones:

| Section Key | Label | Contains |
|---|---|---|
| `dashboard` | Dashboard | Dashboard link |
| `catalog` | Catalog | Products, Taxons, Attributes, Options, Associations |
| `sales` | Sales | Orders, Payments, Shipments |
| `customers` | Customers | Customers, Groups |
| `marketing` | Marketing | Promotions, Product Reviews |
| `configuration` | Configuration | Channels, Countries, Zones, Currencies, Tax, Shipping, Payment |

### Event-Driven Service Composition

Listen to Sylius resource events to trigger plugin behavior at specific lifecycle points:

```xml
<service id="acme_bonus_points.listener.order_complete"
         class="Acme\SyliusBonusPointsPlugin\EventListener\OrderCompleteListener">
    <argument type="service" id="acme_bonus_points.processor.bonus_points"/>
    <tag name="kernel.event_listener"
         event="sylius.order.post_complete"
         method="onOrderComplete"/>
</service>
```

The event naming convention is `sylius.<resource>.<pre|post>_<action>` where action is one of: `create`, `update`, `delete`, or a custom state machine transition.

### Resource Event Objects

The event object passed to resource event listeners is `Sylius\Bundle\ResourceBundle\Event\ResourceControllerEvent`. It wraps the resource being operated on and allows blocking the operation:

```php
namespace Acme\SyliusBonusPointsPlugin\EventListener;

use Sylius\Bundle\ResourceBundle\Event\ResourceControllerEvent;

final class OrderCompleteListener
{
    public function __construct(
        private BonusPointsProcessorInterface $processor,
    ) {}

    public function onOrderComplete(ResourceControllerEvent $event): void
    {
        $order = $event->getSubject();
        $this->processor->awardPointsForOrder($order);
    }
}
```

To prevent an operation from completing, call `$event->stop()` with a message:

```php
public function onPreDelete(ResourceControllerEvent $event): void
{
    $resource = $event->getSubject();
    if ($resource->hasActiveTransactions()) {
        $event->stop('acme_bonus_points.error.cannot_delete_with_active_transactions');
        $event->setErrorCode(Response::HTTP_UNPROCESSABLE_ENTITY);
    }
}
```

## Promotion Actions and Rules

### Custom Promotion Rule Checkers

Create custom promotion rules that check plugin-specific conditions:

```php
namespace Acme\SyliusBonusPointsPlugin\Promotion\Rule;

use Sylius\Component\Promotion\Checker\Rule\RuleCheckerInterface;
use Sylius\Component\Promotion\Model\PromotionSubjectInterface;

final class HasMinimumBonusPointsRuleChecker implements RuleCheckerInterface
{
    public const TYPE = 'has_minimum_bonus_points';

    public function isEligible(
        PromotionSubjectInterface $subject,
        array $configuration,
    ): bool {
        $customer = $subject->getCustomer();
        if (null === $customer || !$customer instanceof BonusPointsAwareInterface) {
            return false;
        }

        return $customer->getBonusPoints() >= $configuration['minimum_points'];
    }
}
```

Register the rule checker:

```xml
<service id="acme_bonus_points.promotion.rule_checker.minimum_points"
         class="Acme\SyliusBonusPointsPlugin\Promotion\Rule\HasMinimumBonusPointsRuleChecker">
    <tag name="sylius.promotion_rule_checker"
         type="has_minimum_bonus_points"
         label="acme_bonus_points.ui.has_minimum_bonus_points"
         form-type="Acme\SyliusBonusPointsPlugin\Form\Type\Rule\HasMinimumBonusPointsConfigurationType"/>
</service>
```

### Custom Promotion Actions

Create custom promotion actions that apply plugin-specific rewards:

```php
namespace Acme\SyliusBonusPointsPlugin\Promotion\Action;

use Sylius\Component\Promotion\Action\PromotionActionCommandInterface;
use Sylius\Component\Promotion\Model\PromotionInterface;
use Sylius\Component\Promotion\Model\PromotionSubjectInterface;

final class AwardBonusPointsAction implements PromotionActionCommandInterface
{
    public const TYPE = 'award_bonus_points';

    public function execute(
        PromotionSubjectInterface $subject,
        array $configuration,
        PromotionInterface $promotion,
    ): bool {
        $customer = $subject->getCustomer();
        if (null === $customer) {
            return false;
        }

        $points = $configuration['points_amount'];
        $customer->setBonusPoints($customer->getBonusPoints() + $points);

        return true;
    }

    public function revert(
        PromotionSubjectInterface $subject,
        array $configuration,
        PromotionInterface $promotion,
    ): void {
        $customer = $subject->getCustomer();
        if (null === $customer) {
            return;
        }

        $points = $configuration['points_amount'];
        $customer->setBonusPoints(
            max(0, $customer->getBonusPoints() - $points),
        );
    }
}
```

## Service Aliases and Interfaces

### Binding Interfaces to Services

Create explicit service aliases so other plugins and the project can type-hint against plugin interfaces:

```yaml
services:
    Acme\SyliusBonusPointsPlugin\Calculator\PointsCalculatorInterface:
        alias: 'acme_bonus_points.calculator.points'
        public: true

    Acme\SyliusBonusPointsPlugin\Repository\BonusPointsRepositoryInterface:
        alias: 'acme_bonus_points.repository.bonus_points'
        public: true
```

### Public vs Private Services

Sylius resource services (repositories, factories, controllers) are public by default. Plugin-internal services should be private to prevent external coupling. Make a service public only when it must be accessible from the container at runtime (Behat contexts, console commands, API controllers).

## Console Commands

### Registering Plugin Commands

Create Symfony console commands for administrative tasks:

```php
namespace Acme\SyliusBonusPointsPlugin\Command;

use Symfony\Component\Console\Attribute\AsCommand;
use Symfony\Component\Console\Command\Command;
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Output\OutputInterface;
use Symfony\Component\Console\Style\SymfonyStyle;

#[AsCommand(
    name: 'acme:bonus-points:expire',
    description: 'Expire bonus points older than the configured threshold',
)]
final class ExpireBonusPointsCommand extends Command
{
    public function __construct(
        private BonusPointsExpirationServiceInterface $expirationService,
    ) {
        parent::__construct();
    }

    protected function execute(InputInterface $input, OutputInterface $output): int
    {
        $io = new SymfonyStyle($input, $output);
        $expiredCount = $this->expirationService->expireOldPoints();
        $io->success(sprintf('Expired %d bonus points entries.', $expiredCount));

        return Command::SUCCESS;
    }
}
```

Register the command as a service with the `console.command` tag (or use autoconfiguration):

```xml
<service id="acme_bonus_points.command.expire"
         class="Acme\SyliusBonusPointsPlugin\Command\ExpireBonusPointsCommand">
    <argument type="service" id="acme_bonus_points.service.expiration"/>
    <tag name="console.command"/>
</service>
```

### Scheduled Commands

Document cron configuration for periodic commands:

```bash
# Run bonus points expiration daily at midnight
0 0 * * * cd /path/to/sylius && bin/console acme:bonus-points:expire --env=prod
```

## Order Processing

### Custom Order Processors

Integrate into Sylius's order processing pipeline by implementing `OrderProcessorInterface`:

```php
namespace Acme\SyliusBonusPointsPlugin\OrderProcessing;

use Sylius\Component\Order\Model\OrderInterface;
use Sylius\Component\Order\Processor\OrderProcessorInterface;

final class BonusPointsOrderProcessor implements OrderProcessorInterface
{
    public function __construct(
        private BonusPointsCalculatorInterface $calculator,
    ) {}

    public function process(OrderInterface $order): void
    {
        if ($order->isEmpty()) {
            return;
        }

        $pointsDiscount = $this->calculator->calculateDiscount($order);
        if ($pointsDiscount <= 0) {
            return;
        }

        // Apply discount as an adjustment
        $adjustment = $this->createAdjustment($pointsDiscount);
        $order->addAdjustment($adjustment);
    }
}
```

Register the processor with the appropriate tag and priority:

```xml
<service id="acme_bonus_points.order_processor.bonus_points"
         class="Acme\SyliusBonusPointsPlugin\OrderProcessing\BonusPointsOrderProcessor">
    <argument type="service" id="acme_bonus_points.calculator"/>
    <tag name="sylius.order_processor" priority="40"/>
</service>
```

The priority determines when the processor runs relative to other processors. Core processors use specific priorities (prices: 50, shipping: 40, taxes: 30). Choose a priority that ensures the bonus points discount is calculated after prices but before or after taxes, depending on the business requirement.
