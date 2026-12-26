# Testing with Behat

## Overview

Sylius uses a three-tier testing strategy: Behat for acceptance testing, PHPSpec for unit-level specification, and PHPUnit for integration testing. The plugin skeleton ships with configurations for all three. Behat is the most prominent -- Sylius core contains thousands of Behat scenarios, and plugins are expected to follow the same approach for admin and shop user flows.

## Behat and Mink

### Behat Configuration

The plugin skeleton includes a `behat.yml.dist` file configured for the test application:

```yaml
# behat.yml.dist
default:
    extensions:
        Behat\MinkExtension:
            sessions:
                default:
                    symfony: ~
                javascript:
                    selenium2:
                        browser: chrome
            base_url: "http://localhost:8080/"
        FriendsOfBehat\SymfonyExtension:
            bootstrap: tests/Application/config/bootstrap.php
            kernel:
                class: Tests\Acme\SyliusBonusPointsPlugin\Application\Kernel
    suites:
        admin_bonus_points:
            contexts:
                - Acme\SyliusBonusPointsPlugin\Tests\Behat\Context\Admin\BonusPointsContext
            filters:
                tags: "@admin_bonus_points"
```

### Writing Feature Files

Feature files describe user-facing behavior in Gherkin syntax:

```gherkin
# features/admin/managing_bonus_points.feature
@admin_bonus_points
Feature: Managing bonus points in the admin
    In order to reward loyal customers
    As an Administrator
    I want to manage bonus points

    Background:
        Given the store operates on a single channel in "United States"
        And there is a customer "john@example.com"
        And I am logged in as an administrator

    Scenario: Browsing bonus points
        Given the customer "john@example.com" has 500 bonus points
        When I browse bonus points
        Then I should see 1 bonus points entry in the list
        And I should see a bonus points entry for "john@example.com" with 500 points

    Scenario: Adding bonus points to a customer
        When I want to add bonus points
        And I specify 200 points for customer "john@example.com"
        And I add it
        Then I should be notified that it has been successfully created
        And the customer "john@example.com" should have 200 bonus points
```

### Context Classes

Context classes implement the step definitions. Follow Sylius conventions by separating UI interaction (page objects) from assertions:

```php
namespace Acme\SyliusBonusPointsPlugin\Tests\Behat\Context\Admin;

use Behat\Behat\Context\Context;
use Webmozart\Assert\Assert;

final class BonusPointsContext implements Context
{
    public function __construct(
        private IndexPageInterface $indexPage,
        private CreatePageInterface $createPage,
        private BonusPointsRepositoryInterface $bonusPointsRepository,
        private CustomerRepositoryInterface $customerRepository,
    ) {}

    /**
     * @Given the customer :email has :points bonus points
     */
    public function theCustomerHasBonusPoints(string $email, int $points): void
    {
        $customer = $this->customerRepository->findOneByEmail($email);
        Assert::notNull($customer);

        $bonusPoints = new BonusPoints();
        $bonusPoints->setCustomer($customer);
        $bonusPoints->setPoints($points);

        $this->bonusPointsRepository->add($bonusPoints);
    }

    /**
     * @When I browse bonus points
     */
    public function iBrowseBonusPoints(): void
    {
        $this->indexPage->open();
    }

    /**
     * @Then I should see :count bonus points entry in the list
     */
    public function iShouldSeeBonusPointsEntriesInTheList(int $count): void
    {
        Assert::eq($this->indexPage->countItems(), $count);
    }

    /**
     * @Then I should see a bonus points entry for :email with :points points
     */
    public function iShouldSeeABonusPointsEntryForWithPoints(
        string $email,
        int $points,
    ): void {
        Assert::true($this->indexPage->hasEntryWithEmailAndPoints($email, $points));
    }
}
```

### Page Objects

Sylius uses page objects to abstract UI interactions. Create page interfaces and implementations for plugin admin pages:

```php
namespace Acme\SyliusBonusPointsPlugin\Tests\Behat\Page\Admin\BonusPoints;

use Sylius\Behat\Page\Admin\Crud\IndexPageInterface as BaseIndexPageInterface;

interface IndexPageInterface extends BaseIndexPageInterface
{
    public function hasEntryWithEmailAndPoints(string $email, int $points): bool;
}
```

