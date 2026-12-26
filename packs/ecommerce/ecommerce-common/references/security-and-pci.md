# Security and PCI-DSS for E-Commerce Plugins

## PCI-DSS Requirements for Plugin Developers

The Payment Card Industry Data Security Standard (PCI-DSS) applies to any system that stores, processes, or transmits cardholder data. E-commerce plugin developers must understand their role in the compliance chain and design plugins that minimize PCI scope.

### Understanding PCI Scope

**Cardholder Data Elements:**

| Data Element | Storage Permitted | Protection Required |
|---|---|---|
| Primary Account Number (PAN) | Yes (encrypted) | Yes -- render unreadable |
| Cardholder Name | Yes | Yes |
| Expiration Date | Yes | Yes |
| Service Code | Yes | Yes |
| Full Track Data | **Never** | N/A |
| CAV2/CVC2/CVV2 | **Never** | N/A |
| PIN / PIN Block | **Never** | N/A |

**Key rule for plugin developers:** Never store CVV, full track data, or PIN data under any circumstances. Not in logs, not in databases, not in temporary files.

### SAQ-A: The Recommended Approach

SAQ-A (Self-Assessment Questionnaire A) applies when all payment processing is fully outsourced to a PCI-compliant third party. This is the easiest compliance path.

**Requirements for SAQ-A eligibility:**

- All cardholder data functions are performed by a PCI DSS-validated third-party service provider.
- The merchant (plugin) does not electronically store, process, or transmit any cardholder data on their systems.
- The merchant confirms that all access to the third-party payment page is via a secure (HTTPS) connection.
- Payment pages are delivered via iframes or redirects from the payment processor.

**Plugin implementation for SAQ-A:**

- Use hosted payment fields (Stripe Elements, Braintree Drop-in UI, PayPal buttons, Adyen Web Components).
- The card form fields render inside an iframe controlled by the payment processor.
- The plugin JavaScript never touches card data -- the iframe submits directly to the processor and returns a token.
- The plugin server only handles the non-sensitive token.

### SAQ-A-EP: Partial Outsourcing

SAQ-A-EP applies when the payment page is on the merchant's website but card data is submitted directly to the processor via JavaScript (not via iframe).

**Additional requirements beyond SAQ-A:**

- Quarterly external vulnerability scans by an Approved Scanning Vendor (ASV).
- Web application firewall or regular application security assessments.
- Content Security Policy headers to prevent script injection.
- Subresource Integrity (SRI) attributes on third-party scripts.

**Risk:** A compromised merchant page (XSS, Magecart attack) can intercept card data before the JavaScript sends it to the processor.

### SAQ-D: Full Scope

SAQ-D applies when the plugin server handles raw card data. This requires compliance with all ~300 PCI-DSS requirements.

**When SAQ-D is unavoidable:**

- Phone order / MOTO processing where card data is entered into the admin panel.
- Legacy integrations that require server-side card data handling.
- Custom payment flows that cannot use hosted fields.

**SAQ-D requirements (summary):**

- Network segmentation -- isolate cardholder data environment.
- Encryption at rest (AES-256) and in transit (TLS 1.2+).
- Access controls -- restrict cardholder data access to authorized personnel.
- Logging and monitoring -- track all access to cardholder data.
- Regular penetration testing and vulnerability scanning.
- Incident response plan.
- Annual audit by a Qualified Security Assessor (QSA).

**Recommendation:** Avoid SAQ-D whenever possible. Refactor to use hosted payment fields.

## Secure Credential Storage

### API Keys and Secrets

E-commerce plugins store sensitive credentials: payment gateway API keys, shipping carrier credentials, webhook signing secrets, third-party service tokens.

**Storage hierarchy (most to least secure):**

1. **Secrets manager** (AWS Secrets Manager, HashiCorp Vault, Azure Key Vault) -- Best for production deployments. Secrets are encrypted, access-logged, and rotatable.
2. **Environment variables** -- Acceptable for most deployments. Secrets are not in source code or database.
3. **Platform encrypted options** (WooCommerce `wp_options` with encryption, Magento `core_config_data` with encryption) -- Platform-specific. Ensure the encryption key is stored outside the database.
4. **Database with application-level encryption** -- Encrypt values before storing with AES-256-GCM. Store the encryption key in environment variables.

