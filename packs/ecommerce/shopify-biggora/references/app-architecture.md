# Shopify App Architecture

## Remix App Structure

The default Shopify app template uses Remix as the full-stack framework. The directory structure follows Remix conventions with Shopify-specific additions:

```
my-shopify-app/
  app/
    routes/
      app._index.tsx          # Main app page (embedded in admin)
      app.products.tsx        # Products management page
      app.settings.tsx        # App settings page
      auth.$.tsx              # OAuth callback handler
      auth.login/
        route.tsx             # Login page for non-embedded access
      webhooks.tsx            # Webhook handler route
    shopify.server.ts         # Shopify API client initialization
    root.tsx                  # Root layout
    entry.server.tsx          # Server entry point
  extensions/
    checkout-ui/              # Checkout UI extension
      src/
        Checkout.tsx
      shopify.extension.toml
    theme-app-extension/      # Theme app extension
      blocks/
        app-block.liquid
      shopify.extension.toml
  prisma/
    schema.prisma             # Database schema for session storage
  shopify.app.toml            # App manifest
  .env                        # Environment variables
  package.json
```

### Route Conventions

Routes under `app/routes/app.*` are embedded admin pages. The `app` prefix ensures Shopify authentication middleware runs. Routes outside this prefix (like `webhooks.tsx` and `auth.$.tsx`) handle unauthenticated or differently authenticated requests.

Each route exports a `loader` for GET requests and an `action` for POST/PUT/DELETE requests. The Shopify adapter provides authentication in both:

```typescript
// app/routes/app.products.tsx
import { json } from "@remix-run/node";
import type { LoaderFunctionArgs, ActionFunctionArgs } from "@remix-run/node";
import { authenticate } from "../shopify.server";

export async function loader({ request }: LoaderFunctionArgs) {
  const { admin } = await authenticate.admin(request);
  const response = await admin.graphql(`
    query {
      products(first: 10) {
        edges {
          node {
            id
            title
            status
          }
        }
      }
    }
  `);
  const { data } = await response.json();
  return json({ products: data.products.edges.map((e: any) => e.node) });
}

export async function action({ request }: ActionFunctionArgs) {
  const { admin } = await authenticate.admin(request);
  const formData = await request.formData();
  const title = formData.get("title") as string;

  const response = await admin.graphql(`
    mutation createProduct($input: ProductInput!) {
      productCreate(input: $input) {
        product { id title }
        userErrors { field message }
      }
    }
  `, {
    variables: { input: { title } },
  });

  const { data } = await response.json();
  return json({ product: data.productCreate.product });
}
```

## App Types

### Public Apps

Public apps are listed on the Shopify App Store and available to all Shopify merchants. Requirements:

- Register on the Shopify Partner Dashboard
- Implement OAuth for multi-tenant authentication
- Handle mandatory GDPR webhooks (customers/data_request, customers/redact, shop/redact)
- Pass the Shopify app review process
- Implement the Billing API for monetization (Shopify takes a revenue share)
- Support all Shopify plans (Basic, Shopify, Advanced, Plus)

Public apps receive an API key and API secret from the Partner Dashboard. These credentials drive the OAuth flow and webhook verification.

### Custom Apps

Custom apps serve a single merchant or organization. Two creation paths:

1. **From the store admin** -- The merchant creates the app directly in Settings > Apps and sales channels > Develop apps. The app receives permanent access tokens without OAuth. Suitable for stores that need API access for integrations.

2. **From the Partner Dashboard** -- The developer creates the app and installs it on a specific store. This path supports the same development workflow as public apps but skips the App Store listing.

Custom apps do not require the full OAuth flow. The access token is generated at installation and stored securely. Custom apps still must implement GDPR webhooks if they handle customer data.

### Private Apps (Legacy)

Private apps were the original mechanism for single-store API access. Shopify deprecated private app creation in January 2022. Existing private apps continue to function but cannot be created. Migrate legacy private apps to custom apps for continued support and access to newer API features.

## OAuth Flow

Public apps authenticate merchants through the OAuth 2.0 authorization code flow:

### Flow Steps

1. **Installation request** -- The merchant clicks "Install" on the App Store listing or a direct install link. Shopify redirects to the app's auth URL with the shop domain and a nonce.

2. **App redirects to Shopify** -- The app validates the request, generates a CSRF state parameter, and redirects the merchant to:
   ```
   https://{shop}.myshopify.com/admin/oauth/authorize?
     client_id={api_key}&
     scope={scopes}&
     redirect_uri={redirect_uri}&
     state={nonce}
   ```

3. **Merchant grants access** -- Shopify displays the permission prompt. The merchant approves the requested scopes.

4. **Shopify redirects back** -- Shopify redirects to the app's callback URL with an authorization code and HMAC signature.

