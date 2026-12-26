# Fulfillment and Shipping

## Fulfillment Service API

Fulfillment services are third-party services that prepare and ship orders on behalf of the merchant. Examples include warehouses, print-on-demand providers, and dropshipping services.

### Registering a Fulfillment Service

```graphql
mutation createFulfillmentService($name: String!, $callbackUrl: URL!) {
  fulfillmentServiceCreate(
    name: $name
    callbackUrl: $callbackUrl
    trackingSupport: true
    inventoryManagement: true
    fulfillmentOrdersOptIn: true
  ) {
    fulfillmentService {
      id
      serviceName
      handle
      callbackUrl
      location {
        id
        name
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

### Fulfillment Service Callbacks

Shopify sends requests to the callback URL for the following operations:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/fetch_tracking_numbers` | POST | Request tracking numbers for fulfilled orders |
| `/fetch_stock` | POST | Request current inventory levels |
| `/fulfillment_order_notification` | POST | Notify of new fulfillment requests |

### Handling Fulfillment Requests

When a merchant requests fulfillment, Shopify sends a notification to the service:

```typescript
// POST /fulfillment_order_notification
export async function action({ request }: ActionFunctionArgs) {
  const payload = await request.json();
  const { kind, fulfillment_order } = payload;

  switch (kind) {
    case "FULFILLMENT_REQUEST":
      // New fulfillment request from merchant
      await processFulfillmentRequest(fulfillment_order);
      break;
    case "CANCELLATION_REQUEST":
      // Merchant wants to cancel a fulfillment
      await processCancellationRequest(fulfillment_order);
      break;
  }

  return json({ success: true });
}

async function processFulfillmentRequest(fulfillmentOrder: any) {
  const { id, line_items, destination, shop_id } = fulfillmentOrder;

  // Create fulfillment in your warehouse system
  const warehouseOrder = await warehouse.createOrder({
    externalId: id,
    items: line_items.map((item: any) => ({
      sku: item.sku,
      quantity: item.quantity,
    })),
    shippingAddress: {
      name: `${destination.first_name} ${destination.last_name}`,
      address1: destination.address1,
      address2: destination.address2,
      city: destination.city,
      province: destination.province,
      country: destination.country_code,
      zip: destination.zip,
      phone: destination.phone,
    },
  });

  // Accept the fulfillment request
  await acceptFulfillmentRequest(id, `Warehouse order ${warehouseOrder.id} created`);
}
```

### Accepting/Rejecting Fulfillment Requests

```graphql
mutation acceptRequest($id: ID!, $message: String) {
  fulfillmentOrderAcceptFulfillmentRequest(
    id: $id
    message: $message
  ) {
    fulfillmentOrder {
      id
      status
    }
    userErrors { field message }
  }
}

mutation rejectRequest($id: ID!, $reason: FulfillmentOrderRejectionReason!, $message: String) {
  fulfillmentOrderRejectFulfillmentRequest(
    id: $id
    reason: $reason
    message: $message
  ) {
    fulfillmentOrder {
      id
      status
    }
    userErrors { field message }
  }
}
```

### Creating Fulfillments

After the warehouse ships the order, create the fulfillment in Shopify:

```graphql
mutation createFulfillment($fulfillment: FulfillmentV2Input!) {
  fulfillmentCreateV2(fulfillment: $fulfillment) {
    fulfillment {
      id
      status
      createdAt
      trackingInfo {
        company
        number
        url
      }
    }
    userErrors { field message }
  }
}
```

Variables:
```json
{
  "fulfillment": {
    "lineItemsByFulfillmentOrder": [
      {
        "fulfillmentOrderId": "gid://shopify/FulfillmentOrder/123",
        "fulfillmentOrderLineItems": [
          {
            "id": "gid://shopify/FulfillmentOrderLineItem/456",
            "quantity": 2
          }
        ]
      }
    ],
    "trackingInfo": {
      "company": "FedEx",
      "number": "794644790132",
      "url": "https://www.fedex.com/fedextrack/?trknbr=794644790132"
    },
    "notifyCustomer": true
  }
}
```

## Carrier Service API

The Carrier Service API provides real-time shipping rates to Shopify checkout. When a customer enters their shipping address, Shopify queries registered carrier services for available rates.

### Registering a Carrier Service

```graphql
mutation createCarrierService {
  carrierServiceCreate(input: {
    name: "My Shipping Rates"
    callbackUrl: "https://my-app.example.com/rates"
    serviceDiscovery: true
    active: true
  }) {
    carrierService {
      id
      name
      callbackUrl
      active
    }
    userErrors { field message }
  }
}
```

### Rate Request Handler

Shopify sends a POST request to the callback URL with shipment details:

```typescript
// POST /rates
export async function action({ request }: ActionFunctionArgs) {
  const payload = await request.json();

  const { rate } = payload;
  const { origin, destination, items, currency, locale } = rate;

  // Calculate rates based on shipment details
  const totalWeight = items.reduce(
    (sum: number, item: any) => sum + item.grams * item.quantity,
    0
  );

  const rates = await calculateShippingRates({
    origin: {
      country: origin.country,
      province: origin.province,
      city: origin.city,
      postal_code: origin.postal_code,
    },
    destination: {
      country: destination.country,
      province: destination.province,
      city: destination.city,
      postal_code: destination.postal_code,
    },
    totalWeightGrams: totalWeight,
    items: items.map((item: any) => ({
      sku: item.sku,
      quantity: item.quantity,
      grams: item.grams,
      price: item.price,
    })),
    currency,
  });

  return json({
    rates: rates.map((rate: any) => ({
      service_name: rate.serviceName,
      service_code: rate.serviceCode,
      total_price: rate.priceInCents.toString(),
      currency,
      min_delivery_date: rate.minDeliveryDate,
      max_delivery_date: rate.maxDeliveryDate,
      description: rate.description,
    })),
  });
}
```

### Rate Response Format

```json
{
  "rates": [
    {
      "service_name": "Standard Shipping",
      "service_code": "standard",
      "total_price": "999",
      "currency": "USD",
      "min_delivery_date": "2025-02-10",
      "max_delivery_date": "2025-02-14",
      "description": "5-7 business days"
    },
    {
      "service_name": "Express Shipping",
      "service_code": "express",
      "total_price": "1999",
      "currency": "USD",
      "min_delivery_date": "2025-02-07",
      "max_delivery_date": "2025-02-08",
      "description": "2-3 business days"
    },
    {
      "service_name": "Overnight",
      "service_code": "overnight",
      "total_price": "3499",
      "currency": "USD",
      "min_delivery_date": "2025-02-06",
      "max_delivery_date": "2025-02-06",
      "description": "Next business day"
    }
  ]
}
```

### Performance Requirements

- Respond within **10 seconds** (Shopify timeout)
- Recommended response time: under **2 seconds**
- Cache carrier API responses (e.g., cache rates by origin+destination+weight for 15 minutes)
- Return an empty `rates` array if unable to calculate (do not return errors)

### Rate Calculation Considerations

- **Dimensional weight** -- Compare actual weight with dimensional weight (L x W x H / divisor). Use the greater value.
- **Handling fees** -- Add flat or percentage-based handling fees to carrier rates.
- **Free shipping thresholds** -- Return a $0 rate when the cart total exceeds a threshold.
- **Zone-based pricing** -- Calculate rates based on origin-destination zone pairs.
- **Item-specific surcharges** -- Add surcharges for oversized, fragile, or hazardous items.

## Delivery Profiles and Shipping Zones

### Querying Delivery Profiles

```graphql
query {
  deliveryProfiles(first: 10) {
    edges {
      node {
        id
        name
        default
        profileLocationGroups {
          locationGroup {
            locations(first: 10) {
              edges {
                node {
                  id
                  name
                  address {
                    city
                    provinceCode
                    countryCode
                  }
                }
              }
            }
          }
          locationGroupZones(first: 20) {
            edges {
              node {
                zone {
                  id
                  name
                  countries {
                    code {
                      countryCode
                    }
                    provinces {
                      code
                    }
                  }
                }
                methodDefinitions(first: 10) {
                  edges {
                    node {
                      id
                      name
                      rateProvider {
                        ... on DeliveryRateDefinition {
                          price { amount currencyCode }
                        }
                        ... on DeliveryParticipant {
                          carrierService { name }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
```

### Concepts

- **Delivery profile** -- A set of shipping rules applied to a group of products. The default profile applies to all products not assigned to a custom profile.
- **Location group** -- A set of fulfillment locations that share the same shipping zones and rates.
- **Shipping zone** -- A geographic region (countries, provinces) with associated shipping rates.
- **Rate definition** -- Either a flat/weight-based rate or a carrier-calculated rate.

## Fulfillment Orders Workflow

The fulfillment orders workflow is the modern approach to order fulfillment in Shopify (replacing the legacy fulfillment API).

### Lifecycle

```
Order Created
     │
     ▼
┌─────────────────┐
│ Fulfillment Order│ (status: OPEN)
│ assigned to      │
│ location/service │
└────────┬────────┘
         │
    ┌────┴────────────────┐
    │                     │
┌───▼─────────┐   ┌──────▼──────┐
│Merchant      │   │Fulfillment  │
│fulfills      │   │service      │
│in-house      │   │handles it   │
└───┬──────────┘   └──────┬──────┘
    │                     │
    │              ┌──────▼──────┐
    │              │Accept/Reject│
    │              └──────┬──────┘
    │                     │
┌───▼─────────────────────▼──┐
│    Fulfillment Created      │
│    (tracking info added)    │
└─────────────┬───────────────┘
              │
        ┌─────▼─────┐
        │  Delivered  │
        └─────────────┘
```

