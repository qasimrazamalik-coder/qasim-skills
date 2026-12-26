# Data Access and Entity Framework in nopCommerce Plugins

## Overview

nopCommerce uses a layered data access architecture combining Linq2DB as the primary ORM and FluentMigrator for schema migrations. In earlier versions (pre-4.40), nopCommerce used Entity Framework Core, but the current architecture has migrated to Linq2DB for improved performance and finer control over SQL generation. Plugins interact with the database exclusively through the `IRepository<T>` pattern and entity builders, ensuring portability between Microsoft SQL Server and PostgreSQL.

## Entity Classes

Plugin entities extend `BaseEntity`, which provides the auto-incrementing integer `Id` property. Define entity classes in the `Domain/` directory of the plugin.

### Basic Entity

```csharp
using Nop.Core;

public class PaymentTransaction : BaseEntity
{
    public string TransactionId { get; set; }
    public string GatewayOrderId { get; set; }
    public int OrderId { get; set; }
    public int CustomerId { get; set; }
    public decimal Amount { get; set; }
    public string CurrencyCode { get; set; }
    public int StatusId { get; set; }
    public string ErrorMessage { get; set; }
    public DateTime CreatedOnUtc { get; set; }
    public DateTime? ProcessedOnUtc { get; set; }

    public PaymentTransactionStatus Status
    {
        get => (PaymentTransactionStatus)StatusId;
        set => StatusId = (int)value;
    }
}

public enum PaymentTransactionStatus
{
    Pending = 0,
    Authorized = 10,
    Captured = 20,
    Refunded = 30,
    Voided = 40,
    Failed = 50
}
```

### Entity Design Rules

- **Always extend `BaseEntity`.** The `Id` property is the primary key and is auto-incremented. Do not override it.
- **Use primitive types for properties.** String, int, decimal, DateTime, bool, and byte arrays. Navigation properties (object references) are not supported in nopCommerce's Linq2DB data layer.
- **Store enum values as integers.** Define an `int` backing property (`StatusId`) and a computed enum property (`Status`) for type-safe access in code.
- **Use UTC for all DateTime properties.** nopCommerce stores and compares dates in UTC. Suffix DateTime properties with `Utc` to clarify the timezone convention.
- **Avoid nullable reference types in entity properties** unless the column is genuinely nullable in the database. Use `string.Empty` as the default for string properties.

### Relationships Between Entities

nopCommerce does not use EF-style navigation properties. Model relationships using foreign key integer properties and resolve related entities via service calls:

```csharp
public class PaymentTransaction : BaseEntity
{
    public int OrderId { get; set; }  // FK to Order table
    public int CustomerId { get; set; }  // FK to Customer table
}

// Resolve relationships in the service layer
public class PaymentTransactionService : IPaymentTransactionService
{
    private readonly IRepository<PaymentTransaction> _transactionRepository;
    private readonly IOrderService _orderService;

    public async Task<Order> GetOrderForTransactionAsync(PaymentTransaction transaction)
    {
        return await _orderService.GetOrderByIdAsync(transaction.OrderId);
    }
}
```

## Entity Builders (Schema Mapping)

Entity builders define the database schema for plugin entities. They map entity properties to table columns with type, length, nullability, and index constraints.

### NopEntityBuilder<T>

```csharp
using FluentMigrator.Builders.Create.Table;
using Nop.Data.Mapping.Builders;
using Nop.Plugin.Payment.Stripe.Domain;

public class PaymentTransactionBuilder : NopEntityBuilder<PaymentTransaction>
{
    public override void MapEntity(CreateTableExpressionBuilder table)
    {
        table
            .WithColumn(nameof(PaymentTransaction.TransactionId))
                .AsString(100).NotNullable()
            .WithColumn(nameof(PaymentTransaction.GatewayOrderId))
                .AsString(100).Nullable()
            .WithColumn(nameof(PaymentTransaction.OrderId))
                .AsInt32().NotNullable()
            .WithColumn(nameof(PaymentTransaction.CustomerId))
                .AsInt32().NotNullable()
            .WithColumn(nameof(PaymentTransaction.Amount))
                .AsDecimal(18, 4).NotNullable()
            .WithColumn(nameof(PaymentTransaction.CurrencyCode))
                .AsString(3).NotNullable()
            .WithColumn(nameof(PaymentTransaction.StatusId))
                .AsInt32().NotNullable().WithDefaultValue(0)
            .WithColumn(nameof(PaymentTransaction.ErrorMessage))
                .AsString(1000).Nullable()
            .WithColumn(nameof(PaymentTransaction.CreatedOnUtc))
                .AsDateTime2().NotNullable()
            .WithColumn(nameof(PaymentTransaction.ProcessedOnUtc))
                .AsDateTime2().Nullable();
    }
}
```