5. **Token exchange** -- The app verifies the HMAC, validates the state parameter, and exchanges the authorization code for an access token:
   ```
   POST https://{shop}.myshopify.com/admin/oauth/access_token
   {
     "client_id": "{api_key}",
     "client_secret": "{api_secret}",
     "code": "{authorization_code}"
   }
   ```

6. **Store the token** -- The app stores the access token in a session storage backend (database, Redis, etc.) associated with the shop domain.

### Offline vs Online Tokens

- **Offline access tokens** -- Persist indefinitely until the app is uninstalled or scopes change. Used for background jobs, webhooks, and cron tasks. Requested by default.
- **Online access tokens** -- Scoped to the logged-in user and expire after a session timeout. Used for user-specific operations where the app should respect individual staff permissions. Requested by adding `&grant_options[]=per-user` to the authorization URL.

The `@shopify/shopify-app-remix` package manages both token types. Configure the auth strategy in `shopify.server.ts`:

```typescript
import "@shopify/shopify-app-remix/adapters/node";
import { shopifyApp } from "@shopify/shopify-app-remix/server";
import { PrismaSessionStorage } from "@shopify/shopify-app-session-storage-prisma";
import prisma from "./db.server";

const shopify = shopifyApp({
  apiKey: process.env.SHOPIFY_API_KEY!,
  apiSecretKey: process.env.SHOPIFY_API_SECRET!,
  appUrl: process.env.SHOPIFY_APP_URL!,
  scopes: process.env.SCOPES!.split(","),
  authPathPrefix: "/auth",
  sessionStorage: new PrismaSessionStorage(prisma),
  isEmbeddedApp: true,
  future: {
    unstable_newEmbeddedAuthStrategy: true,
  },
});

export default shopify;
export const authenticate = shopify.authenticate;
export const login = shopify.login;
```

## App Bridge 4.x

App Bridge is the JavaScript library that enables Shopify apps to embed within the Shopify Admin. Version 4.x is a major shift from previous versions:

### Key Changes in 4.x

- **CDN-loaded** -- No npm package to install. App Bridge loads from a script tag that Shopify injects into the admin iframe.
- **Direct API access** -- Use `shopify.graphql()` to make authenticated API calls directly from the browser without routing through the app server.
- **Session tokens** -- Automatically managed. Use `shopify.idToken()` to get a JWT for server-side verification.
- **Navigation** -- `shopify.navigation.redirect()` replaces the old `Redirect` action.
- **Resource Picker** -- `shopify.resourcePicker()` opens the product/collection/customer picker modal.
- **Modals** -- Use `<ui-modal>` custom elements for modal dialogs.
- **Toast** -- Use `shopify.toast.show()` for notification toasts.

### Using App Bridge in Remix

The Remix template includes App Bridge automatically via the `<script src="https://cdn.shopify.com/shopifycloud/app-bridge.js"></script>` tag in the root layout. Access it through the global `shopify` object:

```typescript
// Client-side component
function ProductPicker() {
  const handlePick = async () => {
    const selected = await shopify.resourcePicker({
      type: "product",
      multiple: true,
    });
    if (selected) {
      console.log("Selected products:", selected);
    }
  };

  return <button onClick={handlePick}>Select Products</button>;
}
```

### Direct Admin API Access

App Bridge 4.x allows GraphQL queries directly from the client without a server round-trip:

```typescript
const response = await shopify.graphql(`
  query {
    shop { name myshopifyDomain }
  }
`);
```

This simplifies apps that primarily read data. Write operations should still go through the server for validation and business logic.

## Authenticated vs Unauthenticated Access

### Authenticated Contexts

Shopify provides several authentication contexts, each suited for a different access pattern:

- **`authenticate.admin(request)`** -- Verifies the session token for embedded admin requests. Returns the admin API client, session, and CORS headers.
- **`authenticate.webhook(request)`** -- Verifies the HMAC signature on incoming webhooks. Returns the topic, shop, and payload.
- **`authenticate.public.appProxy(request)`** -- Verifies the signature on app proxy requests from the storefront. Returns the session and liquid response helpers.
- **`authenticate.public.checkout(request)`** -- Verifies requests from checkout extensions.

### Unauthenticated Access

Some endpoints must be accessible without Shopify authentication:

- **Health check endpoints** -- Used by load balancers and monitoring systems.
- **External API endpoints** -- If the app exposes an API for third-party integrations, authenticate with API keys or other mechanisms separate from Shopify.
- **Static assets** -- CSS, JavaScript, and images served directly.

Use `authenticate.public()` for endpoints that need to verify Shopify origin without requiring a session.

## App Proxy Setup

App proxies allow an app to serve content on the merchant's storefront under the store's domain. Shopify forwards requests from a storefront URL path to the app server.

### Configuration

