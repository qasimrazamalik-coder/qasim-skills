# Wix App Market and Publishing

## Wix Developers Center

The Wix Developers Center (dev.wix.com) is the central hub for managing apps, viewing analytics, configuring OAuth, managing app versions, and submitting apps for review. All CLI apps and Blocks-based apps are managed through the Developers Center.

### Account Setup

1. Create a Wix account or use an existing one.
2. Navigate to the Developers Center and create a new app.
3. The platform generates an App ID, App Secret, and webhook signing key.
4. Configure OAuth redirect URLs, webhook endpoints, and required permissions.

### App Dashboard

The Developers Center app dashboard provides:

- **App details** -- Name, description, icon, screenshots, category, and support links.
- **OAuth configuration** -- Redirect URIs, scopes (permissions), and token settings.
- **Extensions** -- Dashboard pages, site widgets, backend extensions registered by the app.
- **Webhooks** -- Registered webhook subscriptions and delivery logs.
- **Versions** -- Version history, draft versions, and published versions.
- **Analytics** -- Installation count, active installations, uninstallation rate, API usage.
- **Test sites** -- Development and staging sites for testing before submission.

## App Types on the App Market

### Site Apps

Site apps install onto a Wix site and extend its functionality. They may include dashboard pages (visible to the site owner), site widgets (visible to site visitors), and backend extensions (event handlers, SPIs). Site apps request permissions scoped to the site they are installed on.

### Backend Apps

Backend-only apps provide services without a visual UI component. Examples: email marketing integrations, analytics connectors, ERP synchronization. Backend apps register webhook handlers and expose configuration through a minimal dashboard page.

### Blocks Apps

Apps built with Wix Blocks are reusable widgets that site owners add to their pages through the Wix Editor. Blocks apps combine visual design (drag-and-drop in the Blocks editor) with Velo-powered logic. They are distributed through the App Market like any other app.

### Free vs Paid Apps

Apps can be free, freemium, or paid. Wix supports several pricing models:

- **Free** -- No charge to install or use.
- **One-time payment** -- A single charge at installation.
- **Recurring subscription** -- Monthly or annual billing managed through the Wix billing system.
- **Freemium** -- Free tier with paid upgrade for premium features.
- **External billing** -- The app manages its own billing outside Wix. Wix discourages this model and may require justification during review.

Wix charges a revenue share on paid apps sold through the App Market. The current rate is 20% of gross revenue. Payouts are processed monthly through the Developers Center.

## OAuth Integration

### OAuth 2.0 Flow

Wix apps authenticate using the OAuth 2.0 authorization code flow:

1. **Installation redirect** -- When a site owner installs the app, Wix redirects to the app's OAuth URL with a `code` parameter and the `instanceId` (site identifier).
2. **Token exchange** -- The app exchanges the authorization code for an access token and refresh token by calling the Wix OAuth token endpoint with the app ID, app secret, and authorization code.
3. **Access token usage** -- Include the access token in the `Authorization: Bearer <token>` header for all Wix API calls.
4. **Token refresh** -- Access tokens expire after 5 minutes. Use the refresh token to obtain a new access token. Refresh tokens do not expire but are invalidated if the app is uninstalled.

```typescript
// Token exchange example
const tokenResponse = await fetch('https://www.wixapis.com/oauth/access', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    grant_type: 'authorization_code',
    client_id: APP_ID,
    client_secret: APP_SECRET,
    code: authorizationCode,
  }),
});

const { access_token, refresh_token } = await tokenResponse.json();
```

### Permission Scopes

Apps request permission scopes during installation. The site owner sees the requested permissions and must approve them. Common eCommerce scopes:

| Scope | Access |
|-------|--------|
| `ECOM.READ_ORDERS` | Read order data |
| `ECOM.MANAGE_ORDERS` | Create, update, and cancel orders |
| `ECOM.READ_PRODUCTS` | Read product catalog |
| `ECOM.MANAGE_PRODUCTS` | Create, update, and delete products |
| `ECOM.READ_CART` | Read cart data |
| `ECOM.MANAGE_CART` | Modify cart contents |
| `ECOM.READ_INVENTORY` | Read inventory levels |
| `ECOM.MANAGE_INVENTORY` | Update inventory levels |
| `ECOM.READ_FULFILLMENT` | Read fulfillment data |
| `ECOM.MANAGE_FULFILLMENT` | Create and update fulfillments |
| `MANAGE_PAYMENTS` | Access payment data and process refunds |
| `WIX_DATA.READ` | Read Wix Data collections |
| `WIX_DATA.MANAGE` | Create, update, and delete Wix Data items |
| `MEMBERS.READ` | Read site member data |

