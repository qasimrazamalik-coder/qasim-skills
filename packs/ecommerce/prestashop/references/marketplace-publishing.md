# Marketplace Publishing

## PrestaShop Addons Marketplace

The PrestaShop Addons marketplace (addons.prestashop.com) is the official distribution channel for PrestaShop modules. It is the primary way merchants discover, purchase, and install modules. Publishing on Addons provides access to PrestaShop's global merchant base, automatic update distribution, and credibility through the official marketplace.

### Account Setup

1. Create a seller account at addons.prestashop.com.
2. Complete the seller profile with company information, contact details, and payment information for receiving royalties.
3. Accept the PrestaShop Addons terms of service and developer agreement.
4. Verify the account via email confirmation.

PrestaShop takes a commission on each sale (typically 20-30% depending on the agreement). Free modules are also welcome and increase visibility.

## Technical Validation

Every module submitted to the Addons marketplace undergoes automated and manual technical review. The validation process checks for security, coding standards, compatibility, and functionality.

### Automated Checks

The automated validator scans the module archive for:

- **File structure** -- Main module file must exist and match the directory name. `config.xml` must be present and valid. Logo file (logo.png, 32x32 pixels) must be included.
- **PHP syntax** -- All PHP files must parse without syntax errors on PHP 7.2, 7.4, 8.0, and 8.1.
- **Security patterns** -- No usage of dangerous PHP code-execution or shell-execution functions. The validator rejects any calls that can run arbitrary code or interact with the operating system shell. No `file_get_contents()` with remote URLs without validation. No direct `$_GET`/`$_POST`/`$_REQUEST` access -- use `Tools::getValue()` instead.
- **SQL injection prevention** -- All SQL queries must use `pSQL()` or `bqSQL()` for string escaping and `(int)` casting for integer parameters. No raw user input in SQL queries.
- **XSS prevention** -- All output in templates must be escaped. Smarty templates must use `{$variable|escape:'htmlall':'UTF-8'}` for user-provided data. No raw `{$variable}` for user-controlled content without the `nofilter` modifier on trusted content only.
- **Deprecated functions** -- No usage of functions removed in the target PrestaShop version.
- **Licensing** -- Must include a license header in all PHP files. Must not include GPL-licensed third-party code in a proprietary module without compliance.

### Manual Review

After automated checks pass, a PrestaShop reviewer manually evaluates:

- **Functionality** -- Install and test the module on a clean PrestaShop installation. Verify all advertised features work correctly.
- **Uninstall cleanliness** -- Uninstall must remove all database tables, configuration values, hooks, and tabs without leaving orphaned data.
- **Multishop compatibility** -- If the module claims multishop support, test it in a multishop environment.
- **Performance** -- Evaluate front office page load impact. Modules that add significant overhead (heavy SQL queries on every page, unoptimized JavaScript) may be rejected.
- **UI consistency** -- Admin pages must follow PrestaShop's back office design patterns. Use Bootstrap components and PrestaShop's helper classes for forms and lists.
- **Translation readiness** -- All user-facing strings must use the translation system (`$this->l()` or `$this->trans()`). Hardcoded strings cause rejection.

### Common Rejection Reasons

- Direct database queries using `$_GET` or `$_POST` values without sanitization.
- Missing CSRF token validation on form submissions.
- Hardcoded URLs or paths instead of using PrestaShop's link generator.
- JavaScript errors in the browser console.
- Module leaves database tables or configuration entries after uninstall.
- Missing or incomplete `config.xml`.
- Logo file missing or wrong dimensions.
- `index.php` security files missing from directories (PrestaShop requires empty `index.php` files in every module directory to prevent directory listing).

## Module Checker Tool

PrestaShop provides a module validation tool that performs the same automated checks used in the Addons submission process. Run it locally before submission to catch issues early.

### Using the Validator

```bash
# Clone the validator
git clone https://github.com/PrestaShop/module-analyzer.git

# Run validation on a module
php module-analyzer/validate.php /path/to/mymodule/
```

### Checklist Before Submission

Run through this checklist before submitting to Addons:

1. **Security index files** -- Every directory in the module must contain an `index.php` file:
   ```php
   <?php
   header('Expires: Mon, 26 Jul 1997 05:00:00 GMT');
   header('Last-Modified: ' . gmdate('D, d M Y H:i:s') . ' GMT');
   header('Cache-Control: no-store, no-cache, must-revalidate');
   header('Cache-Control: post-check=0, pre-check=0', false);
   header('Pragma: no-cache');
   header('Location: ../');
   exit;
   ```

2. **License headers** -- Add the license header to every PHP file.

3. **config.xml accuracy** -- Verify `config.xml` matches the constructor metadata exactly (name, version, author, description).

4. **Version compatibility** -- Set `ps_versions_compliancy` accurately. Test on both the minimum and maximum declared versions.

