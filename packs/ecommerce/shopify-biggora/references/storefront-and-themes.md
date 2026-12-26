# Storefront and Theme Development

## Theme App Extensions

Theme App Extensions allow apps to inject functionality into Online Store 2.0 themes without modifying theme code directly. Merchants add, configure, and position app content through the theme editor.

### Extension Types

- **App blocks** -- Rendered within theme sections. Merchants drag app blocks into any section that supports blocks. Ideal for product reviews, trust badges, countdown timers, related products widgets.
- **App embed blocks** -- Loaded globally across the entire storefront. Not tied to a specific section. Ideal for chat widgets, analytics scripts, accessibility overlays, notification popups.

### Creating a Theme App Extension

Generate the extension:

```bash
shopify app generate extension --type theme_app_extension
```

This creates the directory structure:

```
extensions/theme-app-extension/
  blocks/
    star-rating.liquid        # App block
  snippets/
    helper.liquid              # Shared Liquid snippets
  assets/
    app.css                    # Stylesheets
    app.js                     # JavaScript
  locales/
    en.default.json            # Translations
  shopify.extension.toml       # Extension configuration
```

### Extension Configuration

```toml
# shopify.extension.toml
api_version = "2025-01"
type = "theme_app_extension"

[extensions.targeting]
handle = "my-theme-extension"
```

### App Block Definition

```liquid
{% comment %} blocks/star-rating.liquid {% endcomment %}

{% schema %}
{
  "name": "Star Rating",
  "target": "section",
  "stylesheet": "app.css",
  "javascript": "app.js",
  "settings": [
    {
      "type": "range",
      "id": "max_stars",
      "label": "Maximum stars",
      "min": 1,
      "max": 10,
      "step": 1,
      "default": 5
    },
    {
      "type": "color",
      "id": "star_color",
      "label": "Star color",
      "default": "#FFD700"
    },
    {
      "type": "checkbox",
      "id": "show_count",
      "label": "Show review count",
      "default": true
    }
  ]
}
{% endschema %}

<div class="star-rating" data-product-id="{{ product.id }}" data-max-stars="{{ block.settings.max_stars }}">
  <div class="star-rating__stars" style="--star-color: {{ block.settings.star_color }};">
    {% for i in (1..block.settings.max_stars) %}
      <span class="star-rating__star" data-value="{{ i }}">&#9733;</span>
    {% endfor %}
  </div>
  {% if block.settings.show_count %}
    <span class="star-rating__count">
      {{ product.metafields.reviews.count | default: 0 }} reviews
    </span>
  {% endif %}
</div>
```

### App Embed Block Definition

```liquid
{% comment %} blocks/chat-widget.liquid {% endcomment %}

{% schema %}
{
  "name": "Chat Widget",
  "target": "body",
  "stylesheet": "chat.css",
  "javascript": "chat.js",
  "settings": [
    {
      "type": "text",
      "id": "welcome_message",
      "label": "Welcome message",
      "default": "How can we help you today?"
    },
    {
      "type": "select",
      "id": "position",
      "label": "Widget position",
      "options": [
        { "value": "bottom-right", "label": "Bottom right" },
        { "value": "bottom-left", "label": "Bottom left" }
      ],
      "default": "bottom-right"
    }
  ]
}
{% endschema %}

<div id="chat-widget"
     class="chat-widget chat-widget--{{ block.settings.position }}"
     data-welcome="{{ block.settings.welcome_message }}"
     data-shop="{{ shop.permanent_domain }}">
</div>
```

## Online Store 2.0 Architecture

Online Store 2.0 introduced a modular theme architecture based on sections and blocks.

### Sections

Sections are reusable, configurable modules that make up a page layout. Each section can contain multiple blocks. Theme sections live in `sections/` and are referenced in templates:

```json
{
  "sections": {
    "header": { "type": "header" },
    "main": { "type": "main-product" },
    "reviews": { "type": "apps" },
    "footer": { "type": "footer" }
  },
  "order": ["header", "main", "reviews", "footer"]
}
```

The `"apps"` section type is a special container that holds app blocks. Merchants can add app blocks from any installed app into this section.

### JSON Templates

Online Store 2.0 uses JSON templates instead of Liquid templates for page structure. JSON templates define which sections appear and their configuration:

```json
{
  "name": "Product",
  "sections": {
    "main": {
      "type": "main-product",
      "settings": {
        "show_vendor": true
      },
      "blocks": {
        "title": { "type": "title" },
        "price": { "type": "price" },
        "variant_picker": { "type": "variant_picker" },
        "buy_buttons": { "type": "buy_buttons" },
        "app_block_1": {
          "type": "shopify://apps/my-app/blocks/star-rating/abc123",
          "settings": {
            "max_stars": 5,
            "star_color": "#FFD700"
          }
        }
      },
      "block_order": ["title", "price", "variant_picker", "buy_buttons", "app_block_1"]
    }
  }
}
```

## Liquid Basics for App Developers

Liquid is Shopify's templating language. App developers working with theme extensions and app proxies must understand core Liquid concepts.

### Variables and Objects

```liquid
{{ product.title }}
{{ product.price | money }}
{{ product.variants.first.sku }}
{{ shop.name }}
{{ customer.first_name }}
```

### Filters

```liquid
{{ "Hello World" | downcase }}                    {# hello world #}
{{ product.price | money }}                        {# $29.99 #}
{{ product.price | money_with_currency }}          {# $29.99 USD #}
{{ product.created_at | date: "%B %d, %Y" }}      {# January 15, 2025 #}
{{ product.description | strip_html | truncate: 100 }}
{{ "my-handle" | replace: "-", " " | capitalize }} {# My handle #}
```

### Control Flow

```liquid
{% if product.available %}
  <button>Add to Cart</button>
{% elsif product.variants.size > 1 %}
  <p>Select a variant</p>
{% else %}
  <p>Sold out</p>
{% endif %}

{% for variant in product.variants %}
  <option value="{{ variant.id }}">
    {{ variant.title }} - {{ variant.price | money }}
  </option>
{% endfor %}

{% unless customer %}
  <a href="/account/login">Log in</a>
{% endunless %}
```

### App Block Context

Inside app blocks, access the following objects:

- `block.settings` -- Settings defined in the block schema
- `product` -- The current product (on product pages)
- `collection` -- The current collection (on collection pages)
- `customer` -- The logged-in customer (null if not logged in)
- `shop` -- The shop object
- `cart` -- The current cart
- `request` -- Request details (host, path, locale)
- `app` -- The app object, providing access to app-owned metafields

### Snippets

Shared Liquid code used across multiple blocks. Place in `extensions/theme-app-extension/snippets/`:

```liquid
{% comment %} snippets/price-display.liquid {% endcomment %}

{% if compare_at_price > price %}
  <span class="price price--sale">{{ price | money }}</span>
  <span class="price price--compare">{{ compare_at_price | money }}</span>
  <span class="price__badge">Sale</span>
{% else %}
  <span class="price">{{ price | money }}</span>
{% endif %}
```

Reference from blocks:

```liquid
{% render 'price-display', price: variant.price, compare_at_price: variant.compare_at_price %}
```

## Storefront API

The Storefront API provides read-only access to products, collections, and checkout data for building custom storefronts and headless commerce experiences.

### Authentication

The Storefront API uses a public access token (not an admin access token). Generate it through the Admin API or Partner Dashboard:

```graphql
mutation {
  storefrontAccessTokenCreate(input: { title: "My Headless Storefront" }) {
    storefrontAccessToken {
      accessToken
    }
    userErrors {
      field
      message
    }
  }
}
```

### Endpoint

```
POST https://{shop}.myshopify.com/api/{version}/graphql.json

Headers:
  Content-Type: application/json
  X-Shopify-Storefront-Access-Token: {storefront_access_token}
```

### Key Queries

#### Browse Products

```graphql
query getProducts($first: Int!) {
  products(first: $first) {
    edges {
      node {
        id
        title
        handle
        description
        priceRange {
          minVariantPrice {
            amount
            currencyCode
          }
          maxVariantPrice {
            amount
            currencyCode
          }
        }
        images(first: 5) {
          edges {
            node {
              url
              altText
              width
              height
            }
          }
        }
        variants(first: 10) {
          edges {
            node {
              id
              title
              availableForSale
              price {
                amount
                currencyCode
              }
            }
          }
        }
      }
    }
  }
}
```

#### Create Cart

