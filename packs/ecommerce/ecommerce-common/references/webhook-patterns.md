# Webhook Patterns for E-Commerce Plugins

## Webhook Verification

Webhooks are HTTP callbacks sent by external services (payment gateways, shipping carriers, marketplaces) to notify the plugin of events. Because webhook endpoints are publicly accessible, every incoming webhook must be verified before processing.

### HMAC Signature Verification

Most modern APIs use HMAC-SHA256 to sign webhook payloads.

**Verification process:**

1. Extract the signature from the request header. Common header names:
   - Stripe: `Stripe-Signature`
   - Shopify: `X-Shopify-Hmac-SHA256`
   - PayPal: `PAYPAL-AUTH-ALGO` + `PAYPAL-CERT-URL` + `PAYPAL-TRANSMISSION-ID` + `PAYPAL-TRANSMISSION-SIG` + `PAYPAL-TRANSMISSION-TIME`
   - WooCommerce: `X-WC-Webhook-Signature`
   - Square: `x-square-hmacsha256-signature`

2. Read the raw request body. Do not parse it to JSON first -- parsing and re-serializing may change whitespace or key ordering, producing a different signature.

3. Compute the expected signature:
   ```
   expected = HMAC-SHA256(webhook_secret, raw_body)
   ```

4. Compare the computed signature to the received signature using a constant-time comparison function. Standard string comparison (`==`, `===`) is vulnerable to timing attacks.

5. If signatures match, process the webhook. If not, return HTTP 401 or 403 and log the failure.

**Timestamp validation (replay prevention):**

Some providers include a timestamp in the signature header (Stripe: `t=<timestamp>` in the `Stripe-Signature` header). Verify the timestamp is within an acceptable window (typically 5 minutes) to prevent replay attacks.

### Certificate-Based Verification

Some providers (PayPal Webhooks, Apple App Store) use certificate-based verification:

1. The provider sends the certificate URL and signature in request headers.
2. Download the certificate from the provider's domain (verify the URL belongs to the expected domain).
3. Use the certificate's public key to verify the signature against the payload.
4. Validate the certificate chain up to a trusted root CA.

Cache downloaded certificates with a TTL to avoid repeated downloads.

### IP Whitelisting

Some providers publish a list of IP addresses that send webhooks. Use IP whitelisting as a supplementary verification method, not as the sole method (IPs can be spoofed).

- Maintain an up-to-date list of provider IPs.
- Check periodically for updates (Stripe publishes IP ranges that change).
- Combine IP whitelisting with HMAC verification for defense-in-depth.

### Webhook Secret Rotation

When rotating the webhook signing secret:

1. Configure the provider with the new secret.
2. During the rotation window, accept signatures from both old and new secrets. Try the new secret first, fall back to the old secret.
3. After confirming all events arrive with the new secret, remove the old secret.
4. Log a warning if events are still arriving with the old secret after the expected rotation window.

## Idempotency

Webhook providers may deliver the same event multiple times due to network issues, retries, or provider-side bugs. Handlers must be idempotent -- processing the same event twice must produce the same result without side effects.

### Event Deduplication

**Event ID tracking:**

1. Every webhook event includes a unique identifier (Stripe: `evt_*`, Shopify: `X-Shopify-Webhook-Id`, PayPal: `PAYPAL-TRANSMISSION-ID`).
2. Before processing, check if the event ID exists in the processed events table.
3. If it exists, return HTTP 200 immediately without reprocessing.
4. If it does not exist, process the event and insert the event ID into the table.
5. Use a database unique constraint on the event ID to handle race conditions where the same event arrives on two concurrent requests.

**Processed events storage:**

```
ProcessedWebhookEvent
  ├── eventId: string (unique index)
  ├── eventType: string
  ├── processedAt: DateTime
  └── result: string (success, error, skipped)
```

Set a TTL on processed events (30-90 days) to prevent unbounded table growth. Use a background job to clean up old records.

### Idempotent Operations

Design event handlers so that repeated execution produces the same result:

- **Order status update:** Set the status to a specific value rather than transitioning. `order.status = 'paid'` is idempotent; `order.status = nextStatus()` may not be.
- **Inventory adjustment:** Track the adjustment source (event ID). Skip the adjustment if an adjustment for the same event ID already exists.
- **Email notifications:** Check if a notification for this event was already sent before sending. Use the event ID as the deduplication key.
- **Refund processing:** Check if a refund with the same refund ID already exists before creating a new one.

## Retry Handling

### How Providers Retry

When a webhook endpoint returns a non-2xx response (or times out), the provider retries the delivery. Retry behavior varies:

| Provider | Retry Attempts | Backoff | Timeout Window |
|----------|---------------|---------|----------------|
| Stripe | Up to 3 days | Exponential | 72 hours |
| Shopify | 19 retries | Exponential | 48 hours |
| PayPal | Multiple | Exponential | 72 hours |
| Square | Multiple | Exponential | 72 hours |
| WooCommerce | 5 retries | Exponential | Configurable |

### Handling Retries in the Plugin