### Querying Fulfillment Orders

```graphql
query getFulfillmentOrders($orderId: ID!) {
  order(id: $orderId) {
    fulfillmentOrders(first: 10) {
      edges {
        node {
          id
          status
          assignedLocation {
            name
            address1
            city
            countryCode
          }
          lineItems(first: 50) {
            edges {
              node {
                id
                totalQuantity
                remainingQuantity
                lineItem {
                  title
                  sku
                  variant {
                    id
                  }
                }
              }
            }
          }
          fulfillmentHolds {
            reason
            reasonNotes
          }
          deliveryMethod {
            methodType
          }
        }
      }
    }
  }
}
```

### Moving Fulfillment Orders

Move a fulfillment order to a different location:

```graphql
mutation moveFulfillmentOrder($id: ID!, $newLocationId: ID!) {
  fulfillmentOrderMove(
    id: $id
    newLocationId: $newLocationId
  ) {
    movedFulfillmentOrder {
      id
      status
      assignedLocation { name }
    }
    userErrors { field message }
  }
}
```

## Tracking Information

### Adding Tracking

```graphql
mutation updateTracking($fulfillmentId: ID!, $trackingInfo: FulfillmentTrackingInput!) {
  fulfillmentTrackingInfoUpdateV2(
    fulfillmentId: $fulfillmentId
    trackingInfoInput: $trackingInfo
    notifyCustomer: true
  ) {
    fulfillment {
      id
      trackingInfo {
        company
        number
        url
      }
    }
    userErrors { field message }
  }
}
```

Variables:
```json
{
  "fulfillmentId": "gid://shopify/Fulfillment/123",
  "trackingInfo": {
    "company": "UPS",
    "number": "1Z999AA10123456784",
    "url": "https://www.ups.com/track?tracknum=1Z999AA10123456784"
  }
}
```

### Tracking Companies

Shopify recognizes standard tracking companies and auto-generates tracking URLs:

| Company | Recognized Names |
|---------|-----------------|
| UPS | "UPS", "United Parcel Service" |
| FedEx | "FedEx", "Federal Express" |
| USPS | "USPS", "United States Postal Service" |
| DHL | "DHL", "DHL Express" |
| Canada Post | "Canada Post" |
| Royal Mail | "Royal Mail" |
| Australia Post | "Australia Post" |

For unrecognized carriers, provide the full tracking URL.

### Tracking Events

Fulfillment events represent tracking updates:

```graphql
mutation addFulfillmentEvent($fulfillmentId: ID!) {
  fulfillmentEventCreate(
    fulfillmentId: $fulfillmentId
    status: IN_TRANSIT
    message: "Package picked up by carrier"
    happenedAt: "2025-02-05T10:00:00Z"
    city: "New York"
    province: "NY"
    country: "US"
    zip: "10001"
  ) {
    fulfillmentEvent {
      id
      status
      message
      happenedAt
    }
    userErrors { field message }
  }
}
```

Fulfillment event statuses: `CONFIRMED`, `IN_TRANSIT`, `OUT_FOR_DELIVERY`, `ATTEMPTED_DELIVERY`, `DELIVERED`, `FAILURE`.

## Local Delivery and Pickup

### Local Delivery

Configure local delivery through delivery profiles. Apps can manage local delivery zones programmatically:

```graphql
query getLocalDeliverySettings($locationId: ID!) {
  location(id: $locationId) {
    localPickupSettingsV2 {
      instructions
      pickupTime
    }
    shipsInventoryFrom
    fulfillsOnlineOrders
  }
}
```

### Local Pickup

In-store pickup orders use the `LOCAL_PICKUP` delivery method type. The fulfillment workflow is:

1. Order placed with local pickup selected
2. Fulfillment order created at the pickup location
3. Merchant prepares the order and marks it as ready
4. Customer picks up the order
5. Merchant marks the fulfillment as delivered

### Pickup Point Delivery

For pickup point networks (lockers, third-party pickup locations):

```graphql
mutation {
  deliveryCustomization {
    # Add pickup points as delivery options
    # Filter or sort based on customer address
  }
}
```

Use a delivery customization function to dynamically show pickup points based on the customer's location.

### Multi-Location Fulfillment

When orders span multiple fulfillment locations:

- Shopify automatically splits the order into multiple fulfillment orders
- Each fulfillment order is assigned to the closest location with available inventory
- Apps can customize location routing with order routing location rule functions
- Track each fulfillment independently with its own tracking number
