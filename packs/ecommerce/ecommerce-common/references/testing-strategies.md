# Testing Strategies for E-Commerce Plugins

## Unit Testing Payment Flows

### Testing the Payment Lifecycle

Each payment lifecycle operation (authorize, capture, refund, void) requires dedicated unit tests. Mock the payment gateway API to isolate the plugin's logic from external dependencies.

**Authorize tests:**

- Successful authorization returns a token and updates order status to "authorized."
- Declined card returns the decline reason and does not update order status.
- Expired card returns the appropriate error code.
- Gateway timeout triggers retry logic and returns a timeout error after max retries.
- 3D Secure required response triggers the authentication redirect flow.
- Partial authorization is handled according to plugin configuration (void or accept).
- Duplicate authorization (same idempotency key) returns the original response.

**Capture tests:**

- Successful capture updates order status to "paid."
- Partial capture creates a capture record for the partial amount.
- Capture on expired authorization returns an expiration error.
- Capture amount exceeding authorization returns an amount mismatch error.
- Duplicate capture (same capture ID) returns idempotent success.

**Refund tests:**

- Full refund updates order status to "refunded."
- Partial refund creates a refund record and updates the remaining balance.
- Refund exceeding captured amount returns an error with the maximum refundable amount.
- Multiple partial refunds that sum to the captured amount transition the order to "fully refunded."
- Refund on an order older than the gateway's refund window returns an appropriate error.

**Void tests:**

- Void on authorized (uncaptured) order releases the hold and updates status to "voided."
- Void on already-captured order returns an error directing to use refund.
- Void on already-voided order returns idempotent success.

### Mocking Gateway APIs

Create gateway mocks that simulate real API behavior:

```
MockGateway
  ├── authorize(amount, token, options) → AuthResponse
  ├── capture(authId, amount) → CaptureResponse
  ├── refund(chargeId, amount) → RefundResponse
  ├── void(authId) → VoidResponse
  └── configure(behavior)
      ├── setDeclineRate(percentage)
      ├── setLatency(ms)
      ├── setErrorCode(code)
      └── setNextResponse(response)
```

**Mock configuration patterns:**

- **Happy path:** Mock returns success for all operations.
- **Specific error:** Configure the mock to return a specific error code for the next call.
- **Intermittent failure:** Configure the mock to fail every Nth call to test retry logic.
- **Latency simulation:** Add configurable delay to test timeout handling.

### Testing Webhook Signature Verification

- Generate a valid HMAC signature using the webhook secret and a sample payload. Verify the handler accepts it.
- Modify one byte of the payload and verify the handler rejects the invalid signature.
- Send a request without a signature header and verify it is rejected.
- Send a request with an empty signature and verify it is rejected.
- Test with the wrong webhook secret and verify it is rejected.
- Verify the handler uses constant-time comparison (not timing-attackable).

### Testing Idempotency

- Submit the same payment request with the same idempotency key twice. Verify the second request returns the same response without creating a duplicate charge.
- Submit a payment request, simulate a failure, and retry with the same idempotency key. Verify recovery.
- Submit different payment requests with different idempotency keys. Verify separate charges are created.

## Integration Testing with Sandboxes

### Setting Up Sandbox Environments

Every major payment gateway and shipping carrier provides a sandbox/test environment:

| Provider | Sandbox Setup | Test Credentials |
|----------|--------------|------------------|
| Stripe | Toggle "Test mode" in dashboard | `sk_test_*` API keys, test card numbers |
| PayPal | Create sandbox accounts at developer.paypal.com | Sandbox client ID and secret |
| Braintree | Use sandbox API endpoint | Sandbox merchant ID, public key, private key |
| Adyen | Use test environment prefix | Test API key with test merchant account |
| UPS | Use testing endpoint | Test access license number |
| FedEx | Use sandbox endpoint | Test account number and meter number |

**Environment configuration:**

- Store sandbox credentials separately from production credentials.
- Use environment variables to switch between sandbox and production: `PAYMENT_GATEWAY_ENV=sandbox`.
- Never use production credentials in automated tests.

### Full Order Lifecycle Tests

