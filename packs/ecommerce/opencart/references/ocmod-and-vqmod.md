# OCMOD and VQMOD Modification Systems

## Overview

OpenCart's modification systems allow extensions to alter core files and third-party extension files without editing them directly. This non-destructive approach means changes survive core updates, can be toggled on/off, and multiple extensions can modify the same file independently. OCMOD is the current standard (OpenCart 2.x+). VQMOD is the legacy predecessor, still encountered in older extensions but no longer recommended for new development.

## OCMOD XML Format

OCMOD modifications are defined in XML files. The system reads these XML definitions, applies the specified search-and-replace operations to the target files, and writes the modified versions to the modification cache directory (`system/storage/modification/`).

### Basic Structure

```xml
<?xml version="1.0" encoding="utf-8"?>
<modification>
    <name>My Extension Modifications</name>
    <code>myextension</code>
    <version>1.0.0</version>
    <author>Developer Name</author>
    <link>https://example.com</link>

    <file path="catalog/controller/checkout/confirm.php">
        <operation>
            <search><![CDATA[
$this->load->model('checkout/order');
            ]]></search>
            <add position="after"><![CDATA[
$this->load->model('extension/myextension/checkout/myhandler');
$this->model_extension_myextension_checkout_myhandler->processOrder($order_id);
            ]]></add>
        </operation>
    </file>
</modification>
```

### Elements Reference

**`<modification>`** -- Root element. Contains metadata and file operations.

**`<name>`** -- Human-readable name displayed in the admin modification list.

**`<code>`** -- Unique identifier for the modification. Use the extension code. OpenCart uses this to manage (enable/disable/delete) the modification.

**`<version>`** -- Modification version for tracking updates.

**`<author>`** -- Developer or company name.

**`<link>`** -- URL to the extension or developer website.

**`<file path="...">`** -- Target file to modify. The path is relative to the OpenCart root. Supports wildcards: `path="catalog/view/theme/*/template/common/header.twig"` matches all themes.

**`<operation>`** -- A single modification operation within a file. A `<file>` can contain multiple `<operation>` elements.

**`<search>`** -- Text to find in the target file. Wrap in `<![CDATA[...]]>` to avoid XML escaping issues.

**`<add>`** -- Text to insert. The `position` attribute controls placement.

### Operation Types

#### Add After

Insert text after the matched search string:

```xml
<operation>
    <search><![CDATA[$data['products'] = [];]]></search>
    <add position="after"><![CDATA[
$data['custom_field'] = $this->config->get('module_mymodule_value');
    ]]></add>
</operation>
```

#### Add Before

Insert text before the matched search string:

```xml
<operation>
    <search><![CDATA[$this->response->setOutput]]></search>
    <add position="before"><![CDATA[
$data['extra_data'] = $this->getExtraData();
    ]]></add>
</operation>
```

#### Replace

Replace the matched search string entirely:

```xml
<operation>
    <search><![CDATA[
$results = $this->model_catalog_product->getProducts($filter_data);
    ]]></search>
    <add position="replace"><![CDATA[
$results = $this->model_catalog_product->getProducts($filter_data);
$results = $this->filterCustomProducts($results);
    ]]></add>
</operation>
```

### Search Attributes

**`index`** -- When the search pattern matches multiple locations, specify which occurrence to target. `index="0"` matches the first occurrence, `index="1"` the second, etc. Omit to match all occurrences (dangerous -- use only when intentional).

```xml
<search index="0"><![CDATA[echo $heading_title;]]></search>
```

**`regex`** -- Enable regular expression matching. Set `regex="true"` on the `<search>` element:

```xml
<search regex="true"><![CDATA[/\$data\['(\w+)'\]\s*=\s*\[\];/]]></search>
<add position="after"><![CDATA[
$data['custom_injected'] = true;
]]></add>
```

Use regex sparingly. Literal string matching is more readable and less fragile.

**`trim`** -- Controls whitespace handling. Set `trim="true"` (default) to ignore leading/trailing whitespace differences. Set `trim="false"` for exact whitespace matching.

### Operation Error Handling

**`error`** attribute on `<operation>`:

- `error="abort"` -- Stop processing all operations in this file if the search pattern is not found. This is the default.
- `error="skip"` -- Skip this operation silently if the search pattern is not found. Use for optional modifications that may not apply to all OpenCart versions.
- `error="log"` -- Log a warning but continue processing.

```xml
<operation error="skip">
    <search><![CDATA[// This line may not exist in all versions]]></search>
    <add position="after"><![CDATA[// Optional enhancement]]></add>
</operation>
```

### Multiple File Targets

An OCMOD file can modify multiple files:

```xml
<modification>
    <name>My Extension</name>
    <code>myextension</code>
    <version>1.0.0</version>
    <author>Developer</author>
    <link>https://example.com</link>

    <file path="catalog/controller/checkout/confirm.php">
        <operation>
            <!-- ... -->
        </operation>
    </file>

    <file path="catalog/model/checkout/order.php">
        <operation>
            <!-- ... -->
        </operation>
    </file>

    <file path="catalog/view/template/checkout/checkout.twig">
        <operation>
            <!-- ... -->
        </operation>
    </file>

    <file path="admin/controller/sale/order.php">
        <operation>
            <!-- ... -->
        </operation>
    </file>
</modification>
```

### Wildcard File Paths

Target multiple files with glob-style wildcards:

```xml
<!-- Modify header template across all themes -->
<file path="catalog/view/theme/*/template/common/header.twig">
    <operation>
        <search><![CDATA[</head>]]></search>
        <add position="before"><![CDATA[
<link rel="stylesheet" href="catalog/view/javascript/myextension/style.css">
        ]]></add>
    </operation>
</file>
```

## install.xml

The `install.xml` file is the standard name for the OCMOD XML file included in `.ocmod.zip` extension packages. When the Extension Installer processes the ZIP file:

1. Extract extension files to their corresponding directories.
2. Find `install.xml` in the ZIP root.
3. Register the OCMOD modification in the database.
4. Apply the modification to generate cached files.

### install.xml Placement

Place `install.xml` at the root of the `.ocmod.zip` file, alongside the `upload/` directory:

```
myextension.ocmod.zip
  install.xml
  upload/
    admin/
      controller/
        extension/
          module/
            mymodule.php
      ...
    catalog/
      ...
```

## Modification Cache

### How the Cache Works

When modifications are refreshed (admin > Extensions > Modifications > Refresh):

1. OpenCart clears the `system/storage/modification/` directory.
2. Reads all enabled OCMOD records from the database.
3. For each target file, reads the original, applies all matching operations in order, and writes the result to the modification cache.
4. The framework's autoloader prioritizes files in the modification cache over originals.

### Cache Directory Structure

The modification cache mirrors the OpenCart directory structure:

```
system/storage/modification/
  catalog/
    controller/
      checkout/
        confirm.php       # Modified version
    view/
      template/
        checkout/
          checkout.twig   # Modified version
  admin/
    controller/
      sale/
        order.php         # Modified version
```

### When to Refresh

Refresh the modification cache after:

- Installing a new extension with OCMOD modifications.
- Enabling or disabling a modification.
- Updating an OCMOD XML file during development.
- Upgrading the OpenCart core (core file changes may affect search patterns).

### Debugging Modifications

- Check `system/storage/modification/` to see the actual modified files. Compare with the originals to verify operations applied correctly.
- If a search pattern fails to match, the operation is skipped or aborted depending on the `error` attribute.
- Check the OpenCart error log for OCMOD error messages.
- Temporarily disable the modification to isolate whether a bug is caused by the OCMOD changes or the extension code.

## VQMOD (Legacy)

VQMOD (Virtual Quick Mod) was the original file modification system for OpenCart, predating OCMOD. It served the same purpose -- modifying core files without direct edits -- but used a separate PHP library rather than being integrated into OpenCart core.

### VQMOD XML Format

```xml
<modification>
    <id>My VQMOD Extension</id>
    <version>1.0.0</version>
    <vqmver>2.6.1</vqmver>
    <author>Developer</author>

    <file name="catalog/controller/checkout/confirm.php">
        <operation info="Add custom processing">
            <search position="after"><![CDATA[
$this->load->model('checkout/order');
            ]]></search>
            <add><![CDATA[
$this->load->model('extension/mymodule');
            ]]></add>
        </operation>
    </file>
</modification>
```

### Key Differences from OCMOD

- VQMOD uses `<file name="...">` instead of `<file path="...">`.
- VQMOD's `<search>` element has the `position` attribute (before, after, replace, top, bottom). OCMOD puts `position` on the `<add>` element.
- VQMOD uses `<id>` instead of `<code>`.
- VQMOD generates cached files in `vqmod/vqcache/` using a different naming convention.
- VQMOD requires a separate installation (the VQMOD library). OCMOD is built into OpenCart core.

### Migrating VQMOD to OCMOD

To convert a VQMOD file to OCMOD:

1. Change `<id>` to `<code>`.
2. Change `<file name="...">` to `<file path="...">`.
3. Move the `position` attribute from `<search>` to `<add>`.
4. Remove `<vqmver>`.
5. Adjust search patterns if the target OpenCart version has different core code.
6. Test by refreshing modifications and verifying the cached output.

### When VQMOD Still Appears

Some legacy extensions and older OpenCart installations (2.x and earlier) still use VQMOD. When maintaining such extensions:

- Keep VQMOD for compatibility with the target OpenCart version.
- When the extension is updated for OC3+, migrate to OCMOD.
- Never mix VQMOD and OCMOD modifications for the same file -- results are unpredictable.

## Best Practices for Non-Destructive Extensions

### Write Narrow Search Patterns

Bad (too broad, matches many places):

```xml
<search><![CDATA[$data = [];]]></search>
```

Good (unique context):

```xml
<search><![CDATA[
// Products
$data['products'] = [];
]]></search>
```

Include enough surrounding code to uniquely identify the target location. Use `index="0"` as a fallback if the pattern still matches multiple locations.

### Use `error="skip"` for Version-Tolerant Modifications

If the extension supports multiple OpenCart versions and certain code blocks exist in some versions but not others, use `error="skip"` to prevent installation failures:

```xml
<operation error="skip">
    <search><![CDATA[// OC 3.0.3.8 specific code]]></search>
    <add position="after"><![CDATA[// Enhancement for 3.0.3.8]]></add>
</operation>

<operation error="skip">
    <search><![CDATA[// OC 3.0.3.9 equivalent code]]></search>
    <add position="after"><![CDATA[// Enhancement for 3.0.3.9]]></add>
</operation>
```

### Prefer Events Over OCMOD When Possible

For OpenCart 3.x+, check whether the desired modification can be achieved through the event system before writing OCMOD XML. Events are more robust across version updates, compose better with other extensions, and are easier to debug. Use OCMOD only when no suitable event trigger exists for the required modification point.

### Test Against the Exact Target Version

Search patterns that work on OpenCart 3.0.3.7 may break on 3.0.3.8 due to minor code changes. Always test OCMOD against every OpenCart version listed in the extension's compatibility range.

### Document OCMOD Operations

Add comments or `info` attributes to explain what each operation does and why:

```xml
<operation error="abort">
    <!-- Inject custom fee calculation after subtotal -->
    <search><![CDATA[$order_data['total'] = $total;]]></search>
    <add position="before"><![CDATA[
$total += $this->getMyCustomFee($order_data);
    ]]></add>
</operation>
```

### Avoid Modifying Third-Party Extension Files

OCMOD can target any file, including files from other extensions. Avoid this practice because the search patterns depend on the other extension's specific code, which can change in any update. Coordinate with the other extension developer or use events to intercept behavior instead.

### Handle Modification Conflicts

When two OCMOD modifications target the same code block, the second modification's search pattern must match the output of the first. Since operation order depends on modification sort order in the database, this creates a fragile dependency. Minimize the risk by keeping search patterns minimal and adding code only at clearly distinct injection points.

### Preserve Whitespace and Formatting

OCMOD is sensitive to whitespace in search patterns. If the core file uses tabs and the search pattern uses spaces (or vice versa), the match will fail. Copy the target code directly from the source file rather than typing it manually. Set `trim="true"` (the default) to tolerate leading and trailing whitespace differences, but be aware that internal whitespace must still match.

### Modifying Twig Templates

When targeting Twig templates with OCMOD, search for Twig syntax elements:

```xml
<file path="catalog/view/template/product/product.twig">
    <operation>
        <search><![CDATA[{{ footer }}]]></search>
        <add position="before"><![CDATA[
<div class="custom-section">
    {% if show_custom_widget %}
        {% include 'extension/myextension/module/widget.twig' %}
    {% endif %}
</div>
        ]]></add>
    </operation>
</file>
```

Twig template modifications are common for injecting UI elements into existing pages. Search for well-known template landmarks (`{{ header }}`, `{{ footer }}`, `{{ content_top }}`, `{{ content_bottom }}`, closing `</div>` tags with unique context) to anchor the insertion points.

### OCMOD for Admin Forms

A frequent use case is adding custom fields to admin forms (product edit, order view, customer edit). The pattern involves three OCMOD operations:

1. **Admin controller**: Add data loading logic after the existing field population code.
2. **Admin view**: Add the form field HTML to the template at the appropriate location.
3. **Admin model**: Add save/retrieve logic for the custom field data.

Combine these operations in a single `install.xml` that targets all three files. Verify the operation order does not create dependencies between the three file modifications.

### Testing OCMOD During Development

During development, avoid repackaging the `.ocmod.zip` for every change. Instead:

1. Edit the OCMOD record directly in the database (`oc_modification` table, `xml` column) or upload the updated XML through the admin Modifications page.
2. Click Refresh in admin > Extensions > Modifications.
3. Inspect the generated file in `system/storage/modification/` to verify the result.
4. Test the affected functionality in the browser.
5. Repeat until the operations produce the desired result, then package the final XML into the `.ocmod.zip`.