### Column Type Mapping

| C# Type | FluentMigrator Method | SQL Server Type | PostgreSQL Type |
|---------|----------------------|----------------|-----------------|
| `string` | `.AsString(length)` | `nvarchar(length)` | `varchar(length)` |
| `string` (long) | `.AsString(int.MaxValue)` | `nvarchar(max)` | `text` |
| `int` | `.AsInt32()` | `int` | `integer` |
| `long` | `.AsInt64()` | `bigint` | `bigint` |
| `decimal` | `.AsDecimal(precision, scale)` | `decimal(p,s)` | `numeric(p,s)` |
| `bool` | `.AsBoolean()` | `bit` | `boolean` |
| `DateTime` | `.AsDateTime2()` | `datetime2` | `timestamp` |
| `Guid` | `.AsGuid()` | `uniqueidentifier` | `uuid` |
| `byte[]` | `.AsBinary(length)` | `varbinary(length)` | `bytea` |

### Naming Conventions

nopCommerce derives the table name from the entity class name. The `PaymentTransaction` entity maps to a table named `PaymentTransaction`. To use a custom table name, override `MapEntity` and call the table builder with a custom name. By convention, use the plugin-specific prefix to avoid name collisions: for example, `StripePaymentTransaction`.

### Entity Builder Discovery

nopCommerce discovers entity builders automatically by scanning plugin assemblies for classes that implement `IEntityBuilder`. No explicit registration is needed -- place the builder class anywhere in the plugin project and it is picked up at startup.

## FluentMigrator Migrations

Migrations define incremental schema changes using FluentMigrator. Each migration is a class decorated with `[NopMigration]` that specifies when the migration runs (installation vs. update) and the execution order.

### Installation Migration

Run once when the plugin is installed:

```csharp
using FluentMigrator;
using Nop.Data.Extensions;
using Nop.Data.Migrations;
using Nop.Plugin.Payment.Stripe.Domain;

[NopMigration("2024-01-15 12:00:00", "Stripe: create PaymentTransaction table",
    MigrationProcessType.Installation)]
public class CreatePaymentTransactionTable : AutoReversingMigration
{
    public override void Up()
    {
        Create.TableFor<PaymentTransaction>();
    }
}
```

`Create.TableFor<T>()` reads the entity builder for `T` and generates the CREATE TABLE statement with all columns, constraints, and the primary key.

### Update Migration

Run when the plugin is already installed and has been updated to a new version:

```csharp
[NopMigration("2024-06-01 12:00:00", "Stripe: add RefundId to PaymentTransaction",
    MigrationProcessType.Update)]
public class AddRefundIdColumn : AutoReversingMigration
{
    public override void Up()
    {
        Create.Column(nameof(PaymentTransaction.RefundId))
            .OnTable(nameof(PaymentTransaction))
            .AsString(100)
            .Nullable();
    }
}
```

### Migration Best Practices

- **Use `AutoReversingMigration`** when possible. It automatically generates the `Down()` method (e.g., dropping a column that `Up()` created). If the migration is not auto-reversible (data transformation, dropping columns), extend `Migration` instead and implement both `Up()` and `Down()`.
- **Use descriptive timestamps.** The timestamp in `[NopMigration]` determines execution order. Use the format `"YYYY-MM-DD HH:mm:ss"` with increasing timestamps for sequential migrations.
- **Include the plugin name in the description.** This makes it easy to identify which plugin owns a migration in logs and error messages.
- **Never modify an existing migration** that has been released. Create a new migration instead. Changing an existing migration causes errors for users who already ran it.
- **Tag migrations correctly.** Use `MigrationProcessType.Installation` for tables created during install. Use `MigrationProcessType.Update` for schema changes in plugin updates. Use `MigrationProcessType.NoMatter` if the migration should run regardless of context.

