# Admin Extensions

## Overview

Admin extensions inject custom functionality into the Shopify Admin interface. They allow apps to add actions, blocks, and links to resource pages (products, orders, customers, collections) and the admin navigation. Admin extensions use Shopify's Polaris design system for visual consistency.

## Admin Action Extensions

Admin actions appear as buttons in the "More actions" dropdown on resource pages. When triggered, they open a modal dialog with custom UI.

### Creating an Admin Action

```bash
shopify app generate extension --type admin_action
```

### Configuration

```toml
# shopify.extension.toml
api_version = "2025-01"

[[extensions]]
type = "ui_extension"
name = "Generate Invoice"
handle = "generate-invoice"

  [[extensions.targeting]]
  module = "./src/ActionExtension.tsx"
  target = "admin.order-details.action.render"
```

### Extension Targets for Actions

| Target | Location |
|--------|----------|
| `admin.product-details.action.render` | Product detail page |
| `admin.order-details.action.render` | Order detail page |
| `admin.customer-details.action.render` | Customer detail page |
| `admin.collection-details.action.render` | Collection detail page |
| `admin.draft-order-details.action.render` | Draft order detail page |

### Implementation

```tsx
import { useEffect, useState } from "react";
import {
  reactExtension,
  useApi,
  AdminAction,
  BlockStack,
  Text,
  TextField,
  Select,
  Button,
  ProgressIndicator,
  Banner,
} from "@shopify/ui-extensions-react/admin";

const TARGET = "admin.order-details.action.render";

export default reactExtension(TARGET, () => <GenerateInvoiceAction />);

function GenerateInvoiceAction() {
  const { data, close, intents } = useApi(TARGET);
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [invoiceFormat, setInvoiceFormat] = useState("pdf");
  const [email, setEmail] = useState("");

  const orderId = data.selected?.[0]?.id;

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const response = await fetch("/api/invoices/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          orderId,
          format: invoiceFormat,
          sendTo: email,
        }),
      });

      if (response.ok) {
        setSuccess(true);
      }
    } catch (error) {
      console.error("Invoice generation failed:", error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <AdminAction title="Generating Invoice">
        <BlockStack spacing="base">
          <ProgressIndicator size="small-200" />
          <Text>Generating invoice...</Text>
        </BlockStack>
      </AdminAction>
    );
  }

  if (success) {
    return (
      <AdminAction title="Invoice Generated" primaryAction={<Button onPress={close}>Done</Button>}>
        <Banner tone="success">Invoice has been generated and sent to {email}.</Banner>
      </AdminAction>
    );
  }

  return (
    <AdminAction
      title="Generate Invoice"
      primaryAction={<Button onPress={handleGenerate}>Generate</Button>}
      secondaryAction={<Button onPress={close}>Cancel</Button>}
    >
      <BlockStack spacing="base">
        <Text>Generate an invoice for this order.</Text>
        <Select
          label="Format"
          value={invoiceFormat}
          onChange={setInvoiceFormat}
          options={[
            { label: "PDF", value: "pdf" },
            { label: "HTML", value: "html" },
          ]}
        />
        <TextField
          label="Send to email"
          value={email}
          onChange={setEmail}
          type="email"
        />
      </BlockStack>
    </AdminAction>
  );
}
```

### Direct API Access from Admin Extensions

Admin extensions can call the Admin API directly using the `query` function from the extension API:

```tsx
function OrderAction() {
  const { query } = useApi("admin.order-details.action.render");

  const fetchOrderDetails = async (orderId: string) => {
    const result = await query(
      `query GetOrder($id: ID!) {
        order(id: $id) {
          name
          totalPriceSet { shopMoney { amount currencyCode } }
          lineItems(first: 50) {
            edges { node { title quantity } }
          }
        }
      }`,
      { variables: { id: orderId } }
    );
    return result.data.order;
  };
}
```

## Admin Block Extensions

Admin blocks appear as persistent content sections on resource detail pages. Unlike actions (which open modals), blocks are always visible on the page.

### Configuration

```toml
[[extensions]]
type = "ui_extension"
name = "Product Analytics"
handle = "product-analytics"

  [[extensions.targeting]]
  module = "./src/BlockExtension.tsx"
  target = "admin.product-details.block.render"
```

### Extension Targets for Blocks

| Target | Location |
|--------|----------|
| `admin.product-details.block.render` | Product detail page |
| `admin.order-details.block.render` | Order detail page |
| `admin.customer-details.block.render` | Customer detail page |
| `admin.collection-details.block.render` | Collection detail page |

