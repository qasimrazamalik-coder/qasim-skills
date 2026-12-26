# Payment Apps

## Payments Apps API Overview

The Payments Apps API allows developers to build payment gateways that integrate natively with Shopify checkout. Unlike external payment providers accessed via redirect, Payments Apps are first-class extensions that appear alongside built-in payment methods in the checkout flow.

Payment apps handle the financial transaction and report results back to Shopify through GraphQL mutations. Shopify manages the order lifecycle, refunds UI, and merchant configuration.

### Supported Payment Method Types

| Type | Description | User Experience |
|------|-------------|-----------------|
| Credit card | Processes card payments directly | Card form in checkout |
| Offsite | Redirects to external payment page | Redirect and return flow |
| Custom (manual) | Alternative payment methods | Custom UI in checkout |

### Prerequisites

- App must be a public app listed on the Shopify App Store (or a custom app for testing)
- App must implement HTTPS endpoints for payment session handling
- App must handle idempotent operations (Shopify may retry requests)
- App must implement the mandatory capture, void, and refund operations

## Credit Card Payment Methods

Credit card payment apps process card data through the app's payment gateway. The card form is rendered by Shopify; card details are tokenized and sent to the app.

### Registration

Register the payment method via the Admin API:

```graphql
mutation {
  paymentsAppConfigure(
    externalHandle: "my-payment-gateway"
    ready: true
  ) {
    paymentsAppConfiguration {
      externalHandle
      ready
    }
    userErrors {
      field
      message
    }
  }
}
```

### Payment Session Lifecycle (Credit Card)

1. **Session creation** -- Shopify sends a POST request to the app's session URL with payment details (amount, currency, customer info, tokenized card data).

2. **Processing** -- The app processes the payment through the gateway and returns a result.

3. **Resolution** -- The app resolves the session via GraphQL mutation:

```graphql
mutation resolveSession($id: ID!) {
  paymentSessionResolve(id: $id) {
    paymentSession {
      id
      status {
        code
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

Or reject:

```graphql
mutation rejectSession($id: ID!, $reason: PaymentSessionRejectionReasonInput!) {
  paymentSessionReject(id: $id, reason: $reason) {
    paymentSession {
      id
      status {
        code
      }
    }
    userErrors {
      field
      message
    }
  }
}
```

### Session Creation Handler

```typescript
// POST /payments/session
import type { ActionFunctionArgs } from "@remix-run/node";
import { json } from "@remix-run/node";

