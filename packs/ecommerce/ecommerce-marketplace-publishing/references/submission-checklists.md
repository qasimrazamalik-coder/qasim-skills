# Marketplace Submission Checklists

## WordPress.org Plugin Directory

The WordPress.org Plugin Directory is the primary distribution channel for WooCommerce plugins. It hosts only free plugins; paid plugins must be distributed separately.

### Requirements

**Licensing:**
- The plugin must be 100% GPL-compatible (GPL-2.0-or-later, GPL-3.0-or-later, MIT, BSD).
- All included libraries and assets must also be GPL-compatible.
- No "phone home" licensing checks that disable functionality.
- No obfuscated code (encoded, encrypted, or minified without providing the source).

**Code quality:**
- Follow the WordPress Coding Standards (WPCS). Run PHP_CodeSniffer with the `WordPress` standard.
- Use WordPress core functions instead of raw PHP equivalents (`wp_remote_get()` instead of `file_get_contents()`, `wp_mkdir_p()` instead of `mkdir()`).
- Prefix all functions, classes, hooks, constants, and global variables with the plugin slug to avoid conflicts.
- Enqueue scripts and styles using `wp_enqueue_script()` and `wp_enqueue_style()` -- never hardcode script or link tags.
- Use `$wpdb->prepare()` for all database queries with user input.
- Sanitize all input (`sanitize_text_field()`, `absint()`, `sanitize_email()`), validate against expected types, and escape all output (`esc_html()`, `esc_attr()`, `esc_url()`).
- Wrap all user-facing strings in translation functions: `__()`, `_e()`, `esc_html__()`, `esc_html_e()`, `_n()`, `_x()`.
- Include a valid `readme.txt` file following the WordPress readme standard (tested sections, screenshots, changelog, FAQ).

**File structure:**
```
my-plugin/
  my-plugin.php          (main plugin file with header comment)
  readme.txt             (WordPress.org readme format)
  uninstall.php          (cleanup on uninstall)
  includes/              (PHP classes and functions)
  admin/                 (admin-specific code)
  public/                (frontend-specific code)
  assets/                (CSS, JS, images)
  languages/             (.pot/.po/.mo translation files)
  templates/             (template files)
```

**Submission process:**
1. Create an account on WordPress.org.
2. Submit the plugin ZIP at the plugin developer submission page.
3. Wait for initial review (1-10 business days).
4. Address reviewer feedback and resubmit.
5. Upon approval, receive SVN repository access.
6. Commit the approved code to the SVN trunk.
7. Tag releases using SVN tags (e.g., `tags/1.0.0`).

**Common rejection reasons specific to WordPress.org:**
- Using `wp_options` for transient data instead of the Transients API.
- Including entire framework libraries (like Bootstrap) that could conflict with themes.
- Calling external APIs without user consent or disclosure.
- Using `admin_notices` on all admin pages instead of only plugin-specific pages.
- Missing `uninstall.php` or incomplete cleanup.

### WooCommerce-Specific Requirements

- Declare WooCommerce compatibility headers: `WC requires at least`, `WC tested up to`.
- Declare HPOS (High-Performance Order Storage) compatibility using `FeaturesUtil::declare_compatibility('custom_order_tables', __FILE__, true)`.
- Use WooCommerce hooks and APIs instead of directly querying WooCommerce database tables.
- Test with the latest WooCommerce version and at least one version back.

## Shopify App Store

The Shopify App Store is the distribution channel for Shopify apps. All apps (free and paid) go through the review process.

### Requirements

**Authentication and API:**
- Implement OAuth 2.0 for app installation. The app must redirect merchants through Shopify's OAuth flow.
- Use session tokens for embedded app authentication (Shopify App Bridge).
- Respect Shopify API rate limits (REST: 2 requests/second per store, GraphQL: 50 points/second).
- Use API versioning -- specify the API version in every request. Migrate to new versions before the old version is deprecated.
- Request only the API scopes the app needs (least privilege).

**App requirements:**
- The app must function as described in the listing. All listed features must work.
- Provide a clear onboarding flow -- the merchant must understand how to use the app within 5 minutes of installation.
- Include an in-app settings page for configuration.
- Implement proper uninstall handling via the `app/uninstalled` webhook -- clean up all data, cancel subscriptions.
- Support the Shopify App Bridge for embedded apps (runs inside the Shopify admin).
- All external pages must use HTTPS.

**Billing:**
- Use the Shopify Billing API (`RecurringApplicationCharge`, `ApplicationCharge`, `UsageCharge`) for paid apps.
- Do not use external payment gateways for app subscriptions.
- Provide a free trial or free plan.
- Clearly communicate pricing before the merchant is charged.

