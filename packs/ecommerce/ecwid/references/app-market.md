# Ecwid App Market

## Overview

The Ecwid App Market is the official marketplace for third-party apps that extend Ecwid (Lightspeed eCom) store functionality. Merchants browse and install apps directly from their Ecwid Control Panel. The App Market supports free apps, paid apps with one-time purchases, and subscription-based pricing.

Apps published to the App Market reach all Ecwid merchants globally. The review process evaluates functionality, security, performance, and user experience before listing.

## App Registration

### Developer Account Setup

1. Sign up for an Ecwid Partner account at the Ecwid Partner Portal.
2. Navigate to the "Apps" section and create a new application.
3. Fill in the application details: name, description, category, and contact information.
4. Configure OAuth settings: redirect URI, required scopes, and storefront/iframe URLs.
5. Ecwid assigns a `client_id` and `client_secret` for the application.

### App Configuration

Each app registration includes:

- **Client ID** -- Public identifier for OAuth and API calls.
- **Client Secret** -- Private key for OAuth token exchange. Store securely; never expose in client-side code.
- **Redirect URI** -- URL where Ecwid sends the OAuth authorization code after merchant approval.
- **Storefront Script URL** -- URL of the JavaScript file to inject into the storefront (for storefront apps).
- **Iframe URL** -- URL of the page to load inside the Ecwid Control Panel (for native apps).
- **Required Scopes** -- API permissions the app requests during installation.

## Iframe Integration (Native Apps)

### Control Panel Embedding

Native apps appear as pages inside the Ecwid Control Panel. Ecwid loads the app's iframe URL with authentication parameters:

```
https://myapp.example.com/ecwid-panel?
  payload={base64_encoded_payload}&
  app_state={custom_state}&
  cache_killer={timestamp}
```

The `payload` parameter is a Base64-encoded JSON object containing:

```json
{
  "store_id": 12345,
  "lang": "en",
  "access_token": "secret_abc123def456",
  "public_token": "public_xyz789",
  "app_state": "",
  "view": "DASHBOARD"
}
```

### Iframe Communication

Use the Ecwid App SDK to communicate between the iframe and the Control Panel:

```html
<script src="https://djqizrxa6f10j.cloudfront.net/ecwid-sdk/css/1.3.0/ecwid-app-ui.min.css"></script>
<script src="https://djqizrxa6f10j.cloudfront.net/ecwid-sdk/js/1.2.0/ecwid-app.min.js"></script>

<script>
  var app = EcwidApp.init({
    appId: "my-app-id",
    autoLoadedflag: true,
    autoHeightEnabled: true
  });

  // Get store info and access token
  app.getPayload(function(payload) {
    var storeId = payload.store_id;
    var accessToken = payload.access_token;
    var language = payload.lang;
    // Initialize the app UI with store context
  });

  // Set the iframe height automatically
  EcwidApp.setSize({ height: document.body.scrollHeight });

  // Show a status message in the Control Panel
  EcwidApp.setAppPublicConfig('{"enabled":true}', function() {
    console.log("Public config saved");
  });
</script>
```

### Native App UI Guidelines

- Use the Ecwid App SDK CSS for consistent styling with the Control Panel.
- Match the Ecwid Control Panel font family, color scheme, and spacing.
- Implement responsive design -- the iframe width varies based on the Control Panel layout.
- Show loading indicators during API calls.
- Use the `EcwidApp.setSize()` method to update the iframe height dynamically as content changes, preventing scrollbars inside the iframe.
- Support the merchant's language by reading the `lang` parameter from the payload.

## App Market Submission

### Listing Requirements

Before submitting an app for review, prepare the following:

- **App name** -- Clear, descriptive name (no keyword stuffing).
- **Short description** -- One-sentence summary (max 140 characters).
- **Full description** -- Detailed explanation of features, benefits, and setup instructions. Supports basic HTML formatting.
- **App icon** -- 256x256 pixel PNG or SVG with transparent background.
- **Screenshots** -- At least 2 screenshots (recommended: 4-5) showing the app in action. Minimum resolution: 1200x800 pixels.
- **Category** -- Select the most relevant category (Marketing, Sales, Shipping, Payment, Store Design, etc.).
- **Support URL** -- Link to the app's support page, documentation, or help center.
- **Privacy policy URL** -- Required for apps that handle customer data.

