# Licensing Guide for E-Commerce Plugins

## Understanding Plugin Licenses

Choosing the right license for an e-commerce plugin affects distribution rights, marketplace eligibility, and monetization options. This guide covers the licenses most commonly used for e-commerce plugins and the requirements imposed by each marketplace.

## Open-Source Licenses

### GPL (GNU General Public License)

**GPL-2.0-or-later** and **GPL-3.0-or-later** are the most common licenses for WordPress, WooCommerce, and PrestaShop plugins because the platforms themselves are GPL-licensed.

**Key provisions:**
- Anyone can use, modify, and distribute the plugin.
- Derivative works must also be distributed under the GPL.
- Source code must be available to anyone who receives the binary/distributed version.
- No restrictions on commercial use -- GPL plugins can be sold.
- No warranty -- distributed "as is."

**What GPL means for plugin developers:**
- Customers who purchase the plugin can redistribute it freely (including to others for free).
- The developer cannot prevent redistribution, but can charge for access to updates, support, and services.
- All PHP code in a WordPress/WooCommerce plugin must be GPL because it directly interacts with GPL-licensed WordPress core (derivative work).
- JavaScript, CSS, and image assets are debated -- WordPress.org requires them to be GPL-compatible, but some legal opinions consider them separate works.

**GPL compliance checklist:**
- Include the full license text in a `LICENSE` or `LICENSE.txt` file.
- Add the license header to the main plugin file and optionally to all source files.
- Include a copyright notice: `Copyright (C) [year] [author]`.
- If using GPL-licensed libraries, maintain their license notices.
- If modifying GPL-licensed code, document the modifications.

### MIT License

The MIT License is a permissive license that allows almost any use with minimal restrictions.

**Key provisions:**
- Anyone can use, copy, modify, merge, publish, distribute, sublicense, and sell the software.
- The only requirement is to include the copyright notice and license text.
- No copyleft -- derivative works can use any license, including proprietary.
- No warranty.

**When to use MIT:**
- For libraries, utilities, or SDKs intended for maximum adoption.
- For plugins targeting platforms that do not require GPL (Shopify, BigCommerce, Magento).
- When the developer wants minimal restrictions on how others use the code.

**MIT compliance:**
- Include the license text in a `LICENSE` file.
- Include the copyright notice in the license file.
- No other requirements.

### Apache License 2.0

The Apache License 2.0 is a permissive license similar to MIT but with explicit patent grants.

**Key provisions:**
- Grants copyright and patent licenses.
- Requires preservation of copyright notice and license text.
- Requires documentation of changes to licensed files.
- Includes a patent retaliation clause -- if a user sues for patent infringement, their license is terminated.
- No copyleft.

**When to use Apache 2.0:**
- When patent protection is a concern (common in enterprise software).
- For modules targeting Adobe Commerce (Magento), which uses the Open Software License but is compatible with Apache 2.0.
- When the project includes inventions that could be patented.

**Compatibility note:** Apache 2.0 is compatible with GPL-3.0 but not with GPL-2.0. If the plugin must be GPL-2.0-compatible (WordPress.org requirement), use MIT instead of Apache 2.0.

### BSD Licenses

BSD 2-Clause ("Simplified") and BSD 3-Clause ("New") are permissive licenses similar to MIT.

**Key differences from MIT:**
- BSD 3-Clause includes a "no endorsement" clause -- the contributor's name cannot be used to promote derived products without permission.
- Otherwise functionally equivalent to MIT for most purposes.

**When to use BSD:**
- Rarely chosen for new plugins. MIT is more widely recognized and achieves the same goal.
- May be encountered in dependencies.

## Proprietary Licenses

### Commercial Plugin License

A proprietary license restricts how the plugin can be used, distributed, and modified.

**Common provisions:**
- License is granted per site, per store, or per domain.
- Redistribution is prohibited.
- Modification may be allowed for the licensee's own use but not for distribution.
- Source code access may or may not be included (depends on the distribution format).
- License may be time-limited (annual renewal) or perpetual.
- Updates and support may be included for a limited period.

**Typical license tiers for e-commerce plugins:**

| Tier | Sites | Support | Updates | Price Model |
|------|-------|---------|---------|-------------|
| Personal | 1 site | 6 months | 1 year | One-time fee |
| Business | 5 sites | 1 year | 1 year | One-time fee |
| Agency | Unlimited sites | 1 year | 1 year | Annual subscription |
| Enterprise | Unlimited + SLA | Priority, 1 year | Lifetime | Annual subscription |

**Enforcement considerations:**
- License verification via activation keys or API calls.
- Domain locking (license valid only for registered domains).
- Update delivery gated by valid license key.
- Balance enforcement with user experience -- overly aggressive checks frustrate legitimate customers.

### Software as a Service (SaaS) Model

Some e-commerce plugins operate as SaaS -- the plugin is a client that connects to the developer's hosted service.

**Licensing characteristics:**
- The plugin code itself may be open-source (MIT, GPL), but the service requires a subscription.
- The service terms of use govern usage, not a traditional software license.
- Data processing agreements (DPA) may be required for GDPR compliance.
- Service Level Agreements (SLA) define uptime guarantees.

## Dual Licensing

### What Is Dual Licensing

Dual licensing offers the same software under two different licenses, allowing users to choose:

- **Open-source license** (GPL, MIT) -- Free to use, subject to the license terms (e.g., GPL's copyleft).
- **Commercial license** -- Paid, with terms that remove open-source restrictions (e.g., no copyleft, no source disclosure).

### Common Dual Licensing Models for Plugins

**Model 1: GPL core + commercial add-ons**
- The base plugin is GPL and listed on WordPress.org (free).
- Premium features are provided as separate commercial add-on plugins.
- Add-ons may be GPL (WordPress.org requirement) or proprietary (distributed outside WordPress.org).
- Revenue comes from add-on sales and support subscriptions.

**Model 2: GPL + commercial support/updates**
- The plugin is GPL. Anyone can use and redistribute it.
- The developer sells access to automatic updates, premium support, and documentation.
- Similar to the model used by WooCommerce extensions, Gravity Forms, and Advanced Custom Fields.

**Model 3: MIT/Apache core + proprietary enterprise edition**
- The core plugin is open-source under MIT or Apache 2.0.
- An enterprise edition adds features (SSO, advanced analytics, SLA support) under a proprietary license.
- Common for Magento/Adobe Commerce modules and BigCommerce apps.

### Dual Licensing Considerations

- Clearly communicate which license applies and what each covers.
- Ensure the open-source version is genuinely useful, not crippled -- marketplaces may reject intentionally limited free versions.
- Track contributions carefully -- if accepting community contributions to the open-source version, ensure contributors agree to the dual-licensing arrangement (Contributor License Agreement or CLA).
- Some marketplaces (WordPress.org) require everything distributed through them to be GPL. Dual licensing must comply with per-platform rules.

## Per-Platform License Requirements

### WordPress.org Plugin Directory

**Requirement:** All code (PHP, JavaScript, CSS), images, and included libraries must be GPL-2.0-or-later compatible.

**Allowed licenses:** GPL-2.0-or-later, GPL-3.0-or-later, MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0 (for assets only; PHP code inherits GPL from WordPress).

**Not allowed:** Proprietary licenses, "free for personal use" licenses, licenses restricting commercial use, split licenses where PHP is GPL but JS is proprietary.

**Monetization within GPL:** Sell support, updates, and hosting. The code itself must be freely distributable, but access to the distribution channel (update server, support forum) can be gated by payment.

### Shopify App Store

**Requirement:** No specific open-source license requirement. Apps can be proprietary.

**Common approach:** Proprietary license with terms embedded in the app's terms of service. The app is a SaaS product; the merchant subscribes through the Shopify Billing API.

**Considerations:** Shopify's App Store policies require apps to function as described. License terms cannot override Shopify's policies (e.g., data portability requirements).

### Magento Marketplace (Adobe Commerce)

**Requirement:** Extensions can use any license. Both open-source and proprietary extensions are accepted.

**Common licenses:** OSL-3.0 (Open Software License, used by Magento core), AFL-3.0 (Academic Free License), MIT, Apache-2.0, proprietary.

**Considerations:** If the extension modifies Magento core files (via plugins or preferences), it may be considered a derivative work of Magento's OSL-3.0 code. OSL-3.0 has a copyleft provision for derivative works. Consult legal counsel for complex cases.

### PrestaShop Addons

**Requirement:** Modules can be proprietary. PrestaShop itself is OSL-3.0, but modules are considered independent works.

**Common approach:** Proprietary license with per-site or per-domain activation. Free modules are also accepted.

**Considerations:** PrestaShop Addons enforces that paid modules provide genuine value. "Freemium" modules that are unusable without payment may be rejected.

### BigCommerce App Marketplace

**Requirement:** No specific open-source license requirement. Apps are typically SaaS products.

**Common approach:** Proprietary or SaaS terms of service. Billing through the BigCommerce Billing API or external billing.

### OpenCart Marketplace

**Requirement:** No specific open-source license requirement. Extensions can be proprietary.

**Common approach:** Proprietary license with per-site activation. The marketplace handles payment and delivery.

## License File Templates

### GPL-2.0-or-later Header

```
/**
 * Plugin Name: My E-Commerce Plugin
 * Description: A brief description.
 * Version: 1.0.0
 * Author: Developer Name
 * License: GPL-2.0-or-later
 * License URI: https://www.gnu.org/licenses/gpl-2.0.html
 */
```

### MIT Header

```
/**
 * Copyright (c) 2026 Developer Name
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 */
```

## Choosing a License: Decision Guide

1. **Publishing to WordPress.org?** Use GPL-2.0-or-later. No other option.
2. **Publishing to Shopify, BigCommerce, or OpenCart?** Use proprietary if monetizing directly, MIT/Apache if building an open-source ecosystem.
3. **Publishing to Magento Marketplace?** Use OSL-3.0, Apache-2.0, or proprietary depending on the business model.
4. **Publishing to PrestaShop Addons?** Use proprietary for paid modules, AFL-3.0 or MIT for free modules.
5. **Multi-platform plugin?** Use dual licensing -- GPL for WordPress distribution, proprietary or MIT for other platforms.
6. **Want maximum adoption?** Use MIT.
7. **Want to prevent competitors from forking?** Use GPL (copyleft requires derivative works to remain GPL) or proprietary.
8. **Unsure?** Start with MIT. It is the least restrictive and can be re-licensed to more restrictive terms for future versions (existing MIT code remains MIT, but new versions can change license).
