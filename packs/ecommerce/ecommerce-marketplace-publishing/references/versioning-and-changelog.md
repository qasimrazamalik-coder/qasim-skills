# Versioning and Changelog Best Practices

## Semantic Versioning (SemVer) for Plugins

### Core Rules

Semantic Versioning (semver.org) provides a clear contract between the plugin developer and its users about what each version change means.

**Version format: `MAJOR.MINOR.PATCH`**

**MAJOR version (breaking changes):**
- Removing a public API method, hook, filter, or event.
- Changing the signature of a public API method (parameter types, return type, parameter order).
- Changing database schema in a way that is not backward-compatible.
- Dropping support for a platform version (e.g., dropping WooCommerce 7.x support).
- Dropping support for a PHP/Node.js version.
- Changing configuration format or storage location without automatic migration.
- Changing default behavior that existing users depend on without a configuration option.

**MINOR version (new features, backward-compatible):**
- Adding a new public API method, hook, filter, or event.
- Adding a new configuration option with a sensible default.
- Adding a new admin page or settings section.
- Adding support for a new payment gateway, shipping carrier, or third-party service.
- Adding a new database table or column (additive schema changes).
- Deprecating (but not removing) existing functionality.

**PATCH version (bug fixes, backward-compatible):**
- Fixing a bug without changing the API.
- Security patches.
- Performance improvements without behavior changes.
- Translation updates.
- Documentation corrections.
- Dependency updates that do not change the plugin's API.

### Version Number Management

**Initial development (0.x.y):**
- Versions below 1.0.0 are considered unstable. Any change can be breaking.
- Use 0.1.0 for the first development release.
- Increment the minor version for feature additions, patch for fixes.
- Release 1.0.0 when the plugin is production-ready and the public API is stable.

**Pre-release versions:**
- `2.0.0-alpha.1` -- Internal testing, API not finalized. May change without notice.
- `2.0.0-beta.1` -- Feature-complete, external testing. API should be stable but may have bugs.
- `2.0.0-rc.1` -- Release candidate. Identical to the expected release unless critical bugs are found.
- Pre-release versions have lower precedence than the release version: `2.0.0-alpha.1 < 2.0.0-beta.1 < 2.0.0-rc.1 < 2.0.0`.

**Build metadata:**
- Append build metadata with `+`: `1.2.3+build.456`, `1.2.3+20260425`.
- Build metadata is ignored for version precedence. `1.2.3+build.1` and `1.2.3+build.2` have the same precedence.
- Useful for tracking build numbers, commit hashes, or build dates.

### Platform-Specific Version Constraints

**WordPress/WooCommerce:**
- WordPress uses its own versioning that does not strictly follow SemVer. Plugin versions should follow SemVer regardless.
- The `readme.txt` requires `Stable tag` to match the latest release version.
- WordPress compares versions using PHP's `version_compare()` function, which handles SemVer correctly.

**Shopify:**
- Shopify apps are web applications; versioning is managed by the developer.
- The Shopify App Store displays the version from the app listing, not from the code.
- API versioning is separate from app versioning -- track Shopify API version compatibility in documentation.

**Magento:**
- Magento uses `composer.json` for version management. The version in `composer.json` must match the version in `etc/module.xml`.
- Magento uses Composer version constraints (e.g., `^2.0`, `~2.1.0`). Follow SemVer to ensure constraint compatibility.
- The Marketplace displays the version from `composer.json`.

**PrestaShop:**
- Module version is defined in the main module class property `$this->version`.
- PrestaShop's upgrade mechanism reads the version to determine which upgrade scripts to run.
- Name upgrade scripts with the version: `upgrade-1.1.0.php`, `upgrade-2.0.0.php`.

## Changelog Format

### Keep a Changelog (keepachangelog.com)

The Keep a Changelog format is the industry standard for human-readable changelogs.

**File location:** `CHANGELOG.md` in the project root.

**Structure:**

```markdown
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Feature in development (not yet released).

## [1.2.0] - 2026-04-25

### Added
- Multi-currency support for EUR, GBP, and JPY.
- Admin dashboard widget showing daily order summary.

### Changed
- Improved error messages during checkout validation.
- Updated payment gateway SDK from v12 to v15.

### Deprecated
- Legacy REST API v1 endpoints. Use v2 endpoints. Removal planned for 3.0.0.

### Fixed
- Rounding error in cart total calculation with tax-inclusive pricing.
- Shipping rate cache not invalidating when customer changes address.

### Security
- Patched stored XSS vulnerability in admin order notes.

## [1.1.1] - 2026-03-10

### Fixed
- Coupon validation failing for percentage-based discounts over 50%.
- Order confirmation email not sending for guest checkouts.

## [1.1.0] - 2026-02-15

### Added
- Support for subscription products with recurring billing.
- Bulk action to export orders as CSV.

### Changed
- Minimum PHP version raised from 7.4 to 8.0.

## [1.0.0] - 2026-01-01

### Added
- Initial release with payment processing, shipping integration, and order management.
```