5. **Clean archive** -- Remove `.git/`, `.DS_Store`, `node_modules/`, IDE configuration files, and test fixtures from the submission archive.

6. **SQL prefix** -- All database queries must use `_DB_PREFIX_` instead of the literal `ps_` prefix.

7. **No hardcoded shop URL** -- Never hardcode `localhost`, development domains, or production URLs.

8. **HTTPS compatibility** -- All external resource URLs (CDN scripts, API endpoints, images) must use HTTPS.

## Documentation Requirements

### Module Description

Provide a clear, detailed description for the marketplace listing:

- **Title** -- Descriptive module name (max 60 characters).
- **Short description** -- One-sentence summary (max 150 characters).
- **Full description** -- Detailed explanation of features, benefits, and use cases. Include screenshots and configuration instructions. Minimum 300 words recommended.
- **Keywords** -- Up to 10 keywords for marketplace search visibility.

### Screenshots

- Minimum 3 screenshots showing the module in action.
- Include both front office (customer-facing) and back office (admin) screenshots.
- Resolution: minimum 1000px wide.
- Format: PNG or JPEG.
- No watermarks or promotional text overlays.

### Installation and Configuration Guide

Include a PDF or HTML documentation file covering:

- System requirements (PHP version, PrestaShop version, required PHP extensions).
- Step-by-step installation instructions.
- Configuration guide with screenshots of every settings page.
- Troubleshooting section for common issues.
- Contact information for support.

### Changelog

Maintain a changelog documenting all version changes. Include the changelog in the module archive and on the marketplace listing. Format:

```
Version 1.2.0 - 2025-03-15
- Added: Support for PrestaShop 8.1
- Fixed: Cart calculation error with specific tax rules
- Improved: Admin panel performance for large catalogs

Version 1.1.0 - 2024-11-01
- Added: Multi-currency support
- Added: CSV export feature
- Fixed: Multishop configuration not saving correctly
```

## Pricing Models

### Free Modules

Free modules increase visibility and build reputation. They appear in marketplace search results alongside paid modules. Use free modules for lead generation, brand awareness, or community contribution.

### One-Time Purchase

Charge a fixed price for the module. The merchant pays once and receives all future updates within the same major version. Pricing guidance:

- Simple utility modules: $30-80
- Feature-rich modules: $80-200
- Complex integrations (ERP, payment, marketplace connectors): $150-500+

### Subscription Model

Some modules use annual subscription pricing for ongoing services (API access, data feeds, premium support). The marketplace supports recurring billing. Clearly communicate renewal terms in the module description.

### Pricing Strategy

- Research competitor pricing for similar modules on the Addons marketplace.
- Factor in ongoing support and maintenance costs.
- Consider offering a free "lite" version with a paid "pro" version for upselling.
- PrestaShop takes a commission -- factor this into the price.

## Version Compatibility

### Supporting Multiple PrestaShop Versions

Define version compatibility in the constructor:

```php
$this->ps_versions_compliancy = ['min' => '1.7.6.0', 'max' => '8.99.99'];
```

### Version-Specific Code

Use version checks for features that differ between PrestaShop versions:

```php
if (version_compare(_PS_VERSION_, '8.0.0', '>=')) {
    // PrestaShop 8.x specific code (Symfony controllers, Twig)
} else {
    // PrestaShop 1.7.x compatible code (legacy controllers)
}
```

### Testing Matrix

Test the module on multiple PrestaShop versions before submission:

| PrestaShop Version | PHP Version | Status |
|-------------------|-------------|--------|
| 1.7.8.x | PHP 7.2, 7.4 | Supported |
| 8.0.x | PHP 7.4, 8.0 | Supported |
| 8.1.x | PHP 8.0, 8.1 | Supported |

Use Docker images for each version to automate testing:

```bash
# Test on PrestaShop 1.7.8
docker run -d prestashop/prestashop:1.7.8-apache

# Test on PrestaShop 8.1
docker run -d prestashop/prestashop:8.1-apache
```

### Upgrade Path

When releasing a new major version of the module:

- Maintain the previous major version with security patches for at least 6 months.
- Provide upgrade scripts in the `upgrade/` directory for automatic migration.
- Document breaking changes in the changelog.
- Notify existing customers through the Addons marketplace update system.

## Post-Publication

### Update Distribution

Module updates submitted to Addons are distributed automatically to merchants through the PrestaShop back office module manager. Merchants see an "Update available" notification and can apply the update with one click.

### Support Obligations

The Addons marketplace requires sellers to provide customer support. Respond to support requests within 48 hours (business days). PrestaShop monitors seller response times and may delist modules with poor support records.

### Analytics

The Addons seller dashboard provides:

- Download and sales statistics.
- Revenue reports with commission breakdown.
- Customer review and ratings.
- Support ticket metrics.

Monitor reviews and address negative feedback promptly. High ratings and positive reviews significantly impact module visibility in marketplace search results.