```graphql
mutation createCart($lines: [CartLineInput!]!) {
  cartCreate(input: { lines: $lines }) {
    cart {
      id
      checkoutUrl
      lines(first: 10) {
        edges {
          node {
            id
            quantity
            merchandise {
              ... on ProductVariant {
                id
                title
                price { amount currencyCode }
              }
            }
          }
        }
      }
      cost {
        totalAmount {
          amount
          currencyCode
        }
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

Variables:
```json
{
  "lines": [
    {
      "merchandiseId": "gid://shopify/ProductVariant/123",
      "quantity": 2
    }
  ]
}
```

### Headless Commerce Frameworks

The Storefront API powers headless storefronts built with:

- **Hydrogen** -- Shopify's official React framework for headless commerce, built on Remix
- **Next.js** -- Using the `@shopify/hydrogen-react` package for Storefront API hooks
- **Gatsby** -- With the `gatsby-source-shopify` plugin
- **Custom frontends** -- Any framework using the Storefront API directly via HTTP

### Rate Limiting

The Storefront API has separate rate limits from the Admin API:
- **Standard** -- 100 requests/second per app per store (IP-based for public tokens)
- **Calculated cost** -- Similar to Admin API but with higher limits

## Dynamic Sources and App-Owned Metafields

### App-Owned Metafields in Themes

Apps can create metafield definitions that merchants access in the theme editor as dynamic sources. This enables app data to appear in themes without custom Liquid code.

#### Creating App-Owned Metafields

```graphql
mutation {
  metafieldDefinitionCreate(definition: {
    name: "Loyalty Points"
    namespace: "$app:loyalty"
    key: "points"
    type: "number_integer"
    ownerType: CUSTOMER
    access: {
      storefront: PUBLIC_READ
    }
  }) {
    createdDefinition {
      id
    }
    userErrors {
      field
      message
    }
  }
}
```

The `$app:` namespace prefix reserves the namespace for the app. Only the owning app can write to `$app:` namespaces.

#### Accessing in Themes

Merchants connect app metafields via the theme editor's dynamic source picker. In Liquid, app metafields are accessed through the `app` object:

```liquid
{% if customer %}
  <p>Your loyalty points: {{ customer.metafields.app--loyalty.points }}</p>
{% endif %}
```

### Dynamic Sources in Sections

Theme sections can reference dynamic sources in their settings schema:

```json
{
  "type": "text",
  "id": "custom_text",
  "label": "Custom text",
  "default": "dynamicSources": true
}
```

When `dynamicSources` is enabled, merchants can connect the setting to any metafield, including app-owned metafields, from the theme editor.

## Theme Extension Development and Preview

### Development Workflow

1. Generate the extension: `shopify app generate extension --type theme_app_extension`
2. Add blocks, snippets, assets, and locales
3. Start the dev server: `shopify app dev`
4. Open the theme editor on the development store
5. Add app blocks or enable app embed blocks
6. Changes to extension files trigger automatic reloads

### Preview URLs

The CLI provides a preview URL for testing theme extensions:

```
https://{shop}.myshopify.com/admin/themes/{theme_id}/editor?context=apps
```

### Testing Across Themes

Test app blocks with multiple themes:
- **Dawn** (default Shopify theme)
- **Craft**, **Sense**, **Refresh** (official Shopify themes)
- Popular third-party themes from the Theme Store

Verify that app blocks render correctly in:
- Product pages
- Collection pages
- Cart pages
- Blog and article pages
- Custom pages

### Asset Loading

Place CSS and JavaScript in the `assets/` directory. Reference them in block schemas:

```json
{
  "name": "My Block",
  "target": "section",
  "stylesheet": "app.css",
  "javascript": "app.js"
}
```

Assets load only when the block is active on the page. Embed blocks load on every page.

### Localization

Provide translations in `locales/`:

```json
{
  "star_rating": {
    "name": "Star Rating",
    "settings": {
      "max_stars": {
        "label": "Maximum stars"
      },
      "star_color": {
        "label": "Star color"
      },
      "show_count": {
        "label": "Show review count"
      }
    }
  }
}
```

Reference in schemas:

```json
{
  "name": "t:star_rating.name",
  "settings": [
    {
      "id": "max_stars",
      "label": "t:star_rating.settings.max_stars.label"
    }
  ]
}
```

### Limitations

- Theme app extensions cannot access the DOM of other sections
- JavaScript runs in the page context (not sandboxed)
- CSS should be scoped to avoid conflicts with theme styles (use BEM or unique class prefixes)
- App blocks cannot modify checkout (use checkout extensions instead)
- Maximum of one theme app extension per app
- File size limits: 10 KB per Liquid file, 100 KB per asset file