- **Return HTTP 200 immediately** to acknowledge receipt. Process the payload asynchronously.
- If processing fails, let the provider retry. The idempotency layer ensures no duplicate processing.
- If the endpoint is consistently slow (processing takes > 10 seconds), the provider may treat it as a timeout and retry. Move processing to a background queue.
- Track retry counts per event type. A high retry rate indicates a processing bug or infrastructure issue.

### Graceful Degradation

If the webhook handler encounters a transient error (database unavailable, downstream API error):

1. Return HTTP 503 (Service Unavailable) to signal the provider to retry later.
2. Do not return HTTP 200 if processing failed -- this prevents retries and loses the event.
3. Do not return HTTP 4xx (except 401 for signature failures) -- some providers interpret 4xx as a permanent failure and stop retrying.

## Event Ordering

### Out-of-Order Events

Webhook events may arrive out of order. For example, a `refund.completed` event may arrive before the corresponding `charge.succeeded` event due to network delays or provider-side race conditions.

### Handling Strategies

**Strategy 1: Idempotent state setting (recommended)**

Set the entity to the state indicated by the event, regardless of current state:

- `charge.succeeded` → set order status to `paid`.
- `refund.completed` → set order status to `refunded`.
- If `refund.completed` arrives first, the order is set to `refunded`. When `charge.succeeded` arrives later, ignore it because `refunded` is a later state than `paid`.

Implement a state precedence hierarchy:

```
pending < authorized < paid < partially_refunded < refunded
                       paid < shipped < delivered
```

Only allow forward state transitions. Ignore events that would move the state backward.

**Strategy 2: Event timestamp comparison**

Compare the event's timestamp to the last processed event's timestamp for the same entity:

- If the incoming event is newer, process it.
- If the incoming event is older, skip it.
- Store the last processed event timestamp per entity per event type.

**Strategy 3: Event buffering and reordering**

Buffer events for a short window (5-30 seconds) and process them in chronological order:

- Store incoming events in a queue sorted by timestamp.
- A background processor reads events in order after the buffer window expires.
- More complex but guarantees in-order processing.

This approach adds latency and complexity. Use only when strict ordering is required.

### Handling Missing Events

If an event references an entity that does not exist (e.g., a `charge.succeeded` event for an order not yet created):

- Queue the event for later processing.
- Retry processing after a delay (30 seconds, 1 minute, 5 minutes).
- After max retries, log the orphaned event and alert for manual investigation.
- Optionally, fetch the entity state directly from the provider's API to reconcile.

## Dead Letter Queues

### Purpose

A dead letter queue (DLQ) captures webhook events that failed processing after all retries. This prevents data loss and enables manual investigation and reprocessing.

### DLQ Implementation

```
DeadLetterEvent
  ├── id: string
  ├── eventId: string (original webhook event ID)
  ├── eventType: string
  ├── provider: string (stripe, paypal, shipping_carrier)
  ├── payload: JSON (raw webhook body)
  ├── headers: JSON (original request headers)
  ├── failureReason: string
  ├── failureCount: integer
  ├── firstFailedAt: DateTime
  ├── lastFailedAt: DateTime
  ├── status: enum (pending_review, reprocessing, resolved, ignored)
  └── resolvedAt: DateTime | null
```

### DLQ Processing Workflow

1. **Automatic retry** -- Retry dead letter events on a schedule (every hour) with a maximum retry count. Some failures are transient and resolve on their own.
2. **Manual review** -- Alert the merchant or administrator when events enter the DLQ. Provide a UI to view event details, payload, and failure reason.
3. **Reprocessing** -- Allow manual reprocessing of individual events or batches from the admin UI.
4. **Resolution** -- Mark events as `resolved` (successfully reprocessed) or `ignored` (not applicable, duplicate, etc.).

### Monitoring and Alerting

- Alert when the DLQ size exceeds a threshold (e.g., > 10 events in 1 hour).
- Alert when a specific event type consistently fails (indicates a bug).
- Track DLQ metrics: events per day, average time to resolution, most common failure reasons.
- Include DLQ health in the plugin's status dashboard.

## Webhook Endpoint Best Practices

### Response Time

- Return HTTP 200 within 5 seconds. Most providers timeout at 10-30 seconds.
- Do not perform heavy processing synchronously. Queue the event for background processing.
- A fast acknowledgment with asynchronous processing is the most reliable pattern.

### Endpoint Security

- Use HTTPS only. Reject HTTP webhook requests.
- Apply rate limiting to the webhook endpoint (100-500 requests per minute depending on expected volume).
- Log all incoming webhook requests (event type, provider, timestamp, processing result) for debugging.
- Do not expose the webhook endpoint in public documentation or API listings.

### Monitoring

- Track webhook processing success rate, latency, and error rate per provider and event type.
- Set up alerts for sudden drops in webhook volume (may indicate a misconfigured webhook URL or provider issue).
- Track the time between event creation (provider timestamp) and processing completion (plugin timestamp) to measure end-to-end latency.
- Periodically reconcile plugin state with provider state (fetch recent events from the provider API and compare to processed events) to detect missed webhooks.