### Adding Indexes

```csharp
[NopMigration("2024-01-15 12:01:00", "Stripe: add indexes to PaymentTransaction",
    MigrationProcessType.Installation)]
public class AddPaymentTransactionIndexes : AutoReversingMigration
{
    public override void Up()
    {
        Create.Index("IX_PaymentTransaction_OrderId")
            .OnTable(nameof(PaymentTransaction))
            .OnColumn(nameof(PaymentTransaction.OrderId))
            .Ascending()
            .WithOptions().NonClustered();

        Create.Index("IX_PaymentTransaction_TransactionId")
            .OnTable(nameof(PaymentTransaction))
            .OnColumn(nameof(PaymentTransaction.TransactionId))
            .Ascending()
            .WithOptions().NonClustered()
            .WithOptions().Unique();
    }
}
```

### Seeding Data

Insert default data during installation:

```csharp
[NopMigration("2024-01-15 12:02:00", "Stripe: seed default data",
    MigrationProcessType.Installation)]
public class SeedDefaultData : Migration
{
    private readonly IRepository<PaymentTransactionStatus> _statusRepo;

    public SeedDefaultData(IRepository<PaymentTransactionStatus> statusRepo)
    {
        _statusRepo = statusRepo;
    }

    public override void Up()
    {
        // Seed operations using IRepository
    }

    public override void Down()
    {
        // Reverse seed operations
    }
}
```

## IRepository<T> Pattern

`IRepository<T>` is the primary data access interface in nopCommerce. It provides CRUD operations, querying, and bulk operations for any entity type.

### Core Methods

```csharp
public interface IRepository<TEntity> where TEntity : BaseEntity
{
    Task<TEntity> GetByIdAsync(int? id, ...);
    Task<IList<TEntity>> GetByIdsAsync(IList<int> ids, ...);
    Task<IList<TEntity>> GetAllAsync(
        Func<IQueryable<TEntity>, IQueryable<TEntity>> func = null, ...);
    Task<IPagedList<TEntity>> GetAllPagedAsync(
        Func<IQueryable<TEntity>, IQueryable<TEntity>> func = null,
        int pageIndex = 0, int pageSize = int.MaxValue, ...);
    Task InsertAsync(TEntity entity, bool publishEvent = true);
    Task InsertAsync(IList<TEntity> entities, bool publishEvent = true);
    Task UpdateAsync(TEntity entity, bool publishEvent = true);
    Task UpdateAsync(IList<TEntity> entities, bool publishEvent = true);
    Task DeleteAsync(TEntity entity, bool publishEvent = true);
    Task DeleteAsync(IList<TEntity> entities, bool publishEvent = true);
    Task<int> DeleteAsync(Expression<Func<TEntity, bool>> predicate);
    IQueryable<TEntity> Table { get; }
}
```

### Basic CRUD Operations

