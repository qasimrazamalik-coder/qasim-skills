# Ecwid JavaScript SDK

## Overview

The Ecwid JavaScript SDK provides client-side access to the storefront widget for customization, event handling, and cart manipulation. The SDK is available through the global `Ecwid` object, which initializes automatically when the Ecwid storefront widget loads on a page. All SDK methods are available only after the widget initializes -- use `Ecwid.OnAPILoaded.add(callback)` to ensure the API is ready before calling any methods.

The storefront operates as a single-page application (SPA). Product browsing, category navigation, cart, and checkout all render within a single `<div>` container without full page reloads. This means standard browser events like `DOMContentLoaded`, `popstate`, or `hashchange` are unreliable for detecting storefront navigation. Use the Ecwid event system instead.

## Widget Embedding

### Basic Embedding

Embed the Ecwid storefront on any HTML page by including the widget script and a container element:

```html
<div id="my-store-12345"></div>
<script>
  window.ecwid_script_defer = true;
  window.ecwid_dynamic_widgets = true;

  var script = document.createElement('script');
  script.charset = 'utf-8';
  script.src = 'https://app.ecwid.com/script.js?12345&data_platform=code';
  script.defer = true;
  document.body.appendChild(script);

  // Initialize the storefront after script loads
  script.onload = function() {
    xProductBrowser(
      "categoriesPerRow=3",
      "views=grid(20,3) list(60) table(60)",
      "categoryView=grid",
      "searchView=list",
      "id=my-store-12345"
    );
  };
</script>
```

Replace `12345` with the actual store ID. The `xProductBrowser()` function renders the full storefront widget into the specified container.

### Dynamic Widgets

Individual storefront components can be embedded separately:

- **Product Browser** -- Full catalog with categories, search, and product pages via `xProductBrowser()`.
- **Search Widget** -- Standalone search bar via `xSearchPanel()`.
- **Mini Cart** -- Floating cart icon with item count via `xMinicart()`.
- **Category Menu** -- Category navigation sidebar via `xCategories()`.

Each widget accepts configuration parameters controlling layout, pagination, and display options.

### Responsive Configuration

Control the storefront layout for different screen sizes:

```javascript
xProductBrowser(
  "categoriesPerRow=3",
  "views=grid(20,3) list(60) table(60)",
  "categoryView=grid",
  "searchView=list",
  "responsive=yes",
  "id=my-store-12345"
);
```

The `responsive=yes` parameter enables automatic layout adjustment based on the container width, not the viewport width. This allows the storefront to adapt correctly when embedded in a sidebar or a narrow column.

## Page Events

### Ecwid.OnAPILoaded

Fire once when the Ecwid JavaScript API finishes loading. Use this as the entry point for all SDK interactions:

```javascript
Ecwid.OnAPILoaded.add(function() {
  console.log("Ecwid API is ready");
  // Safe to call any Ecwid SDK method here
});
```

This event fires only once per page load. If the API has already loaded when the listener is added, the callback executes immediately.

### Ecwid.OnPageLoaded

Fire every time a storefront page finishes rendering. The callback receives a `page` object describing the current page:

```javascript
Ecwid.OnPageLoaded.add(function(page) {
  console.log("Page type:", page.type);

  if (page.type === "PRODUCT") {
    console.log("Product ID:", page.productId);
    console.log("Product Name:", page.name);
    // Modify product page DOM here
  }

  if (page.type === "CATEGORY") {
    console.log("Category ID:", page.categoryId);
    console.log("Category Name:", page.name);
  }

  if (page.type === "CART") {
    // Cart page loaded
  }

  if (page.type === "CHECKOUT") {
    // Checkout page loaded
  }
});
```

**Page types:**

| Type | Description | Available Properties |
|------|-------------|---------------------|
| `CATEGORY` | Category or main store page | `categoryId`, `name` |
| `PRODUCT` | Product detail page | `productId`, `name`, `categoryId` |
| `CART` | Shopping cart page | (none) |
| `CHECKOUT` | Checkout page | (none) |
| `ORDER_CONFIRMATION` | Thank-you page after order | `orderId`, `orderNumber` |
| `ADDRESS_BOOK` | Customer address management | (none) |
| `ACCOUNT_SETTINGS` | Customer account settings | (none) |
| `FAVORITES` | Customer favorites/wishlist | (none) |
| `SEARCH` | Search results page | `query` |

### Ecwid.OnPageSwitch

Fire when navigation begins, before the new page renders. Use for cleanup, transition animations, or cancelling pending requests:

```javascript
Ecwid.OnPageSwitch.add(function(page) {
  console.log("Navigating to:", page.type);
  // Clean up event listeners or pending operations from the previous page
});
```

The `page` parameter describes the destination page. This event fires before `OnPageLoaded` for the same navigation.

### Ecwid.OnCartChanged

Fire whenever the cart contents change (item added, removed, quantity updated, or cart cleared):

