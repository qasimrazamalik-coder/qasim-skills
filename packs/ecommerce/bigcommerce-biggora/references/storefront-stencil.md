# BigCommerce Storefront and Stencil Themes

## Stencil Overview

Stencil is BigCommerce's theme framework for building and customizing storefronts. Themes are server-side rendered on BigCommerce infrastructure using Handlebars templates, with YAML front matter controlling data injection. Stencil themes do not require the merchant to manage hosting -- BigCommerce handles serving, caching, and CDN distribution.

Stencil replaced the legacy Blueprint theme framework. All new theme development must use Stencil. Blueprint themes are in maintenance mode with no new features.

## Stencil CLI

The Stencil CLI provides local development, bundling, and deployment tools.

### Installation

```bash
npm install -g @bigcommerce/stencil-cli
```

Requires Node.js LTS. Check the BigCommerce documentation for the currently supported Node.js version.

### Commands

| Command | Description |
|---------|-------------|
| `stencil init` | Configure the local theme to connect to a sandbox store. Prompts for the store URL, API account credentials, and port. |
| `stencil start` | Start the local development server with hot reloading. Proxies API requests to the connected store. |
| `stencil bundle` | Package the theme into a `.zip` file for upload to BigCommerce. Validates the theme structure and configuration. |
| `stencil push` | Upload the bundled theme directly to the connected store. Optionally activate the theme after upload. |
| `stencil pull` | Download the currently active theme's configuration (settings and widget placements) from the store. |
| `stencil release` | Tag a theme release for version tracking. |

### Local Development Flow

1. Clone or create a Stencil theme directory.
2. Run `stencil init` to connect to a BigCommerce sandbox store.
3. Run `stencil start` to launch the local server (default: `http://localhost:3000`).
4. Edit templates, SCSS, and JavaScript. The browser refreshes automatically.
5. Test with real store data (products, categories, orders) from the connected sandbox.
6. Run `stencil bundle` to validate and package the theme.
7. Run `stencil push` to upload to the store.

### Configuration Files

- **`config.json`** -- Theme metadata (name, version, author) and theme settings (colors, fonts, layout options) that merchants can customize via the BigCommerce admin's "Customize" panel.
- **`.stencil`** -- Local configuration file created by `stencil init`. Contains the store URL and API credentials. Add this to `.gitignore`.
- **`schema.json`** -- Defines the structure and validation rules for theme settings in `config.json`. Controls what appears in the merchant's customization panel.
- **`schemaTranslations.json`** -- Translations for theme setting labels and descriptions.

## Theme Directory Structure

```
theme/
  config.json              # Theme settings and metadata
  schema.json              # Settings panel structure
  package.json             # Node.js dependencies
  templates/
    layout/
      base.html            # Base layout wrapping all pages
    pages/
      home.html            # Homepage template
      product.html         # Product detail page
      category.html        # Category listing page
      cart.html            # Cart page
      brand.html           # Brand page
      page.html            # Custom/static pages
      search.html          # Search results page
      account/
        orders.html        # Customer account pages
    components/
      header.html          # Reusable header partial
      footer.html          # Reusable footer partial
      products/
        card.html          # Product card component
        options.html       # Product options selector
      cart/
        content.html       # Cart content component
  assets/
    scss/                  # SCSS stylesheets
    js/                    # JavaScript modules
    img/                   # Theme images
    fonts/                 # Custom fonts
  lang/
    en.json                # Translation strings
```

## Handlebars Templates

Stencil templates use Handlebars syntax with BigCommerce-specific helpers.

### Core Syntax

```handlebars
{{! Comment }}
{{variable}}                       {{! Output a variable }}
{{{html_variable}}}                {{! Output without HTML escaping }}
{{#if condition}}...{{/if}}        {{! Conditional }}
{{#each collection}}...{{/each}}   {{! Loop }}
{{> components/header}}            {{! Partial inclusion }}
```

### BigCommerce Helpers

| Helper | Description |
|--------|-------------|
| `{{cdn "path"}}` | Generate CDN URL for a theme asset |
| `{{stylesheet "path"}}` | Include a stylesheet |
| `{{bundle "path"}}` | Include a JavaScript bundle |
| `{{lang "key"}}` | Translation string lookup |
| `{{money price}}` | Format a price with the store's currency settings |
| `{{truncate text 100}}` | Truncate text to a character limit |
| `{{if theme_settings.feature_enabled}}` | Access theme settings from config.json |
| `{{inject "name" value}}` | Inject a server-side value into the JavaScript context |
| `{{jsContext}}` | Output all injected values as a JSON script block |
| `{{getFonts}}` | Load Google Fonts specified in theme settings |
| `{{getImage image "original"}}` | Get a sized image URL from a Stencil image object |
| `{{assignVar "name" value}}` | Assign a variable for use later in the template |
| `{{getVar "name"}}` | Retrieve a previously assigned variable |