### Implementation

```tsx
import {
  reactExtension,
  useApi,
  AdminBlock,
  BlockStack,
  InlineStack,
  Text,
  Heading,
  ProgressIndicator,
  Divider,
  Badge,
} from "@shopify/ui-extensions-react/admin";

export default reactExtension("admin.product-details.block.render", () => <ProductAnalytics />);

function ProductAnalytics() {
  const { data, query } = useApi("admin.product-details.block.render");
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchAnalytics() {
      const productId = data.selected?.[0]?.id;
      if (!productId) return;

      const result = await query(
        `query ProductMetrics($id: ID!) {
          product(id: $id) {
            totalInventory
            totalVariants
            tracksInventory
            metafield(namespace: "analytics", key: "views_30d") { value }
          }
        }`,
        { variables: { id: productId } }
      );

      setAnalytics(result.data.product);
      setLoading(false);
    }
    fetchAnalytics();
  }, [data.selected]);

  if (loading) {
    return (
      <AdminBlock title="Product Analytics">
        <ProgressIndicator size="small-200" />
      </AdminBlock>
    );
  }

  return (
    <AdminBlock title="Product Analytics">
      <BlockStack spacing="base">
        <InlineStack spacing="base">
          <BlockStack spacing="tight">
            <Text size="small" fontWeight="bold">Total Inventory</Text>
            <Text size="large">{analytics?.totalInventory ?? 0}</Text>
          </BlockStack>
          <BlockStack spacing="tight">
            <Text size="small" fontWeight="bold">Variants</Text>
            <Text size="large">{analytics?.totalVariants ?? 0}</Text>
          </BlockStack>
          <BlockStack spacing="tight">
            <Text size="small" fontWeight="bold">Views (30d)</Text>
            <Text size="large">{analytics?.metafield?.value ?? "N/A"}</Text>
          </BlockStack>
        </InlineStack>
        <Divider />
        <InlineStack spacing="tight">
          <Text size="small">Inventory tracking:</Text>
          <Badge tone={analytics?.tracksInventory ? "success" : "warning"}>
            {analytics?.tracksInventory ? "Enabled" : "Disabled"}
          </Badge>
        </InlineStack>
      </BlockStack>
    </AdminBlock>
  );
}
```

## Admin Link Extensions

Admin links add navigation items to resource pages. Clicking a link navigates to a page within the embedded app or to an external URL.

### Configuration

```toml
[[extensions]]
type = "ui_extension"
name = "View Analytics Dashboard"
handle = "analytics-link"

  [[extensions.targeting]]
  target = "admin.product-details.action.link"
  module = "./src/LinkExtension.tsx"
```

### Link Targets

| Target | Location |
|--------|----------|
| `admin.product-details.action.link` | Product page "More actions" menu |
| `admin.order-details.action.link` | Order page "More actions" menu |
| `admin.customer-details.action.link` | Customer page "More actions" menu |

### Implementation

```tsx
import { reactExtension, useApi, Link } from "@shopify/ui-extensions-react/admin";

export default reactExtension("admin.product-details.action.link", () => <AnalyticsLink />);

function AnalyticsLink() {
  const { data } = useApi("admin.product-details.action.link");
  const productId = data.selected?.[0]?.id;

  return (
    <Link href={`/app/analytics/products/${encodeURIComponent(productId ?? "")}`}>
      View Analytics Dashboard
    </Link>
  );
}
```

## Navigation and App Sections

### App Navigation

Define the app's navigation structure in `shopify.app.toml`:

```toml
[app_settings]
embedded = true

[[app_settings.nav]]
label = "Dashboard"
path = "/"

[[app_settings.nav]]
label = "Products"
path = "/products"

[[app_settings.nav]]
label = "Orders"
path = "/orders"

[[app_settings.nav]]
label = "Settings"
path = "/settings"
```

Navigation items appear in the left sidebar when the app is open in the Shopify Admin.

### App Sections

App sections organize content within the embedded app. Each section corresponds to a Remix route:

```
app/routes/
  app._index.tsx        # Dashboard (/)
  app.products.tsx      # Products (/products)
  app.products.$id.tsx  # Product detail (/products/:id)
  app.orders.tsx        # Orders (/orders)
  app.settings.tsx      # Settings (/settings)
```

## Polaris Design System

