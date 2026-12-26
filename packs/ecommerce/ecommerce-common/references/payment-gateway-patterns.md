# Payment Gateway Integration Patterns

## Payment Lifecycle Operations

Every payment gateway plugin must implement the four core operations that define the payment lifecycle. Each operation has specific requirements for error handling, idempotency, and state management.

### Authorize

Authorization places a temporary hold on the customer's funds without transferring them to the merchant. The gateway returns an authorization token that the plugin must persist for subsequent capture or void operations.

**Implementation requirements:**

- Send the payment amount, currency, payment method token, and order reference to the gateway.
- Store the authorization ID, status, timestamp, and raw gateway response on the order.
- Set an expiration reminder -- most authorizations expire after 7 days (Stripe), 29 days (PayPal), or varies by card network.
- Handle partial authorizations where the issuer approves less than the requested amount. Either void the partial auth and request the full amount, or accept the partial amount and adjust the order.
- Implement 3D Secure authentication before or during authorization when required.

**Error handling:**

- Card declined: Return the decline reason to the checkout UI. Common codes: insufficient funds, incorrect CVC, expired card, fraud suspicion.
- Gateway timeout: Implement a query/retrieve endpoint to check whether the authorization succeeded before retrying. Blind retries can create duplicate authorizations.
- Rate limit exceeded: Implement exponential backoff with jitter. Start at 1 second, double on each retry, cap at 60 seconds.

### Capture

Capture transfers previously authorized funds to the merchant. This typically happens when the order ships.

**Implementation requirements:**

- Accept the authorization ID and capture amount. Support partial captures (capture $50 of a $100 authorization).
- Update the order payment status to "captured" with the capture ID and timestamp.
- Handle the case where the authorization has expired. If expired, inform the merchant and optionally re-authorize.
- Support multiple partial captures against a single authorization (common for split-shipment orders).
- After a full capture or the final partial capture, the remaining authorized amount is automatically released by most gateways.

**Error handling:**

- Authorization expired: Return a clear error. Do not silently re-authorize without merchant consent.
- Amount exceeds authorization: Reject the capture and return the maximum capturable amount.
- Already captured: Return idempotent success if the same capture ID is submitted twice.

### Refund

Refunds return captured funds to the customer. Both full and partial refunds must be supported.

**Implementation requirements:**

- Accept the capture/charge ID and refund amount. Validate that the refund amount does not exceed the captured amount minus previous refunds.
- Store the refund ID, amount, reason code, and timestamp on the order.
- Update inventory if the refund is associated with a return (configurable -- not all refunds are returns).
- Support reason codes: duplicate charge, fraudulent, requested by customer, product not as described.
- Trigger platform notifications (email to customer, admin notification) on successful refund.

**Error handling:**

- Refund exceeds available amount: Return the maximum refundable amount.
- Charge too old: Some gateways have refund windows (120 days for Stripe, 180 days for PayPal). Fall back to credit memo or manual bank transfer.
- Refund pending: Some refunds are not instant. Track the refund status via webhooks and update the order when the refund settles.

### Void

Void cancels an authorization before capture, releasing the held funds immediately.

**Implementation requirements:**

- Accept the authorization ID. Void the full authorization (partial voids are not supported by most gateways).
- Update the order payment status to "voided."
- Must be idempotent -- voiding an already-voided authorization returns success.
- Void is only possible before capture. If the charge has been captured, use refund instead.

**Error handling:**

- Already captured: Return an error directing the caller to use refund instead.
- Authorization not found: Return a clear error with the provided authorization ID.

## Webhook Handling

Payment gateways send asynchronous notifications for events that happen outside the plugin's direct API calls: successful charges, failed charges, disputes, refund completions, subscription renewals.

### Webhook Endpoint Design

- Register a dedicated webhook endpoint (e.g., `/webhooks/stripe`, `/webhooks/paypal`).
- Return HTTP 200 immediately upon receiving the webhook. Process the payload asynchronously (queue the event for background processing).
- If processing fails, the gateway will retry. Design handlers to tolerate replays.

### Signature Verification

Every incoming webhook must be verified before processing.

**HMAC-SHA256 (Stripe, most modern gateways):**

1. Extract the signature from the request header (`Stripe-Signature`, `X-Signature`).
2. Compute the expected signature using the webhook signing secret and the raw request body.
3. Compare signatures using a constant-time comparison function to prevent timing attacks.
4. Reject the webhook with HTTP 401 if the signature does not match.

**Certificate-based (PayPal IPN, some legacy gateways):**

1. Forward the received payload back to the gateway's verification endpoint.
2. The gateway responds with "VERIFIED" or "INVALID."
3. Only process verified payloads.

### Event Types to Handle

- `payment.authorized` -- Update order to "authorized" status.
- `payment.captured` / `charge.succeeded` -- Update order to "paid" status.
- `payment.failed` / `charge.failed` -- Update order to "payment failed," notify merchant.
- `refund.created` / `refund.completed` -- Update order refund status.
- `dispute.created` / `chargeback.opened` -- Flag order, notify merchant, freeze shipment.
- `dispute.resolved` -- Update dispute status, restore funds if won.
- `subscription.renewed` -- Extend subscription period, create new order/invoice.
- `subscription.cancelled` -- Deactivate subscription, notify customer.

### Webhook Replay and Ordering

Events may arrive out of order or be replayed. Include a timestamp or sequence number check:

- Store the last processed event timestamp per event type.
- If an incoming event has a timestamp older than the last processed event, skip it (unless it represents a state change that was missed).
- Use the event ID for deduplication -- maintain a table of processed event IDs with a TTL of 30 days.

## Error Codes and Retry Logic

### Common Gateway Error Codes

| Code | Meaning | Action |
|------|---------|--------|
| `card_declined` | Issuer declined the transaction | Show decline reason to customer |
| `insufficient_funds` | Not enough balance | Ask customer to use another card |
| `expired_card` | Card has expired | Ask customer to update card |
| `incorrect_cvc` | CVC does not match | Ask customer to re-enter CVC |
| `processing_error` | Temporary gateway error | Retry with exponential backoff |
| `rate_limit` | Too many requests | Retry after delay |
| `authentication_required` | 3DS required | Redirect to 3DS authentication |
| `fraud_suspected` | Gateway fraud check failed | Do not retry; review manually |
| `invalid_amount` | Amount out of range | Validate amount before sending |

### Retry Strategy

- **Retryable errors:** `processing_error`, `rate_limit`, `gateway_timeout`.
- **Non-retryable errors:** `card_declined`, `insufficient_funds`, `fraud_suspected`, `invalid_amount`.
- **Retry schedule:** 1s, 2s, 4s, 8s, 16s, 32s, 60s (max). Include jitter (random 0-500ms) to prevent thundering herd.
- **Max retries:** 5 attempts for transient errors. Log and alert after exhaustion.
- **Idempotency keys:** Send a unique idempotency key with each request. If a retry hits the gateway with the same key, the gateway returns the original response instead of processing a duplicate.

## 3D Secure and Strong Customer Authentication

### When 3D Secure Applies

- All European Economic Area (EEA) transactions under PSD2/SCA regulation.
- Transactions flagged by the issuer as requiring authentication.
- Merchant-initiated opt-in for fraud reduction.

### 3D Secure 2.x Flow

1. **Create payment intent** with the amount and customer details.
2. **Gateway evaluates risk** and returns one of:
   - `succeeded` -- No 3DS required, payment complete.
   - `requires_action` -- 3DS authentication needed.
3. **Redirect or render inline challenge** -- The customer authenticates with their bank.
4. **Handle callback** -- The gateway sends the authentication result.
5. **Confirm payment** -- If authentication succeeded, confirm the payment intent. If failed or abandoned, cancel.

### Frictionless Flow

3DS 2.x supports frictionless authentication where the issuer approves the transaction based on risk data without customer interaction. Send as much customer data as possible (email, phone, billing address, device fingerprint, browser info) to increase the chance of frictionless approval.

### Exemptions

Certain transactions can request SCA exemptions:

- **Low-value transactions** -- Under 30 EUR.
- **Trusted beneficiaries** -- Customer has whitelisted the merchant.
- **Recurring payments** -- After the initial authenticated payment.
- **Merchant-initiated transactions** -- Charges initiated by the merchant (e.g., usage-based billing).

The gateway may still require 3DS even if an exemption is requested. Always handle the `requires_action` response.

## Tokenization Patterns

### Client-Side Tokenization

The preferred approach for SAQ-A compliance:

1. Load the gateway's JavaScript SDK (Stripe.js, Braintree SDK, Adyen Web Components).
2. Render hosted payment fields inside an iframe controlled by the gateway.
3. When the customer submits the form, the SDK sends card data directly to the gateway and returns a token/nonce.
4. The plugin receives only the token, never the card number.
5. Use the token to create a charge or save it for future use.

### Server-Side Tokenization

Required when the plugin must handle raw card data (e.g., phone orders, card-on-file migration):

1. Collect card data via a secure form over TLS.
2. Immediately tokenize by sending the card data to the gateway's token API.
3. Discard the raw card data from memory. Do not log, store, or transmit it further.
4. This approach requires SAQ-D compliance.

### Network Tokens

Network tokenization (Visa Token Service, Mastercard DSRP, Amex tokens) replaces the PAN with a network-level token that updates automatically when the card is reissued. Gateways like Stripe and Adyen support network tokens transparently. Benefit: reduced declines due to expired or reissued cards.

## PCI Scope Considerations

### SAQ-A (Recommended for Plugins)

- Card data is collected entirely by the gateway's hosted fields or redirect.
- The plugin server never processes, stores, or transmits cardholder data.
- Annual self-assessment questionnaire with ~20 questions.
- Requires TLS on the checkout page and secure hosting practices.

### SAQ-A-EP

- Card data is collected on the merchant's page but sent directly to the gateway via JavaScript.
- The merchant's page could be compromised to intercept card data (e.g., Magecart attacks).
- More requirements than SAQ-A, including vulnerability scans and web application firewall.

### SAQ-D

- The plugin handles raw card data server-side.
- Full PCI audit with ~300+ requirements.
- Penetration testing, network segmentation, encryption at rest and in transit, access controls.
- Avoid this level unless absolutely necessary.

### Plugin Developer Responsibilities

Regardless of SAQ level:

- Never log card numbers, CVV, or full track data.
- Use TLS 1.2+ for all API communication.
- Rotate API keys and webhook secrets regularly.
- Store gateway credentials in environment variables or a secrets manager, never in source code or database.
- Implement Content Security Policy headers to prevent script injection on checkout pages.
- Monitor for and patch JavaScript supply chain attacks (compromised CDN scripts, typosquatting npm packages).