```csharp
public class PaymentTransactionService : IPaymentTransactionService
{
    private readonly IRepository<PaymentTransaction> _transactionRepository;

    public PaymentTransactionService(IRepository<PaymentTransaction> transactionRepository)
    {
        _transactionRepository = transactionRepository;
    }

    // Create
    public async Task InsertTransactionAsync(PaymentTransaction transaction)
    {
        await _transactionRepository.InsertAsync(transaction);
    }

    // Read by ID
    public async Task<PaymentTransaction> GetTransactionByIdAsync(int id)
    {
        return await _transactionRepository.GetByIdAsync(id);
    }

    // Read with filter
    public async Task<IList<PaymentTransaction>> GetTransactionsByOrderIdAsync(int orderId)
    {
        return await _transactionRepository.GetAllAsync(query =>
            query.Where(t => t.OrderId == orderId)
                 .OrderByDescending(t => t.CreatedOnUtc));
    }

    // Read with pagination
    public async Task<IPagedList<PaymentTransaction>> GetTransactionsPagedAsync(
        int pageIndex, int pageSize, int? statusId = null)
    {
        return await _transactionRepository.GetAllPagedAsync(query =>
        {
            if (statusId.HasValue)
                query = query.Where(t => t.StatusId == statusId.Value);

            return query.OrderByDescending(t => t.CreatedOnUtc);
        }, pageIndex, pageSize);
    }

    // Update
    public async Task UpdateTransactionAsync(PaymentTransaction transaction)
    {
        await _transactionRepository.UpdateAsync(transaction);
    }

    // Delete
    public async Task DeleteTransactionAsync(PaymentTransaction transaction)
    {
        await _transactionRepository.DeleteAsync(transaction);
    }

    // Bulk delete with predicate
    public async Task DeleteOldTransactionsAsync(DateTime olderThanUtc)
    {
        await _transactionRepository.DeleteAsync(t => t.CreatedOnUtc < olderThanUtc);
    }
}
```

### Event Publishing

By default, `InsertAsync`, `UpdateAsync`, and `DeleteAsync` publish entity events (`EntityInsertedEvent<T>`, `EntityUpdatedEvent<T>`, `EntityDeletedEvent<T>`). Other plugins can subscribe to these events using `IConsumer<T>`. Pass `publishEvent: false` to suppress event publishing for bulk operations or internal data management.

### Caching with IRepository

`IRepository<T>` supports built-in caching via cache key parameters:

```csharp
public async Task<PaymentTransaction> GetTransactionByGatewayIdAsync(string gatewayId)
{
    return (await _transactionRepository.GetAllAsync(
        query => query.Where(t => t.TransactionId == gatewayId),
        cache => cache.PrepareKeyForDefaultCache(
            new CacheKey($"Stripe.Transaction.ByGateway.{gatewayId}"))
    )).FirstOrDefault();
}
```

The cache is automatically invalidated when the entity is inserted, updated, or deleted through the repository.

## Custom Queries with Linq2DB

For queries that exceed the capabilities of `IRepository<T>`, use Linq2DB directly through `INopDataProvider`:

```csharp
public class PaymentReportService : IPaymentReportService
{
    private readonly INopDataProvider _dataProvider;

    public PaymentReportService(INopDataProvider dataProvider)
    {
        _dataProvider = dataProvider;
    }

    // Join across plugin and core tables
    public async Task<IList<PaymentSummary>> GetPaymentSummaryAsync(
        DateTime fromUtc, DateTime toUtc)
    {
        var transactions = _dataProvider.GetTable<PaymentTransaction>();
        var orders = _dataProvider.GetTable<Order>();

        var query = from t in transactions
                    join o in orders on t.OrderId equals o.Id
                    where t.CreatedOnUtc >= fromUtc && t.CreatedOnUtc <= toUtc
                          && t.StatusId == (int)PaymentTransactionStatus.Captured
                    group t by t.CurrencyCode into g
                    select new PaymentSummary
                    {
                        CurrencyCode = g.Key,
                        TotalAmount = g.Sum(x => x.Amount),
                        TransactionCount = g.Count()
                    };

        return await query.ToListAsync();
    }

    // Raw SQL for complex queries
    public async Task<IList<PaymentTransaction>> GetDuplicateTransactionsAsync()
    {
        return await _dataProvider.QueryAsync<PaymentTransaction>(
            "SELECT * FROM PaymentTransaction WHERE TransactionId IN " +
            "(SELECT TransactionId FROM PaymentTransaction GROUP BY TransactionId HAVING COUNT(*) > 1)");
    }
}
```

### INopDataProvider Methods

