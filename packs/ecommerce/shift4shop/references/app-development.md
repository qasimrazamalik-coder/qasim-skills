# Shift4Shop App Development

## Developer Portal

The Shift4Shop Developer Portal is the central hub for app registration, API key management, and documentation access.

### Account Setup

1. Navigate to the Shift4Shop Developer Portal (devportal.shift4shop.com).
2. Create a developer account with a valid email address.
3. Verify the email and complete the developer profile.
4. Accept the developer terms of service.

The developer account is separate from a merchant store account. A single developer account can manage multiple registered apps.

### App Registration

Register a new app to obtain OAuth credentials:

1. Log in to the Developer Portal.
2. Click "Create New App".
3. Fill in app details:
   - **App Name** -- Display name shown to merchants.
   - **App Description** -- Clear description of functionality.
   - **App URL** -- The app's primary URL.
   - **Redirect URI(s)** -- OAuth callback URL(s) for the authorization flow. Must use HTTPS.
   - **App Icon** -- 128x128 pixel icon in PNG or JPG format.
   - **Category** -- Select the most relevant app category.
4. Select required API permission scopes.
5. Submit the registration.

The portal issues a **Client ID** and **Client Secret** upon registration. Store the Client Secret securely -- it is shown only once and cannot be retrieved later.

### Permission Scopes

Request only the minimum scopes required for the app's functionality:

| Scope | Access |
|-------|--------|
| products | Read/write products, variants, options, images |
| orders | Read/write orders, shipments, transactions |
| customers | Read/write customer accounts, addresses |
| categories | Read/write product categories |
| manufacturers | Read/write brand/manufacturer data |
| crm | Read/write CRM records |
| webhooks | Create/manage webhook subscriptions |
| store_settings | Read store configuration (read-only) |

Merchants see the requested scopes during the OAuth authorization step and can reject apps that request excessive permissions.

## OAuth Flow Implementation

### Authorization Code Flow

Implement the full OAuth 2.0 authorization code flow for public apps:

```javascript
const express = require('express');
const axios = require('axios');
const crypto = require('crypto');
const app = express();

const CLIENT_ID = process.env.SHIFT4SHOP_CLIENT_ID;
const CLIENT_SECRET = process.env.SHIFT4SHOP_CLIENT_SECRET;
const REDIRECT_URI = process.env.SHIFT4SHOP_REDIRECT_URI;

// Step 1: Redirect merchant to authorization page
app.get('/auth/install', (req, res) => {
  const state = crypto.randomBytes(16).toString('hex');
  // Store state in session for CSRF verification
  req.session.oauthState = state;

  const authUrl = new URL('https://apirest.3dcart.com/oauth/authorize');
  authUrl.searchParams.set('client_id', CLIENT_ID);
  authUrl.searchParams.set('redirect_uri', REDIRECT_URI);
  authUrl.searchParams.set('response_type', 'code');
  authUrl.searchParams.set('state', state);

  res.redirect(authUrl.toString());
});

// Step 2: Handle OAuth callback
app.get('/auth/callback', async (req, res) => {
  const { code, state } = req.query;

  // Verify state parameter to prevent CSRF
  if (state !== req.session.oauthState) {
    return res.status(403).send('Invalid state parameter');
  }

  try {
    // Step 3: Exchange authorization code for access token
    const tokenResponse = await axios.post(
      'https://apirest.3dcart.com/oauth/token',
      new URLSearchParams({
        grant_type: 'authorization_code',
        code: code,
        client_id: CLIENT_ID,
        client_secret: CLIENT_SECRET,
        redirect_uri: REDIRECT_URI,
      }),
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
    );

    const { access_token, refresh_token, expires_in } = tokenResponse.data;

    // Store tokens securely (encrypted, in database)
    await storeTokens(req.session.storeUrl, {
      accessToken: access_token,
      refreshToken: refresh_token,
      expiresAt: Date.now() + expires_in * 1000,
    });

    res.redirect('/dashboard');
  } catch (error) {
    console.error('OAuth token exchange failed:', error.response?.data);
    res.status(500).send('Authentication failed');
  }
});
```

### Token Refresh

Access tokens expire after 24 hours. Implement automatic token refresh:

```javascript
async function getValidAccessToken(storeUrl) {
  const tokens = await getStoredTokens(storeUrl);

  // Refresh if token expires within 5 minutes
  if (tokens.expiresAt - Date.now() < 5 * 60 * 1000) {
    const response = await axios.post(
      'https://apirest.3dcart.com/oauth/token',
      new URLSearchParams({
        grant_type: 'refresh_token',
        refresh_token: tokens.refreshToken,
        client_id: CLIENT_ID,
        client_secret: CLIENT_SECRET,
      }),
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
    );

    const { access_token, refresh_token, expires_in } = response.data;

    await storeTokens(storeUrl, {
      accessToken: access_token,
      refreshToken: refresh_token,
      expiresAt: Date.now() + expires_in * 1000,
    });

    return access_token;
  }

  return tokens.accessToken;
}
```

