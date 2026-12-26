# Admin Area Extension in nopCommerce Plugins

## Overview

nopCommerce provides a comprehensive admin panel built with ASP.NET Core MVC, Razor views, and Kendo UI components. Plugins extend the admin area to provide configuration pages, custom data management interfaces, menu items, and dashboard widgets. The admin follows a consistent pattern: controllers handle requests, models carry data, views render HTML, and Kendo UI provides rich interactive components like data grids, drop-downs, and date pickers.

## Admin Controllers

Admin controllers inherit from `BasePluginController` and use the `[AuthorizeAdmin]` and `[Area(AreaNames.Admin)]` attributes to enforce admin authentication and routing.

### Configuration Controller

```csharp
using Microsoft.AspNetCore.Mvc;
using Nop.Web.Framework;
using Nop.Web.Framework.Controllers;
using Nop.Web.Framework.Mvc.Filters;

[AuthorizeAdmin]
[Area(AreaNames.Admin)]
[AutoValidateAntiforgeryToken]
public class StripePaymentController : BasePluginController
{
    private readonly ISettingService _settingService;
    private readonly IStoreContext _storeContext;
    private readonly INotificationService _notificationService;
    private readonly ILocalizationService _localizationService;
    private readonly IPermissionService _permissionService;

    public StripePaymentController(
        ISettingService settingService,
        IStoreContext storeContext,
        INotificationService notificationService,
        ILocalizationService localizationService,
        IPermissionService permissionService)
    {
        _settingService = settingService;
        _storeContext = storeContext;
        _notificationService = notificationService;
        _localizationService = localizationService;
        _permissionService = permissionService;
    }

    public async Task<IActionResult> Configure()
    {
        if (!await _permissionService.AuthorizeAsync(StandardPermissionProvider.ManagePaymentMethods))
            return AccessDeniedView();

        var storeId = await _storeContext.GetActiveStoreScopeConfigurationAsync();
        var settings = await _settingService.LoadSettingAsync<StripePaymentSettings>(storeId);

        var model = new ConfigurationModel
        {
            UseSandbox = settings.UseSandbox,
            ApiKey = settings.ApiKey,
            WebhookSecret = settings.WebhookSecret,
            CaptureImmediately = settings.CaptureImmediately,
            ActiveStoreScopeConfiguration = storeId
        };

        return View(
            "~/Plugins/Nop.Plugin.Payment.Stripe/Views/Configure.cshtml", model);
    }

    [HttpPost]
    public async Task<IActionResult> Configure(ConfigurationModel model)
    {
        if (!await _permissionService.AuthorizeAsync(StandardPermissionProvider.ManagePaymentMethods))
            return AccessDeniedView();

        if (!ModelState.IsValid)
            return await Configure();

        var storeId = await _storeContext.GetActiveStoreScopeConfigurationAsync();
        var settings = await _settingService.LoadSettingAsync<StripePaymentSettings>(storeId);

        settings.UseSandbox = model.UseSandbox;
        settings.ApiKey = model.ApiKey;
        settings.WebhookSecret = model.WebhookSecret;
        settings.CaptureImmediately = model.CaptureImmediately;

        await _settingService.SaveSettingAsync(settings, storeId);
        await _settingService.ClearCacheAsync();

        _notificationService.SuccessNotification(
            await _localizationService.GetResourceAsync("Admin.Plugins.Saved"));

        return await Configure();
    }
}
```

### Key Patterns

- **Permission checks.** Always verify permissions at the start of each action method. Use `StandardPermissionProvider` for built-in permissions or define custom permission providers.
- **Store-scoped settings.** Load and save settings with the active store scope to support multi-store configurations.
- **View path convention.** Use the full virtual path `~/Plugins/{SystemName}/Views/{ViewName}.cshtml` to locate plugin views. The tilde resolves to the web root.
- **Anti-forgery tokens.** The `[AutoValidateAntiforgeryToken]` attribute on the controller class protects all POST endpoints against CSRF attacks.
- **Model state validation.** Check `ModelState.IsValid` before processing POST data. If invalid, redisplay the form with validation messages.

## Admin Models

Admin view models carry data between controllers and views. Use FluentValidation for server-side validation.

### Configuration Model

