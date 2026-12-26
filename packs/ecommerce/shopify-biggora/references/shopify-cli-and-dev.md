# Shopify CLI and Development Environment

## Shopify CLI 3.x

Shopify CLI is the command-line tool for creating, developing, testing, and deploying Shopify apps and extensions. Version 3.x is distributed as an npm package and replaces the older Ruby-based CLI.

### Installation

```bash
# Install globally
npm install -g @shopify/cli

# Or use npx without global installation
npx shopify app init
```

Verify installation:

```bash
shopify version
```

### Core Commands

#### App Initialization

```bash
# Create a new app from the Remix template
shopify app init

# Create with a specific template
shopify app init --template https://github.com/Shopify/shopify-app-template-remix

# Initialize in a specific directory
shopify app init --path my-app-directory
```

The `init` command prompts for:
- App name
- Template (Remix is the default and recommended choice)
- Package manager (npm, yarn, pnpm)

#### Local Development

```bash
# Start local development server with tunnel
shopify app dev

# Use a specific store
shopify app dev --store my-dev-store.myshopify.com

# Reset app configuration (useful when switching between stores)
shopify app dev --reset

# Skip tunnel creation (use your own tunnel)
shopify app dev --no-tunnel
```

The `shopify app dev` command:
1. Authenticates with the Partner Dashboard
2. Creates or updates the app in the Partner Dashboard
3. Sets up a Cloudflare tunnel (default) or uses a provided tunnel URL
4. Configures the app URL and redirect URLs
5. Installs the app on the specified dev store
6. Starts the local Remix server with hot reload
7. Watches extension directories for changes

#### Extension Generation

```bash
# Generate a new extension (interactive prompts)
shopify app generate extension

# Generate a specific extension type
shopify app generate extension --type checkout_ui
shopify app generate extension --type theme_app_extension
shopify app generate extension --type product_discount
shopify app generate extension --type admin_action
```

Available extension types:
- `checkout_ui` -- Checkout UI extension
- `theme_app_extension` -- Theme app extension
- `product_discount` -- Product discount function
- `order_discount` -- Order discount function
- `shipping_discount` -- Shipping discount function
- `payment_customization` -- Payment customization function
- `delivery_customization` -- Delivery customization function
- `cart_transform` -- Cart transform function
- `admin_action` -- Admin action extension
- `admin_block` -- Admin block extension
- `admin_link` -- Admin link extension
- `web_pixel` -- Web pixel extension

#### Deployment

```bash
# Deploy extensions and update app configuration
shopify app deploy

# Deploy with a specific version message
shopify app deploy --message "v1.2.0 - Added checkout extension"

# Force deploy without confirmation
shopify app deploy --force
```

The `deploy` command:
1. Builds all extensions
2. Uploads extension bundles to Shopify
3. Updates the app configuration on the Partner Dashboard
4. Creates a new app version

#### Other Commands

```bash
# View app information
shopify app info

# List available extension types
shopify app generate extension --help

# Open the app in the browser
shopify app open

# View environment variables
shopify app env show

# Pull environment variables from the Partner Dashboard
shopify app env pull

# Push local configuration to the Partner Dashboard
shopify app config push

# Link to an existing app on the Partner Dashboard
shopify app config link
```

## Development Store Setup

Development stores are free Shopify stores for app testing. They provide full access to Shopify features without a paid plan.

### Creating a Development Store