Polaris is Shopify's design system. While admin extensions use a subset of Polaris components provided by the extension API, the main embedded app can use the full `@shopify/polaris` React component library.

### Core Components for Embedded Apps

```tsx
import {
  Page,
  Layout,
  Card,
  DataTable,
  EmptyState,
  Badge,
  Button,
  ButtonGroup,
  Banner,
  Modal,
  FormLayout,
  TextField,
  Select,
  Checkbox,
  ResourceList,
  ResourceItem,
  Thumbnail,
  Pagination,
  Filters,
  Tabs,
  Toast,
  Frame,
  Loading,
  SkeletonPage,
  SkeletonBodyText,
} from "@shopify/polaris";
```

### Page Layout Pattern

```tsx
import { Page, Layout, Card, DataTable, Button, Badge } from "@shopify/polaris";

function ProductsPage({ products }: { products: any[] }) {
  return (
    <Page
      title="Products"
      primaryAction={<Button variant="primary" url="/app/products/new">Add Product</Button>}
    >
      <Layout>
        <Layout.Section>
          <Card>
            <DataTable
              columnContentTypes={["text", "text", "numeric", "text"]}
              headings={["Product", "Status", "Inventory", "Actions"]}
              rows={products.map((p) => [
                p.title,
                <Badge tone={p.status === "ACTIVE" ? "success" : "warning"}>{p.status}</Badge>,
                p.totalInventory,
                <Button size="slim" url={`/app/products/${p.id}`}>View</Button>,
              ])}
            />
          </Card>
        </Layout.Section>
      </Layout>
    </Page>
  );
}
```

### Resource List Pattern

```tsx
import { Page, Card, ResourceList, ResourceItem, Text, Thumbnail, Badge } from "@shopify/polaris";

function OrdersPage({ orders }: { orders: any[] }) {
  return (
    <Page title="Orders">
      <Card>
        <ResourceList
          resourceName={{ singular: "order", plural: "orders" }}
          items={orders}
          renderItem={(order) => (
            <ResourceItem
              id={order.id}
              url={`/app/orders/${order.id}`}
              accessibilityLabel={`View details for order ${order.name}`}
            >
              <Text as="h3" variant="bodyMd" fontWeight="bold">{order.name}</Text>
              <Text as="p" variant="bodySm">{order.email}</Text>
              <Badge tone={order.fulfillmentStatus === "FULFILLED" ? "success" : "attention"}>
                {order.fulfillmentStatus}
              </Badge>
            </ResourceItem>
          )}
        />
      </Card>
    </Page>
  );
}
```

## Embedded App Best Practices

### Navigation

- Use `shopify.navigation.redirect()` for internal navigation within the admin
- Use the Remix `<Link>` component for app-internal navigation
- Deep link to Shopify admin pages: `shopify://admin/orders/{order_id}`

### Loading States

- Show `<Loading />` from Polaris during page transitions
- Use `<SkeletonPage>` for initial page loads
- Show progress indicators for async operations

### Error Handling

- Display errors using `<Banner tone="critical">` for page-level errors
- Use inline validation for form fields
- Show toast notifications for transient success/error messages

### Performance

- Lazy load heavy components
- Use Remix loaders for server-side data fetching
- Implement optimistic UI updates for mutations
- Cache API responses where appropriate

### Accessibility

- Use semantic Polaris components (they handle ARIA attributes)
- Provide `accessibilityLabel` props on interactive elements
- Support keyboard navigation
- Test with screen readers

### Responsive Design

- Polaris components are responsive by default
- Use `Layout.Section` with `variant="oneThird"` or `variant="oneHalf"` for multi-column layouts
- Test on mobile admin (Shopify mobile app renders embedded apps)

### Data Fetching in Embedded Apps

Prefer server-side data fetching via Remix loaders over client-side fetching:

```tsx
// Preferred: Server-side loader
export async function loader({ request }: LoaderFunctionArgs) {
  const { admin } = await authenticate.admin(request);
  const response = await admin.graphql(`query { products(first: 10) { edges { node { id title } } } }`);
  const { data } = await response.json();
  return json({ products: data.products.edges.map((e: any) => e.node) });
}

// The component receives data from the loader
export default function Products() {
  const { products } = useLoaderData<typeof loader>();
  return <ProductsList products={products} />;
}
```

Client-side fetching via App Bridge `shopify.graphql()` is appropriate for:
- User-triggered actions (search, filter)
- Real-time data that should not delay page load
- Resource pickers and other interactive components