**Performance:**
- The app must load within 3 seconds in the Shopify admin.
- API calls must be efficient -- batch requests where possible, use GraphQL for complex queries.
- Do not make API calls on every page load if the data can be cached.

**Listing requirements:**
- App name: unique, not containing "Shopify" or implying Shopify endorsement.
- App icon: 1200x1200 pixels, square, no rounded corners.
- Screenshots: at least 3, showing the app in context within the Shopify admin.
- Video: recommended, showing the installation and key features.
- Description: clear value proposition, feature list, pricing details, and support information.
- Privacy policy URL: required, describing data collection and usage.

**Submission process:**
1. Create a Partner account at partners.shopify.com.
2. Create an app listing in the Partner Dashboard.
3. Fill in all listing details, screenshots, and pricing.
4. Submit for review.
5. Shopify reviews the app (5-15 business days). Automated checks run first, then manual review.
6. Address feedback and resubmit if needed.
7. Upon approval, the app is published to the App Store.

## Magento Marketplace (Adobe Commerce Marketplace)

The Magento Marketplace is known for its rigorous technical review process, including automated code quality analysis.

### Requirements

**Code quality (EQP - Extension Quality Program):**
- Pass the Magento Coding Standard check (based on PHPCS with Magento-specific sniffs).
- Pass PHPStan or Psalm static analysis at a level defined by Magento.
- Pass MFTF (Magento Functional Testing Framework) tests.
- No use of ObjectManager directly -- use dependency injection exclusively.
- Follow Magento's module structure strictly.
- Include `etc/module.xml` with proper module declaration and dependencies.
- Include `registration.php` for module registration.
- All classes must be in the module's namespace.
- Use Magento's API contracts (interfaces) rather than concrete implementations.

**Module structure:**
```
vendor/module-name/
  registration.php
  etc/
    module.xml
    di.xml                 (dependency injection)
    config.xml             (default configuration)
    adminhtml/
      system.xml           (admin configuration)
      routes.xml           (admin routes)
    frontend/
      routes.xml           (frontend routes)
  Api/                     (service contracts / interfaces)
  Model/                   (business logic)
  Block/                   (view models)
  Controller/              (request handlers)
  view/
    adminhtml/
      layout/
      templates/
    frontend/
      layout/
      templates/
      web/                 (CSS, JS, images)
  Setup/                   (install/upgrade scripts)
  Test/                    (unit and integration tests)
  composer.json
```

**Security requirements:**
- No direct SQL queries -- use Magento's repository pattern and collection API.
- All form submissions must validate the form key (CSRF token).
- All output must be escaped using block escaping methods.
- No use of dynamic code execution functions (such as code evaluation, shell command execution, or process spawning functions).
- No hardcoded credentials or sensitive data.

**Submission process:**
1. Create an Adobe Commerce Marketplace developer account.
2. Submit the extension package (ZIP) through the Marketplace portal.
3. Automated technical review runs EQP checks (code quality, security scanning, copy-paste detection).
4. Marketing review checks listing quality, screenshots, and description.
5. Manual code review for security and best practices.
6. Address all feedback and resubmit.
7. Upon approval, the extension is published.

**Review timeline:** 5-25 business days depending on complexity and review queue.

## PrestaShop Addons

PrestaShop Addons is the official marketplace for PrestaShop modules.

### Requirements

**Module validation:**
- Run the PrestaShop Module Validator (online tool) and fix all errors.
- Follow PrestaShop Coding Standards.
- Include a valid `config.xml` with module metadata.
- Include proper `install()` and `uninstall()` methods that register/unregister hooks and create/drop database tables.
- All hooks must be registered in the `install()` method.
- Use PrestaShop's `Db` class with proper escaping for database queries.
- Use Smarty templates for views (not raw PHP).
- Support multi-shop mode if applicable.
- Support multi-language for all user-facing strings.

**Module structure:**
```
mymodule/
  mymodule.php            (main module class)
  config.xml              (module configuration)
  logo.png                (module icon, 57x57)
  controllers/            (front and admin controllers)
  classes/                (module classes)
  views/
    templates/
      admin/
      front/
      hook/
    css/
    js/
  translations/           (translation files)
  sql/                    (install/uninstall SQL)
  upgrade/                (upgrade scripts)
```