**Change categories:**
- **Added** -- New features.
- **Changed** -- Changes to existing functionality.
- **Deprecated** -- Features that will be removed in a future version.
- **Removed** -- Features removed in this version.
- **Fixed** -- Bug fixes.
- **Security** -- Vulnerability patches.

**Writing guidelines:**
- Write entries in imperative mood ("Add multi-currency support" not "Added multi-currency support" or "Adds multi-currency support"). Note: the Keep a Changelog examples use past tense, but imperative mood is also widely accepted. Choose one style and maintain consistency.
- Each entry should be one line. Add a link to an issue or PR for details.
- Group related changes under the same category.
- Order categories by importance: Security, then Removed, then Deprecated, then others.
- The `[Unreleased]` section collects changes since the last release. Move entries to a versioned section when releasing.

### Automated Changelog Generation

Consider tools that generate changelog entries from commit messages or PR titles:

- **Conventional Commits** -- Structure commit messages as `feat:`, `fix:`, `chore:`, etc. Tools like `standard-version` or `release-please` generate changelogs from these.
- **GitHub Release Notes** -- GitHub auto-generates release notes from merged PR titles.
- **Manual curation** -- Auto-generated changelogs often lack context. Curate and edit before publishing.

## Migration Guides

### When to Write a Migration Guide

Write a migration guide for every MAJOR version release that includes breaking changes. Consider a migration guide for MINOR versions that introduce significant new features replacing old patterns.

### Migration Guide Structure

```markdown
# Migration Guide: v1.x to v2.0

## Overview
Summary of why this major version was released and the key changes.

## Breaking Changes

### 1. Changed settings storage format
**Before (v1.x):** Settings stored in `wp_options` as serialized PHP array.
**After (v2.0):** Settings stored in `wp_options` as JSON.
**Migration:** Automatic migration runs on first activation of v2.0. No manual action required.
**Rollback:** Downgrading to v1.x after migration requires restoring the database from backup.

### 2. Removed `legacy_checkout_hook` filter
**Before (v1.x):** Custom checkout fields registered via `legacy_checkout_hook`.
**After (v2.0):** Use `modern_checkout_fields` filter instead.
**Migration:** Search code for `legacy_checkout_hook` and replace with `modern_checkout_fields`. 
The callback signature has changed:
  - v1.x: `function($fields)` returns modified fields array.
  - v2.0: `function($fields, $context)` returns modified fields array.
    The `$context` parameter provides order and customer data.

## Deprecated Features
Features deprecated in v1.x and removed in v2.0. 
Listed with the version they were deprecated and the replacement.

## New Requirements
- PHP 8.0+ (was PHP 7.4+).
- WooCommerce 8.0+ (was WooCommerce 7.0+).

## Step-by-Step Upgrade Process
1. Back up the database and plugin files.
2. Deactivate the v1.x plugin.
3. Upload v2.0 files.
4. Activate v2.0 -- automatic migration runs.
5. Verify settings in the admin panel.
6. Test checkout flow on a staging site.
7. Deploy to production.
```

## Deprecation Policy

### Deprecation Timeline

1. **Announce deprecation** in a MINOR release. Add `@deprecated` annotations to code and document in the changelog under "Deprecated."
2. **Emit deprecation warnings** at runtime when deprecated features are used. Log warnings with the replacement path.
3. **Maintain deprecated features** for at least one MINOR release cycle (recommended: two MINOR releases or 6 months, whichever is longer).
4. **Remove deprecated features** in the next MAJOR release. Document in the changelog under "Removed" and in the migration guide.

### Communicating Deprecation

- Add `@deprecated Since X.Y.0. Use [replacement] instead.` to PHPDoc/JSDoc.
- Emit a runtime deprecation notice (PHP: `trigger_error('...', E_USER_DEPRECATED)`, JavaScript: `console.warn('...')`).
- Document in the changelog: "Deprecated: `old_function()`. Use `new_function()` instead. Will be removed in X.0.0."
- Send a notification or blog post for significant deprecations that affect many users.

### Supporting Multiple Versions

When maintaining multiple major versions simultaneously:

- **Current major (e.g., v3.x):** Receives new features, bug fixes, and security patches.
- **Previous major (e.g., v2.x):** Receives bug fixes and security patches only. No new features.
- **Older majors (e.g., v1.x):** Receives critical security patches only, or is end-of-life.
- Communicate the support timeline clearly in documentation and the marketplace listing.
