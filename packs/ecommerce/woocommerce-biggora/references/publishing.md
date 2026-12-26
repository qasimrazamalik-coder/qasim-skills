# WooCommerce Plugin Publishing

## WordPress.org Plugin Directory Submission

The WordPress.org plugin directory is the primary free distribution channel for WooCommerce plugins. Submission requires adherence to WordPress coding standards, GPL-compatible licensing, and a review process.

### Submission Process

1. **Create a WordPress.org account** at https://wordpress.org/plugins/developers/add/
2. **Submit the plugin ZIP file** via the plugin submission form.
3. **Wait for review** (typically 1--10 business days). The review team checks for security issues, GPL compliance, and guideline violations.
4. **Receive SVN access** after approval. The plugin is assigned a slug and an SVN repository.
5. **Deploy via SVN** to make the plugin available in the directory.

### Pre-Submission Checklist

- [ ] Plugin slug is unique and descriptive (check existing plugins).
- [ ] No trademark violations in plugin name (avoid "WooCommerce" as the first word; use it descriptively, e.g., "My Plugin for WooCommerce").
- [ ] `readme.txt` is complete and valid.
- [ ] All code is GPL-2.0-or-later compatible.
- [ ] No external service calls without disclosure.
- [ ] No tracking or analytics without user consent.
- [ ] No "powered by" links injected into the frontend.
- [ ] No obfuscated code (base64_decode, eval, encoded strings).
- [ ] All user input is sanitized and escaped.
- [ ] All database queries use `$wpdb->prepare()`.
- [ ] Nonces are verified on all form submissions.
- [ ] Capability checks on all admin operations.
- [ ] No direct file system writes outside of uploads directory.
- [ ] Text domain matches plugin slug.
- [ ] All strings are translatable via `__()`, `_e()`, `esc_html__()`, etc.
- [ ] Assets (CSS, JS) are enqueued properly, not injected via `echo`.

## readme.txt Format

WordPress.org uses a custom Markdown-like format in `readme.txt`. This file generates the plugin page on wordpress.org.

```
=== My WooCommerce Plugin ===
Contributors: developername
Tags: woocommerce, payment, shipping, ecommerce
Requires at least: 6.0
Tested up to: 6.7
Requires PHP: 7.4
Stable tag: 1.0.0
License: GPL-2.0-or-later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Short description of the plugin (150 characters max). This appears in search results.

== Description ==

A longer description of the plugin. This is the main content on the plugin page.

**Key Features:**

* Feature one with description
* Feature two with description
* Feature three with description

**Requirements:**

* WordPress 6.0 or later
* WooCommerce 8.0 or later
* PHP 7.4 or later

**Third-Party Services:**

This plugin connects to [My Payment Service](https://example.com) to process payments. By using this plugin, you agree to their [Terms of Service](https://example.com/terms) and [Privacy Policy](https://example.com/privacy).

== Installation ==

1. Upload the plugin files to the `/wp-content/plugins/my-woo-plugin` directory, or install the plugin through the WordPress plugins screen.
2. Activate the plugin through the 'Plugins' screen in WordPress.
3. Navigate to WooCommerce > Settings > My Plugin to configure the plugin.
4. Enter your API credentials and configure the desired settings.

== Frequently Asked Questions ==

= Does this plugin require WooCommerce? =

Yes, WooCommerce 8.0 or later must be installed and activated.

= Is this plugin compatible with HPOS? =

Yes, this plugin fully supports WooCommerce High-Performance Order Storage.

= Does this plugin work with the block checkout? =

Yes, this plugin supports both the classic shortcode checkout and the block-based checkout.

== Screenshots ==

1. Plugin settings page in WooCommerce admin.
2. Payment form on the checkout page.
3. Order details with plugin data in the admin.

== Changelog ==

= 1.0.0 - 2025-01-15 =
* Initial release
* Payment gateway integration
* Admin settings page
* HPOS compatibility

= 0.9.0 - 2024-12-01 =
* Beta release for testing

== Upgrade Notice ==

= 1.0.0 =
Initial stable release. Install to enable payment processing via My Payment Service.
```

### readme.txt Validation

Validate the readme file before submission:

- **WordPress readme validator**: https://wordpress.org/plugins/developers/readme-validator/
- Verify that `Stable tag` matches the plugin header version.
- Verify `Tested up to` reflects the current WordPress version.
- Tags should be relevant and limited to 5.
- Contributors must match wordpress.org usernames.

### Key readme.txt Rules

| Field | Rule |
|-------|------|
| `Stable tag` | Must match the `Version` header in the main plugin file. Do not use `trunk`. |
| `Tested up to` | The latest WordPress version confirmed compatible. Update with each WP release. |
| `Requires at least` | Minimum WordPress version. Must match the plugin header. |
| `Requires PHP` | Minimum PHP version. Must match the plugin header. |
| `Tags` | Maximum 5 tags. Use existing popular tags when possible. |
| `Contributors` | Comma-separated wordpress.org usernames. |
| `License` | Must be GPL-2.0-or-later or compatible. |

