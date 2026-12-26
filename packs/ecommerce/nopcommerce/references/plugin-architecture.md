# nopCommerce Plugin Architecture

## Plugin Directory Structure

Every nopCommerce plugin is a self-contained .NET class library project located under the `Plugins/` directory in the solution root. The naming convention follows the pattern `Nop.Plugin.{Group}.{Name}`, where `{Group}` indicates the functional category and `{Name}` identifies the plugin.

A typical plugin directory structure:

```
Plugins/
  Nop.Plugin.Payment.Stripe/
    Controllers/
      StripePaymentController.cs
    Data/
      StripePaymentRecordBuilder.cs
      Migrations/
        InitialCreate.cs
    Domain/
      StripePaymentRecord.cs
    Infrastructure/
      NopStartup.cs
      RouteProvider.cs
      EventConsumers/
        OrderPlacedConsumer.cs
    Models/
      ConfigurationModel.cs
      PaymentInfoModel.cs
    Services/
      StripePaymentService.cs
      IStripePaymentService.cs
    Validators/
      ConfigurationValidator.cs
      PaymentInfoValidator.cs
    Views/
      Configure.cshtml
      PaymentInfo.cshtml
      _ViewImports.cshtml
    Components/
      StripePaymentViewComponent.cs
    Content/
      logo.png
    plugin.json
    Nop.Plugin.Payment.Stripe.csproj
```

### Key Directories