### API Client Wrapper

Build a reusable API client with automatic authentication and rate limit handling:

```javascript
const axios = require('axios');

class Shift4ShopAPIClient {
  constructor(storeUrl, getAccessToken) {
    this.storeUrl = storeUrl;
    this.getAccessToken = getAccessToken;
    this.client = axios.create({
      baseURL: `${storeUrl}/3dCartWebAPI/v2`,
      headers: { 'Content-Type': 'application/json' },
    });

    this.client.interceptors.request.use(async (config) => {
      const token = await this.getAccessToken();
      config.headers.Authorization = `Bearer ${token}`;
      return config;
    });

    this.client.interceptors.response.use(null, async (error) => {
      if (error.response?.status === 429) {
        const retryAfter = parseInt(
          error.response.headers['retry-after'] || '30',
          10
        );
        await new Promise((r) => setTimeout(r, retryAfter * 1000));
        return this.client.request(error.config);
      }
      throw error;
    });
  }

  async getProducts(params = {}) {
    const response = await this.client.get('/Products', { params });
    return response.data;
  }

  async getOrders(params = {}) {
    const response = await this.client.get('/Orders', { params });
    return response.data;
  }

  async updateOrder(orderId, data) {
    const response = await this.client.put(`/Orders/${orderId}`, [data]);
    return response.data;
  }
}
```

## Template Customization

### Core Template Engine

The Shift4Shop Core Template Engine renders storefronts using HTML templates with platform-specific tags. Templates control page layout, product display, navigation, and checkout flow.

### Template Tag Reference

Template tags use bracket syntax: `[tag_name]`. Common tags:

**Product Tags**:

| Tag | Output |
|-----|--------|
| `[product_name]` | Product title |
| `[product_price]` | Current price |
| `[product_saleprice]` | Sale price (if on sale) |
| `[product_sku]` | SKU code |
| `[product_description]` | Full description |
| `[product_shortdescription]` | Short description |
| `[thumbnail]` | Product thumbnail image tag |
| `[product_image]` | Full-size product image tag |
| `[add_to_cart]` | Add-to-cart form |
| `[product_options]` | Product options selectors |
| `[product_stock]` | Stock quantity |
| `[product_weight]` | Product weight |
| `[product_brand]` | Manufacturer/brand name |

**Layout Tags**:

| Tag | Output |
|-----|--------|
| `[store_name]` | Store name |
| `[store_logo]` | Store logo image |
| `[main_menu]` | Primary navigation |
| `[search_box]` | Search form |
| `[cart_contents]` | Mini cart summary |
| `[breadcrumbs]` | Breadcrumb navigation |
| `[footer]` | Footer content |
| `[head_tags]` | Required head elements |

**Conditional Tags**:

```html
[if product_saleprice]
  <div class="sale-badge">SALE</div>
  <span class="original">[product_price]</span>
  <span class="sale">[product_saleprice]</span>
[else]
  <span class="regular">[product_price]</span>
[/if]

[if product_stock > 0]
  <span class="in-stock">In Stock ([product_stock] available)</span>
[else]
  <span class="out-of-stock">Out of Stock</span>
[/if]
```

### Theme File Structure

```
/themes/{theme-name}/
  frame.html           -- Master layout (header, footer, nav)
  home.html            -- Homepage content area
  product.html         -- Product detail page
  listing.html         -- Category/search listing
  cart.html            -- Shopping cart
  checkout.html        -- Checkout pages
  registration.html    -- Customer registration
  login.html           -- Customer login
  /assets/
    /css/
      styles.css       -- Main stylesheet
      responsive.css   -- Mobile/responsive styles
    /js/
      custom.js        -- Custom JavaScript
    /images/
      logo.png         -- Theme images
```

### Editing Templates

**Admin Editor**: Navigate to Design > Themes > Edit Template (HTML). Select a template file from the dropdown. The editor provides syntax highlighting and a save button. Changes apply immediately to the live store.

**FTP Access**: Connect via FTP to access theme files directly. FTP credentials are in the admin under Settings > FTP Settings. Use FTP for batch editing, local development with preferred editors, and version control workflows.

### Custom CSS Patterns

Add custom CSS in the theme's stylesheet or inject via the frame.html template:

```css
/* Product card hover effect */
.product-card {
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  border-radius: 8px;
  overflow: hidden;
}

.product-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

/* Responsive product grid */
.product-listing {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 24px;
  padding: 16px 0;
}

@media (max-width: 640px) {
  .product-listing {
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }
}
```

## JavaScript SDK

