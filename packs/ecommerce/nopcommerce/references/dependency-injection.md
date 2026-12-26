# Dependency Injection in nopCommerce Plugins

## NopStartup Class

Every nopCommerce plugin registers its services by implementing the `INopStartup` interface. The nopCommerce application startup pipeline discovers all `INopStartup` implementations across loaded plugin assemblies and calls their methods during application initialization.

### Interface Definition

```csharp
public interface INopStartup
{
    void ConfigureServices(IServiceCollection services, IConfiguration configuration);
    void Configure(IApplicationBuilder application);
    int Order { get; }
}
```

### Complete NopStartup Implementation

```csharp
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Nop.Core.Infrastructure;

public class NopStartup : INopStartup
{
    public void ConfigureServices(IServiceCollection services, IConfiguration configuration)
    {
        // Register plugin services
        services.AddScoped<IStripePaymentService, StripePaymentService>();
        services.AddScoped<IStripeWebhookProcessor, StripeWebhookProcessor>();

        // Register event consumers
        services.AddScoped<IConsumer<OrderPlacedEvent>, OrderPlacedConsumer>();
        services.AddScoped<IConsumer<OrderPaidEvent>, OrderPaidConsumer>();

        // Register validators
        services.AddScoped<IValidator<ConfigurationModel>, ConfigurationValidator>();

        // Register model factories
        services.AddScoped<IStripeModelFactory, StripeModelFactory>();
    }

    public void Configure(IApplicationBuilder application)
    {
        // Register middleware (optional)
        // application.UseMiddleware<StripeWebhookMiddleware>();
    }

    public int Order => 3000;
}
```

### Order Property

The `Order` property determines when the plugin's `ConfigureServices` and `Configure` methods are called relative to other `INopStartup` implementations:

| Order Range | Purpose |
|-------------|---------|
| 0-100 | Core infrastructure (data access, caching, file system) |
| 100-500 | Core services (authentication, authorization, localization) |
| 500-1000 | Core MVC pipeline (routing, model binding, view engine) |
| 1000-2000 | Core application services (orders, customers, products) |
| 2000-3000 | Reserved for future core expansion |
| 3000+ | Plugins |

Use a value of 3000 or higher for plugins. If a plugin depends on services registered by another plugin, assign a higher order value to ensure the dependency is registered first. For example, if Plugin A registers `INotificationService` at order 3000, Plugin B that consumes `INotificationService` should use order 3100.

## IServiceCollection Registration

Plugins register their services using the standard `IServiceCollection` extension methods from `Microsoft.Extensions.DependencyInjection`.

### Registration Patterns

```csharp
public void ConfigureServices(IServiceCollection services, IConfiguration configuration)
{
    // Interface-to-implementation mapping (most common)
    services.AddScoped<IMyService, MyService>();

    // Concrete class registration (when no interface exists)
    services.AddScoped<MyHelper>();

    // Factory registration (for complex construction)
    services.AddScoped<IPaymentProcessor>(sp =>
    {
        var settings = sp.GetRequiredService<ISettingService>()
            .LoadSettingAsync<StripePaymentSettings>().Result;
        return new StripePaymentProcessor(settings.ApiKey);
    });

    // Decorator pattern (wrap an existing service)
    services.Decorate<IOrderProcessingService, CustomOrderProcessingService>();

    // Register all implementations of an interface
    services.AddScoped<IConsumer<OrderPlacedEvent>, OrderPlacedConsumer>();
    services.AddScoped<IConsumer<OrderPaidEvent>, OrderPaidConsumer>();
}
```

### Overriding Core Services

Replace a core nopCommerce service with a custom implementation by re-registering the interface:

```csharp
// Override the core tax service with a custom implementation
services.AddScoped<ITaxService, CustomTaxService>();
```

The last registration wins. Since plugins have a higher `Order` value than core services, plugin registrations override core registrations. Use this pattern cautiously -- overriding core services affects the entire application and may break other plugins.

To extend rather than replace a core service, use the decorator pattern:

```csharp
public class CustomTaxService : ITaxService
{
    private readonly ITaxService _innerService;

    public CustomTaxService(ITaxService innerService)
    {
        _innerService = innerService;
    }

    public async Task<TaxRateResult> GetTaxRateAsync(TaxRateRequest request)
    {
        // Add custom logic before/after the core implementation
        var result = await _innerService.GetTaxRateAsync(request);
        // Modify result if needed
        return result;
    }
}
```