Request only the minimum scopes required. Over-requesting permissions reduces installation conversion rates and may trigger additional review scrutiny.

### Instance API

After installation, retrieve site-specific information using the Instance API:

```typescript
const instanceResponse = await fetch(
  'https://www.wixapis.com/apps/v1/instance',
  {
    headers: { Authorization: `Bearer ${accessToken}` },
  }
);
const instance = await instanceResponse.json();
// instance.instance.instanceId -- unique site installation ID
// instance.instance.siteUrl -- the site's public URL
// instance.site.siteDisplayName -- the site's display name
```

### Webhook Authentication

Wix signs webhook payloads with the app's webhook public key. Verify incoming webhooks:

1. Extract the JWT from the request body.
2. Decode and verify the JWT using the app's public key (available in the Developers Center).
3. Check the `instanceId` claim to confirm the webhook is from the expected site.
4. Process the payload only after successful verification.

## App Market Submission

### Listing Requirements

Before submitting an app, prepare the following:

- **App name** -- Unique, descriptive, and not infringing on trademarks. Maximum 30 characters.
- **Short description** -- 80 characters max. Appears in search results and category listings.
- **Full description** -- Detailed explanation of features, use cases, and value proposition. Supports basic formatting.
- **App icon** -- 200x200px, PNG or SVG, with transparent or solid background.
- **Screenshots** -- At least 3 screenshots showing the app in use. Resolution: 1440x900px minimum. Show the app within the Wix dashboard or site context.
- **Demo site** -- A live Wix site with the app installed and configured, accessible to reviewers.
- **Support URL** -- Link to a support page, knowledge base, or help center.
- **Privacy policy URL** -- Required for all apps that collect or process user data.
- **Category** -- Select the most relevant category (eCommerce, Marketing, Analytics, etc.).

### Submission Process

1. Complete all listing details in the Developers Center.
2. Ensure the app passes automated validation checks (no broken links, valid OAuth, required fields present).
3. Submit the app for review through the Developers Center.
4. The Wix review team evaluates the app (typically 5-10 business days).
5. If approved, the app is published to the App Market.
6. If rejected, the review team provides feedback. Address the issues and resubmit.

### Review Criteria

The Wix app review evaluates:

**Functionality:**
- The app works as described in the listing.
- No critical bugs, crashes, or broken features.
- Error handling is implemented -- the app does not show raw error messages to users.
- The app loads within a reasonable time (under 3 seconds for dashboard pages).

**Security:**
- OAuth implementation follows Wix best practices.
- Webhook signatures are verified.
- Sensitive data (API keys, tokens) is not exposed in client-side code.
- The app does not request unnecessary permissions.

**UX Quality:**
- Dashboard pages use the Wix Design System for visual consistency.
- Site widgets are responsive and work across device sizes.
- The app provides clear onboarding and setup instructions.
- Error states and empty states are handled gracefully.

**Compliance:**
- Privacy policy is accessible and accurate.
- The app complies with GDPR and CCPA requirements.
- Data collection and usage is disclosed to the user.
- The app does not inject ads, tracking scripts, or unwanted content into the site.

### Common Rejection Reasons

- Missing or incomplete privacy policy.
- Dashboard pages that do not use Wix Design System components.
- App requests permissions that it does not use.
- No demo site provided or the demo site is broken.
- App description does not accurately reflect functionality.
- OAuth redirect URLs are misconfigured.
- Webhooks fail to verify signatures.
- App loads external scripts that are not disclosed.
- Performance issues: dashboard page takes more than 5 seconds to load.

### Version Management

After initial publication, update apps through the versioning system:

1. Create a new version in the Developers Center.
2. Make code changes and test on development sites.
3. Submit the new version for review (updates typically have faster review times).
4. Upon approval, the new version is rolled out to all installations.

Minor updates (bug fixes, text changes) may be auto-approved. Major changes (new permissions, new extensions, architectural changes) undergo full review.

### Analytics and Monitoring

The Developers Center provides app analytics:

- **Installations** -- Daily and cumulative installation counts.
- **Uninstallations** -- Uninstallation count and rate. High churn signals quality or value issues.
- **Active installations** -- Sites where the app is currently installed and active.
- **API usage** -- Request counts per API endpoint. Monitor for unexpected spikes or failures.
- **Error rates** -- Webhook delivery failures, API error rates.

Monitor these metrics after each release to catch regressions early. A spike in uninstallations after an update indicates a breaking change or degraded experience.