Shift4Shop provides a lightweight JavaScript SDK for client-side store interactions:

```html
<script src="https://cdn.shift4shop.com/sdk/v1/shift4shop-sdk.min.js"></script>
<script>
  // Initialize the SDK
  Shift4Shop.init({
    storeUrl: window.location.origin
  });

  // Add to cart programmatically
  Shift4Shop.cart.add({
    catalogId: 1001,
    quantity: 1,
    options: { Color: 'Red' }
  }).then(function(response) {
    console.log('Added to cart:', response);
    Shift4Shop.cart.updateMiniCart();
  });

  // Get cart contents
  Shift4Shop.cart.get().then(function(cart) {
    console.log('Cart items:', cart.items);
    console.log('Cart total:', cart.total);
  });
</script>
```

The SDK handles CSRF tokens and session management automatically. Use it for client-side features like quick-add buttons, wishlist functionality, and cart drawers.

## Custom Modules

Build custom modules for server-side or client-side functionality:

### Client-Side Modules

Inject JavaScript modules via template files for custom storefront behavior. Use safe DOM manipulation methods -- set `textContent` for plain text or use `createElement` and `appendChild` for structured content. Avoid setting raw HTML from untrusted sources to prevent XSS vulnerabilities:

```javascript
// Custom product quick-view modal using safe DOM methods
(function() {
  document.querySelectorAll('.quick-view-btn').forEach(function(btn) {
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      var productId = this.dataset.productId;

      // Fetch product data as JSON from a safe server endpoint
      fetch('/api/products/' + encodeURIComponent(productId))
        .then(function(response) { return response.json(); })
        .then(function(product) {
          var modal = document.getElementById('quick-view-modal');
          var body = modal.querySelector('.modal-body');

          // Clear previous content safely
          while (body.firstChild) {
            body.removeChild(body.firstChild);
          }

          // Build DOM elements safely
          var title = document.createElement('h2');
          title.textContent = product.name;
          body.appendChild(title);

          var price = document.createElement('p');
          price.className = 'product-price';
          price.textContent = '$' + product.price.toFixed(2);
          body.appendChild(price);

          var desc = document.createElement('p');
          desc.textContent = product.shortDescription;
          body.appendChild(desc);

          modal.classList.add('active');
        });
    });
  });

  document.querySelector('.modal-close').addEventListener('click', function() {
    document.getElementById('quick-view-modal').classList.remove('active');
  });
})();
```

### Server-Side Integration Modules

Build external services that interact with the store via the REST API:

```javascript
// Order fulfillment module
const cron = require('node-cron');

// Run every 5 minutes
cron.schedule('*/5 * * * *', async () => {
  const apiClient = new Shift4ShopAPIClient(STORE_URL, getAccessToken);

  // Fetch new orders
  const newOrders = await apiClient.getOrders({
    orderstatus: 1,
    limit: 50,
  });

  for (const order of newOrders) {
    try {
      // Push to fulfillment provider
      const tracking = await fulfillmentProvider.createShipment(order);

      // Update order with tracking info
      await apiClient.updateOrder(order.OrderID, {
        OrderStatusID: 4,
        ShipmentList: [
          {
            ShipmentID: 1,
            TrackingCode: tracking.trackingNumber,
            ShipmentDate: new Date().toISOString(),
          },
        ],
      });
    } catch (error) {
      console.error(`Failed to process order ${order.OrderID}:`, error);
    }
  }
});
```

## Integration Best Practices

### Security

- Encrypt OAuth tokens at rest in the database.
- Validate the `state` parameter in OAuth callbacks to prevent CSRF attacks.
- Verify webhook signatures using HMAC-SHA256.
- Never expose Client Secret, Private Key, or access tokens in client-side code.
- Use HTTPS for all redirect URIs and webhook endpoints.
- Use safe DOM manipulation methods (`textContent`, `createElement`, `appendChild`) instead of setting raw HTML from API responses to prevent XSS.

### Performance

- Cache product and category data locally to reduce API calls.
- Use the `lastupdatestart` filter for incremental data synchronization.
- Batch related operations and process them sequentially with rate limit awareness.
- Use `countonly=true` before paginating large datasets to estimate processing time.

### Reliability

- Implement automatic token refresh with a buffer before expiration.
- Handle rate limit responses (429) with exponential backoff.
- Log all API errors with request details for debugging.
- Design webhook handlers to be idempotent -- processing the same event twice must produce the same result.
- Implement dead-letter queues for failed webhook processing.

### Data Handling

- Always wrap request bodies in arrays (API v2 convention).
- Include the resource ID in update payloads (e.g., `CatalogID` for products).
- Parse dates as ISO 8601 strings without timezone assumptions.
- Handle empty arrays in responses gracefully -- an empty result set is a valid response.