```csharp
using Nop.Web.Framework.Models;
using Nop.Web.Framework.Mvc.ModelBinding;

public record ConfigurationModel : BaseNopModel
{
    [NopResourceDisplayName("Plugins.Payment.Stripe.Fields.UseSandbox")]
    public bool UseSandbox { get; set; }

    [NopResourceDisplayName("Plugins.Payment.Stripe.Fields.ApiKey")]
    public string ApiKey { get; set; }

    [NopResourceDisplayName("Plugins.Payment.Stripe.Fields.WebhookSecret")]
    public string WebhookSecret { get; set; }

    [NopResourceDisplayName("Plugins.Payment.Stripe.Fields.CaptureImmediately")]
    public bool CaptureImmediately { get; set; }

    public int ActiveStoreScopeConfiguration { get; set; }
}
```

### Grid Model (for Data Grids)

```csharp
public record TransactionListModel : BaseSearchModel
{
    public string SearchTransactionId { get; set; }
    public int SearchStatusId { get; set; }
    public DateTime? SearchFromDate { get; set; }
    public DateTime? SearchToDate { get; set; }
}

public record TransactionModel : BaseNopEntityModel
{
    public string TransactionId { get; set; }
    public string OrderId { get; set; }
    public string Amount { get; set; }
    public string Status { get; set; }
    public string CreatedOn { get; set; }
}
```

### Validator

```csharp
using FluentValidation;
using Nop.Web.Framework.Validators;

public class ConfigurationValidator : BaseNopValidator<ConfigurationModel>
{
    public ConfigurationValidator(ILocalizationService localizationService)
    {
        RuleFor(x => x.ApiKey)
            .NotEmpty()
            .WithMessageAwait(localizationService.GetResourceAsync(
                "Plugins.Payment.Stripe.Fields.ApiKey.Required"));

        RuleFor(x => x.ApiKey)
            .Must(key => key.StartsWith("sk_"))
            .When(x => !string.IsNullOrEmpty(x.ApiKey))
            .WithMessage("API key must start with 'sk_'.");
    }
}
```

## Razor Views

Admin views use Razor syntax with nopCommerce-specific tag helpers and HTML helpers. Views must include `_ViewImports.cshtml` for tag helper registration.

### _ViewImports.cshtml

Place in the plugin's `Views/` directory:

```cshtml
@inherits Nop.Web.Framework.Mvc.Razor.NopRazorPage<TModel>
@addTagHelper *, Microsoft.AspNetCore.Mvc.TagHelpers
@addTagHelper *, Nop.Web.Framework
@using Nop.Web.Framework.UI
@using Nop.Web.Framework.Extensions
```

### Configuration View

```cshtml
@model ConfigurationModel

@{
    Layout = "_ConfigurePlugin";
    ViewBag.Title = "Stripe Payment - Configure";
}

<form asp-controller="StripePayment" asp-action="Configure" method="post">
    <div class="card card-default">
        <div class="card-header">
            @T("Plugins.Payment.Stripe.Configuration")
        </div>
        <div class="card-body">
            <div class="form-group row">
                <div class="col-md-3">
                    <nop-label asp-for="UseSandbox" />
                </div>
                <div class="col-md-9">
                    <nop-editor asp-for="UseSandbox" />
                    <span asp-validation-for="UseSandbox"></span>
                </div>
            </div>
            <div class="form-group row">
                <div class="col-md-3">
                    <nop-label asp-for="ApiKey" />
                </div>
                <div class="col-md-9">
                    <nop-editor asp-for="ApiKey" />
                    <span asp-validation-for="ApiKey"></span>
                </div>
            </div>
            <div class="form-group row">
                <div class="col-md-3">
                    <nop-label asp-for="WebhookSecret" />
                </div>
                <div class="col-md-9">
                    <nop-editor asp-for="WebhookSecret" />
                    <span asp-validation-for="WebhookSecret"></span>
                </div>
            </div>
            <div class="form-group row">
                <div class="col-md-3">
                    <nop-label asp-for="CaptureImmediately" />
                </div>
                <div class="col-md-9">
                    <nop-editor asp-for="CaptureImmediately" />
                    <span asp-validation-for="CaptureImmediately"></span>
                </div>
            </div>
        </div>
        <div class="card-footer">
            <button type="submit" name="save" class="btn btn-primary">
                @T("Admin.Common.Save")
            </button>
        </div>
    </div>
</form>
```

### Key View Helpers

| Helper | Purpose |
|--------|---------|
| `<nop-label asp-for="Property" />` | Render a label with the locale resource name from `[NopResourceDisplayName]` |
| `<nop-editor asp-for="Property" />` | Render the appropriate editor (text input, checkbox, dropdown) based on property type |
| `<nop-select asp-for="Property" asp-items="Model.AvailableItems" />` | Render a dropdown list |
| `@T("ResourceKey")` | Render a localized string |
| `Layout = "_ConfigurePlugin"` | Use the standard plugin configuration layout with breadcrumb and navigation |