```php
namespace Acme\SyliusBonusPointsPlugin\Tests\Behat\Page\Admin\BonusPoints;

use Sylius\Behat\Page\Admin\Crud\IndexPage as BaseIndexPage;

final class IndexPage extends BaseIndexPage implements IndexPageInterface
{
    public function hasEntryWithEmailAndPoints(string $email, int $points): bool
    {
        $row = $this->getDocument()->find('css', sprintf(
            'table tbody tr:contains("%s"):contains("%d")',
            $email,
            $points,
        ));

        return null !== $row;
    }
}
```

### Registering Behat Services

Register page objects and contexts as Symfony services in the test application:

```yaml
# tests/Behat/Resources/services.yml
services:
    acme_bonus_points.behat.page.admin.bonus_points.index:
        class: Acme\SyliusBonusPointsPlugin\Tests\Behat\Page\Admin\BonusPoints\IndexPage
        parent: sylius.behat.page.admin.crud.index
        arguments:
            - 'acme_bonus_points_admin_bonus_points_index'
        public: true

    acme_bonus_points.behat.context.admin.bonus_points:
        class: Acme\SyliusBonusPointsPlugin\Tests\Behat\Context\Admin\BonusPointsContext
        arguments:
            - '@acme_bonus_points.behat.page.admin.bonus_points.index'
            - '@acme_bonus_points.behat.page.admin.bonus_points.create'
            - '@acme_bonus_points.repository.bonus_points'
            - '@sylius.repository.customer'
        public: true
```

### Sylius Behat Helpers

Sylius provides reusable Behat contexts and helpers:

| Helper | Purpose |
|---|---|
| `SharedStorageInterface` | Share data between step definitions (store created entities for later assertion) |
| `NotificationCheckerInterface` | Assert flash messages (success, error, warning) |
| `CurrentPageResolverInterface` | Determine which page is currently displayed |
| `Sylius\Behat\Context\Setup\*` | Reusable setup contexts (channels, products, customers, orders) |
| `Sylius\Behat\Context\Ui\Admin\*` | Reusable admin UI interaction contexts |

Use `SharedStorage` to pass entities between Given/When/Then steps:

```php
/**
 * @Given I have a customer :email
 */
public function iHaveACustomer(string $email): void
{
    $customer = $this->customerRepository->findOneByEmail($email);
    $this->sharedStorage->set('customer', $customer);
}

/**
 * @When I add :points bonus points
 */
public function iAddBonusPoints(int $points): void
{
    $customer = $this->sharedStorage->get('customer');
    // ... use the customer from shared storage
}
```

## PHPSpec

### Unit-Level Specifications

PHPSpec provides a behavior-driven approach to unit testing. Sylius core uses PHPSpec extensively for domain logic:

```php
namespace spec\Acme\SyliusBonusPointsPlugin\Calculator;

use PhpSpec\ObjectBehavior;
use Prophecy\Argument;

class PointsCalculatorSpec extends ObjectBehavior
{
    function let(BonusPointsRepositoryInterface $repository): void
    {
        $this->beConstructedWith($repository, 10);
    }

    function it_is_initializable(): void
    {
        $this->shouldHaveType(PointsCalculator::class);
    }

    function it_implements_the_calculator_interface(): void
    {
        $this->shouldImplement(PointsCalculatorInterface::class);
    }

    function it_calculates_points_for_an_order_total(): void
    {
        $this->calculate(5000)->shouldReturn(500); // $50.00 * 10 points
    }

    function it_returns_zero_for_zero_total(): void
    {
        $this->calculate(0)->shouldReturn(0);
    }

    function it_rounds_down_fractional_points(): void
    {
        $this->calculate(999)->shouldReturn(99); // $9.99 * 10 = 99.9 -> 99
    }
}
```

### PHPSpec Configuration

```yaml
# phpspec.yml
suites:
    main:
        namespace: Acme\SyliusBonusPointsPlugin
        psr4_prefix: Acme\SyliusBonusPointsPlugin
        src_path: src
        spec_path: tests
        spec_prefix: spec
```