**Submission process:**
1. Create a PrestaShop Addons seller account.
2. Run the online module validator and fix all issues.
3. Upload the module ZIP with listing details, screenshots, and documentation.
4. Technical review by the PrestaShop team (3-10 business days).
5. Address feedback and resubmit if needed.
6. Module is published upon approval.

**Pricing:**
- Sellers set their own prices.
- PrestaShop takes a commission on each sale.
- Free modules are allowed but still require review.

## BigCommerce App Marketplace

### Requirements

**Partnership:**
- Apply to the BigCommerce Technology Partner Program before submitting an app.
- Complete the partner onboarding process.

**Technical requirements:**
- Implement OAuth 2.0 for app installation using BigCommerce's auth flow.
- Use the BigCommerce API (REST or GraphQL) for all data access.
- Store the `access_token`, `store_hash`, and `context` returned during installation.
- Handle the `load`, `uninstall`, and `remove_user` callbacks.
- All app pages must load over HTTPS.
- App must function in the BigCommerce control panel as an embedded iframe (single-click app) or as an external app with proper auth.

**App listing:**
- App name: descriptive, unique, not containing "BigCommerce."
- App icon: 350x130 pixels (landscape format).
- Screenshots: at least 2 showing the app in use.
- Description: feature list, pricing, support contact.
- Category selection: choose the most relevant category.

**Submission process:**
1. Apply to the Technology Partner Program.
2. Build and test the app using a sandbox store.
3. Submit the app through the Developer Portal with listing details.
4. BigCommerce reviews the app (10-20 business days).
5. Address feedback and resubmit.
6. App is published upon approval.

## OpenCart Marketplace

### Requirements

**Extension structure:**
- Follow OpenCart's MVC (MVCL) pattern: Model, View, Controller, Language.
- Use OpenCart's modification system (OCMOD) for core file modifications instead of directly editing core files.
- Include proper install and uninstall methods.
- Support the OpenCart event system for hooking into platform events.
- All database queries must use OpenCart's database class with proper escaping.

**Extension structure:**
```
upload/
  admin/
    controller/extension/module/mymodule.php
    model/extension/module/mymodule.php
    view/template/extension/module/mymodule.twig
    language/en-gb/extension/module/mymodule.php
  catalog/
    controller/extension/module/mymodule.php
    model/extension/module/mymodule.php
    view/template/extension/module/mymodule.twig
    language/en-gb/extension/module/mymodule.php
  system/
    library/              (shared libraries)
```

**Submission process:**
1. Create an OpenCart Marketplace seller account.
2. Upload the extension ZIP with listing details, screenshots, and documentation.
3. Basic review by the OpenCart team (1-5 business days).
4. Extension is published upon approval.

**Pricing:**
- Sellers set their own prices.
- OpenCart takes a commission on paid extensions.
- Free extensions are allowed.

## Cross-Platform Pre-Submission Checklist Summary

Use this universal checklist before submitting to any marketplace:

### Code

- [ ] All linter/code sniffer errors resolved.
- [ ] No hardcoded credentials, API keys, or debug statements.
- [ ] All functions, classes, and constants properly namespaced/prefixed.
- [ ] All user input sanitized and validated.
- [ ] All database queries parameterized.
- [ ] All output properly escaped.
- [ ] CSRF protection on all state-changing operations.
- [ ] Clean install and uninstall routines implemented.
- [ ] Compatible with minimum and maximum supported platform versions.
- [ ] No conflicts with popular third-party plugins (test with top 10 in the category).

### Listing

- [ ] Icon at required dimensions and format.
- [ ] Banner/header image at required dimensions (if applicable).
- [ ] At least 3 screenshots with captions.
- [ ] Short description under 150 characters.
- [ ] Long description with feature list, use cases, and setup overview.
- [ ] Changelog for all versions.
- [ ] Privacy policy URL (if the plugin collects or transmits data).
- [ ] Support contact or URL.
- [ ] Demo URL or video (if applicable).

### Documentation

- [ ] Installation guide.
- [ ] Configuration guide with screenshots.
- [ ] User guide for key features.
- [ ] FAQ addressing common issues.
- [ ] Developer documentation for hooks/filters/events (if applicable).

### Testing

- [ ] Tested on a clean installation of the platform.
- [ ] Tested with the minimum supported platform version.
- [ ] Tested with the latest platform version.
- [ ] Tested with the minimum supported PHP/Node.js version.
- [ ] Tested the install, activate, deactivate, and uninstall lifecycle.
- [ ] Tested with sample data (products, orders, customers).
- [ ] Tested on mobile viewport sizes (if customer-facing UI).
- [ ] Tested with another language/locale (if multi-language supported).
