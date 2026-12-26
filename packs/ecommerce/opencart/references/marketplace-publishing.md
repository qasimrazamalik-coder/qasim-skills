# OpenCart Marketplace Publishing

## Overview

The OpenCart Marketplace (marketplace.opencart.com) is the official distribution channel for commercial and free OpenCart extensions. Publishing on the marketplace provides visibility to OpenCart store owners, a standardized installation mechanism, and buyer protection through the marketplace review process. This reference covers the complete publishing workflow from packaging to ongoing maintenance.

## Extension Packaging

### .ocmod.zip Format

OpenCart extensions are distributed as `.ocmod.zip` files. The Extension Installer in the admin panel processes these packages, extracting files and applying OCMOD modifications automatically.

### Package Structure (OC3)

```
myextension.ocmod.zip
  install.xml              # OCMOD modifications (optional)
  upload/                  # Files to copy into the OpenCart installation
    admin/
      controller/
        extension/
          module/
            mymodule.php
      model/
        extension/
          module/
            mymodule.php
      view/
        template/
          extension/
            module/
              mymodule.twig
      language/
        en-gb/
          extension/
            module/
              mymodule.php
    catalog/
      controller/
        extension/
          module/
            mymodule.php
      model/
        extension/
          module/
            mymodule.php
      view/
        template/
          extension/
            module/
              mymodule.twig
      language/
        en-gb/
          extension/
            module/
              mymodule.php
    system/
      library/
        myextension/        # Custom library files (if needed)
```

### Package Structure (OC4)

```
myextension.ocmod.zip
  install.xml              # OCMOD modifications (optional)
  upload/
    extension/
      myextension/
        admin/
          controller/
            module/
              mymodule.php
          model/
            module/
              mymodule.php
          view/
            template/
              module/
                mymodule.twig
          language/
            en-gb/
              module/
                mymodule.php
        catalog/
          controller/
            module/
              mymodule.php
          model/
            module/
              mymodule.php
          view/
            template/
              module/
                mymodule.twig
          language/
            en-gb/
              module/
                mymodule.php
        install.json
```

### Packaging Rules

- The `upload/` directory structure must mirror the OpenCart installation directory exactly. The Extension Installer copies files preserving the directory structure.
- Place `install.xml` at the root of the ZIP (sibling to `upload/`), not inside `upload/`.
- Do not include files outside the `upload/` directory except `install.xml`.
- Do not include hidden files (`.DS_Store`, `.git/`, `.idea/`), OS metadata, or development files (`node_modules/`, test files, build scripts).
- Use UTF-8 encoding for all PHP, XML, and Twig files.
- Set consistent file permissions (644 for files, 755 for directories).

### SQL Installation Scripts

If the extension creates database tables, include the SQL in the `install()` method of the admin controller rather than as a separate SQL file. This ensures the table creation runs in the correct database with the correct table prefix (`DB_PREFIX`). Always use `IF NOT EXISTS` for `CREATE TABLE` statements and `IF EXISTS` for `DROP TABLE` in `uninstall()`.

## Marketplace Submission Process

### Account Setup

1. Create a developer account at marketplace.opencart.com.
2. Complete the developer profile with company/individual information, payment details (for receiving sales revenue), and contact information.
3. Agree to the marketplace developer terms of service.

### Submission Steps

1. **Create a new extension listing** -- Select the extension type (module, payment, shipping, theme, etc.) and the compatible OpenCart versions.
2. **Upload the .ocmod.zip file** -- The marketplace validates the package structure and scans for basic issues.
3. **Fill in the listing details**:
   - Extension name (clear, descriptive, not keyword-stuffed).
   - Short description (one-paragraph summary).
   - Full description (features, requirements, configuration instructions).
   - Screenshots (admin settings page, frontend display, key features).
   - Demo URL (optional but strongly recommended).
   - Change log (version history with bullet points per version).
4. **Set pricing** -- Free or paid (set the price in USD). The marketplace takes a commission on paid extensions.
5. **Submit for review** -- The marketplace team reviews the extension for quality, security, and compliance.

### Review Process

The OpenCart marketplace team evaluates submissions against several criteria:

- **Functionality**: The extension must work as described. Install, configure, and test on a clean OpenCart installation of the declared compatible version.
- **Code quality**: PHP code must follow reasonable coding standards. No obfuscated code. No calls to external servers without disclosure and justification.
- **Security**: No SQL injection vulnerabilities, XSS vectors, or insecure file operations. All user input must be validated and escaped.
- **Installation**: The `.ocmod.zip` must install cleanly via the Extension Installer without manual file copying or database imports.
- **Uninstallation**: The extension must clean up its database tables, events, and settings when uninstalled.
- **Compatibility**: The extension must work on the OpenCart versions declared in the listing. Do not claim compatibility with untested versions.
- **No core file modifications**: The extension must not require manual editing of core files. All modifications must use OCMOD or events.
- **Language files**: All user-facing strings must use language files, not hardcoded text.

### Review Timeline

Initial reviews typically take 1-5 business days. Rejections include feedback specifying what to fix. Resubmissions enter the queue again. Complex extensions or extensions with issues may require multiple review cycles.

