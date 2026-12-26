# API Platform Integration

## Overview

Sylius 1.13+ introduces API Platform as the primary API layer, replacing the legacy FOSRestBundle/JMSSerializerBundle-based API (Sylius API v1). Sylius 2.0 makes API Platform the default storefront interface, enabling headless commerce architectures. API Platform provides automatic REST and GraphQL endpoints with serialization, validation, pagination, filtering, and OpenAPI documentation.

Sylius ships with API Platform resource definitions for all core entities (products, orders, customers, carts, channels, payments, shipments). Plugins extend this API by adding new resources, customizing serialization, and defining custom operations.

## Resource Declaration

### Attribute-Based Configuration

Expose a plugin entity through API Platform using PHP attributes:

```php
namespace Acme\SyliusBonusPointsPlugin\Entity;

use ApiPlatform\Metadata\ApiResource;
use ApiPlatform\Metadata\Get;
use ApiPlatform\Metadata\GetCollection;
use ApiPlatform\Metadata\Post;
use ApiPlatform\Metadata\Put;
use ApiPlatform\Metadata\Delete;
use Symfony\Component\Serializer\Annotation\Groups;

#[ApiResource(
    operations: [
        new GetCollection(),
        new Get(),
        new Post(),
        new Put(),
        new Delete(),
    ],
    normalizationContext: ['groups' => ['bonus_points:read']],
    denormalizationContext: ['groups' => ['bonus_points:write']],
    paginationItemsPerPage: 30,
)]
class BonusPoints implements BonusPointsInterface
{
    #[Groups(['bonus_points:read'])]
    private ?int $id = null;

    #[Groups(['bonus_points:read', 'bonus_points:write'])]
    private int $points = 0;

    #[Groups(['bonus_points:read'])]
    private ?\DateTimeInterface $createdAt = null;

    #[Groups(['bonus_points:read', 'bonus_points:write'])]
    private ?CustomerInterface $customer = null;
}
```

### XML-Based Configuration

For plugins that prefer XML (matching Sylius core style), define resources in `src/Resources/config/api_platform/`:

```xml
<!-- src/Resources/config/api_platform/BonusPoints.xml -->
<resources xmlns="https://api-platform.com/schema/metadata/resources-3.0">
    <resource class="Acme\SyliusBonusPointsPlugin\Entity\BonusPoints"
              shortName="BonusPoints">
        <operations>
            <operation class="ApiPlatform\Metadata\GetCollection"/>
            <operation class="ApiPlatform\Metadata\Get"/>
            <operation class="ApiPlatform\Metadata\Post"/>
            <operation class="ApiPlatform\Metadata\Put"/>
            <operation class="ApiPlatform\Metadata\Delete"/>
        </operations>
        <normalizationContext>
            <values>
                <value name="groups">
                    <values>
                        <value>bonus_points:read</value>
                    </values>
                </value>
            </values>
        </normalizationContext>
    </resource>
</resources>
```

Register the API Platform mapping path in the bundle extension:

```php
public function prepend(ContainerBuilder $container): void
{
    $container->prependExtensionConfig('api_platform', [
        'mapping' => [
            'paths' => [
                __DIR__ . '/../Resources/config/api_platform',
            ],
        ],
    ]);
}
```

## Serialization Groups

### Sylius Serialization Group Conventions

Sylius defines standard serialization groups that plugins should follow:

| Group | Context | Purpose |
|---|---|---|
| `shop:read` | Shop API GET | Fields visible to storefront customers |
| `shop:write` | Shop API POST/PUT | Fields writable by customers (cart, addresses) |
| `admin:read` | Admin API GET | Fields visible to administrators |
| `admin:write` | Admin API POST/PUT | Fields writable by administrators |
| `<resource>:read` | Resource-specific | Custom read fields for the resource |
| `<resource>:write` | Resource-specific | Custom write fields for the resource |

### Adding Fields to Core Resources

