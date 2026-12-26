# Magento 2 REST and GraphQL API

## REST API Overview

Magento 2 exposes REST endpoints based on service contracts. Every repository interface method can be exposed as a REST endpoint via `webapi.xml` configuration. The API supports JSON request/response bodies and uses HTTP methods semantically (GET for reads, POST for creates, PUT for updates, DELETE for deletes).

## webapi.xml Configuration

Declare REST (and SOAP) endpoints in `etc/webapi.xml`:

```xml
<?xml version="1.0"?>
<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:noNamespaceSchemaLocation="urn:magento:module:Magento_Webapi:etc/webapi.xsd">
    <!-- GET /V1/vendorname-module/entities/:entityId -->
    <route url="/V1/vendorname-module/entities/:entityId" method="GET">
        <service class="VendorName\ModuleName\Api\CustomEntityRepositoryInterface" method="getById"/>
        <resources>
            <resource ref="VendorName_ModuleName::entity_view"/>
        </resources>
    </route>

    <!-- GET /V1/vendorname-module/entities (with search criteria) -->
    <route url="/V1/vendorname-module/entities" method="GET">
        <service class="VendorName\ModuleName\Api\CustomEntityRepositoryInterface" method="getList"/>
        <resources>
            <resource ref="VendorName_ModuleName::entity_view"/>
        </resources>
    </route>

    <!-- POST /V1/vendorname-module/entities -->
    <route url="/V1/vendorname-module/entities" method="POST">
        <service class="VendorName\ModuleName\Api\CustomEntityRepositoryInterface" method="save"/>
        <resources>
            <resource ref="VendorName_ModuleName::entity_manage"/>
        </resources>
    </route>

    <!-- PUT /V1/vendorname-module/entities/:entityId -->
    <route url="/V1/vendorname-module/entities/:entityId" method="PUT">
        <service class="VendorName\ModuleName\Api\CustomEntityRepositoryInterface" method="save"/>
        <resources>
            <resource ref="VendorName_ModuleName::entity_manage"/>
        </resources>
    </route>

    <!-- DELETE /V1/vendorname-module/entities/:entityId -->
    <route url="/V1/vendorname-module/entities/:entityId" method="DELETE">
        <service class="VendorName\ModuleName\Api\CustomEntityRepositoryInterface" method="deleteById"/>
        <resources>
            <resource ref="VendorName_ModuleName::entity_manage"/>
        </resources>
    </route>
</routes>
```

Key concepts:
- `url` defines the REST endpoint path. Parameters prefixed with `:` map to method arguments by name.
- `service` links to a PHP interface method. The method's return type and argument types determine the JSON request/response structure.
- `resources` define the ACL resource required to access the endpoint.

### Special Resource References

| Resource | Access level |
|---|---|
| `self` | Authenticated customer accessing their own data |
| `anonymous` | No authentication required (public endpoint) |
| `Magento_Backend::admin` | Any admin user |
| Custom ACL resource | Admin user with the specific permission |

### Customer Self-Service Endpoints

Use `self` resource for endpoints where customers manage their own data:

```xml
<route url="/V1/vendorname-module/my-entities" method="GET">
    <service class="VendorName\ModuleName\Api\CustomerEntityRepositoryInterface" method="getMyEntities"/>
    <resources>
        <resource ref="self"/>
    </resources>
    <data>
        <parameter name="customerId" force="true">%customer_id%</parameter>
    </data>
</route>
```

The `%customer_id%` token is replaced with the authenticated customer's ID. The `force="true"` attribute prevents the caller from overriding this value.

## Authentication

Magento REST API supports three authentication mechanisms:

### Admin Token Authentication

Request an admin token and include it in the Authorization header:

```bash
# Obtain token
curl -X POST https://magento.example.com/rest/V1/integration/admin/token \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Use token
curl https://magento.example.com/rest/V1/products/sku123 \
  -H "Authorization: Bearer <admin-token>"
```

### Customer Token Authentication