Define the proxy in `shopify.app.toml`:

```toml
[app_proxy]
url = "https://my-app.example.com/proxy"
subpath = "apps"
prefix = "my-app"
```

This maps `https://{shop}.myshopify.com/apps/my-app/*` to `https://my-app.example.com/proxy/*`.

### Request Verification

Shopify signs proxy requests with query parameters (`signature`, `timestamp`, `shop`, etc.). Verify the signature before processing:

```typescript
export async function loader({ request }: LoaderFunctionArgs) {
  const { session, liquid } = await authenticate.public.appProxy(request);

  // Return Liquid content rendered in the theme
  return liquid("Hello, {{ shop.name }}! Your loyalty points: {{ app.metafields.loyalty.points }}");

  // Or return JSON for AJAX requests
  // return json({ points: 150 });
}
```

### Use Cases

- **Customer-facing features** -- Loyalty dashboards, wishlists, product customizers
- **Dynamic content** -- Personalized recommendations, custom product pages
- **API endpoints for theme JavaScript** -- AJAX calls from theme Liquid/JavaScript that need app server logic

## Scopes and Access Tokens

### Scope Categories

Scopes define what resources the app can read or write. Request the minimum scopes necessary:

- **Read scopes** -- `read_products`, `read_orders`, `read_customers`, `read_inventory`, `read_fulfillments`
- **Write scopes** -- `write_products`, `write_orders`, `write_customers`, `write_inventory`, `write_fulfillments`
- **Specialized scopes** -- `read_content` (pages, blogs), `read_themes`, `write_price_rules`, `read_shipping`, `write_payment_terms`
- **Protected scopes** -- Some scopes (like `read_all_orders`) require Shopify approval before use

### Scope Changes

When an app updates its required scopes, Shopify prompts the merchant to re-authorize. The `@shopify/shopify-app-remix` package detects scope mismatches and triggers re-authorization automatically.

Define scopes in `shopify.app.toml`:

```toml
[access_scopes]
scopes = "read_products,write_products,read_orders,write_fulfillments"
```

### Token Security

- Store access tokens encrypted at rest
- Never log access tokens
- Never expose tokens to the client side
- Use session storage adapters that handle encryption (`@shopify/shopify-app-session-storage-prisma`, `@shopify/shopify-app-session-storage-redis`)
- Implement the `app/uninstalled` webhook to clean up stored sessions when a merchant uninstalls

## Session Management

The `@shopify/shopify-app-remix` package abstracts session management. Sessions are stored in a backend (Prisma/PostgreSQL, Redis, MongoDB, MySQL, or a custom adapter) and contain:

- **Shop domain** -- The `.myshopify.com` domain
- **Access token** -- The encrypted OAuth token
- **Scope** -- The granted scopes
- **Expiry** -- For online tokens, the expiration timestamp
- **User ID** -- For online tokens, the staff member ID

### Session Storage Adapters

Choose a storage adapter based on the deployment environment:

```typescript
// Prisma (PostgreSQL, MySQL, SQLite)
import { PrismaSessionStorage } from "@shopify/shopify-app-session-storage-prisma";
const storage = new PrismaSessionStorage(prisma);

// Redis
import { RedisSessionStorage } from "@shopify/shopify-app-session-storage-redis";
const storage = new RedisSessionStorage("redis://localhost:6379");

// MongoDB
import { MongoDBSessionStorage } from "@shopify/shopify-app-session-storage-mongodb";
const storage = new MongoDBSessionStorage("mongodb://localhost:27017", "shopify-app");
```

### Session Lifecycle

1. **Creation** -- Session created during OAuth token exchange
2. **Retrieval** -- Session loaded on each authenticated request via the session token's shop and user claims
3. **Update** -- Session updated when tokens are refreshed or scopes change
4. **Deletion** -- Session deleted on app uninstall (triggered by the `app/uninstalled` webhook)

Clean up stale sessions periodically. Implement the `app/uninstalled` webhook handler to delete sessions immediately when a merchant uninstalls:

```typescript
// app/routes/webhooks.tsx
import type { ActionFunctionArgs } from "@remix-run/node";
import { authenticate } from "../shopify.server";
import db from "../db.server";

export async function action({ request }: ActionFunctionArgs) {
  const { topic, shop, payload } = await authenticate.webhook(request);

  switch (topic) {
    case "APP_UNINSTALLED":
      // Clean up shop data and sessions
      await db.session.deleteMany({ where: { shop } });
      break;
    case "CUSTOMERS_DATA_REQUEST":
      // Return customer data per GDPR
      break;
    case "CUSTOMERS_REDACT":
      // Delete customer data per GDPR
      break;
    case "SHOP_REDACT":
      // Delete shop data per GDPR
      break;
  }

  return new Response(null, { status: 200 });
}
```