- **Controllers/** -- ASP.NET Core MVC controllers for admin configuration pages, public-facing endpoints, and webhook receivers. Admin controllers inherit from `BasePluginController`.
- **Data/** -- Entity builder classes (schema mapping) and FluentMigrator migration classes.
- **Domain/** -- Entity classes extending `BaseEntity`. These represent the plugin's database tables.
- **Infrastructure/** -- The `NopStartup` class for DI registration, `RouteProvider` for custom route mapping, and event consumers.
- **Models/** -- View models for Razor views. Configuration models represent admin settings forms; public models represent customer-facing UI.
- **Services/** -- Business logic interfaces and implementations. Follow the nopCommerce convention of defining an interface (`IMyService`) and a concrete implementation (`MyService`).
- **Validators/** -- FluentValidation validators for models. nopCommerce uses FluentValidation throughout; validators are auto-discovered if registered in DI.
- **Views/** -- Razor views for admin configuration and public-facing pages. Path convention: `~/Plugins/{PluginSystemName}/Views/{ViewName}.cshtml`.
- **Components/** -- ASP.NET Core View Components for widget zones and reusable UI elements.
- **Content/** -- Static assets (CSS, JavaScript, images). The plugin logo (`logo.png`) is displayed in the admin plugin list.

## Plugin Descriptor (plugin.json)

The `plugin.json` file is the plugin manifest. nopCommerce reads this file to discover, categorize, and manage plugins. Every field serves a specific purpose in the plugin lifecycle.

### Complete Field Reference

```json
{
  "Group": "Payment methods",
  "FriendlyName": "Stripe Payment",
  "SystemName": "Nop.Plugin.Payment.Stripe",
  "Version": "1.2.0",
  "SupportedVersions": [ "4.70" ],
  "Author": "Developer Name",
  "DisplayOrder": 1,
  "FileName": "Nop.Plugin.Payment.Stripe.dll",
  "Description": "Accept credit card payments via Stripe.",
  "LimitedToStores": [],
  "LimitedToCustomerRoles": [],
  "DependsOnSystemNames": []
}
```

### Field Descriptions

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `Group` | string | Yes | Plugin category displayed in the admin. Must match one of the recognized groups. |
| `FriendlyName` | string | Yes | Human-readable name shown in the admin plugin list. |
| `SystemName` | string | Yes | Unique identifier. Must match the assembly name and the output directory name exactly. |
| `Version` | string | Yes | Semantic version of the plugin. Displayed in admin and used for update detection. |
| `SupportedVersions` | string[] | Yes | Array of nopCommerce versions this plugin supports (e.g., `["4.60", "4.70"]`). |
| `Author` | string | Yes | Plugin author name. Displayed in the admin plugin list. |
| `DisplayOrder` | int | No | Sort order in the plugin list. Lower numbers appear first. Default: 0. |
| `FileName` | string | Yes | The compiled DLL filename. Must match `{AssemblyName}.dll`. |
| `Description` | string | No | Brief description shown in the admin. |
| `LimitedToStores` | int[] | No | Array of store IDs. If non-empty, the plugin is only available in the specified stores. |
| `LimitedToCustomerRoles` | int[] | No | Array of customer role IDs. Restrict plugin visibility by role. |
| `DependsOnSystemNames` | string[] | No | Array of other plugin SystemNames that must be installed before this plugin. |

### Plugin Groups

nopCommerce recognizes the following plugin groups. The group name determines the directory prefix and how the plugin is categorized in the admin:

| Group | Directory Prefix | Description |
|-------|-----------------|-------------|
| `Payment methods` | `Nop.Plugin.Payment.*` | Payment gateway integrations (Stripe, PayPal, Square, etc.) |
| `Shipping rate computation methods` | `Nop.Plugin.Shipping.*` | Shipping rate calculators (UPS, FedEx, USPS, flat rate) |
| `Tax providers` | `Nop.Plugin.Tax.*` | Tax calculation providers (Avalara, TaxJar, fixed rate) |
| `Widgets` | `Nop.Plugin.Widgets.*` | Widget zone renderers (Google Analytics, live chat, banners) |
| `Exchange rate providers` | `Nop.Plugin.ExchangeRate.*` | Currency exchange rate feeds |
| `Discount rules` | `Nop.Plugin.DiscountRules.*` | Custom discount requirement rules |
| `External authentication methods` | `Nop.Plugin.ExternalAuth.*` | OAuth/OpenID authentication (Google, Facebook, Microsoft) |
| `Multi-factor authentication methods` | `Nop.Plugin.MultiFactorAuth.*` | MFA providers (Google Authenticator, SMS) |
| `Pickup in store providers` | `Nop.Plugin.Pickup.*` | Store pickup point providers |
| `Misc` | `Nop.Plugin.Misc.*` | General-purpose plugins that do not fit other categories |

Use the group that best matches the plugin's primary function. If the plugin serves multiple purposes, use `Misc` and implement the relevant interfaces.

## BasePlugin Class

The `BasePlugin` class is the foundation of every nopCommerce plugin. It provides lifecycle methods for installation, uninstallation, updates, and configuration.

### Lifecycle Methods

```csharp
public class StripePaymentPlugin : BasePlugin, IPaymentMethod
{
    private readonly ISettingService _settingService;
    private readonly ILocalizationService _localizationService;
    private readonly IWebHelper _webHelper;

    public StripePaymentPlugin(
        ISettingService settingService,
        ILocalizationService localizationService,
        IWebHelper webHelper)
    {
        _settingService = settingService;
        _localizationService = localizationService;
        _webHelper = webHelper;
    }

    public override async Task InstallAsync()
    {
        // 1. Save default settings
        await _settingService.SaveSettingAsync(new StripePaymentSettings
        {
            UseSandbox = true,
            ApiKey = string.Empty,
            WebhookSecret = string.Empty
        });

        // 2. Add locale string resources
        await _localizationService.AddOrUpdateLocaleResourceAsync(new Dictionary<string, string>
        {
            ["Plugins.Payment.Stripe.Fields.ApiKey"] = "API Key",
            ["Plugins.Payment.Stripe.Fields.ApiKey.Hint"] = "Enter your Stripe API key.",
            ["Plugins.Payment.Stripe.Fields.UseSandbox"] = "Use Sandbox",
            ["Plugins.Payment.Stripe.Fields.UseSandbox.Hint"] = "Enable test mode."
        });

        await base.InstallAsync();
    }

    public override async Task UninstallAsync()
    {
        // 1. Delete settings
        await _settingService.DeleteSettingAsync<StripePaymentSettings>();

        // 2. Delete locale resources
        await _localizationService.DeleteLocaleResourcesAsync("Plugins.Payment.Stripe");

        await base.UninstallAsync();
    }

    public override string GetConfigurationPageUrl()
    {
        return $"{_webHelper.GetStoreLocation()}Admin/StripePayment/Configure";
    }
}
```

### Install Flow

When a store administrator clicks "Install" in the admin plugin list:

1. nopCommerce calls `InstallAsync()` on the plugin class.
2. FluentMigrator runs any pending migrations tagged with `MigrationProcessType.Installation`.
3. The plugin's install logic executes (save default settings, add locale resources, seed data).
4. `base.InstallAsync()` marks the plugin as installed in the database.
5. The plugin appears in the active plugin list and its functionality becomes available.

### Uninstall Flow

When the administrator clicks "Uninstall":

1. nopCommerce calls `UninstallAsync()` on the plugin class.
2. The plugin's uninstall logic executes (delete settings, remove locale resources, clean up data).
3. `base.UninstallAsync()` marks the plugin as uninstalled.
4. The plugin DLL remains on disk but is no longer active.

### Update Flow

When a newer version of the plugin is deployed:

1. nopCommerce detects the version change by comparing `plugin.json` version with the stored version.
2. FluentMigrator runs any pending migrations tagged with `MigrationProcessType.Update`.
3. The plugin can implement `UpdateAsync()` (available in newer nopCommerce versions) for custom update logic.
4. The stored version is updated to match `plugin.json`.

## Referencing nopCommerce Libraries

Plugins reference nopCommerce assemblies via project references in the `.csproj` file. The minimum required reference is `Nop.Web.Framework`, which transitively includes `Nop.Core`, `Nop.Data`, and `Nop.Services`.

### Project References

```xml
<ItemGroup>
  <ProjectReference Include="..\..\Presentation\Nop.Web.Framework\Nop.Web.Framework.csproj" />
</ItemGroup>
```

This single reference provides access to:

- **Nop.Core** -- Base entity classes, domain models, configuration, caching interfaces, event infrastructure.
- **Nop.Data** -- `IRepository<T>`, entity builders, migration base classes, database context.
- **Nop.Services** -- All service interfaces and implementations (orders, customers, products, payments, shipping, tax, localization, settings, logging).
- **Nop.Web.Framework** -- MVC infrastructure, controller base classes, model factories, view component base classes, HTML helpers, validators.

### NuGet Package References

For third-party dependencies (payment gateway SDKs, HTTP clients, serializers), add NuGet references in the `.csproj`:

```xml
<ItemGroup>
  <PackageReference Include="Stripe.net" Version="43.0.0" />
</ItemGroup>
```

Set `CopyLocalLockFileAssemblies` to `true` in the `PropertyGroup` to ensure third-party DLLs are copied to the plugin output directory. Without this setting, the third-party DLL is not deployed with the plugin and causes runtime `FileNotFoundException`.

### Assembly Loading

nopCommerce uses a custom plugin assembly loader that scans the `Plugins/` directories at startup. It loads each plugin's DLL and its dependencies into the application domain. The loader handles:

- **Version conflicts** -- If two plugins reference different versions of the same NuGet package, the loader resolves to the version already loaded. Test plugin dependencies carefully to avoid conflicts.
- **Shadow copying** -- Plugin DLLs are shadow-copied to a temporary directory so the original files are not locked. This allows updating plugin files while the application is running (restart required to pick up changes).
- **Dependency resolution** -- The loader resolves transitive dependencies from the plugin's output directory first, then falls back to the main application's dependencies.

### Build Configuration

Configure the plugin project to output directly to the `Nop.Web/Plugins/` directory:

```xml
<PropertyGroup>
  <TargetFramework>net8.0</TargetFramework>
  <OutputPath>..\..\Presentation\Nop.Web\Plugins\Nop.Plugin.Payment.Stripe</OutputPath>
  <OutDir>$(OutputPath)</OutDir>
  <CopyLocalLockFileAssemblies>true</CopyLocalLockFileAssemblies>
</PropertyGroup>
```

Always include `plugin.json` and static content files with `CopyToOutputDirectory`:

```xml
<ItemGroup>
  <None Include="plugin.json">
    <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
  </None>
  <None Include="Content\**">
    <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
  </None>
  <Content Include="Views\**">
    <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
  </Content>
</ItemGroup>
```

## Plugin Loading and Discovery

nopCommerce discovers plugins at application startup through a multi-step process:

1. **Assembly scanning** -- The plugin loader scans the `Presentation/Nop.Web/Plugins/` directory for subdirectories containing `plugin.json` files.
2. **Descriptor parsing** -- Each `plugin.json` is deserialized into a `PluginDescriptor` object. Invalid descriptors are logged and skipped.
3. **Version filtering** -- Plugins whose `SupportedVersions` array does not include the running nopCommerce version are marked as incompatible and not loaded.
4. **Assembly loading** -- The plugin DLL (specified by `FileName`) is loaded into the application domain. Dependencies in the same directory are loaded on demand.
5. **Type discovery** -- The loader finds the class extending `BasePlugin` (or implementing `IPlugin`) and registers it as the plugin entry point.
6. **DI registration** -- All `INopStartup` and `IDependencyRegistrar` implementations in the plugin assembly are invoked to register services.
7. **Migration execution** -- Pending FluentMigrator migrations are executed based on the plugin's installed state and version.

### Installed vs Uninstalled Plugins

A plugin can exist on disk without being installed. The `InstalledPlugins` table in the database tracks which plugins have been activated by an administrator. A plugin that exists on disk but is not installed:

- Has its assembly loaded and types discovered.
- Has its `INopStartup` executed (DI registrations are active).
- Does **not** have its `InstallAsync()` called.
- Does **not** run its installation migrations.
- Is listed in the admin as "Not installed" with an Install button.

This means plugin services are available in the DI container even before installation. Guard against uninstalled state in services that should only operate when the plugin is fully configured.

## Plugin Interfaces by Type

Different plugin types implement specific interfaces that define the contract between the plugin and the nopCommerce core.

### Payment Plugins (IPaymentMethod)

```csharp
public interface IPaymentMethod : IPlugin
{
    Task<ProcessPaymentResult> ProcessPaymentAsync(ProcessPaymentRequest request);
    Task PostProcessPaymentAsync(PostProcessPaymentRequest request);
    Task<CapturePaymentResult> CaptureAsync(CapturePaymentRequest request);
    Task<RefundPaymentResult> RefundAsync(RefundPaymentRequest request);
    Task<VoidPaymentResult> VoidAsync(VoidPaymentRequest request);
    Task<bool> CanRePostProcessPaymentAsync(Order order);
    Task<IList<string>> ValidatePaymentFormAsync(IFormCollection form);
    Task<ProcessPaymentRequest> GetPaymentInfoAsync(IFormCollection form);
    bool SupportCapture { get; }
    bool SupportPartiallyRefund { get; }
    bool SupportRefund { get; }
    bool SupportVoid { get; }
    RecurringPaymentType RecurringPaymentType { get; }
    PaymentMethodType PaymentMethodType { get; }
}
```

### Shipping Plugins (IShippingRateComputationMethod)

```csharp
public interface IShippingRateComputationMethod : IPlugin
{
    Task<GetShippingOptionResponse> GetShippingOptionsAsync(GetShippingOptionRequest request);
    Task<decimal?> GetFixedRateAsync(GetShippingOptionRequest request);
}
```

### Widget Plugins (IWidgetPlugin)

```csharp
public interface IWidgetPlugin : IPlugin
{
    bool HideInWidgetList { get; }
    string GetWidgetViewComponentName(string widgetZone);
    Task<IList<string>> GetWidgetZonesAsync();
}
```

### Tax Plugins (ITaxProvider)

```csharp
public interface ITaxProvider : IPlugin
{
    Task<TaxRateResult> GetTaxRateAsync(TaxRateRequest request);
    Task<TaxTotalResult> GetTaxTotalAsync(TaxTotalRequest request);
}
```

### Discount Requirement Plugins (IDiscountRequirementRule)

```csharp
public interface IDiscountRequirementRule : IPlugin
{
    Task<DiscountRequirementValidationResult> CheckRequirementAsync(
        DiscountRequirementValidationRequest request);
    string GetConfigurationUrl(int discountId, int? discountRequirementId);
}
```

Each interface defines the methods nopCommerce calls when the relevant functionality is triggered (checkout processes a payment, cart calculates shipping rates, etc.). Implement all interface members and register the plugin class in `NopStartup` using the appropriate interface type.

## Plugin Settings

Plugins store configuration values using the nopCommerce settings system. Define a settings class that extends `ISettings`:

```csharp
public class StripePaymentSettings : ISettings
{
    public bool UseSandbox { get; set; }
    public string ApiKey { get; set; }
    public string WebhookSecret { get; set; }
    public bool CaptureImmediately { get; set; }
}
```

Read and write settings using `ISettingService`:

```csharp
// Read
var settings = await _settingService.LoadSettingAsync<StripePaymentSettings>();

// Write
settings.ApiKey = "sk_live_xxx";
await _settingService.SaveSettingAsync(settings);
```

Settings are stored per-store in multi-store configurations. Use the overloaded `LoadSettingAsync<T>(int storeId)` to load store-specific settings.

## Route Registration

Register custom routes by implementing `IRouteProvider`:

```csharp
public class RouteProvider : IRouteProvider
{
    public void RegisterRoutes(IEndpointRouteBuilder endpointRouteBuilder)
    {
        endpointRouteBuilder.MapControllerRoute(
            name: "Plugin.Payment.Stripe.Configure",
            pattern: "Admin/StripePayment/Configure",
            defaults: new { controller = "StripePayment", action = "Configure" });

        endpointRouteBuilder.MapControllerRoute(
            name: "Plugin.Payment.Stripe.Webhook",
            pattern: "stripe/webhook",
            defaults: new { controller = "StripeWebhook", action = "Handle" });
    }

    public int Priority => -1;
}
```

The `Priority` property controls route evaluation order. Use negative values to ensure plugin routes do not conflict with core routes. Admin routes follow the `Admin/{Controller}/{Action}` convention.

## Locale Resources

nopCommerce uses a resource-based localization system. Plugins add their own locale string resources during installation and remove them during uninstallation. Follow the naming convention `Plugins.{Group}.{Name}.{Category}.{Key}` for resource keys.

### Adding Resources

```csharp
await _localizationService.AddOrUpdateLocaleResourceAsync(new Dictionary<string, string>
{
    ["Plugins.Payment.Stripe.Fields.ApiKey"] = "API Key",
    ["Plugins.Payment.Stripe.Fields.ApiKey.Hint"] = "Enter the Stripe API secret key.",
    ["Plugins.Payment.Stripe.Fields.ApiKey.Required"] = "API Key is required.",
    ["Plugins.Payment.Stripe.PaymentMethodDescription"] = "Pay with credit or debit card via Stripe.",
    ["Plugins.Payment.Stripe.Configuration"] = "Stripe Configuration",
    ["Plugins.Payment.Stripe.Menu.Title"] = "Stripe Payments"
});
```

### Multi-Language Support

For plugins distributed internationally, provide translations for each supported language. Use the `AddOrUpdateLocaleResourceAsync` overload that accepts a language ID:

```csharp
var languages = await _languageService.GetAllLanguagesAsync();
foreach (var lang in languages)
{
    var resources = GetResourcesForLanguage(lang.UniqueSeoCode);
    foreach (var (key, value) in resources)
    {
        await _localizationService.AddOrUpdateLocaleResourceAsync(
            key, value, lang.Id);
    }
}
```

### Removing Resources

Delete all plugin resources by prefix during uninstallation:

```csharp
await _localizationService.DeleteLocaleResourcesAsync("Plugins.Payment.Stripe");
```

This removes every resource whose key starts with the specified prefix, keeping the cleanup simple and complete.

## Plugin Logo

Include a `logo.png` file in the plugin root directory (alongside `plugin.json`). The admin plugin list displays this logo next to the plugin name. Requirements:

- **Format:** PNG or JPG.
- **Minimum size:** 150x150 pixels.
- **Recommended size:** 250x250 pixels.
- **Background:** Transparent or white for best display on the admin panel's light background.
- **Content:** A clear, recognizable icon representing the plugin or integrated service.

Ensure the logo file is copied to the output directory via the `.csproj`:

```xml
<None Include="logo.png">
  <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
</None>
```

## Plugin Dependencies

Declare dependencies on other plugins using the `DependsOnSystemNames` array in `plugin.json`:

```json
{
  "DependsOnSystemNames": [ "Nop.Plugin.Misc.SharedLibrary" ]
}
```

When a plugin declares dependencies:

- nopCommerce prevents installation if any dependency is not installed.
- nopCommerce prevents uninstallation of a dependency while a dependent plugin is still installed.
- The dependency order is enforced during the plugin loading sequence.

Use dependencies sparingly. Most plugins should be self-contained. Dependencies create coupling and version compatibility constraints between plugins.
