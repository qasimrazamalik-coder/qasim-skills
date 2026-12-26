# Adobe Commerce Marketplace Publishing

## Overview

The Adobe Commerce Marketplace (formerly Magento Marketplace) is the official distribution channel for Magento 2 extensions. Publishing requires passing technical review (automated code quality checks), functional testing, and marketing review (listing content). The process is rigorous -- expect multiple review cycles, especially for the first submission.

## Submission Process

### 1. Create a Marketplace Account

Register at marketplace.magento.com as a developer or company. Complete the profile with company information, payment details for revenue sharing, and tax documentation (W-9 for US, W-8BEN for international).

### 2. Create the Extension Listing

Before submitting code, create the extension listing with:

- Extension name (unique across the marketplace)
- Short description (160 characters max)
- Long description (detailed feature list, compatibility information)
- Pricing model (free, one-time purchase, or subscription)
- Compatibility (Magento versions, PHP versions)
- Category (Payments, Shipping, Marketing, etc.)

### 3. Submit the Extension Package

Package the extension as a Composer-installable ZIP. The ZIP must contain the module root, including `registration.php`, `composer.json`, `etc/module.xml`, and all source files. Exclude development files such as `.git`, IDE configuration, and test directories.

### 4. Technical Review (Automated)

The extension is automatically scanned for code quality issues. This includes:

- PHP_CodeSniffer with Magento2 coding standard
- Static analysis (PHPStan/Psalm-compatible checks)
- Security vulnerability scanning
- Dependency verification
- License compliance

### 5. Manual QA Review (Functional)

Adobe QA engineers install the extension on a clean Magento instance and test:

- Installation and uninstallation without errors
- Basic functionality as described in the listing
- No interference with core Magento functionality
- Admin panel usability
- Extension configuration

### 6. Marketing Review

Adobe reviews the listing content:

- Accurate description and screenshots
- Professional documentation (user guide, installation guide)
- Support contact information
- Clear pricing and licensing terms

## Technical Review Requirements (MEQP)

MEQP (Magento Extension Quality Program) defines the coding standards. The automated review catches violations in these categories:

### Critical Issues (Automatic Rejection)

- **Direct ObjectManager usage** -- Any call to `ObjectManager::getInstance()` outside of `registration.php` or explicitly allowed contexts.
- **SQL injection vulnerabilities** -- Raw SQL queries without proper binding. Use `$connection->quoteInto()`, `$connection->select()`, or repository/collection patterns.
- **XSS vulnerabilities** -- Unescaped output in templates. All output must use `$escaper->escapeHtml()`, `$escaper->escapeUrl()`, or `$escaper->escapeJs()`.
- **Hardcoded credentials** -- API keys, passwords, or tokens in source code.
- **Modifying core tables** -- Adding columns to or modifying core Magento tables directly. Use EAV attributes or separate tables with foreign keys.
- **Dynamic code execution** -- PHP functions that execute arbitrary code strings at runtime are forbidden.
- **Superglobal access** -- Direct use of `$_GET`, `$_POST`, `$_REQUEST`, `$_SESSION`, `$_SERVER`. Use Magento's request object and session models.

### Major Issues (Likely Rejection)

- **Missing ACL** -- Admin controllers without `ADMIN_RESOURCE` constant.
- **Missing CSRF validation** -- POST actions without form key validation.
- **Deprecated API usage** -- Using methods marked `@deprecated` when alternatives exist.
- **Missing interface preferences** -- Using concrete classes where interfaces exist.
- **Incorrect event observer scope** -- Global observers that should be area-specific.
- **Missing @api annotation** -- Service contract interfaces without `@api` annotation.

### Minor Issues (Warnings)

- **PHPDoc missing** -- Public methods without PHPDoc blocks.
- **Complexity** -- Methods exceeding cyclomatic complexity thresholds.
- **Magic numbers** -- Numeric literals without named constants.
- **Long methods** -- Methods exceeding 50 lines.

## Code Quality Standards

### PHP_CodeSniffer with Magento2 Ruleset

Install and run the Magento coding standard locally before submission:

```bash
composer require --dev magento/magento-coding-standard
vendor/bin/phpcs --standard=Magento2 app/code/VendorName/ModuleName/
```

### Common Fixes

**Escaping in templates:**

```php
<!-- Wrong -->
<?= $block->getName() ?>

<!-- Correct -->
<?= $escaper->escapeHtml($block->getName()) ?>
```

**Request access:**

```php
// Wrong
$value = $_POST['key'];

// Correct
$value = $this->getRequest()->getParam('key');
```

**Database queries:**

```php
// Wrong -- string concatenation in query
$connection->query("SELECT * FROM table WHERE id = " . $id);

// Correct -- parameterized query
$select = $connection->select()
    ->from('table')
    ->where('id = ?', $id);
$connection->fetchAll($select);
```

### PHPStan Configuration

Run PHPStan level 6 or higher:

```bash
composer require --dev phpstan/phpstan
vendor/bin/phpstan analyse app/code/VendorName/ModuleName/ --level=6
```

## Automated Testing Requirements

### Unit Tests

Adobe recommends (and increasingly requires) unit tests for:

- Service classes and business logic
- Data models and transformations
- Plugin and observer logic
- Request/response builders for payment/shipping integrations

Minimum structure:

```
Test/
  Unit/
    Model/
      CustomServiceTest.php
    Plugin/
      ProductPluginTest.php
    Observer/
      OrderPlacedObserverTest.php
  Integration/
    Model/
      CustomEntityRepositoryTest.php
```

### Running Tests

```bash
# Unit tests
vendor/bin/phpunit -c dev/tests/unit/phpunit.xml app/code/VendorName/ModuleName/Test/Unit/

# Integration tests
vendor/bin/phpunit -c dev/tests/integration/phpunit.xml app/code/VendorName/ModuleName/Test/Integration/
```

### MFTF (Magento Functional Testing Framework)

MFTF tests verify end-to-end functionality through browser automation. While not strictly required, they significantly speed up QA review:

```xml
<!-- Test/Mftf/Test/AdminCreateCustomEntityTest.xml -->
<?xml version="1.0" encoding="UTF-8"?>
<tests xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
       xsi:noNamespaceSchemaLocation="urn:magento:mftf:Test/etc/testSchema.xsd">
    <test name="AdminCreateCustomEntityTest">
        <annotations>
            <stories value="Custom Entity Management"/>
            <title value="Admin can create a custom entity"/>
            <description value="Verify that an admin user can create a new custom entity from the admin panel"/>
            <severity value="CRITICAL"/>
            <group value="vendorname_module"/>
        </annotations>
        <before>
            <actionGroup ref="AdminLoginActionGroup" stepKey="loginAsAdmin"/>
        </before>
        <after>
            <actionGroup ref="AdminLogoutActionGroup" stepKey="logout"/>
        </after>
        <amOnPage url="{{AdminCustomEntityIndexPage.url}}" stepKey="navigateToEntityPage"/>
        <click selector="{{AdminCustomEntityGridSection.addButton}}" stepKey="clickAddButton"/>
        <fillField selector="{{AdminCustomEntityFormSection.name}}" userInput="Test Entity" stepKey="fillName"/>
        <click selector="{{AdminCustomEntityFormSection.saveButton}}" stepKey="clickSave"/>
        <see userInput="Entity saved successfully." stepKey="seeSuccessMessage"/>
    </test>
</tests>
```

## Marketing Review Requirements

### Screenshots

Provide at minimum:

- Extension admin configuration page
- Main functionality screens (grid, form, report)
- Storefront impact (if applicable)
- Screenshots must be clear, current, and match the described version

### Documentation

Include:

- **Installation guide** -- Composer install instructions, setup:upgrade, cache flush
- **User guide** -- Step-by-step configuration and usage instructions
- **Release notes** -- Changelog for each version
- **Uninstallation guide** -- Steps to cleanly remove the extension

### Support

- Provide a support email or ticket system URL
- Define SLA (response time, support hours)
- Specify supported Magento versions

## Extension Quality Checklist

Before submitting, verify each item:

### Code Quality
- PHP_CodeSniffer passes with Magento2 standard (zero errors)
- PHPStan level 6 passes (zero errors)
- No direct ObjectManager usage
- All output properly escaped in templates
- No raw SQL queries; using collections/repositories or properly bound queries
- No superglobal access; using Request object
- All admin controllers define ADMIN_RESOURCE
- CSRF form key validation on all POST endpoints
- Service contract interfaces annotated with `@api`

### Architecture
- Uses constructor dependency injection exclusively
- No core table modifications; custom tables with proper foreign keys
- Declarative schema (db_schema.xml) for database changes
- Data patches for data migrations
- Proper use of plugins/observers (no around plugins where before/after suffice)
- Area-scoped configuration (frontend/adminhtml vs global)

### Functionality
- Module installs cleanly on supported Magento versions
- Module uninstalls without leaving orphaned data or broken references
- All features work as described in the listing
- No JavaScript errors in browser console
- Admin configuration saves and reads correctly
- Compatible with Magento's Full Page Cache (Varnish)

### Testing
- Unit tests cover critical business logic
- Integration tests verify repository and service layer
- Manual testing on a clean Magento instance

### Packaging
- composer.json has correct type, name, autoload, and dependencies
- registration.php present and correct
- No development files in the package (tests, .git, IDE configs)
- Version number matches composer.json, module.xml, and changelog
- License file included (OSL-3.0 for open source, or commercial license)

## Versioning and Updates

### Semantic Versioning

Follow SemVer (MAJOR.MINOR.PATCH):

- **MAJOR** -- Backward-incompatible changes (removing API methods, changing database schema destructively)
- **MINOR** -- New features that are backward-compatible
- **PATCH** -- Bug fixes and security patches

### Submitting Updates

1. Increment the version in `composer.json` and `etc/module.xml`.
2. Write a changelog entry describing changes.
3. Package the new version.
4. Upload to the marketplace with release notes.
5. Updates go through the same technical and QA review.

### Backward Compatibility

Maintain backward compatibility by:

- Never removing public API methods in minor/patch releases
- Using `@deprecated` annotation on methods planned for removal
- Providing migration paths in major version upgrades
- Using declarative schema so database changes are non-destructive
- Adding new database columns as nullable to avoid breaking existing data
