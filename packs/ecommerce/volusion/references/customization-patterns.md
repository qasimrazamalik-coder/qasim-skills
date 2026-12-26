# Volusion Customization Patterns

## Template System

Volusion uses a proprietary template engine for storefront rendering. Each storefront page type maps to a template file that combines standard HTML with Volusion-specific template variables. Templates control the layout, structure, and content presentation of the online store.

### Template Structure

Templates are organized by page type:

| Template | Page |
|----------|------|
| template_home.html | Homepage |
| template_product.html | Product detail page |
| template_category.html | Category listing page |
| template_cart.html | Shopping cart |
| template_checkout.html | Checkout flow |
| template_search.html | Search results |
| template_article.html | Content/article pages |
| template_account.html | Customer account pages |

### Template Variables

Volusion template variables use curly-brace syntax to inject dynamic content. Variables are replaced with store data at render time.

Common product variables:

| Variable | Output |
|----------|--------|
| `{product_name}` | Product title |
| `{product_price}` | Current price (formatted) |
| `{product_listprice}` | Original/list price |
| `{product_saleprice}` | Sale price |
| `{product_code}` | SKU/product code |
| `{product_description}` | Long description (HTML) |
| `{product_shortdescription}` | Short description |
| `{product_photo}` | Primary product image URL |
| `{product_photoalttext}` | Image alt text |
| `{product_stockstatus}` | Availability text |
| `{product_qtyonhand}` | Inventory count |
| `{product_weight}` | Product weight |
| `{product_addtocart}` | Add-to-cart button/form |
| `{product_options}` | Product options selector |

Common global variables:

| Variable | Output |
|----------|--------|
| `{store_name}` | Store name |
| `{store_logo}` | Store logo image |
| `{navigation_menu}` | Main navigation HTML |
| `{search_box}` | Search input form |
| `{cart_summary}` | Mini cart (item count, total) |
| `{breadcrumbs}` | Breadcrumb navigation |
| `{footer_content}` | Footer content block |

### Template Editing Methods

**Admin Panel**: Navigate to Design > Templates in the Volusion admin. Select a template file to edit in the built-in code editor. Changes take effect immediately on the live store -- there is no preview or staging mode.

**FTP Access**: Connect to the Volusion store via FTP using credentials from the admin panel (Settings > FTP). Template files are in the `/v/` directory structure. FTP access allows batch editing and use of local development tools.

**Best practices**:

- Always download and back up the original template before editing.
- Make incremental changes and test in the live store after each modification.
- Keep a local copy of all customized templates in version control.
- Document every custom modification with inline HTML comments.

### Template Limitations

The Volusion template language does not support:

- **Conditionals** -- No if/else or ternary logic within templates.
- **Loops** -- No iteration over collections (product lists are rendered by the engine).
- **Filters** -- No string manipulation, date formatting, or math operations.
- **Includes/partials** -- No mechanism to include reusable template fragments.
- **Custom variables** -- Cannot define variables within templates.

These limitations mean complex presentation logic must be implemented with client-side JavaScript that manipulates the DOM after page load.

## Custom HTML/CSS/JS Injection

### CSS Customization

Inject custom styles through multiple methods:

**Admin Style Editor**: Navigate to Design > Style Editor to modify CSS rules through the admin interface. Changes apply to the active theme's stylesheet.

**External Stylesheet**: Add a `<link>` tag to the template header to load an external CSS file:

```html
<link rel="stylesheet" href="/v/css/custom-styles.css" />
```

Upload the CSS file via FTP to the `/v/css/` directory.

**Inline Styles**: Add `<style>` blocks directly in template files for page-specific overrides:

```html
<style>
  .product-detail .price {
    font-size: 24px;
    color: #e63946;
    font-weight: bold;
  }
  .product-detail .sale-badge {
    background: #e63946;
    color: #fff;
    padding: 4px 12px;
    border-radius: 3px;
    display: inline-block;
  }
</style>
```

**CSS patterns for common customizations**:

```css
/* Hide default elements */
.volusion-default-banner { display: none; }

/* Custom product grid */
.category-products {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 24px;
}

/* Responsive adjustments */
@media (max-width: 768px) {
  .category-products {
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }
}

/* Custom checkout styling */
.checkout-step.active {
  border-left: 3px solid #2a9d8f;
  background: #f8f9fa;
}
```

### JavaScript Injection

Add custom JavaScript to templates for dynamic behavior, analytics, and third-party integrations.

**Template Injection**: Add `<script>` tags before the closing `</body>` tag in template files:

```html
<script>
  document.addEventListener('DOMContentLoaded', function() {
    // Custom product image gallery
    var thumbnails = document.querySelectorAll('.product-thumbnail');
    var mainImage = document.querySelector('.product-main-image');

    thumbnails.forEach(function(thumb) {
      thumb.addEventListener('click', function() {
        mainImage.src = this.dataset.fullImage;
        thumbnails.forEach(function(t) { t.classList.remove('active'); });
        this.classList.add('active');
      });
    });
  });
</script>
```

**External Script Loading**: Load external JavaScript files for larger customizations:

```html
<script src="/v/js/custom-scripts.js" defer></script>
```

**Common JavaScript customizations**:

```javascript
// Dynamic quantity selector with inventory validation
(function() {
  var qtyInput = document.querySelector('#qty_input');
  var maxQty = parseInt(document.querySelector('.stock-count')?.textContent || '99', 10);

  if (qtyInput) {
    qtyInput.addEventListener('change', function() {
      var val = parseInt(this.value, 10);
      if (val < 1) this.value = 1;
      if (val > maxQty) {
        this.value = maxQty;
        alert('Only ' + maxQty + ' items available.');
      }
    });
  }
})();

// Lazy-load product images on category pages
(function() {
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function(entries) {
      entries.forEach(function(entry) {
        if (entry.isIntersecting) {
          var img = entry.target;
          img.src = img.dataset.src;
          img.classList.add('loaded');
          observer.unobserve(img);
        }
      });
    });

    document.querySelectorAll('img[data-src]').forEach(function(img) {
      observer.observe(img);
    });
  }
})();
```