**Never acceptable:**

- Hardcoded in source code.
- Stored in version control (even in private repos).
- Stored in plaintext in the database.
- Logged to files or monitoring systems.
- Transmitted in URLs (query parameters are logged by proxies and browsers).

### Credential Rotation

- Support rotating API keys without downtime. Store both old and new keys during the rotation window.
- Implement key rotation reminders -- alert the merchant when credentials have not been rotated in 90 days.
- When a key rotation occurs, invalidate cached values that depend on the old key.

### Admin Panel Security for Credentials

- Mask credential values in the admin UI (show only the last 4 characters).
- Never include credential values in AJAX responses for settings pages. Only send the masked version.
- Require re-authentication before revealing or changing credentials.
- Log all credential access and changes with administrator identity and timestamp.

## CSRF Protection

Cross-Site Request Forgery (CSRF) attacks trick authenticated users into submitting unintended requests.

### Where CSRF Protection is Required

All state-changing operations in the plugin:

- Processing payments and refunds.
- Updating order statuses.
- Modifying plugin settings.
- Creating, updating, or deleting products.
- Any admin panel form submission.

### Implementation Patterns

**Platform-native CSRF (preferred):**

- WooCommerce/WordPress: Use `wp_nonce_field()` in forms and `wp_verify_nonce()` on submission.
- Magento: Use `$this->formKey->getFormKey()` in forms and `_validateFormKey()` in controllers.
- Shopify: Managed by the framework for embedded apps; verify HMAC for external apps.
- PrestaShop: Use `Tools::getToken()` and `Tools::getValue('token')`.

**Custom CSRF protection (when platform methods are unavailable):**

1. Generate a cryptographically random token per session.
2. Include the token in a hidden form field or custom HTTP header.
3. Validate the token on every state-changing request.
4. Regenerate the token after each successful state-changing request (single-use tokens).
5. Use `SameSite=Strict` or `SameSite=Lax` cookie attributes to add defense-in-depth.

### CSRF for AJAX Endpoints

- Include the CSRF token in a custom header (`X-CSRF-Token`).
- Validate the `Origin` or `Referer` header matches the expected domain.
- Reject requests without a valid CSRF token with HTTP 403.

## XSS Prevention

Cross-Site Scripting (XSS) injects malicious scripts into pages viewed by other users.

### Output Encoding

Encode all dynamic content before rendering in HTML:

- **HTML context**: Use HTML entity encoding (`&lt;`, `&gt;`, `&amp;`, `&quot;`, `&#x27;`).
- **JavaScript context**: Use JavaScript string encoding. Never insert untrusted data into `<script>` blocks.
- **URL context**: Use URL encoding (`%20`, `%3C`).
- **CSS context**: Use CSS hex encoding. Avoid inserting untrusted data into `style` attributes.

**Platform-specific encoding functions:**

- WordPress: `esc_html()`, `esc_attr()`, `esc_url()`, `esc_js()`, `wp_kses()`.
- Magento: `$block->escapeHtml()`, `$block->escapeUrl()`, `$block->escapeJs()`.
- PrestaShop: Smarty `{$var|escape:'html'}`, `Tools::safeOutput()`.

### Content Security Policy (CSP)

Set CSP headers to restrict script execution:

```
Content-Security-Policy: 
  default-src 'self';
  script-src 'self' https://js.stripe.com https://www.paypal.com;
  style-src 'self' 'unsafe-inline';
  frame-src https://js.stripe.com https://www.paypal.com;
  connect-src 'self' https://api.stripe.com;
```

- Whitelist only the specific domains required for payment iframes and API calls.
- Avoid `'unsafe-inline'` for `script-src`. Use nonces or hashes for inline scripts.
- Report violations to a logging endpoint: `report-uri /csp-report`.

### Sanitization of User Input

- Sanitize product descriptions, review content, and custom field values before storage.
- Use allowlist-based HTML sanitizers (only permit specific safe tags and attributes).
- Strip `javascript:` URLs, `data:` URLs (except for images when explicitly needed), `on*` event handler attributes.

## SQL Injection Prevention

### Parameterized Queries

Always use parameterized queries or prepared statements. Never concatenate user input into SQL strings.