### Pricing Models

| Model | Description |
|-------|-------------|
| Free | No charge. Use for lead generation, freemium upsells, or companion apps. |
| One-time purchase | Single payment for permanent access. Ecwid collects payment and pays the developer minus commission. |
| Subscription (monthly) | Recurring monthly charge. Ecwid handles billing and subscription management. |
| Subscription (annual) | Recurring annual charge with a discounted rate. |
| External billing | App manages its own billing outside Ecwid. Allowed but less preferred -- merchants trust Ecwid-managed billing. |

Ecwid takes a revenue share (commission) on all App Market transactions. The exact percentage depends on the developer partner tier and agreement.

### Submission Process

1. Complete all listing fields in the Partner Portal.
2. Ensure the app is fully functional with at least one test store.
3. Submit the app for review through the Partner Portal.
4. The Ecwid review team evaluates the app (typically 5-10 business days).
5. Address any feedback or required changes from the review team.
6. Once approved, the app appears in the App Market.

### Review Criteria

The Ecwid review team evaluates apps on:

- **Functionality** -- The app must work as described. All features in the listing must be functional. Broken features, error pages, or incomplete flows cause rejection.
- **Security** -- OAuth tokens must be stored securely. HTTPS is required for all endpoints. No sensitive data exposure in client-side code.
- **Performance** -- Storefront apps must not degrade page load times significantly. Minimize JavaScript bundle size. Avoid synchronous API calls that block rendering.
- **User experience** -- Clear setup instructions, intuitive configuration interface, helpful error messages. The app should be usable without contacting support.
- **Compatibility** -- Test with multiple browsers and devices. Storefront apps must work with different Ecwid themes and storefront layouts.
- **Privacy** -- Apps accessing customer data must have a privacy policy. Data collection must be transparent and minimal.

### Common Rejection Reasons

- Storefront JavaScript errors visible in the browser console.
- Missing or broken OAuth flow.
- No uninstall cleanup (leaving orphaned data or webhook registrations).
- Storefront modifications that break on certain themes or screen sizes.
- Missing HTTPS on any endpoint.
- App description does not match actual functionality.
- No support contact or documentation.

## Developer Partner Program

### Partner Tiers

Ecwid offers a partner program with benefits based on app performance and developer commitment:

- **Registered Partner** -- Basic access to the Partner Portal, API documentation, and sandbox stores. Any developer can reach this tier by registering.
- **Certified Partner** -- Access to priority support, co-marketing opportunities, and reduced revenue share. Requires approved apps with proven merchant adoption.
- **Strategic Partner** -- Dedicated partnership manager, early access to new APIs and features, highest revenue share. By invitation based on significant merchant impact.

### Partner Benefits

- **Sandbox stores** -- Free test stores for development and QA.
- **Technical support** -- Access to the Ecwid developer support team for API questions and integration issues.
- **Documentation** -- Full API reference, SDK guides, and example code.
- **Co-marketing** -- Featured placement in the App Market, inclusion in Ecwid newsletters and blog posts (for certified and strategic partners).
- **Revenue share** -- Competitive commission structure with higher payouts for higher-tier partners.

### App Analytics

The Partner Portal provides app performance metrics:

- **Installations** -- Total installs, active installs, and uninstalls over time.
- **Revenue** -- Monthly recurring revenue, one-time purchases, and refunds.
- **Ratings and reviews** -- Merchant ratings and written reviews.
- **API usage** -- Request counts, error rates, and rate limit hits.

Use these metrics to identify issues (high uninstall rates may indicate UX problems), optimize pricing, and track growth.

## App Lifecycle

### Installation

When a merchant installs an app, Ecwid initiates the OAuth flow. The app receives an authorization code, exchanges it for an access token, and stores the token for future API calls. The app should run any initialization logic (creating default settings, registering webhooks) immediately after installation.

### Uninstallation

When a merchant uninstalls an app, Ecwid sends an `application.uninstalled` webhook. The app should clean up stored data, cancel active webhooks, and remove any scheduled jobs for that store. Access tokens become invalid after uninstallation.

### Subscription Changes

For paid apps, Ecwid sends `application.subscriptionStatusChanged` webhooks when the subscription status changes (activated, suspended, cancelled, renewed). Handle each status appropriately -- suspend app functionality on cancellation, reactivate on renewal.