| Method | Description |
|--------|-------------|
| `GetTable<T>()` | Returns a Linq2DB `ITable<T>` for LINQ queries |
| `QueryAsync<T>(sql, params)` | Execute raw SQL and map results to `T` |
| `ExecuteNonQueryAsync(sql, params)` | Execute raw SQL (INSERT, UPDATE, DELETE) |
| `InsertEntityAsync<T>(entity)` | Insert a single entity bypassing `IRepository` events |
| `BulkInsertEntitiesAsync<T>(entities)` | High-performance bulk insert |
| `UpdateEntityAsync<T>(entity)` | Update a single entity bypassing events |
| `DeleteEntityAsync<T>(entity)` | Delete a single entity bypassing events |
| `TruncateAsync<T>(resetIdentity)` | Truncate the table |

### Cross-Database Compatibility

When writing Linq2DB queries:

- Avoid SQL Server-specific syntax (e.g., `NOLOCK`, `WITH (ROWLOCK)`, `CROSS APPLY`).
- Use Linq2DB LINQ expressions instead of raw SQL when possible. The Linq2DB provider generates the correct SQL for the configured database.
- If raw SQL is necessary, test against both SQL Server and PostgreSQL. Date functions, string concatenation, and type casting syntax differ between databases.
- Use parameterized queries to prevent SQL injection: `_dataProvider.QueryAsync<T>("SELECT * FROM X WHERE Id = @id", new { id = 42 })`.

## Dropping Plugin Tables on Uninstall

Clean up plugin-created tables during uninstallation:

```csharp
public override async Task UninstallAsync()
{
    // Drop plugin tables using the migration runner
    var tableNames = new[] { nameof(PaymentTransaction), nameof(WebhookEvent) };
    foreach (var tableName in tableNames)
    {
        await _nopDataProvider.ExecuteNonQueryAsync($"DROP TABLE IF EXISTS [{tableName}]");
    }

    await _settingService.DeleteSettingAsync<StripePaymentSettings>();
    await _localizationService.DeleteLocaleResourcesAsync("Plugins.Payment.Stripe");

    await base.UninstallAsync();
}
```

Use `DROP TABLE IF EXISTS` to handle cases where the table was already dropped or never created. For PostgreSQL compatibility, omit the square brackets or use double-quoted identifiers.

## Working with Core Entities

Plugins often need to extend core nopCommerce entities (orders, customers, products) with additional data. Since modifying core entity classes is not allowed, use the generic attribute system or custom mapping tables.

### Generic Attributes

Store additional data on core entities without schema changes using `IGenericAttributeService`:

```csharp
// Save a custom attribute on an order
await _genericAttributeService.SaveAttributeAsync(order, "StripePaymentIntentId", "pi_abc123");

// Read the attribute
var paymentIntentId = await _genericAttributeService.GetAttributeAsync<string>(
    order, "StripePaymentIntentId");
```

Generic attributes are stored in the `GenericAttribute` table and are indexed by entity type and entity ID. Use them for small pieces of metadata. For large or frequently queried data sets, create a dedicated plugin entity with a foreign key to the core entity.

### Custom Mapping Tables

For structured data associated with core entities, create a plugin entity with a foreign key:

```csharp
public class OrderPaymentDetail : BaseEntity
{
    public int OrderId { get; set; }  // FK to Order
    public string PaymentIntentId { get; set; }
    public string ChargeId { get; set; }
    public string ReceiptUrl { get; set; }
    public string LastFourDigits { get; set; }
    public string CardBrand { get; set; }
}
```

Query by order ID using `IRepository<OrderPaymentDetail>` and join with the order service for display purposes. This approach keeps plugin data isolated and is more performant than generic attributes for complex queries.

## Data Access Anti-Patterns

- **Using `DbContext` directly.** nopCommerce does not expose `DbContext` in the public API. Always use `IRepository<T>` or `INopDataProvider`.
- **Forgetting to call `Save()` on entities modified through generic attributes.** Changes made via `IGenericAttributeService` are persisted immediately; however, direct entity modifications through `IRepository<T>.UpdateAsync()` require an explicit call.
- **Creating circular entity references.** nopCommerce's data layer does not support navigation properties. Circular foreign keys cause migration failures and infinite loops in serialization.
- **Ignoring the `Table` property for read-only queries.** For queries that only read data without modification, use `_repository.Table` with `.AsNoTracking()` equivalent patterns in Linq2DB for better performance.