**Platform-specific patterns:**

**WordPress/WooCommerce:**
```php
// Correct -- parameterized
$wpdb->prepare("SELECT * FROM {$wpdb->prefix}orders WHERE id = %d", $orderId);

// WRONG -- concatenation
$wpdb->query("SELECT * FROM wp_orders WHERE id = " . $orderId);
```

**Magento:**
```php
// Correct -- bound parameters
$connection->select()
    ->from('sales_order')
    ->where('entity_id = ?', $orderId);
```

**PrestaShop:**
```php
// Correct -- parameterized
Db::getInstance()->executeS(
    'SELECT * FROM `' . _DB_PREFIX_ . 'orders` WHERE `id_order` = ' . (int)$orderId
);
```

### ORM Usage

Use the platform's ORM or data access layer whenever possible. ORMs parameterize queries by default:

- WordPress: `WP_Query`, `$wpdb->prepare()`.
- Magento: Repository pattern, Collection API.
- PrestaShop: `ObjectModel` classes.
- Shopify: GraphQL API (no direct SQL access).

### Input Validation Before Queries

Even with parameterized queries, validate input types:

- Cast numeric inputs to integers before use.
- Validate string inputs against expected patterns (alphanumeric, email format, UUID format).
- Reject unexpected input types early in the request handler.

## Data Encryption

### Encryption at Rest

Encrypt sensitive data stored in the database:

- **Gateway API keys and secrets** -- Always encrypted.
- **Customer payment tokens** -- Encrypted if stored locally (prefer storing at the gateway).
- **Customer PII beyond platform defaults** -- Encrypted if the plugin stores additional personal data.

**Encryption approach:**

- Use AES-256-GCM for authenticated encryption (provides both confidentiality and integrity).
- Generate a unique IV/nonce for each encryption operation.
- Store the IV alongside the ciphertext (it is not secret).
- Store the encryption key in environment variables or a secrets manager, never in the database or code.

### Encryption in Transit

- Use TLS 1.2 or higher for all external API communication.
- Verify TLS certificates -- do not disable certificate validation in production.
- Use certificate pinning for critical payment gateway connections when supported.
- Enforce HTTPS for all plugin endpoints that handle sensitive data.

### Key Management

- Rotate encryption keys on a schedule (annually at minimum).
- Implement key versioning -- new data is encrypted with the current key; old data can be decrypted with previous keys.
- Provide a re-encryption utility that migrates data from old keys to the current key.
- Never use the same key for encryption and HMAC operations.

## Additional Security Considerations

### Rate Limiting

Apply rate limiting to sensitive plugin endpoints:

- Payment submission: 5 attempts per minute per customer/IP.
- Coupon validation: 10 attempts per minute per session.
- Admin login/settings: 10 attempts per minute per IP.
- API endpoints: 60 requests per minute per API key.

Use the platform's rate limiting infrastructure or implement token bucket / sliding window counters.

### Audit Logging

Log security-relevant events:

- Payment attempts (success and failure) with order ID, amount, and gateway response code.
- Admin settings changes with administrator identity and old/new values (mask credentials).
- Credential access and rotation events.
- Failed authentication and authorization attempts.
- Webhook signature verification failures.

Store audit logs separately from application logs. Retain for at least 12 months.

### Dependency Security

- Audit third-party dependencies for known vulnerabilities (npm audit, composer audit, Snyk, Dependabot).
- Pin dependency versions to avoid supply chain attacks via auto-updated packages.
- Verify the integrity of downloaded dependencies (checksum verification, lock files).
- Minimize the number of dependencies -- each dependency is an attack surface.

### File Upload Security

If the plugin accepts file uploads (product images, import files):

- Validate file types by reading magic bytes, not just the file extension.
- Set maximum file size limits.
- Store uploaded files outside the webroot or in cloud storage.
- Generate random filenames to prevent path traversal attacks.
- Scan uploaded files for malware when feasible.
- Never execute uploaded files.

### Access Control

- Enforce the principle of least privilege -- the plugin should only request permissions it needs.
- Separate admin/merchant capabilities from customer capabilities.
- Validate authorization on every request, not just at the UI level.
- Use the platform's role-based access control system (WordPress capabilities, Magento ACL, Shopify access scopes).
