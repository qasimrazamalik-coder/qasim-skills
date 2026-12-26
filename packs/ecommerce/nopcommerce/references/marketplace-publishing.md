# Publishing to the nopCommerce Marketplace

## Overview

The nopCommerce marketplace (marketplace.nopcommerce.com) is the official distribution channel for commercial and free nopCommerce plugins and themes. Publishers submit their plugins through the marketplace portal, where they undergo a review process before becoming available to store owners. The marketplace supports both source code and DLL-only distribution, with different implications for security review and pricing.

## Marketplace Account Setup

Before submitting a plugin, create a developer account on the nopCommerce marketplace:

1. Register at marketplace.nopcommerce.com with a valid email address.
2. Complete the developer profile including company name, website, and contact information.
3. Accept the marketplace developer agreement, which covers revenue sharing, support obligations, and intellectual property terms.
4. Set up payment information for receiving revenue from paid plugin sales (PayPal or bank transfer).

nopCommerce takes a commission on paid plugin sales (typically 20-30%, subject to the current developer agreement terms). Free plugins are listed without any fees.

## Source Code vs DLL Packaging

The marketplace supports two distribution formats. The choice affects pricing, review process, and buyer expectations.

### Source Code Package

- Includes the complete plugin project: `.csproj`, C# source files, views, migrations, and `plugin.json`.
- Buyers can inspect, modify, and debug the code.
- Required for premium-priced plugins (buyers expect source code at higher price points).
- Undergoes source code review by the nopCommerce team for security issues and coding standards.
- Package as a `.zip` file containing the plugin directory structure rooted at `Nop.Plugin.{Group}.{Name}/`.

### DLL Package (Compiled Only)

- Includes only the compiled DLL, `plugin.json`, views (`.cshtml`), content files, and third-party dependency DLLs.
- Source code is not exposed to buyers.
- Suitable for freemium models where the DLL is free and source code is sold separately.
- Faster review process (runtime behavior testing only, no source review).
- Package structure mirrors the `Nop.Web/Plugins/{SystemName}/` directory.

### Package Structure Example (Source Code)

```
Nop.Plugin.Payment.Stripe.zip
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
    Models/
      ConfigurationModel.cs
    Services/
      IStripePaymentService.cs
      StripePaymentService.cs
    Views/
      Configure.cshtml
      _ViewImports.cshtml
    Content/
      logo.png
    plugin.json
    Nop.Plugin.Payment.Stripe.csproj
```

### Package Structure Example (DLL Only)

```
Nop.Plugin.Payment.Stripe.zip
  Nop.Plugin.Payment.Stripe/
    Nop.Plugin.Payment.Stripe.dll
    Stripe.net.dll
    Views/
      Configure.cshtml
      _ViewImports.cshtml
    Content/
      logo.png
    plugin.json
```

## Documentation Requirements

Every marketplace submission requires documentation that helps store owners install, configure, and use the plugin.

### Required Documentation

- **Description** -- A clear, detailed description of the plugin's functionality. Include use cases, feature list, and screenshots. This appears on the marketplace listing page.
- **Installation instructions** -- Step-by-step guide covering: extract the package, copy to `Plugins/` directory, restart the application, navigate to Admin > Configuration > Local Plugins, click Install.
- **Configuration guide** -- Document every setting field with its purpose, valid values, and default behavior. Include screenshots of the configuration page.
- **Changelog** -- Version history with dates and descriptions of changes, new features, and bug fixes.

### Recommended Documentation

- **FAQ section** -- Address common questions and troubleshooting steps.
- **Compatibility notes** -- Specify tested database engines (SQL Server, PostgreSQL), hosting environments (IIS, Kestrel, Linux), and any third-party service requirements.
- **API documentation** -- If the plugin exposes endpoints or integrates with external services, document the API keys, webhook URLs, and callback configuration.
- **Uninstall guide** -- Explain how to cleanly remove the plugin and any data it created.

### Documentation Format

Submit documentation as HTML or Markdown. The marketplace renders it on the plugin's listing page. Include inline screenshots (PNG or JPG, max 2MB each) demonstrating the admin configuration, storefront appearance, and key workflows.

## Version Compatibility

nopCommerce releases new major versions approximately once per year. Each major version may introduce breaking changes in APIs, data access patterns, and view conventions.

### SupportedVersions Field

The `plugin.json` `SupportedVersions` array must list every nopCommerce version the plugin supports:

```json
{
  "SupportedVersions": [ "4.60", "4.70" ]
}
```

- **Single version** -- `["4.70"]` means the plugin works only with nopCommerce 4.70.x.
- **Multiple versions** -- `["4.60", "4.70"]` means the plugin supports both versions. Maintain separate branches or use conditional compilation.
- **Patch versions** -- nopCommerce uses the major.minor format. Patch-level releases (4.70.1, 4.70.2) are expected to be backward compatible; listing `"4.70"` covers all 4.70.x patches.

### Maintaining Multi-Version Compatibility

When supporting multiple nopCommerce versions:

- Use `#if` preprocessor directives for API differences between versions.
- Maintain separate Git branches (e.g., `release/4.60`, `release/4.70`) for major version support.
- Test against each supported version before submission.
- Submit separate packages per nopCommerce version to the marketplace.

### Breaking Changes Between Versions

Common breaking changes in nopCommerce major releases:

| Area | Typical Change | Migration Strategy |
|------|---------------|-------------------|
| Data access | EF Core to Linq2DB transition | Rewrite entity builders and queries |
| DI registration | `IDependencyRegistrar` to `INopStartup` | Move registrations to `NopStartup` |
| View engine | Razor view convention changes | Update view paths and tag helpers |
| Plugin interfaces | Method signature changes | Implement new interface members |
| .NET version | Target framework upgrade (e.g., .NET 7 to .NET 8) | Update `.csproj` TargetFramework |

Subscribe to the nopCommerce GitHub release notes and developer blog for advance notice of breaking changes.

## Submission Process

### Pre-Submission Checklist

1. **Build and test** the plugin against the declared nopCommerce version(s).
2. **Install and uninstall** the plugin multiple times to verify the lifecycle is clean (no orphaned tables, settings, or locale resources).
3. **Test on a fresh nopCommerce installation** -- not just a development environment with accumulated state.
4. **Verify multi-store behavior** if the plugin supports store-scoped settings.
5. **Run the plugin with both SQL Server and PostgreSQL** if claiming cross-database support.
6. **Check for security issues**: no hardcoded secrets, proper input validation, CSRF protection, SQL injection prevention.
7. **Verify the plugin logo** (`logo.png` or `logo.jpg`) is present, at least 150x150 pixels, and clearly represents the plugin.

### Submission Steps

1. Log in to marketplace.nopcommerce.com.
2. Navigate to "My Extensions" and click "Add New Extension."
3. Fill in the listing details: name, category, short description, full description, price, and supported nopCommerce versions.
4. Upload the plugin package (`.zip` file).
5. Upload screenshots (minimum 2, recommended 4-6) showing the configuration page, storefront integration, and key features.
6. Submit for review.

### Review Process

The nopCommerce team reviews submissions for:

- **Functionality** -- The plugin installs, configures, and operates as described.
- **Security** -- No obvious vulnerabilities (SQL injection, XSS, CSRF, hardcoded credentials).
- **Code quality** (source packages) -- Follows nopCommerce coding conventions, uses `IRepository<T>` instead of raw SQL, implements proper async patterns.
- **Compatibility** -- Works with the declared nopCommerce versions without errors.
- **Performance** -- No excessive database queries, memory leaks, or blocking operations.

Review typically takes 3-7 business days. The reviewer may request changes, which start a new review cycle upon resubmission.

### Common Rejection Reasons

- Plugin crashes during install or uninstall.
- Missing `plugin.json` or incorrect `SystemName`/`FileName` values.
- Hardcoded connection strings or API credentials in source code.
- Direct database access bypassing `IRepository<T>`.
- Missing anti-forgery token validation on POST endpoints.
- Incomplete uninstall (orphaned tables or settings).
- Plugin description does not match actual functionality.
- Missing or low-quality screenshots.

## Pricing Models

The marketplace supports several pricing approaches:

### Free

- No charge to download. Ideal for community contributions, open-source projects, and lead generation for consulting services.

### One-Time Purchase

- Buyer pays once and receives the plugin for the declared nopCommerce version(s). Most common model.
- Set separate prices for source code and DLL-only packages.
- Typical price range: $50 - $500 for standard plugins; $500 - $2,000+ for complex integrations (ERP, marketplace, multi-vendor).

### Subscription

- Recurring annual fee. Includes updates and support for the subscription period.
- Appropriate for plugins that require ongoing maintenance (API integrations that change frequently, compliance-related features).
- Clearly communicate what happens when the subscription expires (plugin continues to work but no updates/support vs. plugin deactivates).

### Freemium

- Base version is free (DLL only). Premium features or source code access require payment.
- Effective for building a user base and converting free users to paid customers.

## Support Expectations

### Marketplace Requirements

- Respond to buyer support requests within 2 business days.
- Provide a support channel (email, ticket system, or forum).
- Fix critical bugs (crashes, data loss, security issues) promptly.
- Maintain compatibility with new nopCommerce releases within a reasonable timeframe (typically 60-90 days after a new major release).

### Best Practices

- Include a dedicated support email in the plugin description and configuration page.
- Maintain a public changelog so buyers can track updates.
- Provide a demo site where prospective buyers can test the plugin before purchasing.
- Respond to marketplace reviews professionally, especially negative ones.
- Offer a refund policy (the marketplace may mandate one for certain price tiers).

### Support Boundaries

Clearly define what is included in plugin support vs. custom development:

- **Included** -- Installation help, configuration guidance, bug fixes, compatibility updates.
- **Not included** -- Custom feature development, integration with third-party services not covered by the plugin, store-specific troubleshooting, performance optimization of the buyer's hosting environment.

## Post-Publication

### Updates

Submit plugin updates through the same marketplace portal. Each update requires:

- Updated `plugin.json` with the new version number.
- Updated `SupportedVersions` if adding compatibility with a new nopCommerce release.
- A changelog entry describing what changed.
- Re-upload of the package file.

Updates go through a lighter review process focused on the changes since the last version.

### Metrics and Analytics

The marketplace provides basic analytics:

- Download count (free plugins) and purchase count (paid plugins).
- Rating and review summary.
- Revenue reports (paid plugins).

Monitor these metrics to gauge adoption, identify common issues from reviews, and prioritize feature development.

### Marketing

- Write a blog post announcing the plugin on the nopCommerce community forums.
- Submit the plugin to the nopCommerce newsletter for featured listing consideration.
- Contribute to nopCommerce community discussions to build credibility.
- Cross-link the marketplace listing from the plugin's own website or GitHub repository.
