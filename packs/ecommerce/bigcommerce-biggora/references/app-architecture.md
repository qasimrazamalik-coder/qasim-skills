# BigCommerce App Architecture

## App Types

BigCommerce supports several app types, each suited to different integration patterns.

### Single-Click Apps

Single-click apps are the standard integration model. They appear in the BigCommerce App Marketplace, and merchants install them with a single click. The app runs on external infrastructure (the developer's servers) and communicates with BigCommerce through OAuth-authenticated REST and GraphQL APIs.

Key characteristics:

- Hosted externally -- the developer controls the server, database, and deployment.
- Authenticated via OAuth 2.0 server-to-server flow.
- Rendered inside the BigCommerce admin panel via an iframe when the merchant opens the app.
- Receive lifecycle callbacks for install, load, and uninstall events.
- Can register webhooks to react to store events in real time.

### Connector Apps

Connector apps synchronize data between BigCommerce and external systems (ERP, PIM, CRM, fulfillment, marketing automation). They share the same OAuth authentication as single-click apps but typically operate as background services without a UI panel in the BigCommerce admin.

Connector apps may still register a Load Callback URL to provide a configuration interface, but the primary value is the background data sync. Common patterns include periodic batch sync (pull orders every N minutes) and real-time webhook-driven sync (push product updates on change).

### Scripts-Only Apps

Some integrations only need to inject JavaScript into the storefront (analytics, chat widgets, personalization). These apps use the Script Manager API to add scripts without requiring theme modification. They still authenticate via OAuth and follow the standard lifecycle callbacks.

### Unlisted/Private Apps

Apps that serve a single merchant or a closed group of merchants can be created as unlisted apps. They use the same OAuth flow but do not appear in the public App Marketplace. Share the install URL directly with the target merchants.

## OAuth Flow

BigCommerce uses a server-to-server OAuth 2.0 authorization code grant. The flow does not involve the merchant entering credentials into the app -- BigCommerce handles merchant authentication and passes an authorization code to the app.

### Step-by-Step Flow

**Step 1: Merchant Initiates Installation**

The merchant clicks "Install" on the app listing (or navigates to the app's direct install URL). BigCommerce redirects the merchant's browser to the app's Auth Callback URL with these query parameters:

| Parameter | Description |
|-----------|-------------|
| `code` | Temporary authorization code (single-use, expires in 30 seconds) |
| `scope` | Granted OAuth scopes (space-delimited) |
| `context` | Store context in the format `stores/{store_hash}` |

**Step 2: Exchange Code for Access Token**

The app's server makes a POST request to the BigCommerce OAuth token endpoint:

```
POST https://login.bigcommerce.com/oauth2/token
Content-Type: application/x-www-form-urlencoded

client_id={client_id}
&client_secret={client_secret}
&code={authorization_code}
&scope={granted_scopes}
&grant_type=authorization_code
&redirect_uri={auth_callback_url}
&context={store_context}
```

BigCommerce responds with:

```json
{
  "access_token": "xxxxxxxxxxxxxxxxxxxxxxxx",
  "scope": "store_v2_products store_v2_orders",
  "user": {
    "id": 12345,
    "email": "merchant@example.com"
  },
  "context": "stores/abc123",
  "account_uuid": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
}
```

**Step 3: Store the Access Token**

Persist the access token, store hash (extracted from `context`), user information, and granted scopes in the app's database. The access token does not expire but can be revoked if the merchant uninstalls the app.

**Step 4: Render the App UI**

After receiving the access token, redirect the merchant's browser to the app's main interface. BigCommerce will load this interface inside an iframe in the admin panel.

### Token Security

- Store access tokens encrypted at rest. Use AES-256-GCM or the hosting platform's secrets manager.
- Never expose access tokens in client-side JavaScript, logs, or error reports.
- Scope tokens to the minimum required permissions. If the app only reads products, request only `store_v2_products_read_only`.
- Rotate tokens if a security incident is suspected by having the merchant reinstall the app.

## Lifecycle Callbacks

### Auth Callback

**URL:** Registered during app creation in the Developer Portal.

**When called:** Once, during initial installation.

**Payload:** Query parameters containing `code`, `scope`, and `context`.

**Responsibilities:**

1. Validate the request (check that the `context` and `scope` match expectations).
2. Exchange the authorization code for an access token.
3. Store the access token and store metadata.
4. Provision any store-specific resources (database records, webhook registrations, default settings).
5. Redirect the merchant to the app's main UI.

**Error handling:**

- If the code exchange fails, display a clear error message and instruct the merchant to retry installation.
- If the code has expired (30-second window), redirect the merchant back to the BigCommerce install flow.

### Load Callback

**URL:** Registered during app creation.

**When called:** Every time the merchant opens the app from the BigCommerce admin panel.

**Payload:** Query parameter `signed_payload_jwt` containing a signed JWT.

**JWT Claims:**

```json
{
  "aud": "client_id",
  "iss": "bc",
  "iat": 1234567890,
  "nbf": 1234567890,
  "exp": 1234567890,
  "jti": "uuid",
  "sub": "stores/abc123",
  "user": {
    "id": 12345,
    "email": "merchant@example.com"
  },
  "owner": {
    "id": 12345,
    "email": "owner@example.com"
  },
  "url": "/",
  "channel_id": null
}
```

**Responsibilities:**

1. Verify the JWT signature using the app's Client Secret as the HMAC key.
2. Check the `exp` claim to reject expired tokens.
3. Identify the store from the `sub` claim and the user from the `user` claim.
4. Look up the store's access token in the database.
5. Render the app UI with the appropriate store context.

**Security requirement:** Never skip JWT verification. An unverified load callback allows any party to forge a request and impersonate a merchant.

### Uninstall Callback

**URL:** Registered during app creation.

**When called:** When the merchant removes the app from their store.

**Payload:** Signed JWT similar to the load callback.

**Responsibilities:**

1. Verify the JWT signature.
2. Identify the store from the JWT claims.
3. Delete the store's access token and all store-specific data from the app's database.
4. Cancel any registered webhooks (they become invalid after uninstall anyway, but clean up proactively).
5. Cancel any background jobs or scheduled tasks for the store.
6. Return HTTP 200 to acknowledge receipt.

**Data retention:** Follow data protection regulations (GDPR, CCPA). If the app stored personal data, either delete it on uninstall or retain it per the app's privacy policy with appropriate legal basis.

## Multi-Store Architecture

A single app installation serves one store, but a single app codebase serves many stores. Design the data model for multi-tenancy from the start.

### Database Schema

Key the primary data table by `store_hash`:

```
stores table:
  - store_hash (primary key, string)
  - access_token (encrypted string)
  - scopes (text)
  - owner_email (string)
  - installed_at (timestamp)
  - settings (jsonb)
```

All store-specific data tables should include a `store_hash` foreign key. Never use a global settings table without store isolation.

### Request Routing

Extract the store hash from the JWT (load callback) or from the session (if the app maintains sessions). Pass the store hash through the request context so that all API calls, database queries, and business logic operate within the correct store's scope.

### Rate Limit Isolation

BigCommerce rate limits are per-store, not per-app. Each store has its own API call budget. Track rate limit headers (`X-Rate-Limit-Requests-Left`, `X-Rate-Limit-Time-Reset-Ms`) per store and throttle requests accordingly.

### Background Jobs

When running background sync jobs (product import, order export), queue jobs per store. Avoid a single worker that processes all stores sequentially -- use a work queue with per-store concurrency limits to prevent one store's large catalog from blocking other stores.

## Webhooks

BigCommerce webhooks push real-time event notifications to the app's registered endpoint.

### Registration

Register webhooks via the REST API:

```
POST /v3/hooks
{
  "scope": "store/order/created",
  "destination": "https://your-app.com/webhooks/bigcommerce",
  "is_active": true,
  "headers": {
    "X-Custom-Header": "verification-value"
  }
}
```

### Available Scopes

Commonly used webhook scopes:

| Scope | Trigger |
|-------|---------|
| `store/order/created` | New order placed |
| `store/order/updated` | Order status changed |
| `store/order/statusUpdated` | Order status specifically changed |
| `store/product/created` | New product created |
| `store/product/updated` | Product modified |
| `store/product/deleted` | Product removed |
| `store/customer/created` | New customer registered |
| `store/customer/updated` | Customer details changed |
| `store/cart/created` | Cart created |
| `store/cart/updated` | Cart modified |
| `store/cart/deleted` | Cart abandoned or completed |
| `store/shipment/created` | Shipment created |
| `store/sku/inventory/updated` | Inventory level changed |
| `store/app/uninstalled` | App uninstalled |

### Webhook Payload

BigCommerce webhook payloads are intentionally lightweight -- they contain the event scope and a `data` object with the resource ID, not the full resource body:

```json
{
  "scope": "store/order/created",
  "store_id": "1234567",
  "data": {
    "type": "order",
    "id": 42
  },
  "hash": "abc123def456",
  "created_at": 1234567890,
  "producer": "stores/abc123"
}
```

After receiving the webhook, fetch the full resource from the REST API using the provided ID. This ensures the app always works with the latest data and avoids issues with stale webhook payloads.

### Verification

Verify webhooks by checking the `producer` field matches the expected store hash and optionally using custom headers set during registration. BigCommerce does not sign webhooks with HMAC by default -- rely on custom headers and HTTPS to secure the endpoint.

Additional security measures:

- Restrict the webhook endpoint to BigCommerce IP ranges (available in BigCommerce documentation).
- Include a secret token in the custom headers and validate it on receipt.
- Use HTTPS exclusively for the webhook destination URL.

### Retry Behavior

BigCommerce retries failed webhook deliveries (non-2xx responses) with the following schedule:

- Retry 1: 60 seconds after failure.
- Retry 2: 120 seconds.
- Retry 3: 180 seconds.
- After 3 failures, the webhook is deactivated.

Monitor webhook delivery status via the API and reactivate deactivated webhooks after fixing the issue. Implement idempotent handlers to tolerate duplicate deliveries.

## App Installation Flow Summary

The complete installation flow from merchant's perspective:

1. Merchant browses the BigCommerce App Marketplace.
2. Merchant clicks "Install" on the app.
3. BigCommerce displays the requested OAuth scopes and asks for confirmation.
4. Merchant confirms. BigCommerce redirects to the app's Auth Callback URL with the authorization code.
5. The app's server exchanges the code for an access token.
6. The app provisions the store -- creates database records, registers webhooks, sets defaults.
7. The app redirects the merchant to the app's main UI.
8. BigCommerce renders the app's UI inside an iframe in the admin panel.
9. Subsequent visits trigger the Load Callback with a signed JWT.
10. Uninstallation triggers the Uninstall Callback. The app cleans up store data.

## App Panel UI (BigDesign)

BigCommerce provides BigDesign, a React component library for building app UIs that match the BigCommerce admin panel's look and feel.

### Installation

```bash
npm install @bigcommerce/big-design @bigcommerce/big-design-theme @bigcommerce/big-design-icons
```

### Usage

Wrap the app in the `GlobalStyles` and theme provider:

```jsx
import { GlobalStyles } from '@bigcommerce/big-design';
import { theme } from '@bigcommerce/big-design-theme';
import { ThemeProvider } from 'styled-components';

function App() {
  return (
    <ThemeProvider theme={theme}>
      <GlobalStyles />
      {/* App content */}
    </ThemeProvider>
  );
}
```

BigDesign provides components for tables, forms, modals, panels, tabs, alerts, and typography that automatically match the BigCommerce admin style.

### Iframe Considerations

The app UI renders inside an iframe in the BigCommerce admin panel. Account for:

- **Content Security Policy:** The iframe's CSP is controlled by BigCommerce. Avoid inline scripts.
- **Responsive sizing:** The iframe height does not auto-adjust. Use the BigCommerce SDK's `window.postMessage` to communicate the required height.
- **Navigation:** Links should open in the iframe, not the parent frame. Use `target="_self"` and avoid `target="_blank"` unless opening external resources.
- **Same-origin restrictions:** The app and BigCommerce admin are on different origins. Use `postMessage` for cross-origin communication.

## OAuth Scopes Reference

Request only the scopes the app needs. Each scope grants access to specific API endpoints.

### Available Scopes

| Scope | Access |
|-------|--------|
| `store_v2_products` | Read/write products, categories, brands |
| `store_v2_products_read_only` | Read-only products, categories, brands |
| `store_v2_orders` | Read/write orders, order statuses |
| `store_v2_orders_read_only` | Read-only orders |
| `store_v2_customers` | Read/write customers, customer groups |
| `store_v2_customers_read_only` | Read-only customers |
| `store_v2_content` | Read/write pages, blog, redirects, scripts, widgets |
| `store_v2_content_read_only` | Read-only content |
| `store_v2_marketing` | Read/write coupons, gift certificates, banners |
| `store_v2_marketing_read_only` | Read-only marketing |
| `store_v2_information` | Read/write store settings |
| `store_v2_information_read_only` | Read-only store information |
| `store_cart` | Read/write carts |
| `store_cart_read_only` | Read-only carts |
| `store_checkout` | Read/write checkouts |
| `store_checkout_read_only` | Read-only checkouts |
| `store_channel_settings` | Read/write channel settings |
| `store_sites` | Read/write sites and routes |
| `store_storefront_api` | Create storefront API tokens |
| `store_storefront_api_customer_impersonation` | Create customer impersonation tokens |

Scopes with `_read_only` suffix grant only GET access. Scopes without the suffix grant full CRUD access.

### Scope Selection Strategy

Follow the principle of least privilege:

- Request read-only scopes unless the app must create, update, or delete resources.
- Group related scopes together. If the app manages orders and shipments, both require `store_v2_orders`.
- Document which scopes are needed and why in the app listing. Merchants are more likely to install apps with clear scope justifications.
- If scope requirements change after initial launch, existing installations must be re-authorized. The app detects insufficient scopes when API calls return 403 and prompts the merchant to re-authorize.

## Session Management

After the initial OAuth flow and subsequent load callbacks, the app must maintain user sessions.

### Session Strategy

1. On load callback, verify the JWT and extract the store hash and user ID.
2. Create a session (cookie-based or token-based) mapping to the store's access token.
3. Subsequent requests from the app panel iframe include the session identifier.
4. Validate the session on each request and use the associated store hash to route API calls.

### Session Security

- Set the `SameSite=None` and `Secure` attributes on session cookies. The app runs in a cross-origin iframe, so `SameSite=Lax` or `Strict` will block cookies.
- Set `HttpOnly` to prevent JavaScript access to the session cookie.
- Implement session expiration (e.g., 24 hours) and require re-authentication via the load callback.
- Store session data server-side (Redis, database), not in the cookie itself.

### Multi-User Support

BigCommerce stores can have multiple admin users. The load callback JWT includes the specific user's ID and email. Track per-user sessions so that multiple users can use the app simultaneously without session conflicts. Store user preferences and audit trails per user, not per store.
