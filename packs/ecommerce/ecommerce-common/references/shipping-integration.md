# Shipping Integration Patterns

## Carrier API Integration

### Architecture Overview

Shipping plugins act as a bridge between the e-commerce platform and one or more carrier APIs. The plugin must abstract carrier-specific API differences behind a unified interface so the platform can request rates, create labels, and track shipments without knowing which carrier is being used.

**Core interface methods:**

- `getRates(origin, destination, packages[])` -- Return available shipping methods with prices.
- `createLabel(shipment)` -- Generate a shipping label and return the label URL and tracking number.
- `getTracking(trackingNumber)` -- Return the current tracking status and event history.
- `validateAddress(address)` -- Verify and standardize an address using the carrier's validation API.
- `cancelShipment(shipmentId)` -- Cancel a shipment and void the label if supported.

### Authentication Patterns

Most carrier APIs use one of these authentication methods:

- **API key + secret** (UPS, FedEx REST API) -- Send credentials in request headers or as query parameters.
- **OAuth 2.0** (FedEx REST API v2, DHL Express) -- Obtain a bearer token using client credentials grant, cache the token until expiry.
- **SOAP with WSSE** (legacy UPS, legacy FedEx) -- Sign XML requests with username tokens.
- **Account number + meter number** (FedEx legacy) -- Include account identifiers in the request body.

Store all credentials in environment variables or a secrets manager. Never hardcode carrier credentials.

### Rate Limiting and Throttling

Carrier APIs enforce rate limits (e.g., UPS: 20 requests/second, FedEx: 40 requests/second for production). Implement:

- Request queuing with configurable concurrency limits.
- Exponential backoff on 429 (Too Many Requests) responses.
- Response caching to reduce redundant API calls.

## Rate Calculation

### Request Construction

Build rate requests with the following data:

