# BigCommerce Checkout SDK

## Checkout Approaches

BigCommerce provides three approaches for checkout customization, each offering a different level of control and complexity.

### Optimized One-Page Checkout (Default)

The default BigCommerce checkout is a built-in, fully managed experience. Merchants configure it through the BigCommerce admin panel without writing code. It supports all built-in payment methods, shipping providers, tax calculation, and coupon/gift certificate application. No SDK or custom development is needed.

Use the default checkout when:

- The merchant's requirements are met by the built-in configuration options.
- No custom UI or workflow modifications are needed.
- Time-to-launch is the priority.

### Embedded Checkout

Embedded Checkout allows headless storefronts or external websites to embed the BigCommerce checkout in an iframe. The checkout runs on BigCommerce infrastructure but appears seamlessly within the external site.

### Custom Checkout (Checkout JS SDK)

The Checkout JS SDK provides a JavaScript API for building an entirely custom checkout UI. The SDK abstracts the BigCommerce Checkout and Payments REST APIs, manages checkout state, and handles payment method initialization. The app controls every pixel of the checkout experience.

## Embedded Checkout

### Use Case

Headless storefronts that use the BigCommerce Catalog and Cart APIs for browsing and cart building, but want to use BigCommerce's built-in checkout for payment processing and order creation. The checkout renders inside an iframe on the headless frontend.

### Setup

1. Create a cart via the REST API and generate a redirect URL:

```
POST /v3/carts/{cart_id}/redirect_urls
```

Response:

```json
{
  "data": {
    "cart_url": "https://store.mybigcommerce.com/cart.php?action=loadInCheckout&id={checkoutId}&token={token}",
    "checkout_url": "https://store.mybigcommerce.com/checkout/{checkoutId}/{token}",
    "embedded_checkout_url": "https://store.mybigcommerce.com/cart.php?embedded=1&action=loadInCheckout&id={checkoutId}&token={token}"
  }
}
```

2. Install the Embedded Checkout SDK:

```bash
npm install @bigcommerce/checkout-sdk
```

3. Initialize the embedded checkout:

```javascript
import { embedCheckout } from '@bigcommerce/checkout-sdk';

embedCheckout({
  containerId: 'checkout-container',
  url: embeddedCheckoutUrl, // from the redirect_urls response
  onComplete: (event) => {
    console.log('Order completed:', event.data.orderId);
    // Redirect to order confirmation page
  },
  onError: (error) => {
    console.error('Checkout error:', error);
  },
  onFrameLoad: () => {
    // Checkout iframe has loaded
  },
  onFrameError: (error) => {
    // Iframe loading failed
  },
  onSignOut: () => {
    // Customer signed out during checkout
  }
});
```

4. Add the container element to the HTML:

```html
<div id="checkout-container"></div>
```

### Cross-Origin Configuration

Embedded Checkout requires CORS configuration:

1. In the BigCommerce admin, navigate to Settings > Setup > Channels.
2. Add the headless storefront's domain to the channel's allowed origins.
3. Alternatively, set the allowed CORS origins when creating the Storefront API token:

```json
POST /v3/storefront/api-token
{
  "channel_id": 1,
  "expires_at": 1893456000,
  "allowed_cors_origins": ["https://your-headless-store.com"]
}
```

### Styling

The embedded checkout renders inside an iframe, so direct CSS styling from the parent page does not apply. Customize the checkout appearance through:

- **Stencil theme settings** -- The checkout uses the active Stencil theme's checkout styles.
- **Checkout config API** -- Some visual aspects can be configured via API.
- **Custom checkout** -- For full control, use the Checkout JS SDK instead of Embedded Checkout.

### Event Handling

| Event | Trigger |
|-------|---------|
| `onComplete` | Order successfully placed. Receives the order ID. |
| `onError` | An error occurred during checkout. |
| `onFrameLoad` | The checkout iframe has finished loading. |
| `onFrameError` | The iframe failed to load (network error, invalid URL). |
| `onSignOut` | The customer signed out during checkout. |

Handle `onComplete` to redirect the customer to a confirmation page on the headless frontend. The order ID can be used to fetch order details from the REST API for display.

## Checkout JS SDK

The Checkout JS SDK (`@bigcommerce/checkout-sdk-js`) provides a complete API for building custom checkout experiences. It manages checkout state, handles payment method initialization, and abstracts the underlying REST APIs.

### Installation

```bash
npm install @bigcommerce/checkout-sdk
```

### Initialization

```javascript
import { createCheckoutService, createCheckoutButtonInitializer } from '@bigcommerce/checkout-sdk';

const service = createCheckoutService();

// Load the checkout
const state = await service.loadCheckout(checkoutId);
const checkout = state.data.getCheckout();

console.log('Cart amount:', checkout.grandTotal);
console.log('Line items:', checkout.cart.lineItems);
```

### Checkout State

The SDK maintains a state object that reflects the current checkout. Access state through the service's `getState()` method or the return value of any SDK method:

```javascript
const state = service.getState();
const checkout = state.data.getCheckout();
const customer = state.data.getCustomer();
const billingAddress = state.data.getBillingAddress();
const consignments = state.data.getConsignments();
const paymentMethods = state.data.getPaymentMethods();
const shippingOptions = state.data.getShippingOptions();
const errors = state.errors;
const statuses = state.statuses;
```

### State Subscription

Subscribe to state changes to update the UI reactively:

```javascript
service.subscribe((state) => {
  const checkout = state.data.getCheckout();
  updateUI(checkout);
});

// Subscribe to specific state slices
service.subscribe(
  (state) => updateShipping(state.data.getShippingOptions()),
  (state) => state.data.getShippingOptions()
);
```

### Customer Step

Handle customer identification (guest or registered):

```javascript
// Continue as guest
await service.continueAsGuest({ email: 'customer@example.com' });

// Sign in existing customer
await service.signInCustomer({
  email: 'customer@example.com',
  password: 'password'
});
```

### Shipping Step

Set the shipping address and select a shipping option:

```javascript
// Set shipping address
const address = {
  firstName: 'Jane',
  lastName: 'Doe',
  address1: '123 Main St',
  city: 'Austin',
  stateOrProvince: 'Texas',
  stateOrProvinceCode: 'TX',
  postalCode: '78701',
  countryCode: 'US',
  phone: '5551234567',
  email: 'jane@example.com'
};

await service.updateShippingAddress(address);

// Get available shipping options
const state = service.getState();
const shippingOptions = state.data.getShippingOptions();

// Select a shipping option
await service.selectShippingOption(shippingOptions[0].id);
```

### Billing Step

Set the billing address:

```javascript
// Use shipping address as billing address
await service.updateBillingAddress(address);

// Or set a different billing address
await service.updateBillingAddress({
  firstName: 'Jane',
  lastName: 'Doe',
  address1: '456 Business Ave',
  city: 'Austin',
  stateOrProvince: 'Texas',
  stateOrProvinceCode: 'TX',
  postalCode: '78702',
  countryCode: 'US'
});
```

### Payment Step

Initialize and submit payment:

```javascript
// Load available payment methods
await service.loadPaymentMethods();
const state = service.getState();
const methods = state.data.getPaymentMethods();

// Initialize a payment method (e.g., Stripe)
await service.initializePayment({
  methodId: 'stripe',
  stripe: {
    containerId: 'stripe-card-element',  // DOM element for Stripe Elements
    style: {
      base: { fontSize: '16px' }
    }
  }
});

// Submit the order with payment
await service.submitOrder({
  payment: {
    methodId: 'stripe',
    paymentData: {
      // Payment data depends on the method
    }
  }
});
```

### Coupon and Gift Certificate

```javascript
// Apply coupon
await service.applyCoupon('SAVE20');

// Remove coupon
await service.removeCoupon('SAVE20');

// Apply gift certificate
await service.applyGiftCertificate('GIFT-CODE-123');

// Remove gift certificate
await service.removeGiftCertificate('GIFT-CODE-123');
```

### Error Handling

The SDK throws errors for invalid operations. Wrap SDK calls in try/catch:

```javascript
try {
  await service.submitOrder({ payment: { methodId: 'stripe' } });
} catch (error) {
  if (error.type === 'payment_error') {
    displayPaymentError(error.message);
  } else if (error.type === 'cart_changed') {
    // Cart was modified during checkout -- reload
    await service.loadCheckout(checkoutId);
  } else if (error.type === 'shipping_option_expired') {
    // Shipping rates changed -- recalculate
    await service.loadShippingOptions();
  } else {
    displayGenericError(error.message);
  }
}
```

## Open Checkout

Open Checkout is BigCommerce's open-source React implementation of a custom checkout built on the Checkout JS SDK. It serves as both a production-ready checkout and a reference implementation for custom checkouts.

### Repository

The Open Checkout project is available at `github.com/bigcommerce/checkout-js`. Fork the repository to create a customized checkout.

### Architecture

- **React + TypeScript** -- Component-based UI with type safety.
- **Checkout JS SDK** -- Handles all API communication and state management.
- **Modular payment integrations** -- Each payment method has its own React component.
- **SCSS styling** -- Customizable via SCSS variables and overrides.

### Customization Workflow

1. Fork the `checkout-js` repository.
2. Install dependencies: `npm install`.
3. Configure the local development environment to connect to a sandbox store.
4. Modify React components, styles, and checkout flow.
5. Build the checkout: `npm run build`.
6. Deploy the built assets to a CDN or hosting provider.
7. Configure the BigCommerce store to use the custom checkout URL.

### Common Customizations

- **Custom fields** -- Add fields to the shipping or billing step (e.g., delivery instructions, PO number).
- **Step reordering** -- Change the order of checkout steps (e.g., payment before shipping).
- **Conditional logic** -- Show/hide fields or options based on cart contents, customer group, or location.
- **Branding** -- Replace styles, logos, and copy to match the merchant's brand.
- **Custom payment UIs** -- Replace the default payment form with a custom implementation while still using the SDK for processing.

