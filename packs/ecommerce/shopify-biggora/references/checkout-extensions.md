# Checkout Extensions and Shopify Functions

## Checkout UI Extensions

Checkout UI extensions render custom UI within the Shopify checkout flow. They are React-based, sandboxed, and use a restricted set of Shopify-provided components to ensure consistent checkout UX across all apps.

### Architecture

- **Sandboxed execution** -- Extensions run in a Web Worker, not in the main checkout DOM. They cannot access the DOM, `window`, or external scripts.
- **Checkout UI components** -- A curated set of React components provided by Shopify. No custom HTML or CSS is allowed.
- **Extension targets** -- Specific render points within checkout where extensions can inject UI.
- **Extension APIs** -- Hooks and utilities for reading checkout state and applying changes.

### Creating a Checkout UI Extension

```bash
shopify app generate extension --type checkout_ui
```

Directory structure:

```
extensions/checkout-ui/
  src/
    Checkout.tsx              # Main extension component
  shopify.extension.toml      # Extension configuration
  package.json
```

### Extension Configuration

```toml
# shopify.extension.toml
api_version = "2025-01"

[[extensions]]
type = "ui_extension"
name = "Custom Checkout Banner"
handle = "custom-checkout-banner"

  [[extensions.targeting]]
  module = "./src/Checkout.tsx"
  target = "purchase.checkout.block.render"
```

## Extension Targets

Extension targets define where in the checkout flow the extension renders. Each target corresponds to a specific location.

### Block Targets (Merchant-Positioned)

Merchants can position these blocks anywhere in the checkout layout using the checkout editor:

| Target | Location |
|--------|----------|
| `purchase.checkout.block.render` | Anywhere in checkout (merchant positions via editor) |
| `purchase.checkout.header.render-after` | After the checkout header |
| `purchase.checkout.footer.render-after` | After the checkout footer |

### Static Targets (Fixed Position)

These targets render at fixed positions in the checkout:

| Target | Location |
|--------|----------|
| `purchase.checkout.cart-line-item.render-after` | After each cart line item |
| `purchase.checkout.cart-line-list.render-after` | After the cart line list |
| `purchase.checkout.contact.render-after` | After the contact information section |
| `purchase.checkout.shipping-address.render-after` | After the shipping address form |
| `purchase.checkout.shipping-option-list.render-after` | After the shipping options list |
| `purchase.checkout.payment-method-list.render-after` | After the payment method list |
| `purchase.checkout.reductions.render-after` | After the discount/gift card section |
| `purchase.checkout.actions.render-before` | Before the action buttons (Continue, Pay) |

### Order Status and Thank You Page Targets

| Target | Location |
|--------|----------|
| `purchase.thank-you.block.render` | On the thank you page |
| `purchase.thank-you.cart-line-item.render-after` | After each line item on the thank you page |
| `customer-account.order-status.block.render` | On the order status page in customer account |

### Multiple Targets

An extension can target multiple locations by adding multiple targeting entries:

```toml
[[extensions.targeting]]
module = "./src/CheckoutBanner.tsx"
target = "purchase.checkout.block.render"

[[extensions.targeting]]
module = "./src/ThankYouMessage.tsx"
target = "purchase.thank-you.block.render"
```

## Checkout UI Components

Extensions use Shopify-provided components. No custom HTML, CSS, or external components are allowed.

### Layout Components

```tsx
import {
  BlockStack,
  InlineStack,
  Grid,
  View,
  Divider,
  ScrollView,
} from "@shopify/ui-extensions-react/checkout";

function Layout() {
  return (
    <BlockStack spacing="base">
      <InlineStack spacing="tight" alignment="center">
        <View>Left</View>
        <View>Right</View>
      </InlineStack>
      <Divider />
      <Grid columns={["50%", "50%"]} spacing="base">
        <View>Column 1</View>
        <View>Column 2</View>
      </Grid>
    </BlockStack>
  );
}
```

### Content Components

```tsx
import {
  Text,
  TextBlock,
  Heading,
  Image,
  Icon,
  Badge,
  Banner,
  Tag,
  Link,
  List,
  ListItem,
} from "@shopify/ui-extensions-react/checkout";

function Content() {
  return (
    <BlockStack spacing="base">
      <Heading level={2}>Order Summary</Heading>
      <Banner status="info" title="Free shipping on orders over $50" />
      <Text size="medium" emphasis="bold">Total items: 3</Text>
      <TextBlock>Your order qualifies for free shipping!</TextBlock>
      <Badge tone="success">In Stock</Badge>
      <List>
        <ListItem>Item 1</ListItem>
        <ListItem>Item 2</ListItem>
      </List>
      <Link to="https://example.com/policy">Return Policy</Link>
    </BlockStack>
  );
}
```