## View Components for Widget Zones

Plugins inject UI into admin pages using view components that render in widget zones. Widget zones are named placeholders in admin views where plugins can insert content.

### Defining a View Component

```csharp
using Microsoft.AspNetCore.Mvc;
using Nop.Web.Framework.Components;

public class StripeOrderInfoViewComponent : NopViewComponent
{
    private readonly IPaymentTransactionService _transactionService;

    public StripeOrderInfoViewComponent(IPaymentTransactionService transactionService)
    {
        _transactionService = transactionService;
    }

    public async Task<IViewComponentResult> InvokeAsync(string widgetZone, object additionalData)
    {
        if (additionalData is not int orderId)
            return Content(string.Empty);

        var transactions = await _transactionService.GetTransactionsByOrderIdAsync(orderId);
        if (!transactions.Any())
            return Content(string.Empty);

        var model = new OrderPaymentInfoModel
        {
            Transactions = transactions.Select(t => new TransactionModel
            {
                TransactionId = t.TransactionId,
                Amount = t.Amount.ToString("C"),
                Status = t.Status.ToString(),
                CreatedOn = t.CreatedOnUtc.ToString("g")
            }).ToList()
        };

        return View(
            "~/Plugins/Nop.Plugin.Payment.Stripe/Views/OrderPaymentInfo.cshtml", model);
    }
}
```

### Registering Widget Zones

In the plugin class (implementing `IWidgetPlugin`):

```csharp
public class StripePaymentPlugin : BasePlugin, IPaymentMethod, IWidgetPlugin
{
    public bool HideInWidgetList => true;

    public string GetWidgetViewComponentName(string widgetZone)
    {
        return "StripeOrderInfo";
    }

    public Task<IList<string>> GetWidgetZonesAsync()
    {
        return Task.FromResult<IList<string>>(new List<string>
        {
            AdminWidgetZones.OrderDetailsBlock,
            AdminWidgetZones.CustomerDetailsBlock
        });
    }
}
```

### Common Admin Widget Zones

| Zone Constant | Location |
|---------------|----------|
| `AdminWidgetZones.OrderDetailsBlock` | Order detail page, after order info |
| `AdminWidgetZones.OrderDetailsButtons` | Order detail page, action buttons area |
| `AdminWidgetZones.CustomerDetailsBlock` | Customer detail page, after customer info |
| `AdminWidgetZones.ProductDetailsBlock` | Product edit page, after product info |
| `AdminWidgetZones.DashboardTop` | Admin dashboard, top section |
| `AdminWidgetZones.DashboardBottom` | Admin dashboard, bottom section |
| `AdminWidgetZones.HeaderBefore` | Admin header, before default content |
| `AdminWidgetZones.HeaderAfter` | Admin header, after default content |

## Menus and Sitemap Providers

Add custom menu items to the admin navigation by implementing `IAdminMenuPlugin`:

```csharp
public class StripePaymentPlugin : BasePlugin, IPaymentMethod, IAdminMenuPlugin
{
    private readonly ILocalizationService _localizationService;

    public async Task ManageSiteMapAsync(SiteMapNode rootNode)
    {
        var menuItem = new SiteMapNode
        {
            SystemName = "Nop.Plugin.Payment.Stripe",
            Title = await _localizationService.GetResourceAsync("Plugins.Payment.Stripe.Menu.Title"),
            ControllerName = "StripePayment",
            ActionName = "TransactionList",
            IconClass = "far fa-credit-card",
            Visible = true,
            RouteValues = new RouteValueDictionary { { "area", AreaNames.Admin } }
        };

        // Add under an existing node
        var paymentsNode = rootNode.ChildNodes
            .FirstOrDefault(x => x.SystemName == "Configuration");
        paymentsNode?.ChildNodes.Add(menuItem);
    }
}
```

### Menu Node Properties

| Property | Description |
|----------|-------------|
| `SystemName` | Unique identifier for the menu item |
| `Title` | Display text (use localized strings) |
| `ControllerName` | Target controller name (without "Controller" suffix) |
| `ActionName` | Target action method name |
| `IconClass` | Font Awesome icon class (e.g., `far fa-credit-card`) |
| `Visible` | Whether the menu item is visible |
| `RouteValues` | Additional route values (always include `area = AreaNames.Admin`) |
| `ChildNodes` | Sub-menu items |

## Kendo UI Components

nopCommerce uses Telerik Kendo UI for interactive admin components. The most commonly used components in plugins are data grids, drop-downs, and date pickers.