Add serialization groups to core Sylius entity extensions using the serializer configuration:

```yaml
# src/Resources/config/serialization/Customer.yaml
Acme\SyliusBonusPointsPlugin\Entity\BonusPointsAwareInterface:
    attributes:
        bonusPoints:
            groups:
                - admin:read
                - shop:read
```

This exposes the `bonusPoints` field on Customer API responses without modifying the core serializer configuration.

### Nested Resource Serialization

Control how related resources appear in API responses. Use IRI references for simple associations and embedded objects for detailed views:

```php
#[Groups(['bonus_points:read'])]
#[ApiProperty(readableLink: false)]  // Returns IRI string: /api/v2/customers/1
private ?CustomerInterface $customer = null;

#[Groups(['bonus_points:read'])]
#[ApiProperty(readableLink: true)]   // Returns embedded object with customer data
private ?CustomerInterface $customer = null;
```

## Operations

### Standard CRUD Operations

API Platform generates standard CRUD endpoints automatically. Customize individual operations:

```php
#[ApiResource(
    operations: [
        new GetCollection(
            uriTemplate: '/admin/bonus-points',
            normalizationContext: ['groups' => ['admin:read', 'bonus_points:read']],
            security: "is_granted('ROLE_API_ACCESS')",
        ),
        new Get(
            uriTemplate: '/admin/bonus-points/{id}',
            normalizationContext: ['groups' => ['admin:read', 'bonus_points:read']],
        ),
        new Post(
            uriTemplate: '/admin/bonus-points',
            denormalizationContext: ['groups' => ['admin:write', 'bonus_points:write']],
            security: "is_granted('ROLE_API_ACCESS')",
        ),
    ],
)]
```

### Custom Operations

Define custom operations for business logic that does not fit standard CRUD:

```php
#[ApiResource(
    operations: [
        new Post(
            uriTemplate: '/shop/bonus-points/redeem',
            controller: RedeemBonusPointsAction::class,
            input: RedeemBonusPointsInput::class,
            output: RedeemBonusPointsOutput::class,
            name: 'redeem',
        ),
    ],
)]
```

The action controller:

```php
namespace Acme\SyliusBonusPointsPlugin\Controller\Action;

use Symfony\Component\HttpKernel\Attribute\AsController;

#[AsController]
final class RedeemBonusPointsAction
{
    public function __construct(
        private BonusPointsRedeemerInterface $redeemer,
    ) {}

    public function __invoke(RedeemBonusPointsInput $data): RedeemBonusPointsOutput
    {
        $result = $this->redeemer->redeem(
            $data->customerId,
            $data->points,
            $data->orderId,
        );

        return new RedeemBonusPointsOutput(
            remainingPoints: $result->getRemainingPoints(),
            discountApplied: $result->getDiscountApplied(),
        );
    }
}
```

### Subresource Operations

Expose resources as subresources of parent entities:

```php
#[ApiResource(
    operations: [
        new GetCollection(
            uriTemplate: '/customers/{customerId}/bonus-points',
            uriVariables: [
                'customerId' => new Link(
                    fromProperty: 'bonusPoints',
                    fromClass: CustomerInterface::class,
                ),
            ],
        ),
    ],
)]
```

## Filters

### Built-In Filters

API Platform provides filters for common query patterns:

```php
use ApiPlatform\Doctrine\Orm\Filter\SearchFilter;
use ApiPlatform\Doctrine\Orm\Filter\DateFilter;
use ApiPlatform\Doctrine\Orm\Filter\OrderFilter;
use ApiPlatform\Doctrine\Orm\Filter\RangeFilter;

#[ApiResource]
#[ApiFilter(SearchFilter::class, properties: ['customer.email' => 'partial'])]
#[ApiFilter(DateFilter::class, properties: ['createdAt'])]
#[ApiFilter(OrderFilter::class, properties: ['points', 'createdAt'])]
#[ApiFilter(RangeFilter::class, properties: ['points'])]
class BonusPoints
{
}
```