## SVN Repository Workflow

After approval, WordPress.org provides an SVN repository at `https://plugins.svn.wordpress.org/my-woo-plugin/`.

### Repository Structure

```
my-woo-plugin/
├── trunk/          # Development version (maps to "Development Version" on wordpress.org)
├── branches/       # Feature branches (optional, rarely used)
├── tags/
│   ├── 1.0.0/     # Release 1.0.0
│   ├── 1.0.1/     # Release 1.0.1
│   └── 1.1.0/     # Release 1.1.0
└── assets/         # Plugin page assets (screenshots, banners, icons)
```

### Deploying a New Version

```bash
# Checkout the SVN repository
svn checkout https://plugins.svn.wordpress.org/my-woo-plugin/ my-woo-plugin-svn

cd my-woo-plugin-svn

# Update trunk with the latest code
# (Remove old files, copy new files)
rm -rf trunk/*
cp -r /path/to/my-woo-plugin/* trunk/

# Remove build artifacts that should not be distributed
rm -rf trunk/node_modules trunk/.git trunk/tests trunk/.github
rm -f trunk/.gitignore trunk/.editorconfig trunk/phpunit.xml trunk/composer.lock

# Add new files to SVN
svn add --force trunk/

# Remove deleted files from SVN
svn status trunk/ | grep '^!' | awk '{print $2}' | xargs -I {} svn rm {}

# Create a tag for the release
svn cp trunk tags/1.0.0

# Commit (this triggers the WordPress.org build)
svn commit -m "Release version 1.0.0"
```

### Automated Deployment via GitHub Actions

Automate SVN deployment from GitHub releases:

```yaml
# .github/workflows/deploy.yml
name: Deploy to WordPress.org

on:
  release:
    types: [published]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Install Composer dependencies
        run: composer install --no-dev --optimize-autoloader

      - name: Build assets
        run: |
          npm ci
          npm run build

      - name: WordPress Plugin Deploy
        uses: 10up/action-wordpress-plugin-deploy@stable
        env:
          SVN_USERNAME: ${{ secrets.SVN_USERNAME }}
          SVN_PASSWORD: ${{ secrets.SVN_PASSWORD }}
          SLUG: my-woo-plugin
          VERSION: ${{ github.event.release.tag_name }}
```

## Screenshot and Banner Requirements

### Screenshots

- Place screenshot files in the `assets/` directory of the SVN repository (not in `trunk/`).
- Name files `screenshot-1.png`, `screenshot-2.png`, etc.
- Match numbering to `== Screenshots ==` section in readme.txt.
- Recommended dimensions: 1544x500 pixels or similar aspect ratio.
- Use PNG or JPEG format.

### Plugin Banner

- **Regular**: `banner-772x250.png` (or `.jpg`)
- **Retina**: `banner-1544x500.png` (or `.jpg`)
- Place in the `assets/` directory of the SVN repository.

### Plugin Icon

- **Regular**: `icon-128x128.png` (or `.jpg`)
- **Retina**: `icon-256x256.png` (or `.jpg`)
- SVG is also supported: `icon.svg`
- Place in the `assets/` directory.

### Uploading Assets

```bash
cd my-woo-plugin-svn

# Add assets
cp /path/to/banner-772x250.png assets/
cp /path/to/banner-1544x500.png assets/
cp /path/to/icon-128x128.png assets/
cp /path/to/icon-256x256.png assets/
cp /path/to/screenshot-1.png assets/
cp /path/to/screenshot-2.png assets/

svn add assets/*
svn commit -m "Add plugin assets"
```

## Plugin Review Guidelines and Common Rejections

### Most Common Rejection Reasons

1. **Sanitization and escaping failures**
   - All user input must be sanitized: `sanitize_text_field()`, `absint()`, `wp_kses_post()`.
   - All output must be escaped: `esc_html()`, `esc_attr()`, `esc_url()`, `wp_kses_post()`.
   - Database queries must use `$wpdb->prepare()`.

2. **Including external libraries with known vulnerabilities**
   - Do not bundle outdated jQuery, Bootstrap, or other libraries.
   - Use WordPress-bundled versions when available.

3. **Calling external services without disclosure**
   - Any HTTP request to an external domain must be disclosed in the readme.txt Description section.
   - Include links to the service's terms and privacy policy.

4. **Trademark issues**
   - Do not use "WordPress" or "WooCommerce" as the first word of the plugin name.
   - "For WooCommerce" or "with WooCommerce" is acceptable.

5. **Generic plugin slugs**
   - Plugin slugs must be descriptive and unique.
   - Avoid generic names like "payment-gateway" or "shipping-plugin".

6. **Including unnecessary features**
   - Plugins should do one thing well.
   - Avoid bundling unrelated features to inflate the plugin.