### Data Grid (Kendo Grid)

```cshtml
@model TransactionListModel

<div class="card card-default">
    <div class="card-header">
        @T("Plugins.Payment.Stripe.Transactions")
    </div>
    <div class="card-body">
        <!-- Search form -->
        <div class="row">
            <div class="col-md-6">
                <nop-editor asp-for="SearchTransactionId" />
            </div>
            <div class="col-md-6">
                <nop-select asp-for="SearchStatusId" asp-items="Model.AvailableStatuses" />
            </div>
        </div>
        <button type="button" id="search-transactions" class="btn btn-primary btn-search">
            <i class="fas fa-search"></i>
            @T("Admin.Common.Search")
        </button>

        <!-- Grid -->
        @await Html.PartialAsync("Table", new DataTablesModel
        {
            Name = "transactions-grid",
            UrlRead = new DataUrl("TransactionList", "StripePayment", null),
            SearchButtonId = "search-transactions",
            Length = Model.PageSize,
            LengthMenu = Model.AvailablePageSizes,
            ColumnCollection = new List<ColumnProperty>
            {
                new ColumnProperty(nameof(TransactionModel.TransactionId))
                {
                    Title = T("Plugins.Payment.Stripe.Fields.TransactionId").Text,
                    Width = "200"
                },
                new ColumnProperty(nameof(TransactionModel.OrderId))
                {
                    Title = T("Plugins.Payment.Stripe.Fields.OrderId").Text,
                    Width = "100",
                    Render = new RenderLink(new DataUrl("~/Admin/Order/Edit/"))
                },
                new ColumnProperty(nameof(TransactionModel.Amount))
                {
                    Title = T("Plugins.Payment.Stripe.Fields.Amount").Text,
                    Width = "120"
                },
                new ColumnProperty(nameof(TransactionModel.Status))
                {
                    Title = T("Plugins.Payment.Stripe.Fields.Status").Text,
                    Width = "100"
                },
                new ColumnProperty(nameof(TransactionModel.CreatedOn))
                {
                    Title = T("Plugins.Payment.Stripe.Fields.CreatedOn").Text,
                    Width = "160"
                }
            }
        })
    </div>
</div>
```

### Grid Data Endpoint

```csharp
[HttpPost]
public async Task<IActionResult> TransactionList(TransactionListModel searchModel)
{
    if (!await _permissionService.AuthorizeAsync(StandardPermissionProvider.ManagePaymentMethods))
        return await AccessDeniedDataTablesJson();

    var transactions = await _transactionService.GetTransactionsPagedAsync(
        pageIndex: searchModel.Page - 1,
        pageSize: searchModel.PageSize,
        transactionId: searchModel.SearchTransactionId,
        statusId: searchModel.SearchStatusId);

    var model = await new TransactionListModel().PrepareToGridAsync(searchModel, transactions,
        () => transactions.SelectAwait(async t => new TransactionModel
        {
            Id = t.Id,
            TransactionId = t.TransactionId,
            OrderId = t.OrderId.ToString(),
            Amount = (await _priceFormatter.FormatPriceAsync(t.Amount)).ToString(),
            Status = t.Status.ToString(),
            CreatedOn = (await _dateTimeHelper.ConvertToUserTimeAsync(
                t.CreatedOnUtc, DateTimeKind.Utc)).ToString("g")
        }));

    return Json(model);
}
```

## JavaScript and CSS Bundling

Include custom JavaScript and CSS files in admin views. Reference static files from the plugin's `Content/` directory.

### Including Scripts in Views

```cshtml
@section Scripts {
    <script src="~/Plugins/Nop.Plugin.Payment.Stripe/Content/js/stripe-admin.js"
            asp-append-version="true"></script>
}

@section Styles {
    <link rel="stylesheet"
          href="~/Plugins/Nop.Plugin.Payment.Stripe/Content/css/stripe-admin.css"
          asp-append-version="true" />
}
```

### Registering Scripts via Resource Manager

For scripts that must appear on every admin page (analytics, monitoring), use `IHtmlHelper` extensions or register via the event system:

```csharp
public class AdminHeaderConsumer : IConsumer<PageRenderingEvent>
{
    private readonly INopHtmlHelper _nopHtmlHelper;

    public AdminHeaderConsumer(INopHtmlHelper nopHtmlHelper)
    {
        _nopHtmlHelper = nopHtmlHelper;
    }

    public Task HandleEventAsync(PageRenderingEvent eventMessage)
    {
        _nopHtmlHelper.AddScriptParts(ResourceLocation.Footer,
            "~/Plugins/Nop.Plugin.Misc.MyPlugin/Content/js/global-admin.js");

        _nopHtmlHelper.AddCssFileParts(
            "~/Plugins/Nop.Plugin.Misc.MyPlugin/Content/css/global-admin.css");

        return Task.CompletedTask;
    }
}
```