```bash
# Obtain token
curl -X POST https://magento.example.com/rest/V1/integration/customer/token \
  -H "Content-Type: application/json" \
  -d '{"username":"customer@example.com","password":"password123"}'

# Use token
curl https://magento.example.com/rest/V1/customers/me \
  -H "Authorization: Bearer <customer-token>"
```

### Integration Token (OAuth)

Integration tokens are created in the admin panel (System > Integrations). They provide permanent access without username/password exchange. Use for server-to-server communication:

```bash
curl https://magento.example.com/rest/V1/products \
  -H "Authorization: Bearer <integration-access-token>"
```

Integrations support OAuth 1.0a for more secure server-to-server flows.

## Custom REST Endpoints

Create custom endpoints by defining a service contract interface and exposing it via `webapi.xml`.

### Service Interface

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Api;

interface CustomOperationInterface
{
    /**
     * Perform a custom operation.
     *
     * @param string $sku
     * @param int $quantity
     * @return \VendorName\ModuleName\Api\Data\OperationResultInterface
     * @throws \Magento\Framework\Exception\LocalizedException
     */
    public function execute(string $sku, int $quantity): Data\OperationResultInterface;
}
```

### Result Interface

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Api\Data;

interface OperationResultInterface
{
    /**
     * @return bool
     */
    public function getSuccess(): bool;

    /**
     * @param bool $success
     * @return $this
     */
    public function setSuccess(bool $success): self;

    /**
     * @return string
     */
    public function getMessage(): string;

    /**
     * @param string $message
     * @return $this
     */
    public function setMessage(string $message): self;
}
```

### Important Docblock Rules

Magento's web API framework uses PHPDoc `@param` and `@return` annotations to determine request/response JSON structure. These annotations are **required** and must use fully qualified class names:

- Use `\VendorName\ModuleName\Api\Data\EntityInterface` (not the short name or use-imported name).
- For arrays, use `\VendorName\ModuleName\Api\Data\EntityInterface[]`.
- Scalar types: `string`, `int`, `float`, `bool`.
- Do not use `mixed`, `array` (without type), or `void` as return types for API methods.

### webapi.xml for Custom Endpoint

```xml
<route url="/V1/vendorname-module/custom-operation/:sku" method="POST">
    <service class="VendorName\ModuleName\Api\CustomOperationInterface" method="execute"/>
    <resources>
        <resource ref="VendorName_ModuleName::custom_operation"/>
    </resources>
</route>
```

### Store-Scoped API Requests

Prefix the URL with the store code to execute API calls in a specific store context:

```bash
# Default store
curl https://magento.example.com/rest/V1/products/sku123

# French store
curl https://magento.example.com/rest/fr/V1/products/sku123

# All stores
curl https://magento.example.com/rest/all/V1/products/sku123
```

## Search Criteria for List Endpoints

Use search criteria query parameters for filtering and pagination:

```bash
# Filter by status = 1, paginate to page 2 with 20 items per page
curl "https://magento.example.com/rest/V1/vendorname-module/entities?\
searchCriteria[filterGroups][0][filters][0][field]=status&\
searchCriteria[filterGroups][0][filters][0][value]=1&\
searchCriteria[filterGroups][0][filters][0][conditionType]=eq&\
searchCriteria[pageSize]=20&\
searchCriteria[currentPage]=2&\
searchCriteria[sortOrders][0][field]=created_at&\
searchCriteria[sortOrders][0][direction]=DESC"
```

Supported condition types: `eq`, `neq`, `gt`, `gteq`, `lt`, `lteq`, `like`, `in`, `nin`, `notnull`, `null`, `from`, `to`, `finset`.

## GraphQL API

Magento 2.3+ includes a GraphQL API for frontend applications. GraphQL is the preferred API for headless PWA storefronts.

### Schema Definition (schema.graphqls)

Define GraphQL types, queries, and mutations in `etc/schema.graphqls`:

```graphql
type Query {
    customEntity(id: Int! @doc(description: "Entity ID")): CustomEntity
        @resolver(class: "VendorName\\ModuleName\\Model\\Resolver\\CustomEntity")
        @doc(description: "Retrieve a custom entity by ID")
        @cache(cacheIdentity: "VendorName\\ModuleName\\Model\\Resolver\\CustomEntity\\Identity")

    customEntities(
        filter: CustomEntityFilterInput @doc(description: "Filter criteria")
        pageSize: Int = 20 @doc(description: "Page size")
        currentPage: Int = 1 @doc(description: "Current page")
    ): CustomEntityOutput
        @resolver(class: "VendorName\\ModuleName\\Model\\Resolver\\CustomEntities")
        @doc(description: "Retrieve a list of custom entities")
}

type Mutation {
    createCustomEntity(input: CustomEntityInput!): CustomEntity
        @resolver(class: "VendorName\\ModuleName\\Model\\Resolver\\CreateCustomEntity")
        @doc(description: "Create a new custom entity")

    updateCustomEntity(id: Int!, input: CustomEntityInput!): CustomEntity
        @resolver(class: "VendorName\\ModuleName\\Model\\Resolver\\UpdateCustomEntity")
        @doc(description: "Update an existing custom entity")

    deleteCustomEntity(id: Int!): Boolean
        @resolver(class: "VendorName\\ModuleName\\Model\\Resolver\\DeleteCustomEntity")
        @doc(description: "Delete a custom entity")
}

type CustomEntity @doc(description: "Custom entity data") {
    id: Int @doc(description: "Entity ID")
    name: String @doc(description: "Entity name")
    email: String @doc(description: "Entity email")
    status: Int @doc(description: "Entity status")
    created_at: String @doc(description: "Creation timestamp")
}

type CustomEntityOutput @doc(description: "Custom entity list output") {
    items: [CustomEntity] @doc(description: "List of entities")
    total_count: Int @doc(description: "Total number of matching entities")
    page_info: SearchResultPageInfo @doc(description: "Pagination information")
}

input CustomEntityInput @doc(description: "Custom entity input") {
    name: String @doc(description: "Entity name")
    email: String @doc(description: "Entity email")
    status: Int @doc(description: "Entity status")
}

input CustomEntityFilterInput @doc(description: "Filter input for custom entities") {
    name: FilterTypeInput @doc(description: "Filter by name")
    status: FilterTypeInput @doc(description: "Filter by status")
}
```

### Resolver Classes

Resolvers handle the data fetching logic for GraphQL queries and mutations:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model\Resolver;

use Magento\Framework\GraphQl\Config\Element\Field;
use Magento\Framework\GraphQl\Query\ResolverInterface;
use Magento\Framework\GraphQl\Schema\Type\ResolveInfo;
use VendorName\ModuleName\Api\CustomEntityRepositoryInterface;

class CustomEntity implements ResolverInterface
{
    public function __construct(
        private readonly CustomEntityRepositoryInterface $repository
    ) {
    }

    public function resolve(
        Field $field,
        $context,
        ResolveInfo $info,
        ?array $value = null,
        ?array $args = null
    ): array {
        $entityId = (int) $args['id'];
        $entity = $this->repository->getById($entityId);

        return [
            'id' => $entity->getEntityId(),
            'name' => $entity->getName(),
            'email' => $entity->getEmail(),
            'status' => $entity->getStatus(),
            'created_at' => $entity->getCreatedAt(),
        ];
    }
}
```

### Mutation Resolver

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model\Resolver;

use Magento\Framework\GraphQl\Config\Element\Field;
use Magento\Framework\GraphQl\Exception\GraphQlInputException;
use Magento\Framework\GraphQl\Query\ResolverInterface;
use Magento\Framework\GraphQl\Schema\Type\ResolveInfo;
use VendorName\ModuleName\Api\CustomEntityRepositoryInterface;
use VendorName\ModuleName\Api\Data\CustomEntityInterfaceFactory;

class CreateCustomEntity implements ResolverInterface
{
    public function __construct(
        private readonly CustomEntityRepositoryInterface $repository,
        private readonly CustomEntityInterfaceFactory $entityFactory
    ) {
    }

    public function resolve(
        Field $field,
        $context,
        ResolveInfo $info,
        ?array $value = null,
        ?array $args = null
    ): array {
        if (empty($args['input']['name'])) {
            throw new GraphQlInputException(__('Name is required.'));
        }

        $entity = $this->entityFactory->create();
        $entity->setName($args['input']['name']);
        $entity->setEmail($args['input']['email'] ?? null);
        $entity->setStatus($args['input']['status'] ?? 1);

        $saved = $this->repository->save($entity);

        return [
            'id' => $saved->getEntityId(),
            'name' => $saved->getName(),
            'email' => $saved->getEmail(),
            'status' => $saved->getStatus(),
            'created_at' => $saved->getCreatedAt(),
        ];
    }
}
```