### When to Use PHPSpec vs PHPUnit

- **PHPSpec** -- Pure domain logic, calculators, resolvers, value objects, state machines. Classes with no infrastructure dependencies.
- **PHPUnit** -- Database queries, service wiring, API endpoints, Doctrine mappings, container integration. Classes that require a running Symfony kernel.

## PHPUnit Integration

### Integration Tests

Test service wiring, database operations, and API endpoints with PHPUnit and the Symfony test kernel:

```php
namespace Acme\SyliusBonusPointsPlugin\Tests\Integration;

use Symfony\Bundle\FrameworkBundle\Test\KernelTestCase;

final class BonusPointsRepositoryTest extends KernelTestCase
{
    private BonusPointsRepositoryInterface $repository;

    protected function setUp(): void
    {
        self::bootKernel();
        $this->repository = self::getContainer()->get('acme_bonus_points.repository.bonus_points');
    }

    public function test_it_persists_and_retrieves_bonus_points(): void
    {
        $bonusPoints = new BonusPoints();
        $bonusPoints->setPoints(100);

        $this->repository->add($bonusPoints);

        $found = $this->repository->find($bonusPoints->getId());
        self::assertNotNull($found);
        self::assertSame(100, $found->getPoints());
    }
}
```

### API Endpoint Tests

Test API Platform endpoints:

```php
namespace Acme\SyliusBonusPointsPlugin\Tests\Api;

use ApiPlatform\Symfony\Bundle\Test\ApiTestCase;

final class BonusPointsApiTest extends ApiTestCase
{
    public function test_it_returns_bonus_points_collection(): void
    {
        $response = static::createClient()->request('GET', '/api/v2/admin/bonus-points', [
            'headers' => ['Authorization' => 'Bearer ' . $this->getAdminToken()],
        ]);

        self::assertResponseIsSuccessful();
        self::assertJsonContains(['@type' => 'hydra:Collection']);
    }
}
```

## Test Fixtures

### Fixture Configuration

Create fixture files for populating the test database with sample data:

```yaml
# tests/Application/config/fixtures/bonus_points.yml
sylius_fixtures:
    suites:
        bonus_points:
            listeners:
                logger: ~
            fixtures:
                bonus_points:
                    name: custom
                    options:
                        custom:
                            - points: 500
                              customer: "john@example.com"
                            - points: 200
                              customer: "jane@example.com"
```

### Custom Fixture Classes

Create custom fixtures for plugin-specific data:

```php
namespace Acme\SyliusBonusPointsPlugin\Fixture;

use Sylius\Bundle\FixturesBundle\Fixture\AbstractFixture;
use Symfony\Component\Config\Definition\Builder\ArrayNodeDefinition;

final class BonusPointsFixture extends AbstractFixture
{
    public function __construct(
        private FactoryInterface $bonusPointsFactory,
        private RepositoryInterface $bonusPointsRepository,
        private CustomerRepositoryInterface $customerRepository,
    ) {}

    public function getName(): string
    {
        return 'bonus_points';
    }

    public function load(array $options): void
    {
        foreach ($options['custom'] as $data) {
            $customer = $this->customerRepository->findOneByEmail($data['customer']);
            $bonusPoints = $this->bonusPointsFactory->createNew();
            $bonusPoints->setPoints($data['points']);
            $bonusPoints->setCustomer($customer);
            $this->bonusPointsRepository->add($bonusPoints);
        }
    }

    protected function configureOptionsNode(ArrayNodeDefinition $optionsNode): void
    {
        $optionsNode
            ->children()
                ->arrayNode('custom')
                    ->arrayPrototype()
                        ->children()
                            ->integerNode('points')->isRequired()->end()
                            ->scalarNode('customer')->isRequired()->end()
                        ->end()
                    ->end()
                ->end()
            ->end();
    }
}
```

## CI Configuration

### GitHub Actions

Set up CI to run all three test tiers:

```yaml
# .github/workflows/build.yml
name: Build
on: [push, pull_request]

jobs:
    tests:
        runs-on: ubuntu-latest
        strategy:
            matrix:
                php: ['8.1', '8.2', '8.3']
                sylius: ['^1.13', '^2.0']
        steps:
            - uses: actions/checkout@v4
            - uses: shivammathur/setup-php@v2
              with:
                  php-version: ${{ matrix.php }}
                  extensions: intl, gd, pdo_mysql
            - run: composer require "sylius/sylius:${{ matrix.sylius }}" --no-update
            - run: composer install --no-interaction
            - run: vendor/bin/phpspec run
            - run: vendor/bin/phpunit
            - run: |
                  cd tests/Application
                  bin/console doctrine:database:create --env=test
                  bin/console doctrine:schema:create --env=test
                  bin/console sylius:fixtures:load default --no-interaction --env=test
            - run: vendor/bin/behat --strict --no-interaction
```

### Running Tests Locally

```bash
# PHPSpec (unit specs)
vendor/bin/phpspec run

# PHPUnit (integration tests)
vendor/bin/phpunit

# Behat (acceptance tests)
vendor/bin/behat --strict

# Single Behat scenario
vendor/bin/behat features/admin/managing_bonus_points.feature:15

# Behat with specific suite
vendor/bin/behat --suite=admin_bonus_points
```

### Code Quality Tools

The plugin skeleton includes configuration for code quality tools:

- **PHPStan** -- Static analysis (`vendor/bin/phpstan analyse`)
- **ECS (Easy Coding Standard)** -- Code style checking (`vendor/bin/ecs check src/`)
- **Psalm** -- Type-level static analysis (optional)

Run all quality checks before committing:

```bash
vendor/bin/phpstan analyse -l max src/
vendor/bin/ecs check src/ tests/
vendor/bin/phpspec run
vendor/bin/phpunit
vendor/bin/behat --strict
```

## Test Database Management

### Database Setup for Tests

Configure a separate test database in the test application:

```yaml
# tests/Application/config/packages/test/doctrine.yaml
doctrine:
    dbal:
        url: '%env(resolve:DATABASE_URL)%_test'
```

Set up and tear down the database before each test run:

```bash
cd tests/Application
bin/console doctrine:database:create --env=test --if-not-exists
bin/console doctrine:schema:update --env=test --force
bin/console sylius:fixtures:load default --no-interaction --env=test
```

### Transaction Rollback

For PHPUnit integration tests, wrap each test in a database transaction and roll back afterward to keep the database clean:

```php
use Doctrine\ORM\EntityManagerInterface;

abstract class DatabaseTestCase extends KernelTestCase
{
    private EntityManagerInterface $entityManager;

    protected function setUp(): void
    {
        self::bootKernel();
        $this->entityManager = self::getContainer()->get('doctrine.orm.entity_manager');
        $this->entityManager->beginTransaction();
    }

    protected function tearDown(): void
    {
        $this->entityManager->rollback();
        parent::tearDown();
    }
}
```

## Behat Best Practices

### Scenario Independence

Each Behat scenario must be independent -- it must not depend on state created by a previous scenario. Use the `Background` section for common setup and reset the database between scenarios using Sylius's database purger.

### Context Organization

Organize contexts by responsibility:

- **Setup contexts** -- `Given` steps that create database state (customers, products, orders).
- **UI contexts** -- `When` steps that interact with the browser or HTTP client.
- **Assertion contexts** -- `Then` steps that verify expected outcomes.

Keep contexts focused. A single context class should cover one feature area. Use dependency injection to share services between context classes.

### Debugging Failed Scenarios

When a Behat scenario fails, use these techniques to diagnose:

- **Screenshots on failure** -- Configure Mink to capture screenshots on failed JavaScript scenarios.
- **HTML dump** -- Use `$this->getSession()->getPage()->getContent()` to inspect the raw HTML at the point of failure.
- **Step-by-step execution** -- Run a single scenario with the `--verbose` flag for detailed output.
- **Symfony Profiler** -- Enable the profiler in the test environment to inspect database queries and service calls during the scenario.

```bash
# Run with verbose output for debugging
vendor/bin/behat features/admin/managing_bonus_points.feature --verbose

# Run with specific formatter for detailed step output
vendor/bin/behat --format=pretty --out=std --format=progress --out=std
```