export async function action({ request }: ActionFunctionArgs) {
  const payload = await request.json();

  const {
    id,                    // Payment session ID
    gid,                   // GraphQL ID for mutations
    group,                 // Payment group
    amount,                // Payment amount
    currency,              // Currency code (ISO 4217)
    test,                  // Boolean: test mode
    kind,                  // "sale" or "authorization"
    payment_method,        // Card token details
    customer,              // Customer info
    proposed_at,           // Timestamp
  } = payload;

  // Process payment through the gateway
  const gatewayResult = await processPayment({
    amount,
    currency,
    cardToken: payment_method.data,
    capture: kind === "sale",
  });

  if (gatewayResult.success) {
    // Resolve the session via Shopify GraphQL
    await resolvePaymentSession(gid);
    return json({ redirect_url: null });
  } else {
    await rejectPaymentSession(gid, {
      code: "PROCESSING_ERROR",
      merchantMessage: gatewayResult.error,
    });
    return json({ redirect_url: null });
  }
}
```

## Offsite Payment Methods

Offsite payment methods redirect the customer to an external payment page (bank transfer portal, digital wallet provider, regional payment method).

### Flow

1. Customer selects the payment method at checkout
2. Shopify creates a payment session and sends it to the app
3. The app returns a redirect URL
4. Customer completes payment on the external page
5. External provider redirects back to the app's callback URL
6. The app resolves the payment session

### Session Handler (Offsite)

```typescript
export async function action({ request }: ActionFunctionArgs) {
  const payload = await request.json();

  const { id, gid, amount, currency, customer, cancel_url } = payload;

  // Create a payment intent with the external provider
  const paymentIntent = await externalProvider.createIntent({
    amount,
    currency,
    returnUrl: `https://my-app.example.com/payments/callback?session=${id}`,
    cancelUrl: cancel_url,
    customerEmail: customer.email,
  });

  // Store the mapping between Shopify session and external provider
  await db.paymentSession.create({
    data: {
      shopifySessionId: id,
      shopifyGid: gid,
      externalIntentId: paymentIntent.id,
      amount,
      currency,
    },
  });

  // Return the redirect URL
  return json({ redirect_url: paymentIntent.redirectUrl });
}
```

### Callback Handler

```typescript
// GET /payments/callback
export async function loader({ request }: LoaderFunctionArgs) {
  const url = new URL(request.url);
  const sessionId = url.searchParams.get("session");
  const status = url.searchParams.get("status");

  const session = await db.paymentSession.findUnique({
    where: { shopifySessionId: sessionId! },
  });

  if (!session) {
    throw new Response("Session not found", { status: 404 });
  }

  if (status === "success") {
    // Verify with external provider
    const intent = await externalProvider.getIntent(session.externalIntentId);
    if (intent.status === "completed") {
      await resolvePaymentSession(session.shopifyGid);
    }
  } else {
    await rejectPaymentSession(session.shopifyGid, {
      code: "BUYER_CANCELED",
      merchantMessage: "Customer canceled the payment",
    });
  }

  // Redirect back to Shopify checkout
  return redirect(`https://${session.shop}/checkouts`);
}
```

## Custom Payment Methods

Custom payment methods support alternative payment flows like bank transfers, crypto payments, buy-now-pay-later, or invoice-based payments.

### Manual Capture

For payment methods requiring manual capture (e.g., bank transfer verification):

```graphql
mutation pendingSession($id: ID!, $pendingExpiresAt: DateTime!) {
  paymentSessionPending(id: $id, pendingExpiresAt: $pendingExpiresAt) {
    paymentSession {
      id
      status { code }
    }
    userErrors { field message }
  }
}
```

The payment stays in "pending" state until the app resolves or rejects it (e.g., after confirming the bank transfer arrived).

### Void

Cancel an authorized payment that has not been captured:

```graphql
mutation voidSession($id: ID!) {
  paymentSessionVoid(id: $id) {
    paymentSession {
      id
      status { code }
    }
    userErrors { field message }
  }
}
```

### Capture

Capture a previously authorized payment:

```graphql
mutation captureSession($id: ID!, $amount: MoneyInput!) {
  captureSessionCreate(
    paymentId: $id
    amount: $amount
  ) {
    captureSession {
      id
      status { code }
    }
    userErrors { field message }
  }
}
```

### Refund

Process a refund for a captured payment:

```graphql
mutation refundSession($id: ID!, $amount: MoneyInput!) {
  refundSessionCreate(
    paymentId: $id
    amount: $amount
  ) {
    refundSession {
      id
      status { code }
    }
    userErrors { field message }
  }
}
```

### Refund Handler

```typescript
// POST /payments/refund
export async function action({ request }: ActionFunctionArgs) {
  const payload = await request.json();

  const { id, gid, payment_id, amount, currency, proposed_at } = payload;

  // Process refund through the gateway
  const refundResult = await gateway.refund({
    originalTransactionId: payment_id,
    amount,
    currency,
  });

  if (refundResult.success) {
    await resolveRefundSession(gid);
  } else {
    await rejectRefundSession(gid, {
      code: "PROCESSING_ERROR",
      merchantMessage: refundResult.error,
    });
  }

  return json({});
}
```

## Payment Session Lifecycle

```
┌─────────────────┐
│  Session Created │ ← Shopify sends POST to app
└────────┬────────┘
         │
    ┌────▼────┐
    │Processing│ ← App processes payment
    └────┬────┘
         │
    ┌────┴────────────────────┐
    │                         │