Test the complete order flow end-to-end in the sandbox:

1. **Add to cart** -- Add a product variant with a specific quantity.
2. **Apply coupon** -- Apply a discount code and verify the total updates.
3. **Enter shipping address** -- Provide a valid test address.
4. **Calculate shipping** -- Fetch rates from the carrier sandbox and verify rate display.
5. **Enter payment** -- Use a test card number (Stripe: `4242424242424242`, PayPal: sandbox buyer account).
6. **Place order** -- Submit the order and verify authorization succeeds.
7. **Capture payment** -- Trigger capture (manual or automatic) and verify funds are captured.
8. **Create shipment** -- Generate a shipping label in the carrier sandbox.
9. **Track shipment** -- Verify tracking number is stored and tracking status is retrievable.
10. **Process refund** -- Refund the order (full or partial) and verify the refund in the sandbox dashboard.
11. **Verify notifications** -- Check that order confirmation, shipping, and refund emails are triggered.

### Testing Error Scenarios in Sandbox

Sandbox environments support triggering specific error scenarios:

**Stripe test cards for specific outcomes:**

- `4000000000000002` -- Card declined.
- `4000000000009995` -- Insufficient funds.
- `4000000000000069` -- Expired card.
- `4000002500003155` -- Requires 3D Secure authentication.
- `4000000000000341` -- Attaching succeeds but charge fails.

**PayPal sandbox error simulation:**

- Create sandbox buyer accounts with specific balances.
- Use negative testing headers to trigger specific error codes.

**Shipping carrier sandbox:**

- Use specific test addresses that trigger address validation failures.
- Use package dimensions that exceed carrier limits to test error handling.

## Mocking External APIs

### When to Mock vs. Use Sandbox

| Scenario | Approach |
|----------|----------|
| Unit tests | Mock -- fast, deterministic, no network dependency |
| Integration tests (CI/CD) | Mock or sandbox, depending on reliability |
| End-to-end tests | Sandbox -- tests real API behavior |
| Load tests | Mock -- avoid hitting sandbox rate limits |
| Pre-release validation | Sandbox -- final verification with real API |

### Building Robust API Mocks

**Mock server approach:**

Run a local HTTP server that mimics the gateway/carrier API:

- Return realistic response structures (same fields, same data types).
- Support configurable responses per endpoint.
- Record incoming requests for assertion in tests.
- Simulate latency and timeouts.
- Support concurrent requests.

**Fixture-based approach:**

Store sample API responses as JSON fixtures:

```
test/fixtures/
  ├── stripe/
  │   ├── charge-success.json
  │   ├── charge-declined.json
  │   ├── charge-3ds-required.json
  │   ├── refund-success.json
  │   └── webhook-charge-succeeded.json
  ├── paypal/
  │   ├── order-created.json
  │   ├── order-captured.json
  │   └── webhook-payment-completed.json
  └── ups/
      ├── rate-response.json
      ├── label-response.json
      └── tracking-response.json
```

Load fixtures in tests and return them from mocked API calls. Update fixtures when the API version changes.

### Mocking Webhooks

Test webhook handlers by simulating incoming webhook requests:

1. Load a sample webhook payload from fixtures.
2. Compute the correct HMAC signature using the test webhook secret.
3. Send the payload to the webhook endpoint with the correct headers.
4. Verify the handler processes the event correctly (order status update, inventory adjustment, etc.).
5. Verify the handler returns HTTP 200.

Test replay protection:

1. Send the same webhook event twice.
2. Verify the handler processes it only once (idempotency check).

## Order Lifecycle Testing

### State Machine Verification

Model the order as a state machine and test all valid transitions:

```
States: pending → processing → shipped → delivered
                → cancelled (from pending or processing)
                → refunded (from processing, shipped, or delivered)
                → partially_refunded (from processing, shipped, or delivered)

Invalid transitions to test (must be rejected):
  pending → delivered (skip processing and shipped)
  delivered → processing (backward transition)
  cancelled → shipped (transition from terminal state)
  refunded → processing (transition from terminal state)
```

For each valid transition, verify:

- The order status updates correctly.
- Inventory adjusts correctly (reserve on order, release on cancel, no change on ship).
- Customer notifications fire (email, SMS, webhook).
- Payment state is consistent (authorized for pending, captured for processing, refunded for refunded).

### Concurrency Testing

Test race conditions in critical paths:

- **Inventory race:** Two customers check out the last item simultaneously. Verify only one succeeds and the other receives an out-of-stock error.
- **Double payment:** A customer clicks "Place Order" twice rapidly. Verify only one payment is processed (idempotency key prevents duplicate).
- **Concurrent refund:** Two admin users process a refund for the same order simultaneously. Verify the total refunded does not exceed the order total.
- **Coupon usage race:** Two customers apply a single-use coupon simultaneously. Verify only one order gets the discount.

### Edge Case Tests

- Order with zero total (100% discount coupon) -- verify no payment is processed, order is marked paid.
- Order with a single item of quantity 1000 -- verify inventory, shipping weight, and pricing calculations.
- International order with customs requirements -- verify customs data is included in shipment.
- Order with mixed physical and digital products -- verify partial shipment and immediate download access.
- Order modification after placement (quantity change, item removal) -- verify recalculation.

## Load Testing Checkout

### Why Load Test Checkout

Checkout is the highest-value page in e-commerce. Failures during high traffic (flash sales, holiday seasons) directly lose revenue. Load testing identifies bottlenecks before they impact customers.

### Load Testing Tools

| Tool | Language | Protocol | Notes |
|------|----------|----------|-------|
| k6 | JavaScript | HTTP, WebSocket | Developer-friendly, scriptable, cloud or local |
| Artillery | JavaScript/YAML | HTTP, WebSocket, Socket.io | Scenario-based, CI/CD integration |
| Locust | Python | HTTP | Distributed, real-time dashboard |
| Gatling | Scala/Java | HTTP | High performance, detailed reports |
| JMeter | Java | HTTP, JDBC, JMS | GUI-based, extensive protocol support |

### Checkout Load Test Scenarios

**Scenario 1: Sustained load**

- 100 concurrent users continuously browsing, adding to cart, and checking out for 30 minutes.
- Measure: average response time, 95th percentile response time, error rate, throughput (orders/minute).

**Scenario 2: Spike test (flash sale)**

- Ramp from 0 to 1000 concurrent users in 60 seconds, sustain for 5 minutes, ramp down.
- Measure: how the system handles sudden load increase, error rate during spike, recovery time.

**Scenario 3: Endurance test**

- 50 concurrent users for 4 hours.
- Measure: memory leaks, connection pool exhaustion, database connection growth, response time degradation.

### Key Metrics and Thresholds

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Checkout response time (p95) | < 3 seconds | > 5 seconds |
| Payment processing time (p95) | < 5 seconds | > 10 seconds |
| Error rate | < 0.1% | > 1% |
| Throughput | > 10 orders/min/server | < 5 orders/min/server |
| Inventory accuracy | 100% | Any oversell |

### Common Bottlenecks

- **Database locks** -- Inventory updates with table-level locks cause contention. Use row-level locks or atomic operations.
- **External API latency** -- Payment gateway or shipping rate API response time adds to checkout time. Cache where possible.
- **Session storage** -- File-based sessions do not scale. Use Redis or database-backed sessions.
- **Cart calculation** -- Complex pricing rules, tax calculations, and discount stacking can be CPU-intensive. Cache intermediate results.
- **Image processing** -- Generating product thumbnails on-the-fly during checkout. Pre-generate and cache.

### Interpreting Results

- If response time increases linearly with load, the bottleneck is CPU-bound. Optimize computations or add horizontal scaling.
- If response time increases exponentially, the bottleneck is contention-based (locks, connection limits). Reduce lock duration or increase pool sizes.
- If error rate spikes at a specific concurrency level, a resource limit is being hit (max connections, file descriptors, memory). Identify and raise the limit or add capacity.
- Compare results against real traffic patterns. If the store handles 500 concurrent users during peak, the load test should verify stability at 750-1000 concurrent users (1.5-2x headroom).