### Form Components

```tsx
import {
  TextField,
  Checkbox,
  ChoiceList,
  Choice,
  Select,
  DatePicker,
  PhoneField,
  Button,
  Pressable,
} from "@shopify/ui-extensions-react/checkout";

function FormExample() {
  const [giftMessage, setGiftMessage] = useState("");
  const [wrapGift, setWrapGift] = useState(false);

  return (
    <BlockStack spacing="base">
      <Checkbox checked={wrapGift} onChange={setWrapGift}>
        Gift wrap this order (+$5.00)
      </Checkbox>
      {wrapGift && (
        <TextField
          label="Gift message"
          value={giftMessage}
          onChange={setGiftMessage}
          multiline={3}
          maxLength={200}
        />
      )}
      <ChoiceList name="shipping-speed" value={["standard"]}>
        <Choice id="standard">Standard (5-7 days)</Choice>
        <Choice id="express">Express (2-3 days)</Choice>
        <Choice id="overnight">Overnight</Choice>
      </ChoiceList>
      <Button onPress={() => console.log("Applied")}>Apply</Button>
    </BlockStack>
  );
}
```

### Feedback Components

```tsx
import {
  SkeletonText,
  SkeletonImage,
  Spinner,
  Progress,
} from "@shopify/ui-extensions-react/checkout";
```

## Reading and Writing Checkout Data

### Reading Data

```tsx
import {
  useCartLines,
  useShippingAddress,
  useBuyerJourney,
  useCheckoutToken,
  useCost,
  useCustomer,
  useDiscountCodes,
  useEmail,
  useExtensionLanguage,
  useMetafield,
  useNote,
  useOrder,
  usePhone,
  useShippingOptionTarget,
  useSubtotalAmount,
  useTotalAmount,
  useLocalizationCountry,
} from "@shopify/ui-extensions-react/checkout";

function CheckoutInfo() {
  const cartLines = useCartLines();
  const shippingAddress = useShippingAddress();
  const customer = useCustomer();
  const totalAmount = useTotalAmount();
  const subtotalAmount = useSubtotalAmount();
  const discountCodes = useDiscountCodes();
  const email = useEmail();
  const note = useNote();
  const country = useLocalizationCountry();

  return (
    <BlockStack spacing="base">
      <Text>Items: {cartLines.length}</Text>
      <Text>Subtotal: {subtotalAmount.amount} {subtotalAmount.currencyCode}</Text>
      <Text>Total: {totalAmount.amount} {totalAmount.currencyCode}</Text>
      {shippingAddress && (
        <Text>Shipping to: {shippingAddress.city}, {shippingAddress.countryCode}</Text>
      )}
      {customer && (
        <Text>Customer: {customer.firstName} {customer.lastName}</Text>
      )}
    </BlockStack>
  );
}
```

### Writing Data

```tsx
import {
  useApplyCartLinesChange,
  useApplyDiscountCodeChange,
  useApplyNoteChange,
  useApplyMetafieldChange,
  useApplyShippingAddressChange,
  useApplyAttributeChange,
} from "@shopify/ui-extensions-react/checkout";

function CartModifier() {
  const applyCartLinesChange = useApplyCartLinesChange();
  const applyDiscountCode = useApplyDiscountCodeChange();
  const applyNote = useApplyNoteChange();
  const applyAttribute = useApplyAttributeChange();

  const addFreeGift = async () => {
    const result = await applyCartLinesChange({
      type: "addCartLine",
      merchandiseId: "gid://shopify/ProductVariant/FREE_GIFT_ID",
      quantity: 1,
    });
    if (result.type === "error") {
      console.error("Failed to add gift:", result.message);
    }
  };

  const applyDiscount = async () => {
    await applyDiscountCode({
      type: "addDiscountCode",
      code: "WELCOME10",
    });
  };

  const setOrderNote = async () => {
    await applyNote({
      type: "updateNote",
      note: "Please leave at the door",
    });
  };

  const setCustomAttribute = async () => {
    await applyAttribute({
      type: "updateAttribute",
      key: "gift_wrap",
      value: "true",
    });
  };

  return (
    <BlockStack spacing="base">
      <Button onPress={addFreeGift}>Add Free Gift</Button>
      <Button onPress={applyDiscount}>Apply Welcome Discount</Button>
    </BlockStack>
  );
}
```

### Buyer Journey Intercept

Block or warn during checkout progression:

```tsx
import { useBuyerJourneyIntercept } from "@shopify/ui-extensions-react/checkout";

function AgeVerification() {
  const [confirmed, setConfirmed] = useState(false);

  useBuyerJourneyIntercept(({ canBlockProgress }) => {
    if (canBlockProgress && !confirmed) {
      return {
        behavior: "block",
        reason: "Age verification required",
        errors: [
          {
            message: "Please confirm you are 18 or older to purchase this product.",
          },
        ],
      };
    }
    return { behavior: "allow" };
  });

  return (
    <Checkbox checked={confirmed} onChange={setConfirmed}>
      I confirm I am 18 years or older
    </Checkbox>
  );
}
```

## Shopify Functions

Shopify Functions are server-side extensions that run on Shopify infrastructure. They customize backend logic for discounts, payments, delivery, and cart transformations.

### Function Types

| Function Type | Purpose |
|--------------|---------|
| Product discount | Apply discounts to individual products/variants |
| Order discount | Apply discounts to the entire order |
| Shipping discount | Discount shipping rates |
| Payment customization | Hide, reorder, or rename payment methods |
| Delivery customization | Hide, reorder, or rename delivery options |
| Cart transform | Modify cart contents (merge lines, expand bundles) |
| Fulfillment constraints | Add rules for fulfillment routing |
| Order routing location rule | Customize fulfillment location selection |

### Creating a Function

```bash
shopify app generate extension --type product_discount
```

Directory structure:

```
extensions/product-discount/
  src/
    run.ts                    # Function logic
    run.graphql               # Input query
  shopify.extension.toml
  package.json
```

### Function Input (GraphQL)

Define what data the function receives via a GraphQL query:

```graphql
# src/run.graphql
query RunInput {
  cart {
    lines {
      id
      quantity
      merchandise {
        ... on ProductVariant {
          id
          product {
            id
            title
            hasAnyTag(tags: ["sale", "clearance"])
            metafield(namespace: "custom", key: "discount_pct") {
              value
            }
          }
        }
      }
      cost {
        amountPerQuantity {
          amount
          currencyCode
        }
      }
    }
  }
  discountNode {
    metafield(namespace: "$app:discount-config", key: "settings") {
      value
    }
  }
}
```

### Function Output (TypeScript)

```typescript
// src/run.ts
import type { RunInput, FunctionRunResult } from "../generated/api";

type Configuration = {
  discountPercentage: number;
  minimumQuantity: number;
};

export function run(input: RunInput): FunctionRunResult {
  const config: Configuration = JSON.parse(
    input.discountNode.metafield?.value ?? '{"discountPercentage": 10, "minimumQuantity": 2}'
  );

  const targets = input.cart.lines
    .filter((line) => {
      if (line.merchandise.__typename !== "ProductVariant") return false;
      return line.merchandise.product.hasAnyTag && line.quantity >= config.minimumQuantity;
    })
    .map((line) => ({
      productVariant: {
        id: line.merchandise.__typename === "ProductVariant" ? line.merchandise.id : "",
      },
    }));

  if (targets.length === 0) {
    return { discountApplicationStrategy: "FIRST", discounts: [] };
  }

  return {
    discountApplicationStrategy: "FIRST",
    discounts: [
      {
        targets,
        value: {
          percentage: {
            value: config.discountPercentage.toString(),
          },
        },
        message: `${config.discountPercentage}% off sale items`,
      },
    ],
  };
}
```

### Payment Customization Function

```typescript
// src/run.ts (payment customization)
import type { RunInput, FunctionRunResult } from "../generated/api";

export function run(input: RunInput): FunctionRunResult {
  const cartTotal = parseFloat(input.cart.cost.totalAmount.amount);

  const operations = input.paymentMethods
    .filter((method) => {
      // Hide COD for orders over $500
      if (method.name.includes("Cash on Delivery") && cartTotal > 500) {
        return true;
      }
      return false;
    })
    .map((method) => ({
      hide: {
        paymentMethodId: method.id,
      },
    }));

  return { operations };
}
```

### Delivery Customization Function

```typescript
// src/run.ts (delivery customization)
import type { RunInput, FunctionRunResult } from "../generated/api";

export function run(input: RunInput): FunctionRunResult {
  const countryCode = input.cart.deliveryGroups[0]?.deliveryAddress?.countryCode;

  const operations = input.cart.deliveryGroups.flatMap((group) =>
    group.deliveryOptions
      .filter((option) => {
        // Hide express shipping for PO Box addresses
        const address = group.deliveryAddress;
        if (address?.address1?.toLowerCase().includes("po box") &&
            option.title.toLowerCase().includes("express")) {
          return true;
        }
        return false;
      })
      .map((option) => ({
        hide: {
          deliveryOptionHandle: option.handle,
        },
      }))
  );

  return { operations };
}
```