### Static File Serving

Plugin static files are served from the `Plugins/{SystemName}/Content/` directory. Ensure the `.csproj` includes content files in the output:

```xml
<ItemGroup>
  <None Include="Content\**">
    <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
  </None>
</ItemGroup>
```

## Configuration Pages

Every plugin can provide a configuration page accessible from the admin plugin list. The `GetConfigurationPageUrl()` method in the plugin class returns the URL:

```csharp
public override string GetConfigurationPageUrl()
{
    return $"{_webHelper.GetStoreLocation()}Admin/StripePayment/Configure";
}
```

The admin displays a "Configure" button next to the plugin in the plugin list. Clicking it navigates to this URL. The configuration page typically uses the `_ConfigurePlugin` layout, which provides breadcrumb navigation and a consistent card-based layout.

### Multi-Store Configuration

For stores running multiple storefronts, settings can be overridden per store. Use the store scope override pattern:

```csharp
// In the controller
var storeId = await _storeContext.GetActiveStoreScopeConfigurationAsync();
var settings = await _settingService.LoadSettingAsync<StripePaymentSettings>(storeId);

// In the view, show per-store override checkboxes
if (Model.ActiveStoreScopeConfiguration > 0)
{
    // Show override checkboxes for each field
}
```

The admin provides a store selector dropdown. When a specific store is selected, settings can be overridden for that store while inheriting defaults from the global configuration.

## Custom Permission Providers

Define custom permissions for fine-grained access control:

```csharp
public class StripePermissionProvider : IPermissionProvider
{
    public static readonly PermissionRecord ManageStripePayments = new()
    {
        Name = "Admin area. Manage Stripe Payments",
        SystemName = "ManageStripePayments",
        Category = "Plugin"
    };

    public virtual IEnumerable<PermissionRecord> GetPermissions()
    {
        return new[] { ManageStripePayments };
    }

    public virtual HashSet<(string systemRoleName, PermissionRecord[] permissions)>
        GetDefaultPermissions()
    {
        return new HashSet<(string, PermissionRecord[])>
        {
            (NopCustomerDefaults.AdministratorsRoleName,
                new[] { ManageStripePayments })
        };
    }
}
```

Install the permission provider during plugin installation:

```csharp
public override async Task InstallAsync()
{
    var permissionProvider = new StripePermissionProvider();
    await _permissionService.InstallPermissionsAsync(permissionProvider);
    await base.InstallAsync();
}
```

Check the custom permission in controllers:

```csharp
if (!await _permissionService.AuthorizeAsync(StripePermissionProvider.ManageStripePayments))
    return AccessDeniedView();
```

## Admin Notifications

Display feedback messages to administrators after actions (save, delete, import) using `INotificationService`:

```csharp
// Success notification (green banner)
_notificationService.SuccessNotification(
    await _localizationService.GetResourceAsync("Plugins.Payment.Stripe.Saved"));

// Error notification (red banner)
_notificationService.ErrorNotification("Failed to connect to Stripe API.");

// Warning notification (yellow banner)
_notificationService.WarningNotification("API key is using test mode.");
```

Notifications appear as dismissible banners at the top of the admin page after a redirect. They are stored in TempData and displayed once.

## Admin Extension Best Practices

- **Follow the card layout pattern.** Wrap content in `<div class="card card-default">` with `card-header`, `card-body`, and `card-footer` sections. This maintains visual consistency with the core admin.
- **Use nop tag helpers.** Prefer `<nop-label>`, `<nop-editor>`, and `<nop-select>` over raw HTML form elements. Tag helpers automatically apply localization, validation, and consistent styling.
- **Keep controller actions thin.** Move business logic to service classes. Controllers should only handle model binding, permission checks, and view rendering.
- **Localize all visible strings.** Never hardcode English strings in views or notification messages. Use `@T("ResourceKey")` in views and `_localizationService.GetResourceAsync()` in controllers.
- **Validate on both client and server.** FluentValidation runs server-side. Enable unobtrusive jQuery validation for client-side feedback by including the validation scripts in the view.
- **Paginate data grids.** Never load all records into a grid at once. Use `GetAllPagedAsync` in the service layer and `PrepareToGridAsync` in the controller to support server-side pagination, sorting, and filtering.