This enables query parameters like:

- `GET /bonus-points?customer.email=john` -- Search by customer email
- `GET /bonus-points?createdAt[after]=2024-01-01` -- Filter by date range
- `GET /bonus-points?order[points]=desc` -- Sort by points descending
- `GET /bonus-points?points[gte]=100` -- Filter points >= 100

### Custom Filters

Create custom Doctrine ORM filters for complex query logic:

```php
namespace Acme\SyliusBonusPointsPlugin\Filter;

use ApiPlatform\Doctrine\Orm\Filter\AbstractFilter;
use ApiPlatform\Doctrine\Orm\Util\QueryNameGeneratorInterface;
use ApiPlatform\Metadata\Operation;
use Doctrine\ORM\QueryBuilder;

final class ChannelFilter extends AbstractFilter
{
    protected function filterProperty(
        string $property,
        $value,
        QueryBuilder $queryBuilder,
        QueryNameGeneratorInterface $queryNameGenerator,
        string $resourceClass,
        ?Operation $operation = null,
        array $context = [],
    ): void {
        if ('channel' !== $property) {
            return;
        }

        $parameterName = $queryNameGenerator->generateParameterName($property);
        $queryBuilder
            ->andWhere(sprintf('o.channel = :%s', $parameterName))
            ->setParameter($parameterName, $value);
    }

    public function getDescription(string $resourceClass): array
    {
        return [
            'channel' => [
                'property' => 'channel',
                'type' => 'string',
                'required' => false,
                'description' => 'Filter by channel code',
            ],
        ];
    }
}
```

## Data Providers

### Custom State Providers

Override how resources are fetched from the database using state providers (API Platform 3.x):

```php
namespace Acme\SyliusBonusPointsPlugin\State;

use ApiPlatform\Metadata\Operation;
use ApiPlatform\State\ProviderInterface;

final class BonusPointsProvider implements ProviderInterface
{
    public function __construct(
        private BonusPointsRepositoryInterface $repository,
        private ChannelContextInterface $channelContext,
    ) {}

    public function provide(
        Operation $operation,
        array $uriVariables = [],
        array $context = [],
    ): object|array|null {
        $channel = $this->channelContext->getChannel();

        if ($operation instanceof GetCollection) {
            return $this->repository->findByChannel($channel);
        }

        return $this->repository->findOneByIdAndChannel(
            $uriVariables['id'],
            $channel,
        );
    }
}
```

Register the provider on the resource:

```php
#[ApiResource(
    provider: BonusPointsProvider::class,
)]
```

### Custom State Processors

Override how resources are persisted using state processors:

```php
namespace Acme\SyliusBonusPointsPlugin\State;

use ApiPlatform\Metadata\Operation;
use ApiPlatform\State\ProcessorInterface;

final class BonusPointsProcessor implements ProcessorInterface
{
    public function __construct(
        private ProcessorInterface $persistProcessor,
        private EventDispatcherInterface $eventDispatcher,
    ) {}

    public function process(
        mixed $data,
        Operation $operation,
        array $uriVariables = [],
        array $context = [],
    ): mixed {
        $this->eventDispatcher->dispatch(
            new BonusPointsEvent($data),
            'acme_bonus_points.pre_process',
        );

        $result = $this->persistProcessor->process(
            $data, $operation, $uriVariables, $context,
        );

        $this->eventDispatcher->dispatch(
            new BonusPointsEvent($result),
            'acme_bonus_points.post_process',
        );

        return $result;
    }
}
```

## Custom Endpoints

### Adding Endpoints to Core Resources

Add custom endpoints to existing Sylius resources by defining additional operations. Use the `provider` and `processor` options to attach custom logic:

```xml
<!-- Extend the Order resource with a custom operation -->
<resource class="Sylius\Component\Core\Model\OrderInterface">
    <operations>
        <operation class="ApiPlatform\Metadata\Post"
                   uriTemplate="/shop/orders/{tokenValue}/apply-bonus"
                   controller="Acme\SyliusBonusPointsPlugin\Controller\Action\ApplyBonusAction"
                   name="apply_bonus">
            <denormalizationContext>
                <values>
                    <value name="groups">
                        <values>
                            <value>bonus_points:apply</value>
                        </values>
                    </value>
                </values>
            </denormalizationContext>
        </operation>
    </operations>
</resource>
```

### Security and Authorization

Secure API endpoints using Symfony security expressions:

```php
#[ApiResource(
    operations: [
        new GetCollection(
            security: "is_granted('ROLE_API_ACCESS')",
            securityMessage: 'Admin access required.',
        ),
        new Get(
            security: "is_granted('ROLE_API_ACCESS') or object.getCustomer() == user",
            securityMessage: 'Access denied.',
        ),
    ],
)]
```

### Validation

Apply Symfony validation constraints to API input:

```php
use Symfony\Component\Validator\Constraints as Assert;

class BonusPoints
{
    #[Assert\NotBlank]
    #[Assert\Positive]
    #[Groups(['bonus_points:write'])]
    private int $points;

    #[Assert\NotNull]
    #[Groups(['bonus_points:write'])]
    private ?CustomerInterface $customer = null;
}
```

Validation groups can be tied to specific operations:

```php
#[ApiResource(
    operations: [
        new Post(
            validationContext: ['groups' => ['Default', 'bonus_points:create']],
        ),
    ],
)]
```

## GraphQL Support

API Platform provides automatic GraphQL support when the `api-platform/graphql` package is installed. All resources exposed through API Platform become available as GraphQL types with queries and mutations.

### Enabling GraphQL

```yaml
# config/packages/api_platform.yaml
api_platform:
    graphql:
        enabled: true
```

### Custom GraphQL Resolvers

Add custom query and mutation resolvers for business logic:

```php
namespace Acme\SyliusBonusPointsPlugin\GraphQL\Resolver;

use ApiPlatform\GraphQl\Resolver\MutationResolverInterface;

final class RedeemBonusPointsMutationResolver implements MutationResolverInterface
{
    public function __invoke(?object $item, array $context): ?object
    {
        // Custom redemption logic
        return $item;
    }
}
```

### Sylius 2.0 API Conventions

Sylius 2.0 organizes API endpoints into two namespaces:

- `/api/v2/admin/` -- Admin API requiring `ROLE_API_ACCESS` authentication
- `/api/v2/shop/` -- Shop API for storefront operations (cart, checkout, customer account)

Plugins should follow this convention and prefix their endpoints accordingly. Use JWT authentication for admin API and customer token authentication for shop API.

## Pagination

### Default Pagination

API Platform uses cursor-based or offset pagination. Sylius defaults to page-based pagination with 30 items per page:

```php
#[ApiResource(
    paginationItemsPerPage: 30,
    paginationMaximumItemsPerPage: 100,
    paginationClientItemsPerPage: true,
)]
```

Clients control pagination with query parameters:

- `GET /bonus-points?page=2` -- Page 2 of results
- `GET /bonus-points?itemsPerPage=50` -- 50 items per page (when client control is enabled)

### Disabling Pagination

For resources where all items must be returned (configuration lists, lookup tables):

```php
#[ApiResource(
    paginationEnabled: false,
)]
```

## Error Handling

### Validation Errors

API Platform returns RFC 7807 Problem Details format for validation errors:

```json
{
    "@type": "ConstraintViolationList",
    "title": "An error occurred",
    "violations": [
        {
            "propertyPath": "points",
            "message": "This value should be positive."
        }
    ]
}
```

### Custom Error Responses

Return custom error responses from action controllers:

```php
use Symfony\Component\HttpKernel\Exception\UnprocessableEntityHttpException;

#[AsController]
final class RedeemBonusPointsAction
{
    public function __invoke(RedeemBonusPointsInput $data): RedeemBonusPointsOutput
    {
        if ($data->points > $this->getAvailablePoints($data->customerId)) {
            throw new UnprocessableEntityHttpException(
                'Insufficient bonus points for redemption.',
            );
        }

        // Process redemption
    }
}
```

### Exception Normalization

Register custom exception normalizers to control error response format for domain-specific exceptions:

```php
namespace Acme\SyliusBonusPointsPlugin\Serializer;

use Symfony\Component\Serializer\Normalizer\NormalizerInterface;

final class InsufficientPointsExceptionNormalizer implements NormalizerInterface
{
    public function normalize(
        mixed $object,
        ?string $format = null,
        array $context = [],
    ): array {
        return [
            'type' => '/errors/insufficient-points',
            'title' => 'Insufficient Bonus Points',
            'detail' => $object->getMessage(),
            'available_points' => $object->getAvailablePoints(),
            'requested_points' => $object->getRequestedPoints(),
        ];
    }

    public function supportsNormalization(
        mixed $data,
        ?string $format = null,
        array $context = [],
    ): bool {
        return $data instanceof InsufficientPointsException;
    }
}
```

## DTO Input/Output

### Input DTOs

Use input DTOs to decouple API input from entity structure:

```php
namespace Acme\SyliusBonusPointsPlugin\Dto;

use Symfony\Component\Validator\Constraints as Assert;

final class RedeemBonusPointsInput
{
    #[Assert\NotBlank]
    #[Assert\Positive]
    public int $points;

    #[Assert\NotBlank]
    public string $customerId;

    #[Assert\NotBlank]
    public string $orderId;
}
```

### Output DTOs

Use output DTOs to control the response shape:

```php
namespace Acme\SyliusBonusPointsPlugin\Dto;

final class RedeemBonusPointsOutput
{
    public function __construct(
        public readonly int $remainingPoints,
        public readonly int $discountApplied,
        public readonly string $transactionId,
    ) {}
}
```

Register DTOs on the operation:

```php
#[ApiResource(
    operations: [
        new Post(
            uriTemplate: '/shop/bonus-points/redeem',
            input: RedeemBonusPointsInput::class,
            output: RedeemBonusPointsOutput::class,
        ),
    ],
)]
```

## Testing API Endpoints

### Functional API Tests

Test API endpoints with Symfony's built-in HTTP client:

```php
namespace Acme\SyliusBonusPointsPlugin\Tests\Api;

use Symfony\Bundle\FrameworkBundle\Test\WebTestCase;

final class BonusPointsEndpointTest extends WebTestCase
{
    public function test_it_lists_bonus_points_for_authenticated_admin(): void
    {
        $client = static::createClient();
        $client->request(
            'GET',
            '/api/v2/admin/bonus-points',
            [],
            [],
            [
                'HTTP_ACCEPT' => 'application/ld+json',
                'HTTP_Authorization' => 'Bearer ' . $this->getAdminToken(),
            ],
        );

        $this->assertResponseStatusCodeSame(200);
        $response = json_decode($client->getResponse()->getContent(), true);
        $this->assertArrayHasKey('hydra:member', $response);
    }

    public function test_it_denies_access_to_unauthenticated_requests(): void
    {
        $client = static::createClient();
        $client->request('GET', '/api/v2/admin/bonus-points');

        $this->assertResponseStatusCodeSame(401);
    }
}
```

### OpenAPI Documentation

API Platform auto-generates OpenAPI (Swagger) documentation. Customize the documentation with metadata:

```php
#[ApiResource(
    shortName: 'BonusPoints',
    description: 'Manage customer bonus points for loyalty rewards.',
)]
```

Access the generated documentation at `/api/v2/docs` (JSON) or through the Swagger UI at `/api/v2`.