7. **Missing nonce verification**
   - All admin form submissions must include and verify nonces.
   - AJAX handlers must use `check_ajax_referer()`.

8. **Direct database queries instead of WordPress APIs**
   - Use `get_option()` / `update_option()` instead of direct `$wpdb` queries for options.
   - Use `WP_Query` or `wc_get_orders()` instead of direct SQL.

9. **Undisclosed affiliate links or advertising**
   - No injected links or advertisements without user consent.

10. **Bundling premium/freemium code paths that expose but disable features**
    - Free plugins must not show disabled "premium" features that are purely promotional.

## WooCommerce.com Marketplace Submission

The WooCommerce.com marketplace is the official marketplace for premium WooCommerce extensions. Submission requires a more rigorous review.

### Requirements for WooCommerce.com

- Plugin must follow all WordPress coding standards.
- Full HPOS compatibility is mandatory.
- Block checkout compatibility is strongly recommended.
- The plugin must use WooCommerce APIs and hooks, not direct database queries.
- Quality documentation must be provided.
- A support plan must be in place.
- Revenue sharing applies (typically 40% to the developer, 60% to WooCommerce.com, though terms vary).

### Submission Steps

1. Apply via the WooCommerce.com developer portal.
2. Provide a detailed description, documentation, and demo site access.
3. The WooCommerce team reviews code quality, security, UX, and compatibility.
4. If approved, sign the marketplace agreement.
5. Provide ongoing support and updates.

### Independent Distribution

Many WooCommerce plugin developers distribute independently through their own websites using:

- **EDD (Easy Digital Downloads)** -- For selling digital products from a WordPress site.
- **WooCommerce itself** -- Use WooCommerce to sell WooCommerce plugins (with the Software Add-on or custom licensing).
- **Freemius** -- SDK for WordPress plugin monetization with licensing, analytics, and deployment.
- **Gumroad or LemonSqueezy** -- Simple digital product sales platforms.

## Auto-Updates and Version Management

### WordPress Auto-Updates

WordPress 5.5+ supports plugin auto-updates. Users can enable auto-updates per plugin in the Plugins screen. Ensure each release is backward-compatible to avoid breaking stores on auto-update.

### Update URI Header

For plugins not hosted on wordpress.org, use the `Update URI` header to prevent false update notifications:

```php
/**
 * Plugin Name: My Premium WooCommerce Plugin
 * Update URI: https://example.com/my-plugin/
 */
```

### Custom Update Server

For self-hosted premium plugins, implement a custom update server:

```php
add_filter('pre_set_site_transient_update_plugins', function ($transient) {
    if (empty($transient->checked)) {
        return $transient;
    }

    $plugin_slug = 'my-woo-plugin/my-woo-plugin.php';
    $current_version = $transient->checked[$plugin_slug] ?? '';

    // Check the update server
    $response = wp_remote_get('https://updates.example.com/api/v1/check', [
        'body' => [
            'slug'    => 'my-woo-plugin',
            'version' => $current_version,
            'license' => get_option('my_plugin_license_key'),
        ],
    ]);

    if (is_wp_error($response)) {
        return $transient;
    }

    $update_data = json_decode(wp_remote_retrieve_body($response), true);

    if (isset($update_data['new_version']) && version_compare($update_data['new_version'], $current_version, '>')) {
        $transient->response[$plugin_slug] = (object) [
            'slug'        => 'my-woo-plugin',
            'plugin'      => $plugin_slug,
            'new_version' => $update_data['new_version'],
            'url'         => $update_data['homepage'],
            'package'     => $update_data['download_url'],
            'tested'      => $update_data['tested_up_to'],
            'requires'    => $update_data['requires'],
        ];
    }

    return $transient;
});
```

### Semantic Versioning

Follow semantic versioning (MAJOR.MINOR.PATCH):

- **MAJOR** (1.0.0 -> 2.0.0) -- Breaking changes. Major API changes, database schema changes that are not backward-compatible.
- **MINOR** (1.0.0 -> 1.1.0) -- New features. Backward-compatible additions.
- **PATCH** (1.0.0 -> 1.0.1) -- Bug fixes. Backward-compatible fixes only.

### Version Checklist Before Release

- [ ] Update `Version` in the main plugin file header.
- [ ] Update `Stable tag` in `readme.txt`.
- [ ] Update `WC tested up to` if a new WooCommerce version has been released.
- [ ] Update `Tested up to` if a new WordPress version has been released.
- [ ] Update changelog in `readme.txt`.
- [ ] Run the full test suite.
- [ ] Test on the minimum supported PHP, WordPress, and WooCommerce versions.
- [ ] Test HPOS compatibility.
- [ ] Test with the block-based checkout.
- [ ] Generate fresh .pot file: `wp i18n make-pot . languages/my-woo-plugin.pot`.
- [ ] Run `composer install --no-dev` for production.
- [ ] Remove development files from the distribution package.