## SEO Customization

### Built-in SEO Fields

Volusion provides per-page SEO fields editable through the admin panel:

- **Meta Title** -- Set per product, category, and content page.
- **Meta Description** -- Set per product, category, and content page.
- **URL Slug** -- Customize the page URL path for each resource.
- **Canonical URL** -- Automatically generated; can be overridden in template headers.
- **Sitemap** -- Auto-generated XML sitemap at `/sitemap.xml`.

### Custom SEO Enhancements

**Structured Data (JSON-LD)**: Inject schema.org markup in product templates for rich search results:

```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "{product_name}",
  "image": "{product_photo}",
  "description": "{product_shortdescription}",
  "sku": "{product_code}",
  "offers": {
    "@type": "Offer",
    "price": "{product_price}",
    "priceCurrency": "USD",
    "availability": "https://schema.org/InStock",
    "url": "{canonical_url}"
  }
}
</script>
```

**Open Graph Tags**: Add social sharing metadata in the template `<head>`:

```html
<meta property="og:title" content="{product_name}" />
<meta property="og:description" content="{product_shortdescription}" />
<meta property="og:image" content="{product_photo}" />
<meta property="og:type" content="product" />
<meta property="og:url" content="{canonical_url}" />
```

**Robots Meta Tags**: Control indexing per page type:

```html
<!-- In category template for filtered/sorted pages -->
<meta name="robots" content="noindex, follow" />
```

## Third-Party Integration Patterns

### Analytics Integration

Inject tracking scripts in the global template header or footer:

```html
<!-- Google Analytics 4 -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-XXXXXXXXXX"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-XXXXXXXXXX');
</script>
```

For eCommerce tracking, parse product data from the page DOM and push events:

```javascript
// Product view tracking
(function() {
  var productName = document.querySelector('.product-name')?.textContent;
  var productPrice = document.querySelector('.product-price')?.textContent?.replace(/[^0-9.]/g, '');
  var productId = document.querySelector('[data-product-id]')?.dataset.productId;

  if (productName && productPrice) {
    gtag('event', 'view_item', {
      currency: 'USD',
      value: parseFloat(productPrice),
      items: [{
        item_id: productId,
        item_name: productName,
        price: parseFloat(productPrice)
      }]
    });
  }
})();
```

### Payment Gateway Integration

Volusion supports major payment gateways through built-in admin configuration:

- **Stripe** -- Configure in Settings > Payment. No custom code required.
- **PayPal** -- Standard, Express Checkout, and PayPal Pro options available.
- **Authorize.Net** -- AIM and SIM integration modes.
- **Square** -- Direct integration through admin settings.

Custom payment gateway integration is not supported via API. All payment configuration must be done through the Volusion admin panel.

### Shipping Provider Integration

Built-in shipping integrations configured through the admin:

- **Real-time rates** -- UPS, USPS, FedEx, DHL via admin configuration.
- **Flat rate** -- Configure fixed shipping rates by weight, price, or quantity.
- **Free shipping** -- Set thresholds for free shipping promotions.

Custom shipping rate calculations are not available through the API. For custom shipping logic, integrate at the fulfillment stage via the Orders API rather than at checkout.

### Live Chat and Support Widgets

Add third-party chat widgets by inserting their script tags in the global template footer:

```html
<!-- Example: generic live chat widget -->
<script>
  (function() {
    var s = document.createElement('script');
    s.src = 'https://chat-provider.com/widget.js';
    s.dataset.siteId = 'YOUR_SITE_ID';
    s.async = true;
    document.body.appendChild(s);
  })();
</script>
```

### Email Marketing Integration

Integrate email platforms (Mailchimp, Klaviyo, Constant Contact) by adding signup forms to templates:

```html
<form action="https://provider.com/subscribe" method="POST" class="newsletter-form">
  <input type="email" name="email" placeholder="Enter your email" required />
  <button type="submit">Subscribe</button>
  <input type="hidden" name="list_id" value="YOUR_LIST_ID" />
</form>
```

For automated email triggers (abandoned cart, post-purchase), use the Orders API to poll for qualifying orders and push data to the email platform.

## Data Import/Export

### Admin CSV Import/Export

Volusion supports bulk data management through CSV files in the admin panel:

- **Products**: Export and import product catalogs via Inventory > Import/Export.
- **Customers**: Export customer lists for migration or email marketing.
- **Orders**: Export order data for reporting and accounting.

CSV import supports creating and updating records. Use the `ProductCode` (SKU) field as the unique identifier for product updates.

### API-Based Sync

For automated data synchronization, use the REST API with these patterns:

**Incremental Product Sync**:

1. Store the timestamp of the last successful sync.
2. Query `GET /v1/products?lastModified={timestamp}&pageSize=100`.
3. Process each page of results.
4. Update the sync timestamp on completion.

**Full Catalog Export**:

1. Paginate through all products using `GET /v1/products?pageSize=100&pageNumber={n}`.
2. Transform data to the target format.
3. Write to the destination system.
4. Respect rate limits with delays between requests.

**Order Feed**:

1. Poll `GET /v1/orders?lastModified={timestamp}` at regular intervals.
2. Filter for relevant status changes.
3. Push order data to the fulfillment or ERP system.
4. Update processed order status back via `PUT /v1/orders/{orderId}`.