1. Log in to the [Shopify Partner Dashboard](https://partners.shopify.com)
2. Navigate to Stores > Add store
3. Select "Development store"
4. Choose the store type:
   - **Development store** -- For building and testing apps. Cannot process real payments.
   - **Managed development store** -- Created for a specific client. Can be transferred to the client.
5. Set the store name, password, and address
6. Select "Create development store"

### Configuring the Development Store

After creation, configure the store for testing:

- **Enable test payments** -- Settings > Payments > Activate Shopify payments in test mode (or use Bogus Gateway)
- **Add test products** -- Use the admin to create products or import sample data
- **Enable checkout extensibility** -- Settings > Checkout > Customize checkout (required for checkout extensions)
- **Staff accounts** -- Add staff accounts for testing multi-user scenarios
- **Enable developer preview** -- Settings > Developer preview > Enable unstable API version (for testing new API features)

### Test Data

Seed the development store with test data:
- Products with variants, images, and metafields
- Customers with addresses and order history
- Draft orders and completed orders
- Collections (manual and automated)
- Discount codes and automatic discounts

Use the Admin API or Shopify CLI to create test data programmatically.

## Local Development with `shopify app dev`

### Tunnel Configuration

By default, `shopify app dev` creates a Cloudflare tunnel. The tunnel URL changes each time unless a custom tunnel is used.

#### Using a Custom Tunnel

For stable tunnel URLs, use ngrok or Cloudflare Argo:

```bash
# Start ngrok in a separate terminal
ngrok http 3000

# Start the app without the built-in tunnel
shopify app dev --no-tunnel

# Set the tunnel URL in the app config
# Or provide it during `shopify app dev` when prompted
```

For ngrok with a stable domain (requires a paid plan):

```bash
ngrok http 3000 --domain=my-app.ngrok-free.app
```

#### Tunnel URL in App Configuration

When the tunnel URL changes, `shopify app dev` automatically updates:
- The app URL in the Partner Dashboard
- The allowed redirection URLs
- The app proxy URL (if configured)

### Theme App Extension Preview

Theme app extensions have a dedicated preview mode:

```bash
# Start the dev server
shopify app dev

# The CLI outputs a preview URL for theme extensions:
# https://{shop}.myshopify.com/?preview_theme_id={id}&pb=0
```

Navigate to the theme editor on the development store to see app blocks and embed blocks in real time.

### Hot Reload

- **Remix routes** -- Hot module replacement via Vite. Changes to route files, components, and server code reload automatically.
- **Extensions** -- File changes trigger automatic rebuilds. The extension preview updates within seconds.
- **Shopify Functions** -- Require a manual rebuild (`shopify app function build`) since they compile to Wasm.

## Environment Variables

### Required Variables

The minimum environment variables for a Shopify Remix app:

```env
SHOPIFY_API_KEY=your_api_key
SHOPIFY_API_SECRET=your_api_secret
SHOPIFY_APP_URL=https://your-tunnel-url.trycloudflare.com
SCOPES=read_products,write_products,read_orders
```

### Variable Management

- **Local development** -- Store variables in `.env` at the project root. The `.env` file is gitignored by default.
- **Production** -- Set variables through the hosting provider (Heroku config vars, Vercel environment variables, Railway variables, Fly.io secrets).
- **CLI-managed** -- `shopify app env pull` downloads the current API key and secret from the Partner Dashboard into `.env`.

### Additional Variables

```env
# Database URL for session storage
DATABASE_URL=postgresql://user:password@localhost:5432/shopify_app

# Port for local development
PORT=3000

# Node environment
NODE_ENV=development

# Shopify API version (optional, defaults to latest stable)
SHOPIFY_API_VERSION=2025-01

# App-specific configuration
APP_BILLING_PLAN_NAME=Premium
APP_BILLING_AMOUNT=9.99
```

## App Versioning and Deployment

### Version Management

Each `shopify app deploy` creates a new app version. Versions are immutable snapshots of:
- Extension source code (compiled and bundled)
- App configuration from `shopify.app.toml`
- Webhook subscriptions
- App proxy settings

### Deployment Pipeline

A typical deployment pipeline:

1. **Development** -- `shopify app dev` with a development store
2. **Staging** -- Deploy to a staging environment, test with a separate development store
3. **Production** -- `shopify app deploy` to create a new version, release to merchants

### Release Management

```bash
# Deploy a new version
shopify app deploy --message "v2.0.0 - Checkout extension update"

# View deployed versions
shopify app versions list
```

App versions do not automatically roll out to all merchants. Extensions update immediately on deploy. The app server (Remix) must be deployed separately to the hosting provider.

### Hosting Options

Common hosting platforms for Shopify Remix apps:

- **Heroku** -- `Procfile` with `web: npm run start`. Automatic SSL.
- **Fly.io** -- `fly.toml` configuration. Global edge deployment. Shopify recommends this.
- **Vercel** -- Remix adapter for Vercel. Serverless functions.
- **Railway** -- One-click deploys from GitHub. Managed PostgreSQL for session storage.
- **Render** -- Docker or native Node.js deployment. Free tier available.
- **AWS/GCP/Azure** -- Full control. Requires managing infrastructure, SSL, and scaling.

## Debug Logging

### Enable Verbose Logging

```bash
# Run with debug output
DEBUG=* shopify app dev

# Filter to Shopify-specific debug logs
DEBUG=shopify:* shopify app dev
```

### Remix Debugging

```typescript
// In shopify.server.ts, enable API logging
const shopify = shopifyApp({
  // ...config
  logger: {
    level: "debug",
    httpRequests: true,   // Log all API requests
    timestamps: true,
  },
});
```

### Extension Debugging

- **Checkout extensions** -- Use `console.log()` in extension code. View logs in the browser developer tools under the extension iframe.
- **Shopify Functions** -- Use STDERR output for debugging. Run functions locally with test input:

```bash
# Test a function with sample input
shopify app function run --path extensions/product-discount

# Build and preview
shopify app function build --path extensions/product-discount
```

### Common Issues and Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| Tunnel URL mismatch | App URL in Partner Dashboard does not match local tunnel | Run `shopify app dev --reset` |
| OAuth redirect error | Redirect URL not whitelisted | Check allowed redirect URLs in Partner Dashboard |
| Extension not loading | Extension not deployed or app not installed | Run `shopify app dev` to install and preview |
| Session not found | Session storage empty or misconfigured | Check database connection, run migrations |
| API version error | Using deprecated API version | Update `SHOPIFY_API_VERSION` in `.env` |
| CORS errors | App Bridge not loaded correctly | Verify the app is loaded in the embedded admin context |
| Rate limit exceeded | Too many API calls during development | Add delays between bulk operations, check throttle status |