### Common Rejection Reasons

- Missing `uninstall()` method or incomplete cleanup.
- Hardcoded English strings instead of language files.
- SQL queries without `$this->db->escape()` on user input.
- OCMOD search patterns that do not match the declared compatible version.
- Missing or insufficient documentation.
- Extension does not work on a clean installation (depends on undeclared third-party libraries or modifications).
- Files outside the `upload/` directory in the ZIP (except `install.xml`).
- Including development artifacts (`.git/`, `composer.lock`, `node_modules/`).

## Documentation Requirements

### Minimum Documentation

Every marketplace listing must include:

- **Installation instructions**: Step-by-step guide for installing via the Extension Installer. Mention clearing the modification cache if OCMOD is used.
- **Configuration guide**: Explain each setting on the admin settings page. Include screenshots.
- **Requirements**: PHP version, OpenCart version, required PHP extensions, and any third-party service accounts (payment gateway credentials, API keys).
- **Troubleshooting**: Common issues and solutions (modification cache not refreshed, permissions errors, conflicting extensions).

### Recommended Documentation

- **Usage examples**: How end users (store customers) interact with the extension.
- **FAQ**: Answers to common pre-sale and post-sale questions.
- **Change log**: Version history with dates and bullet-point descriptions of changes.
- **Compatibility notes**: Known conflicts with popular extensions or themes. Tested OpenCart version list.
- **API documentation**: If the extension provides API endpoints, document the request/response format.

### Documentation Format

Provide documentation as:

- The marketplace listing description (Markdown or HTML formatting supported).
- A PDF or HTML file included in the extension package for offline reference.
- An external documentation website (link from the marketplace listing).

## Version Compatibility

### Supporting Multiple OpenCart Versions

When an extension supports multiple major OpenCart versions (e.g., OC3 and OC4), choose one of these approaches:

**Separate packages**: Maintain separate codebases and marketplace listings for each major version. This is the cleanest approach but requires maintaining multiple codebases.

**Conditional code**: Use a single codebase with version detection:

```php
if (version_compare(VERSION, '4.0.0.0', '>=')) {
    // OC4 specific code
} else {
    // OC3 fallback
}
```

This approach increases complexity and testing burden. Prefer separate packages for major version differences (OC3 vs OC4) and conditional code only for minor version differences within the same major version.

### Version Numbering

Follow semantic versioning for extension releases:

- **Major** (1.0.0 -> 2.0.0): Breaking changes, major feature additions, OC version compatibility changes.
- **Minor** (1.0.0 -> 1.1.0): New features, non-breaking enhancements.
- **Patch** (1.0.0 -> 1.0.1): Bug fixes, security patches, minor improvements.

### Compatibility Testing Checklist

Before declaring compatibility with an OpenCart version:

- Install on a clean instance of that exact version.
- Test OCMOD modifications apply without errors (check the modification cache).
- Test the install/uninstall cycle (install, configure, use, uninstall, reinstall).
- Test with a popular theme other than the default to verify template compatibility.
- Test with common extensions enabled (popular payment gateways, SEO extensions) to verify no conflicts.
- Test on PHP versions supported by that OpenCart version.

## Pricing

### Free Extensions

Free extensions are useful for building reputation, driving traffic to paid extensions, and contributing to the OpenCart ecosystem. Free extensions undergo the same review process as paid ones.

### Paid Extensions

- Set prices in USD. The marketplace displays prices in the buyer's currency where possible.
- The OpenCart marketplace takes a commission percentage on each sale (refer to the current developer terms for the exact rate).
- Developers receive payouts on a regular schedule (monthly or upon reaching a threshold).
- Consider offering tiered pricing: single-domain license, multi-domain license, developer license.

### Support Expectations

Marketplace buyers expect:

- **Installation support**: Help with installation issues for a reasonable period after purchase.
- **Bug fixes**: Patch confirmed bugs in a timely manner.
- **Compatibility updates**: Update the extension when new OpenCart versions are released.
- **Response time**: Respond to support inquiries within 1-3 business days.

Clearly state the support policy in the marketplace listing (support period, what is included, how to contact).

## Post-Publication Maintenance

### Updating Extensions

1. Upload a new `.ocmod.zip` with the updated version number.
2. Update the marketplace listing description and change log.
3. Buyers who purchased the extension can download the update.
4. Major version updates with breaking changes may warrant a new listing rather than an update to the existing one.

### Monitoring Reviews and Ratings

- Respond to buyer reviews professionally, especially negative ones.
- Address reported issues promptly. Unresolved issues lead to negative reviews and reduced visibility.
- Use feedback to guide feature development and identify common configuration difficulties.

### Extension Analytics

The marketplace provides basic analytics: download counts, sales figures, and review ratings. Use these metrics to evaluate the extension's market fit and prioritize development effort across multiple extensions.

### Security Advisories

If a security vulnerability is discovered in a published extension:

1. Develop and test the fix immediately.
2. Publish the updated version.
3. Notify existing buyers about the security update through the marketplace messaging system.
4. Document the vulnerability and fix in the change log without providing exploit details.