## Service Lifetimes

nopCommerce follows standard ASP.NET Core service lifetime conventions. Choosing the correct lifetime is critical for avoiding runtime errors, memory leaks, and concurrency issues.

### Scoped (Per-Request)

Most plugin services should be registered as `Scoped`. A new instance is created for each HTTP request and shared across all consumers within that request.

```csharp
services.AddScoped<IMyService, MyService>();
```

Use `Scoped` for:

- Services that depend on `IRepository<T>` (repositories are scoped)
- Services that depend on `IWorkContext` or `IStoreContext` (per-request state)
- Services that access the database
- Most business logic services

### Singleton (Application Lifetime)

A single instance is created when first requested and shared across all requests for the application's lifetime.

```csharp
services.AddSingleton<ICurrencyCache, CurrencyCache>();
```

Use `Singleton` for:

- Caches that should persist across requests
- Configuration objects loaded once at startup
- Thread-safe utility classes with no request-specific state
- HTTP client factories (use `IHttpClientFactory` instead of raw `HttpClient`)

### Transient (Per-Resolution)

A new instance is created every time the service is requested from the container.

```csharp
services.AddTransient<IEmailTemplateBuilder, EmailTemplateBuilder>();
```

Use `Transient` for:

- Lightweight, stateless services
- Services that hold mutable state that should not be shared
- Builder or factory objects

### Lifetime Validation Rules

- **Never inject Scoped into Singleton.** The scoped service is captured once and reused across all requests, which causes stale data, disposed database contexts, and concurrency errors. ASP.NET Core throws an `InvalidOperationException` in Development mode when this happens.
- **Never inject Transient into Singleton** for the same reason -- the transient instance is captured once.
- **Singleton into Scoped is safe.** The singleton is shared but that is its intended behavior.
- **Scoped into Transient is safe** within the same request scope.

### HttpClient Registration

Register HTTP clients for external API calls using `IHttpClientFactory`:

```csharp
services.AddHttpClient<IStripeApiClient, StripeApiClient>(client =>
{
    client.BaseAddress = new Uri("https://api.stripe.com/v1/");
    client.DefaultRequestHeaders.Add("Accept", "application/json");
    client.Timeout = TimeSpan.FromSeconds(30);
});
```

`IHttpClientFactory` manages the underlying `HttpMessageHandler` pool, preventing socket exhaustion. Never create `HttpClient` instances directly in plugin code.

## Autofac Integration

nopCommerce uses Autofac as its advanced DI container, layered on top of `IServiceCollection`. Plugins can leverage Autofac features when `IServiceCollection` is insufficient.

### IDependencyRegistrar

For advanced scenarios, implement `IDependencyRegistrar` to register services directly with the Autofac `ContainerBuilder`:

```csharp
using Autofac;
using Nop.Core.Configuration;
using Nop.Core.Infrastructure;
using Nop.Core.Infrastructure.DependencyManagement;

public class DependencyRegistrar : IDependencyRegistrar
{
    public void Register(ContainerBuilder builder, ITypeFinder typeFinder, AppSettings appSettings)
    {
        // Register with Autofac-specific features
        builder.RegisterType<StripePaymentService>()
            .As<IStripePaymentService>()
            .InstancePerLifetimeScope();

        // Named registrations
        builder.RegisterType<LiveStripeClient>()
            .Named<IStripeClient>("live")
            .InstancePerLifetimeScope();

        builder.RegisterType<SandboxStripeClient>()
            .Named<IStripeClient>("sandbox")
            .InstancePerLifetimeScope();

        // Keyed services with resolution
        builder.Register(context =>
        {
            var settings = context.Resolve<StripePaymentSettings>();
            return settings.UseSandbox
                ? context.ResolveNamed<IStripeClient>("sandbox")
                : context.ResolveNamed<IStripeClient>("live");
        }).As<IStripeClient>().InstancePerLifetimeScope();

        // Property injection (when constructor injection is not possible)
        builder.RegisterType<StripeWebhookHandler>()
            .As<IStripeWebhookHandler>()
            .PropertiesAutowired()
            .InstancePerLifetimeScope();
    }

    public int Order => 3000;
}
```