### Cart Transform Function

```typescript
// src/run.ts (cart transform)
import type { RunInput, FunctionRunResult } from "../generated/api";

export function run(input: RunInput): FunctionRunResult {
  const operations: any[] = [];

  // Expand bundles: replace a bundle product with its component items
  for (const line of input.cart.lines) {
    if (line.merchandise.__typename !== "ProductVariant") continue;

    const bundleComponents = line.merchandise.product.metafield?.value;
    if (bundleComponents) {
      const components = JSON.parse(bundleComponents);
      operations.push({
        expand: {
          cartLineId: line.id,
          expandedCartItems: components.map((component: any) => ({
            merchandiseId: component.variantId,
            quantity: component.quantity * line.quantity,
          })),
        },
      });
    }
  }

  return { operations };
}
```

### Function Deployment

Functions compile to WebAssembly and deploy with the app:

```bash
# Build a specific function
shopify app function build --path extensions/product-discount

# Run with test input
shopify app function run --path extensions/product-discount

# Deploy with the app
shopify app deploy
```

## Post-Purchase Extensions

Post-purchase extensions render on the order confirmation page between payment and the thank you page. Use them for upsells, surveys, and additional offers.

```tsx
import {
  extend,
  BlockStack,
  Button,
  CalloutBanner,
  Heading,
  Image,
  Text,
  TextContainer,
} from "@shopify/post-purchase-ui-extensions-react";

extend("Checkout::PostPurchase::ShouldRender", async ({ inputData, storage }) => {
  // Determine if the extension should render
  const { initialPurchase } = inputData;
  const hasEligibleProduct = initialPurchase.lineItems.some(
    (item) => parseFloat(item.totalPriceSet.shopMoney.amount) > 50
  );
  if (hasEligibleProduct) {
    await storage.update({ show: true });
  }
  return { render: hasEligibleProduct };
});

extend("Checkout::PostPurchase::Render", (root, { inputData, storage, calculateChangeset, applyChangeset, done }) => {
  const upsellVariantId = "gid://shopify/ProductVariant/UPSELL_ID";

  function AcceptOffer() {
    const handleAccept = async () => {
      const changeset = await calculateChangeset({
        changes: [
          {
            type: "add_variant",
            variantId: extractNumericId(upsellVariantId),
            quantity: 1,
          },
        ],
      });
      await applyChangeset(changeset.token);
      done();
    };

    return (
      <BlockStack spacing="base">
        <CalloutBanner title="Special offer just for you!">
          <Text>Add a matching accessory for 20% off</Text>
        </CalloutBanner>
        <Image source="https://example.com/upsell-product.jpg" />
        <Heading>Matching Leather Case</Heading>
        <TextContainer>
          <Text>Only $19.99 (was $24.99)</Text>
        </TextContainer>
        <Button onPress={handleAccept}>Add to Order</Button>
        <Button onPress={() => done()} subdued>No thanks</Button>
      </BlockStack>
    );
  }

  root.appendChild(root.createComponent(AcceptOffer));
});
```

## Thank You and Order Status Page Extensions

### Thank You Page Extension

```tsx
import {
  reactExtension,
  Banner,
  BlockStack,
  Text,
  Link,
  useOrder,
} from "@shopify/ui-extensions-react/checkout";

export default reactExtension("purchase.thank-you.block.render", () => <ThankYouExtension />);

function ThankYouExtension() {
  const order = useOrder();

  return (
    <BlockStack spacing="base">
      <Banner status="success" title="Thank you for your purchase!">
        <Text>
          Your order {order?.name} has been confirmed. Track your shipment
          status on your <Link to="/account/orders">order history page</Link>.
        </Text>
      </Banner>
      <Text>
        Earn loyalty points on every purchase! Join our rewards program
        to get exclusive discounts.
      </Text>
    </BlockStack>
  );
}
```

### Order Status Page Extension

```tsx
import {
  reactExtension,
  BlockStack,
  Text,
  useOrder,
} from "@shopify/ui-extensions-react/checkout";

export default reactExtension("customer-account.order-status.block.render", () => <OrderStatusExtension />);

function OrderStatusExtension() {
  const order = useOrder();

  return (
    <BlockStack spacing="base">
      <Text emphasis="bold">Estimated Delivery</Text>
      <Text>Your order is expected to arrive within 5-7 business days.</Text>
      <Text size="small" appearance="subdued">
        Need help? Contact support@example.com
      </Text>
    </BlockStack>
  );
}
```