```javascript
Ecwid.OnCartChanged.add(function(cart) {
  console.log("Cart items:", cart.items.length);
  console.log("Cart subtotal:", cart.subtotal);
  // Update external cart counter or analytics
});
```

The `cart` object contains `items` (array of cart items), `subtotal`, and `productsQuantity` (total item count).

### Ecwid.OnOrderPlaced

Fire after a customer successfully places an order:

```javascript
Ecwid.OnOrderPlaced.add(function(order) {
  console.log("Order number:", order.orderNumber);
  console.log("Order total:", order.total);
  console.log("Payment status:", order.paymentStatus);
  // Send conversion tracking data to analytics
});
```

The `order` object includes `orderNumber`, `vendorOrderNumber`, `total`, `tax`, `shipping`, `paymentStatus`, `fulfillmentStatus`, and `items`.

## Cart Manipulation

### Ecwid.Cart.addProduct

Add a product to the cart programmatically:

```javascript
Ecwid.Cart.addProduct({
  id: 12345,
  quantity: 2,
  options: {
    "Size": "Large",
    "Color": "Blue"
  },
  callback: function(success, product, cart) {
    if (success) {
      console.log("Added to cart:", product.name);
      console.log("Cart total:", cart.subtotal);
    } else {
      console.log("Failed to add product");
    }
  }
});
```

**Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | Number | Yes | Product ID |
| `quantity` | Number | No | Quantity to add (default: 1) |
| `options` | Object | No | Product option selections as key-value pairs |
| `callback` | Function | No | Called after the operation completes |

The callback receives three arguments: `success` (boolean), `product` (added product details), and `cart` (updated cart state).

### Ecwid.Cart.get

Retrieve the current cart contents:

```javascript
Ecwid.Cart.get(function(cart) {
  console.log("Total items:", cart.productsQuantity);
  console.log("Subtotal:", cart.subtotal);

  cart.items.forEach(function(item) {
    console.log(
      item.product.name, "x", item.quantity,
      "=", item.product.price * item.quantity
    );
    if (item.options) {
      Object.keys(item.options).forEach(function(key) {
        console.log("  Option:", key, "=", item.options[key]);
      });
    }
  });
});
```

**Cart object structure:**

```javascript
{
  items: [
    {
      quantity: 2,
      product: {
        id: 12345,
        name: "Product Name",
        price: 29.99,
        sku: "SKU-001",
        weight: 0.5,
        imageUrl: "https://..."
      },
      options: {
        "Size": "Large",
        "Color": "Blue"
      }
    }
  ],
  productsQuantity: 2,
  subtotal: 59.98
}
```

### Ecwid.Cart.clear

Remove all items from the cart:

```javascript
Ecwid.Cart.clear();
```

No callback is provided. Listen for `Ecwid.OnCartChanged` to react to the cart clearing.

### Ecwid.Cart.removeProduct

Remove a specific item from the cart by its index:

```javascript
Ecwid.Cart.removeProduct(0); // Remove the first item
```

The index corresponds to the item's position in the `cart.items` array returned by `Ecwid.Cart.get()`.

### Ecwid.Cart.calculateTotal

Force a cart total recalculation. Use after modifying cart items or applying custom discounts:

```javascript
Ecwid.Cart.calculateTotal(function(order) {
  console.log("Calculated total:", order.total);
  console.log("Tax:", order.tax);
  console.log("Shipping:", order.shipping);
});
```

## Storefront Customization

### Custom CSS

Inject custom CSS to override storefront styles. Apply CSS through the Ecwid Control Panel (Design > CSS) or dynamically through JavaScript:

```javascript
Ecwid.OnPageLoaded.add(function(page) {
  var style = document.createElement('style');
  style.textContent = [
    '.ecwid-productBrowser .grid-product__title {',
    '  font-family: "Helvetica Neue", sans-serif;',
    '  font-size: 16px;',
    '  color: #333;',
    '}',
    '.ecwid-productBrowser .grid-product__price {',
    '  color: #e74c3c;',
    '  font-weight: bold;',
    '}',
    '.ecwid-productBrowser .form-control--button-primary {',
    '  background-color: #2ecc71;',
    '  border-radius: 4px;',
    '}'
  ].join('\n');
  document.head.appendChild(style);
});
```

**Important:** Ecwid uses Shadow DOM in some rendering modes. CSS injected into the main document may not reach storefront elements inside shadow roots. Use `Ecwid.OnPageLoaded` and check whether the storefront renders in shadow DOM before injecting styles.

### Product Page Modification

Modify the product detail page after it renders:

```javascript
Ecwid.OnPageLoaded.add(function(page) {
  if (page.type !== "PRODUCT") return;

  // Add a custom badge above the product name
  var productName = document.querySelector('.product-details__product-title');
  if (productName) {
    var badge = document.createElement('div');
    badge.className = 'custom-badge';
    badge.textContent = 'Best Seller';
    badge.style.cssText = 'background:#e74c3c;color:#fff;padding:4px 8px;display:inline-block;margin-bottom:8px;font-size:12px;';
    productName.parentNode.insertBefore(badge, productName);
  }

  // Add a custom section below the product description
  var description = document.querySelector('.product-details__product-description');
  if (description) {
    var customSection = document.createElement('div');
    customSection.className = 'custom-shipping-info';

    var heading = document.createElement('h3');
    heading.textContent = 'Shipping Information';
    customSection.appendChild(heading);

    var text = document.createElement('p');
    text.textContent = 'Free shipping on orders over $50.';
    customSection.appendChild(text);

    description.parentNode.insertBefore(customSection, description.nextSibling);
  }
});
```

**DOM manipulation caveats:**

- Always check that elements exist before modifying them. The storefront layout varies by store configuration and theme.
- Re-apply modifications in every `OnPageLoaded` callback because the SPA destroys and rebuilds DOM elements on navigation.
- Avoid caching DOM references across page transitions -- elements are replaced, not updated.

### Custom Checkout Fields

Add custom input fields to the checkout form using DOM creation methods:

```javascript
Ecwid.OnPageLoaded.add(function(page) {
  if (page.type !== "CHECKOUT") return;

  var orderComments = document.querySelector('.ec-cart__body');
  if (orderComments) {
    var wrapper = document.createElement('div');
    wrapper.className = 'custom-checkout-field';

    var label = document.createElement('label');
    label.setAttribute('for', 'gift-message');
    label.textContent = 'Gift Message (optional)';
    wrapper.appendChild(label);

    var textarea = document.createElement('textarea');
    textarea.id = 'gift-message';
    textarea.rows = 3;
    textarea.style.cssText = 'width:100%;margin-top:4px;';
    wrapper.appendChild(textarea);

    orderComments.appendChild(wrapper);
  }
});
```

Custom checkout field values must be captured and stored through the REST API using order extra fields or update the order via a webhook handler after placement.

## Public Config

Apps can store public configuration that the storefront JavaScript can read without authentication:

```javascript
// Reading public app config (set via the REST API)
Ecwid.getAppPublicConfig("my-app-namespace", function(config) {
  if (config) {
    var settings = JSON.parse(config);
    console.log("App setting:", settings.displayBadge);
  }
});
```

Public config is set server-side through the REST API endpoint `PUT /api/v3/{storeId}/storage/{appNamespace}` and read client-side through the SDK. Use public config for app settings that the storefront JavaScript needs (display options, feature flags, custom text) without exposing sensitive data.

## Store Information

Retrieve basic store information without authentication:

```javascript
Ecwid.OnAPILoaded.add(function() {
  var storeData = Ecwid.getStaticBaseUrl();
  console.log("Store static URL:", storeData);

  Ecwid.getOwnerId(function(ownerId) {
    console.log("Store ID:", ownerId);
  });
});
```

## Navigation

Control storefront navigation programmatically:

```javascript
// Navigate to a specific product
Ecwid.openPage('product', { id: 12345 });

// Navigate to a category
Ecwid.openPage('category', { id: 67890 });

// Navigate to the cart
Ecwid.openPage('cart');

// Navigate to search results
Ecwid.openPage('search', { keyword: 'shoes' });
```

The `openPage` method triggers the SPA navigation, which fires `OnPageSwitch` followed by `OnPageLoaded` events.

## Event Lifecycle Order

When a customer navigates from one page to another, events fire in this order:

1. `Ecwid.OnPageSwitch` -- Navigation starts, old page still visible.
2. Old page DOM elements are destroyed.
3. New page DOM elements are created and rendered.
4. `Ecwid.OnPageLoaded` -- New page is fully rendered and interactive.

When a customer adds a product to the cart:

1. `Ecwid.Cart.addProduct` callback fires with success/failure.
2. `Ecwid.OnCartChanged` fires with the updated cart state.

When a customer completes checkout:

1. `Ecwid.OnPageLoaded` fires with `page.type === "ORDER_CONFIRMATION"`.
2. `Ecwid.OnOrderPlaced` fires with the order details.

## Best Practices

- **Always use `Ecwid.OnAPILoaded`** as the entry point. Never call SDK methods at the top level of a script -- the `Ecwid` object may not exist yet.
- **Re-apply DOM modifications on every `OnPageLoaded`** call. The SPA rebuilds DOM elements on each navigation; cached references become stale.
- **Use `OnPageSwitch` for cleanup** of timers, intervals, or event listeners attached during a previous `OnPageLoaded`.
- **Test with multiple themes** -- the storefront DOM structure varies by theme and store configuration. Use defensive selectors and always null-check before DOM manipulation.
- **Avoid blocking the main thread** -- heavy computation in event callbacks delays storefront rendering. Use `requestAnimationFrame` or `setTimeout` for non-critical operations.
- **Namespace custom CSS classes** -- prefix custom class names with the app identifier to avoid collisions with other apps or Ecwid's own classes.
- **Use `textContent` for plain text and safe DOM creation methods for structured content** -- avoid assigning raw HTML strings to prevent cross-site scripting vulnerabilities.