- **Origin address** -- The warehouse or fulfillment center address, including country code.
- **Destination address** -- The customer's shipping address, validated and standardized.
- **Packages** -- An array of packages, each with length, width, height (in the carrier's expected unit), weight, and declared value.
- **Ship date** -- The expected handoff date to the carrier.
- **Service type filter** -- Optionally restrict to specific services (ground, express, overnight).
- **Residential indicator** -- Whether the destination is residential (affects pricing for UPS/FedEx).

### Dimensional Weight Calculation

Carriers charge by the greater of actual weight and dimensional weight. Calculate dimensional weight before submitting the rate request to accurately predict costs.

**Formula:**

```
dimensional_weight = (length x width x height) / divisor
```

**Common divisors:**

| Carrier | Domestic Divisor | International Divisor |
|---------|-----------------|----------------------|
| UPS | 139 (in3/lb) | 139 (in3/lb) |
| FedEx | 139 (in3/lb) | 139 (in3/lb) |
| USPS | 166 (in3/lb) | 166 (in3/lb) |
| DHL | 5000 (cm3/kg) | 5000 (cm3/kg) |

Use the greater of actual weight and dimensional weight as the billable weight.

### Rate Caching

Carrier rate API calls add latency to the checkout experience. Implement caching:

- **Cache key** -- Hash of origin postal code, destination postal code, package dimensions, weight, and ship date.
- **TTL** -- 15-60 minutes for domestic rates, 30-120 minutes for international rates.
- **Cache invalidation** -- Invalidate when the cart changes (items added/removed, quantity changed, address updated).
- **Cache storage** -- Use in-memory cache (Redis, Memcached) or the platform's transient/cache API.

### Multi-Carrier Rate Shopping

When the store integrates multiple carriers, fetch rates from all carriers in parallel and return a merged, sorted list. Sort options by price (cheapest first) or delivery date (fastest first), configurable by the merchant.

Handle partial failures gracefully -- if one carrier API is down, return rates from the remaining carriers and log the failure.

### Free Shipping Thresholds

Apply free shipping rules before returning rates to the checkout:

- If the cart total exceeds the free shipping threshold, add a "Free Shipping" option with zero cost.
- Support per-product free shipping eligibility (some products qualify, some do not).
- Support per-region free shipping (free domestic, paid international).

## Label Generation

### Creating Shipment Labels

After order placement, generate shipping labels by sending a shipment request to the carrier API.

**Required data:**

- Shipper name, address, phone.
- Recipient name, address, phone.
- Package dimensions, weight, declared value.
- Service type (ground, express, etc.).
- Reference numbers (order ID, SKU list).
- Customs information for international shipments (HS codes, item descriptions, quantities, values, country of origin).

**Response handling:**

- Store the tracking number on the order.
- Store the label as a PDF or PNG -- either download and store locally, or store the carrier-provided URL.
- If the carrier returns a commercial invoice (international shipments), store it alongside the label.
- Set the order status to "shipped" or "label created" based on the merchant's workflow preference.

### Label Formats

Support multiple label formats based on printer requirements:

- **4x6 thermal** (ZPL, EPL, PNG) -- Standard for shipping label printers (Zebra, DYMO).
- **8.5x11 PDF** -- For standard laser/inkjet printers.
- **4x6 PDF** -- Compact PDF for thermal printers without ZPL support.

Allow the merchant to configure their preferred label format in plugin settings.

### Batch Label Generation

For high-volume merchants, support batch label creation:

- Accept an array of orders and generate labels in a single API call or parallel calls.
- Return a combined PDF with all labels or a ZIP file of individual labels.
- Track failures per order -- do not fail the entire batch if one label fails.
- Provide a summary report: successful labels, failed labels with error reasons.

### Void/Cancel Labels

Support voiding unused labels:

- Call the carrier's void API with the tracking number or shipment ID.
- Update the order status to remove the tracking number.
- Voiding is typically available for 24 hours (UPS) to 14 days (USPS) after label creation.
- Some carriers charge for voided labels after a grace period.

## Tracking Integration

### Polling-Based Tracking

For carriers without webhook support, poll the tracking API at regular intervals:

- Poll frequency: Every 4-6 hours for in-transit packages, every 12-24 hours for pre-shipment.
- Stop polling after delivery confirmation or 30 days, whichever comes first.
- Use a background job scheduler (cron, platform task scheduler) for polling.

### Webhook-Based Tracking

For carriers that support tracking webhooks (FedEx, UPS, DHL):

- Register a webhook endpoint with the carrier when creating the shipment.
- Receive real-time tracking updates as the package moves through the carrier network.
- Verify webhook signatures using the carrier's authentication method.

### Status Normalization

Map carrier-specific tracking statuses to a normalized set:

| Normalized Status | Description | Example Carrier Statuses |
|-------------------|-------------|--------------------------|
| `label_created` | Label generated, not yet picked up | "Shipment information sent to FedEx" |
| `picked_up` | Carrier has the package | "Picked up", "Package received" |
| `in_transit` | Moving through carrier network | "In transit", "Departed facility" |
| `out_for_delivery` | On the delivery vehicle | "Out for delivery" |
| `delivered` | Successfully delivered | "Delivered", "Left at front door" |
| `exception` | Delivery problem | "Delivery attempted", "Address unknown" |
| `returned` | Package returned to sender | "Returned to sender" |

Store the full tracking event history on the order for auditing. Display the normalized status to the customer.

### Customer Notifications

Trigger notifications at key tracking milestones:

- **Shipped** -- When the label is created or the first scan occurs. Include the tracking number and a tracking URL.
- **Out for delivery** -- When the package is on the delivery vehicle.
- **Delivered** -- When delivery is confirmed.
- **Exception** -- When there is a delivery problem. Include instructions (reschedule delivery, contact carrier).

Use the platform's notification system (WooCommerce emails, Shopify notifications, Magento email templates) to send these notifications.

## International Shipping

### Customs Documentation

International shipments require customs declarations:

- **Commercial invoice** -- Itemized list of goods with HS codes, quantities, unit values, total value, and country of origin.
- **Customs declaration (CN22/CN23)** -- Required by postal services for international mail.
- **Electronic Export Information (EEI)** -- Required for US exports over $2,500.

### HS Code Management

Harmonized System (HS) codes classify goods for customs. Maintain a mapping of products to HS codes:

- Store the HS code at the product or category level.
- Use the first 6 digits for international classification; additional digits vary by country.
- Validate HS codes against the destination country's tariff schedule when possible.

### Duties and Taxes

Support Delivered Duty Paid (DDP) and Delivered At Place (DAP) shipping:

- **DDP** -- The merchant pays duties and taxes upfront. The customer pays the full amount at checkout with no surprise charges on delivery.
- **DAP** -- The customer pays duties and taxes on delivery. Cheaper for the merchant but worse customer experience.

Use a duty calculator API (Zonos, Avalara Cross-Border, carrier-provided) to estimate duties and taxes at checkout for DDP shipments.

## Error Handling

### Common Carrier API Errors

| Error | Cause | Resolution |
|-------|-------|------------|
| Invalid address | Address cannot be verified | Prompt customer to correct address; use address validation API |
| Package too large | Dimensions exceed carrier limits | Split into multiple packages or use freight service |
| Service not available | Selected service not available for route | Fall back to available services |
| Account suspended | Billing issue with carrier account | Alert merchant; disable carrier until resolved |
| Timeout | Carrier API unresponsive | Retry with exponential backoff; fall back to cached rates |

### Fallback Strategies

- If the primary carrier API is down, fall back to flat-rate shipping or cached rate tables.
- Show a "shipping rates unavailable, please try again" message rather than blocking checkout entirely.
- Log all carrier API failures with request/response details for debugging.
- Implement circuit breaker pattern: after N consecutive failures, stop calling the carrier API for M minutes to avoid cascading failures.