### Autofac Lifetime Mapping

| Autofac Lifetime | IServiceCollection Equivalent |
|-----------------|-------------------------------|
| `InstancePerLifetimeScope()` | `AddScoped()` |
| `SingleInstance()` | `AddSingleton()` |
| `InstancePerDependency()` | `AddTransient()` |

### When to Use Autofac vs IServiceCollection

- **Use `IServiceCollection`** for simple interface-to-implementation mappings, which covers 90% of plugin needs.
- **Use Autofac** for named/keyed registrations, conditional resolution, property injection, interceptors, or when registering open generics with constraints.

## Middleware Registration

Register ASP.NET Core middleware in the `Configure` method of `INopStartup`:

```csharp
public void Configure(IApplicationBuilder application)
{
    application.UseMiddleware<StripeWebhookSignatureMiddleware>();
}
```

### Custom Middleware Example

```csharp
public class StripeWebhookSignatureMiddleware
{
    private readonly RequestDelegate _next;

    public StripeWebhookSignatureMiddleware(RequestDelegate next)
    {
        _next = next;
    }

    public async Task InvokeAsync(HttpContext context, ISettingService settingService)
    {
        if (context.Request.Path.StartsWithSegments("/stripe/webhook"))
        {
            // Enable request body buffering for signature verification
            context.Request.EnableBuffering();

            var settings = await settingService.LoadSettingAsync<StripePaymentSettings>();
            var signature = context.Request.Headers["Stripe-Signature"].FirstOrDefault();

            if (string.IsNullOrEmpty(signature))
            {
                context.Response.StatusCode = 401;
                return;
            }

            // Read body for verification, then reset position
            using var reader = new StreamReader(context.Request.Body, leaveOpen: true);
            var body = await reader.ReadToEndAsync();
            context.Request.Body.Position = 0;

            if (!VerifySignature(body, signature, settings.WebhookSecret))
            {
                context.Response.StatusCode = 401;
                return;
            }
        }

        await _next(context);
    }
}
```

Middleware registered in `Configure` runs for every request that matches the path. Keep middleware lightweight and short-circuit early for non-matching paths.

## Task Scheduling

nopCommerce provides a built-in task scheduling system through `IScheduleTask`. Schedule periodic background work without external schedulers like Hangfire or Quartz.

### Implementing a Scheduled Task

```csharp
public class SyncOrdersTask : IScheduleTask
{
    private readonly IStripePaymentService _stripeService;
    private readonly ILogger _logger;

    public SyncOrdersTask(
        IStripePaymentService stripeService,
        ILogger logger)
    {
        _stripeService = stripeService;
        _logger = logger;
    }

    public async Task ExecuteAsync()
    {
        try
        {
            await _stripeService.SyncPendingPaymentsAsync();
        }
        catch (Exception ex)
        {
            await _logger.ErrorAsync("Failed to sync Stripe payments", ex);
        }
    }
}
```

### Registering the Task

Register the scheduled task during plugin installation:

```csharp
public override async Task InstallAsync()
{
    // Register the scheduled task
    await _scheduleTaskService.InsertTaskAsync(new ScheduleTask
    {
        Name = "Stripe payment sync",
        Type = typeof(SyncOrdersTask).FullName,
        Seconds = 300, // Run every 5 minutes
        Enabled = true,
        StopOnError = false
    });

    await base.InstallAsync();
}

public override async Task UninstallAsync()
{
    // Remove the scheduled task
    var task = await _scheduleTaskService.GetTaskByTypeAsync(typeof(SyncOrdersTask).FullName);
    if (task != null)
        await _scheduleTaskService.DeleteTaskAsync(task);

    await base.UninstallAsync();
}
```

### Task Configuration

| Property | Type | Description |
|----------|------|-------------|
| `Name` | string | Display name in the admin task list |
| `Type` | string | Full type name of the `IScheduleTask` implementation |
| `Seconds` | int | Interval between executions in seconds |
| `Enabled` | bool | Whether the task runs automatically |
| `StopOnError` | bool | If true, disable the task after an unhandled exception |
| `LastStartUtc` | DateTime? | Timestamp of the last execution start (set by the scheduler) |
| `LastEndUtc` | DateTime? | Timestamp of the last execution end (set by the scheduler) |
| `LastSuccessUtc` | DateTime? | Timestamp of the last successful execution (set by the scheduler) |