### Deployment

After building the custom checkout:

1. Host the built assets on a CDN (Cloudflare, AWS CloudFront, Vercel).
2. In the BigCommerce admin, navigate to Settings > Setup > Checkout.
3. Under "Custom Checkout," enter the URL to the hosted `loader.js` file.
4. The store loads the custom checkout instead of the default.

## Payment Method Integration

The Checkout JS SDK supports built-in payment method initializers for major providers:

### Supported Payment Methods

| Provider | Method ID | Notes |
|----------|-----------|-------|
| Stripe | `stripev3` | Uses Stripe Elements for card input |
| PayPal | `paypalcommerce` | PayPal buttons and hosted fields |
| Braintree | `braintree` | Drop-in UI or hosted fields |
| Square | `squarev2` | Square payment form |
| Adyen | `adyenv3` | Adyen Drop-in or Components |
| Amazon Pay | `amazonpay` | Amazon Pay button |
| Apple Pay | `applepay` | Apple Pay on Safari |
| Google Pay | `googlepay` | Google Pay button |
| Affirm | `affirm` | Buy now, pay later |
| Klarna | `klarna` | Buy now, pay later |
| Afterpay | `afterpay` | Buy now, pay later |

### Payment Method Initialization

Each payment method requires a specific initialization configuration:

```javascript
// Stripe
await service.initializePayment({
  methodId: 'stripev3',
  stripev3: {
    containerId: 'stripe-element',
    options: {
      classes: { base: 'form-input' }
    }
  }
});

// PayPal Commerce
await service.initializePayment({
  methodId: 'paypalcommerce',
  paypalcommerce: {
    container: '#paypal-button',
    onRenderButton: () => {},
    submitForm: () => {},
    onValidate: (resolve, reject) => { resolve(); }
  }
});

// Braintree
await service.initializePayment({
  methodId: 'braintree',
  braintree: {
    containerId: 'braintree-container',
    threeDSecure: {
      addFrame: (error, iframe, cancel) => { document.body.appendChild(iframe); },
      removeFrame: () => {}
    }
  }
});
```

### Hosted Payment Fields

For PCI compliance, most payment methods render card input fields in iframes controlled by the payment provider. The SDK handles iframe creation and communication. The checkout UI only provides container elements where the iframes are mounted.

This keeps the checkout page out of PCI scope (SAQ-A) because card data never touches the merchant's servers or JavaScript.

## Checkout Customization API

Beyond the Checkout JS SDK, BigCommerce provides REST API endpoints for programmatic checkout manipulation:

### Modifying Checkout Server-Side

```
PUT /v3/checkouts/{id}
{
  "customer_message": "Please leave at the back door"
}
```

### Adding Custom Line Items

Add fees, discounts, or service charges as custom line items:

```
POST /v3/checkouts/{id}/custom-items
{
  "custom_items": [
    {
      "name": "Gift Wrapping",
      "quantity": 1,
      "list_price": 5.00,
      "sku": "GIFT-WRAP"
    }
  ]
}
```

### Checkout Webhooks

Monitor checkout progress with webhooks:

| Scope | Trigger |
|-------|---------|
| `store/cart/created` | Customer starts a cart |
| `store/cart/updated` | Cart contents change |
| `store/cart/converted` | Cart converts to an order |
| `store/cart/abandoned` | Cart is abandoned (configurable timeout) |
| `store/order/created` | Checkout completed, order created |

Use cart abandonment webhooks to trigger recovery emails or retargeting campaigns.

### Checkout Settings

Configure checkout behavior via the REST API:

```
PUT /v3/checkout/settings
{
  "custom_checkout_url": "https://cdn.example.com/checkout/loader.js",
  "order_confirmation_use_custom_checkout": true,
  "is_analytics_enabled": true,
  "is_recaptcha_enabled": true,
  "guest_checkout_enabled": true
}
```

## Best Practices

- **Start with Embedded Checkout.** Only build a custom checkout if the merchant has specific requirements that Embedded Checkout cannot satisfy. Custom checkouts require ongoing maintenance for payment method updates and PCI compliance.
- **Use the SDK for payment handling.** Never implement payment processing directly against gateway APIs from the checkout. The SDK handles tokenization, 3D Secure, and PCI compliance.
- **Test with real payment sandboxes.** Configure payment methods in test/sandbox mode and run complete checkout flows. Test edge cases: declined cards, 3D Secure challenges, partial payments, and coupon application.
- **Handle state changes gracefully.** Cart contents, shipping rates, and prices can change during checkout (e.g., inventory sells out, promotions expire). Subscribe to state changes and update the UI accordingly.
- **Implement error recovery.** When a payment fails, preserve the customer's entered information and allow retry without re-entering shipping and billing details.
- **Optimize for mobile.** Ensure the checkout UI is responsive and touch-friendly. Support Apple Pay and Google Pay for one-tap mobile checkout.