### GraphQL Authentication Context

Check customer authentication in resolvers:

```php
public function resolve(Field $field, $context, ResolveInfo $info, ?array $value = null, ?array $args = null): array
{
    if ($context->getExtensionAttributes()->getIsCustomer() === false) {
        throw new GraphQlAuthorizationException(__('Customer is not authorized.'));
    }

    $customerId = (int) $context->getUserId();
    // ... proceed with customer-specific logic
}
```

### Cache Identity Classes

Implement cache identity for query-level caching:

```php
<?php
declare(strict_types=1);

namespace VendorName\ModuleName\Model\Resolver\CustomEntity;

use Magento\Framework\GraphQl\Query\Resolver\IdentityInterface;

class Identity implements IdentityInterface
{
    private string $cacheTag = 'vendorname_custom_entity';

    public function getIdentities(array $resolvedData): array
    {
        $ids = [];

        if (isset($resolvedData['id'])) {
            $ids[] = sprintf('%s_%s', $this->cacheTag, $resolvedData['id']);
        }

        $ids[] = $this->cacheTag;

        return $ids;
    }
}
```

### Extending Existing GraphQL Schema

Add fields to existing types by declaring them in `schema.graphqls`:

```graphql
# Extend the product type with custom attributes
type ProductInterface {
    custom_attribute: String
        @resolver(class: "VendorName\\ModuleName\\Model\\Resolver\\Product\\CustomAttribute")
        @doc(description: "Custom product attribute value")
}

# Extend the cart with custom data
type Cart {
    custom_cart_data: CustomCartData
        @resolver(class: "VendorName\\ModuleName\\Model\\Resolver\\Cart\\CustomCartData")
}
```

## API Versioning

Magento REST API uses URL versioning (`/V1/`, `/V2/`). The version prefix is part of the route URL in `webapi.xml`. Follow these rules:

- Use `V1` for initial release.
- Increment to `V2` only when making backward-incompatible changes to the request/response structure.
- Maintain both versions simultaneously during the deprecation period.
- Document deprecation timelines in the module changelog.

For GraphQL, versioning is handled through the schema -- add new fields without removing old ones. Mark deprecated fields with the `@deprecated` directive:

```graphql
type CustomEntity {
    id: Int
    name: String
    old_field: String @deprecated(reason: "Use new_field instead")
    new_field: String
}
```

## Error Handling in APIs

### REST Error Responses

Throw typed exceptions that Magento maps to HTTP status codes:

| Exception class | HTTP status |
|---|---|
| `NoSuchEntityException` | 404 |
| `InputException` | 400 |
| `AuthenticationException` | 401 |
| `AuthorizationException` | 403 |
| `CouldNotSaveException` | 500 |
| `CouldNotDeleteException` | 500 |
| `LocalizedException` | 500 |

### GraphQL Error Responses

Use GraphQL-specific exceptions:

| Exception class | Category |
|---|---|
| `GraphQlInputException` | Input validation errors |
| `GraphQlAuthorizationException` | Authentication/authorization failures |
| `GraphQlNoSuchEntityException` | Entity not found |
| `GraphQlAlreadyExistsException` | Duplicate entity |

## Rate Limiting

Magento does not include built-in API rate limiting. Implement rate limiting through:
- Web server configuration (Nginx `limit_req`, Apache `mod_ratelimit`)
- Reverse proxy (Varnish, Cloudflare)
- Custom Magento plugin on the web API dispatch layer