┌───▼───┐  ┌─────────┐  ┌───▼────┐
│Resolved│  │ Pending  │  │Rejected│
│(success│  │(awaiting)│  │(failed)│
└───┬────┘  └────┬─────┘  └────────┘
    │            │
    │       ┌────┴────┐
    │       │         │
    │  ┌────▼──┐ ┌───▼────┐
    │  │Resolve│ │ Reject │
    │  └───┬───┘ └────────┘
    │      │
┌───▼──────▼──┐
│  Authorized  │ ← (for "authorization" kind)
└──────┬───────┘
       │
  ┌────┴────┐
  │         │
┌─▼──┐  ┌──▼──┐
│Void│  │Capture│
└────┘  └──┬───┘
           │
      ┌────▼────┐
      │ Captured │
      └────┬─────┘
           │
      ┌────▼────┐
      │  Refund  │ (partial or full)
      └──────────┘
```

### Status Codes

| Code | Meaning |
|------|---------|
| `PENDING` | Payment is awaiting external confirmation |
| `RESOLVED` | Payment was successfully processed |
| `REJECTED` | Payment was declined or failed |
| `VOIDED` | Authorization was canceled before capture |
| `CAPTURED` | Funds have been collected |
| `PARTIALLY_REFUNDED` | Part of the captured amount was refunded |
| `REFUNDED` | Full amount was refunded |

### Rejection Reason Codes

| Code | When to Use |
|------|-------------|
| `PROCESSING_ERROR` | General processing failure |
| `BUYER_CANCELED` | Customer canceled the payment |
| `AUTHENTICATION_ERROR` | 3D Secure or other authentication failed |
| `INSUFFICIENT_FUNDS` | Card declined due to insufficient funds |
| `INVALID_PAYMENT_METHOD` | Card expired, invalid number, etc. |
| `RISKY` | Payment flagged as fraudulent |

## Redirect-Based Flows

For offsite payments, implement the redirect flow carefully:

### Security Considerations

- Validate the return URL is from the expected external provider
- Verify the payment status with the provider's API (do not trust URL parameters alone)
- Use signed/encrypted state parameters to prevent tampering
- Implement a timeout for pending redirects

### Handling Edge Cases

- **Customer closes browser during redirect** -- Implement a webhook from the external provider to resolve the session independently
- **Double submission** -- Make session resolution idempotent; resolving an already-resolved session should be a no-op
- **Timeout** -- Set `pendingExpiresAt` to auto-reject sessions that are not resolved within a reasonable time

## Testing with Sandbox Payments

### Development Store Testing

Development stores automatically simulate payments. No real transactions are processed.

### Test Cards for Credit Card Payments

| Card Number | Result |
|-------------|--------|
| `4242 4242 4242 4242` | Successful payment |
| `4000 0000 0000 0002` | Declined (generic) |
| `4000 0000 0000 9995` | Declined (insufficient funds) |
| `4000 0000 0000 0069` | Declined (expired card) |

Use any future expiry date and any 3-digit CVC.

### Testing Lifecycle Operations

Test the complete payment lifecycle:
1. Create a test order with the payment method
2. Verify authorization succeeds
3. Capture the payment
4. Process a partial refund
5. Process the remaining refund
6. Test void on an uncaptured authorization

### Webhook Testing

Verify that payment status webhooks fire correctly:
- `orders/paid` -- After successful capture
- `orders/partially_fulfilled` -- After partial fulfillment
- `refunds/create` -- After refund processing

### Load Testing

Simulate concurrent payment sessions to verify:
- Thread safety in session handling
- Database connection pooling under load
- External gateway rate limits
- Idempotency of session resolution

### Logging and Monitoring

Implement structured logging for payment operations:

```typescript
logger.info("Payment session processing", {
  sessionId: payload.id,
  amount: payload.amount,
  currency: payload.currency,
  kind: payload.kind,
  test: payload.test,
});

logger.info("Payment session resolved", {
  sessionId: payload.id,
  gatewayTransactionId: result.transactionId,
  processingTimeMs: Date.now() - startTime,
});

logger.error("Payment session failed", {
  sessionId: payload.id,
  errorCode: result.errorCode,
  errorMessage: result.errorMessage,
});
```