### Partials

Partials are reusable template fragments stored in `templates/components/`. Include them with the `{{>}}` syntax:

```handlebars
{{> components/products/card product=this}}
```

Pass data to partials using named parameters. Partials have access to the parent context unless explicitly scoped.

### Dynamic Components

Use `{{dynamicComponent}}` to render a component based on a variable:

```handlebars
{{dynamicComponent "components/products" type=product.type}}
```

This renders `components/products/{type}.html` based on the product type.

## Front Matter YAML

Each template file can include a YAML front matter block at the top, delimited by `---`. The front matter declares which data objects BigCommerce should inject into the template context.

### Syntax

```yaml
---
product:
  videos:
    limit: 5
  images:
    limit: 10
  reviews:
    limit: 5
products:
  new:
    limit: 8
  featured:
    limit: 8
  top_sellers:
    limit: 8
category:
  products:
    limit: 24
cart: true
customer:
  addresses: true
  orders:
    limit: 5
---
```

### Available Front Matter Keys

| Key | Description |
|-----|-------------|
| `product` | Product detail data (on product pages). Sub-keys: `videos`, `images`, `reviews`, `related_products`, `similar_by_views`. |
| `products` | Product lists. Sub-keys: `new`, `featured`, `top_sellers`. Each accepts `limit` and `sort`. |
| `category` | Category data including products. Sub-keys: `products` (with `limit` and `sort`). |
| `brand` | Brand data. Sub-keys: `products`. |
| `cart` | Boolean. Include cart data in the template context. |
| `customer` | Customer data (for logged-in users). Sub-keys: `addresses`, `orders`, `recently_viewed`, `wishlists`. |
| `blog` | Blog posts. Sub-keys: `recent_posts` with `limit`. |
| `forms` | Form configurations for contact, account creation. |
| `shop_by_brand` | List of brands with product counts. |
| `shop_by_price` | Price range facets. |

### Custom Front Matter

Pass custom data to templates by defining arbitrary keys:

```yaml
---
custom:
  my_data: true
---
```

Access in the template:

```handlebars
{{#if custom.my_data}}
  {{! Render custom content }}
{{/if}}
```

## Theme Objects

Stencil templates have access to global objects available on every page:

| Object | Contents |
|--------|----------|
| `settings` | Store settings (name, logo URL, address, currency) |
| `theme_settings` | Values from config.json configurable by the merchant |
| `urls` | Store URLs (home, cart, login, account, search) |
| `navigation` | Main and footer navigation menus |
| `page_type` | Current page type (product, category, cart, etc.) |
| `customer` | Logged-in customer data (null if guest) |
| `cart` | Cart contents (if `cart: true` in front matter) |
| `currency_selector` | Available currencies for multi-currency stores |
| `head` | Additional head tags (meta, scripts injected via Script Manager) |
| `header` | Header content (announcements, banners) |
| `footer` | Footer content |

## Custom Templates

Create custom templates for specific products, categories, or pages:

1. Create a template file in `templates/pages/custom/` (e.g., `templates/pages/custom/landing-page.html`).
2. The template appears in the BigCommerce admin when editing a product or page under "Template File."
3. The merchant selects the custom template to apply it to a specific product or page.

Naming convention: `templates/pages/custom/product/my-template.html` for product templates, `templates/pages/custom/category/my-template.html` for category templates.

## Widgets API

The Widgets API allows apps and themes to inject dynamic content blocks into storefront pages without modifying theme templates directly.

### Concepts

- **Widget Template** -- A Handlebars template string registered via the API. Defines the HTML structure and uses template variables for dynamic data.
- **Widget** -- An instance of a widget template with specific data values. Multiple widgets can use the same template with different data.
- **Widget Region** -- A named area in the theme where widgets can be placed. Regions are defined in theme templates using the `{{{region name="region_name"}}}` helper.
- **Placement** -- Associates a widget with a specific region on a specific page (or all pages).

### API Endpoints

```
POST   /v3/content/widget-templates          # Create a widget template
GET    /v3/content/widget-templates          # List widget templates
PUT    /v3/content/widget-templates/{uuid}   # Update a widget template
DELETE /v3/content/widget-templates/{uuid}   # Delete a widget template

POST   /v3/content/widgets                   # Create a widget
GET    /v3/content/widgets                   # List widgets
PUT    /v3/content/widgets/{uuid}            # Update a widget
DELETE /v3/content/widgets/{uuid}            # Delete a widget

POST   /v3/content/placements               # Place a widget in a region
GET    /v3/content/placements               # List placements
PUT    /v3/content/placements/{uuid}        # Update a placement
DELETE /v3/content/placements/{uuid}        # Remove a placement

GET    /v3/content/regions                  # List available widget regions for a template
```

### Creating a Widget

Step 1 -- Register a widget template:

```json
POST /v3/content/widget-templates
{
  "name": "Promo Banner",
  "template": "<div class='promo-banner' style='background: {{backgroundColor}};'><h2>{{title}}</h2><p>{{message}}</p><a href='{{linkUrl}}'>{{linkText}}</a></div>"
}
```

Step 2 -- Create a widget instance:

```json
POST /v3/content/widgets
{
  "name": "Summer Sale Banner",
  "widget_template_uuid": "template-uuid-here",
  "widget_configuration": {
    "backgroundColor": "#FFD700",
    "title": "Summer Sale",
    "message": "Up to 50% off selected items",
    "linkUrl": "/sale",
    "linkText": "Shop Now"
  }
}
```

Step 3 -- Place the widget in a region:

```json
POST /v3/content/placements
{
  "widget_uuid": "widget-uuid-here",
  "template_file": "pages/home",
  "region": "home_below_menu",
  "sort_order": 1
}
```

### Theme Region Definition

Define widget regions in theme templates:

```handlebars
<div class="page-content">
  {{{region name="home_below_menu"}}}
  {{! Other page content }}
  {{{region name="home_below_featured"}}}
</div>
```

## Script Manager

The Script Manager API injects JavaScript into storefront pages without modifying theme files. Use it for analytics, chat widgets, tracking pixels, and third-party integrations.

### API Endpoints

```
POST   /v3/content/scripts                  # Create a script
GET    /v3/content/scripts                  # List scripts
GET    /v3/content/scripts/{uuid}           # Get a script
PUT    /v3/content/scripts/{uuid}           # Update a script
DELETE /v3/content/scripts/{uuid}           # Delete a script
```

### Creating a Script

```json
POST /v3/content/scripts
{
  "name": "Analytics Tracking",
  "description": "Google Analytics 4 integration",
  "html": "<script async src='https://www.googletagmanager.com/gtag/js?id=G-XXXXXXXXXX'></script><script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-XXXXXXXXXX');</script>",
  "src": "",
  "auto_uninstall": true,
  "load_method": "default",
  "location": "head",
  "visibility": "all_pages",
  "kind": "script_tag",
  "consent_category": "analytics"
}
```

Key parameters:

| Parameter | Options | Description |
|-----------|---------|-------------|
| `location` | `head`, `footer` | Where to inject the script |
| `visibility` | `all_pages`, `storefront`, `checkout`, `order_confirmation` | Which pages load the script |
| `load_method` | `default`, `async`, `defer` | Script loading strategy |
| `auto_uninstall` | boolean | Remove the script when the app is uninstalled |
| `consent_category` | `essential`, `functional`, `analytics`, `targeting` | GDPR consent category |

Set `auto_uninstall: true` for all app-injected scripts. This ensures clean removal when the merchant uninstalls the app.

## Page Builder

Page Builder is BigCommerce's drag-and-drop visual editor for storefront pages. It allows merchants to customize page layouts by placing and configuring widgets without editing code.

### Integration

Apps integrate with Page Builder by creating widgets with rich configuration schemas. When a widget template includes a `schema` property, Page Builder renders configuration controls automatically:

```json
POST /v3/content/widget-templates
{
  "name": "Product Carousel",
  "schema": [
    {
      "type": "tab",
      "label": "Content",
      "sections": [
        {
          "label": "Products",
          "settings": [
            {
              "type": "input",
              "label": "Heading",
              "id": "heading",
              "default": "Featured Products"
            },
            {
              "type": "number",
              "label": "Number of products",
              "id": "productCount",
              "default": 8,
              "min": 1,
              "max": 20
            },
            {
              "type": "select",
              "label": "Sort order",
              "id": "sortOrder",
              "default": "featured",
              "options": [
                {"label": "Featured", "value": "featured"},
                {"label": "Newest", "value": "newest"},
                {"label": "Best Selling", "value": "best_selling"}
              ]
            }
          ]
        }
      ]
    },
    {
      "type": "tab",
      "label": "Design",
      "sections": [
        {
          "label": "Appearance",
          "settings": [
            {
              "type": "color",
              "label": "Background Color",
              "id": "bgColor",
              "default": "#ffffff"
            }
          ]
        }
      ]
    }
  ],
  "template": "<div style='background:{{bgColor}}'><h2>{{heading}}</h2>{{! product rendering logic }}</div>"
}
```

### Schema Setting Types

| Type | Renders As |
|------|-----------|
| `input` | Text input |
| `number` | Number input with optional min/max |
| `select` | Dropdown selector |
| `boolean` | Toggle switch |
| `color` | Color picker |
| `imageManager` | Image uploader |
| `productId` | Product selector |
| `categoryId` | Category selector |
| `range` | Slider |
| `alignment` | Horizontal alignment selector |
| `regexInput` | Text input with regex validation |

Page Builder widgets with well-designed schemas provide a better merchant experience. Include sensible defaults for all settings and organize settings into logical tabs and sections.