Administrators can view, enable, disable, and manually trigger scheduled tasks from Admin > System > Schedule Tasks. The task scheduler runs in a background hosted service and respects the configured interval.

### Best Practices for Scheduled Tasks

- Wrap the `ExecuteAsync` body in try-catch and log errors. Unhandled exceptions in tasks are silently swallowed unless `StopOnError` is true.
- Use a reasonable interval. Avoid intervals shorter than 60 seconds to prevent overlapping executions.
- Implement idempotency. The task may run multiple times for the same data if the previous run failed mid-execution.
- Scope database work in transactions when processing batches.
- Track progress using a plugin-specific status table if the task processes large datasets.

## Resolving Services at Runtime

In cases where constructor injection is not available (static methods, legacy code, factory patterns), resolve services from the DI container using `EngineContext`:

```csharp
var orderService = EngineContext.Current.Resolve<IOrderService>();
```

Use `EngineContext.Current.Resolve<T>()` sparingly. It is a service locator pattern and should be a last resort when constructor injection is not possible. Prefer constructor injection in controllers, services, event consumers, and scheduled tasks.

### Resolving Scoped Services Outside a Request

When resolving scoped services outside an HTTP request (scheduled tasks, background workers), create a scope explicitly:

```csharp
using var scope = EngineContext.Current.Resolve<IServiceScopeFactory>().CreateScope();
var orderService = scope.ServiceProvider.GetRequiredService<IOrderService>();
```

This creates a new dependency scope and ensures scoped services like `IRepository<T>` and `IWorkContext` are properly initialized and disposed.

## Common Service Dependencies

Plugins frequently inject these core nopCommerce services:

| Service | Purpose |
|---------|---------|
| `ISettingService` | Read and write plugin configuration settings |
| `ILocalizationService` | Access locale string resources for multi-language support |
| `IWorkContext` | Access the current customer, language, and currency for the request |
| `IStoreContext` | Access the current store in multi-store configurations |
| `IOrderService` | Query and manage orders |
| `ICustomerService` | Query and manage customers |
| `IProductService` | Query and manage products |
| `ILogger` | Write structured log entries to the nopCommerce system log |
| `INotificationService` | Display success, error, and warning notifications in the admin |
| `IPermissionService` | Check and enforce user permissions |
| `IWebHelper` | Access request-related utilities (current URL, store location, IP address) |
| `IEventPublisher` | Publish custom events that other plugins can subscribe to |
| `ICacheManager` | Read and write to the distributed cache (memory or Redis) |

### Publishing Custom Events

Define a custom event class and publish it to notify other plugins:

```csharp
// Define the event
public class PaymentCapturedEvent
{
    public PaymentTransaction Transaction { get; }
    public Order Order { get; }

    public PaymentCapturedEvent(PaymentTransaction transaction, Order order)
    {
        Transaction = transaction;
        Order = order;
    }
}

// Publish the event
await _eventPublisher.PublishAsync(new PaymentCapturedEvent(transaction, order));

// Subscribe in another plugin
public class PaymentCapturedConsumer : IConsumer<PaymentCapturedEvent>
{
    public async Task HandleEventAsync(PaymentCapturedEvent eventMessage)
    {
        // React to payment capture
    }
}
```

Custom events enable loose coupling between plugins. The publisher does not need to know about consumers, and consumers can be added or removed independently.

## Caching with ICacheManager

Inject `IStaticCacheManager` or `IShortTermCacheManager` to cache frequently accessed data:

```csharp
public class MyService : IMyService
{
    private readonly IStaticCacheManager _cacheManager;
    private readonly IRepository<MyEntity> _repository;

    public async Task<IList<MyEntity>> GetActiveItemsAsync()
    {
        var cacheKey = _cacheManager.PrepareKeyForDefaultCache(
            new CacheKey("MyPlugin.ActiveItems"));

        return await _cacheManager.GetAsync(cacheKey, async () =>
        {
            return await _repository.GetAllAsync(query =>
                query.Where(e => e.IsActive));
        });
    }
}
```

Cache entries are automatically invalidated when the cache key's associated entity type is modified through `IRepository<T>`. For manual invalidation, call `_cacheManager.RemoveByPrefixAsync("MyPlugin.")`.
