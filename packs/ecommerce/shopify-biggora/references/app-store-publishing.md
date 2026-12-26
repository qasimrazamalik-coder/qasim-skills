# App Store Publishing

## App Listing Requirements

Publishing to the Shopify App Store requires meeting listing standards, implementing mandatory features, and passing the app review process.

### Required Listing Information

| Field | Requirements |
|-------|-------------|
| App name | Unique, descriptive, not misleading. Cannot contain "Shopify" unless approved. Maximum 30 characters. |
| Tagline | Short description of core functionality. Maximum 100 characters. |
| Detailed description | Explain what the app does, who it is for, and key features. Minimum 200 characters. |
| Key benefits | 3-5 bullet points highlighting core value propositions. |
| Category | Select the most relevant App Store category (e.g., Marketing, Sales, Shipping). |
| Screenshots | 3-5 screenshots showing the app in action. Minimum resolution 1600x900. Show real UI, not mockups. |
| App icon | 1200x1200 PNG with no rounded corners (Shopify applies them). Must be visually distinct. |
| Video (optional) | 30-60 second demo video. Hosted on YouTube or Vimeo. Strongly recommended for conversion. |
| Support URL | Link to documentation, FAQ, or support portal. Must be active. |
| Privacy policy URL | Link to privacy policy. Required for all apps handling customer data. |
| Pricing | Free, freemium, free trial, or paid. Define plan tiers and pricing. |

### Screenshots Best Practices

- Show the embedded admin interface with real data
- Include annotations highlighting key features
- Show the merchant experience (admin views) and optionally the customer experience (storefront)
- Demonstrate the extension surfaces (checkout, theme, admin actions)
- Use consistent branding across all screenshots

### App Description Best Practices

Structure the description clearly:

1. Opening paragraph -- What the app does and the problem it solves
2. Key features -- Bulleted list of capabilities
3. How it works -- Brief workflow description
4. Who it is for -- Target merchant profile (small business, enterprise, specific industry)
5. Support information -- How to get help

## App Review Process and Timeline

### Submission Steps

1. Complete the app listing in the Partner Dashboard
2. Verify all mandatory features are implemented (GDPR webhooks, billing, etc.)
3. Submit for review via the Partner Dashboard
4. Shopify's review team evaluates the app
5. Receive approval or feedback with required changes

### Timeline

- **Initial review** -- 5-10 business days (varies by complexity and review queue)
- **Resubmission after changes** -- 3-5 business days
- **Average total time** -- 2-4 weeks from first submission to approval

### What Reviewers Evaluate

| Area | Criteria |
|------|----------|
| Functionality | App works as described. All features function correctly. |
| Performance | App loads quickly. API calls are efficient. No excessive rate limit usage. |
| Security | OAuth implemented correctly. HMAC verification on webhooks. No exposed credentials. |
| UX quality | Consistent with Shopify admin (Polaris design system). Clear error messages. Responsive. |
| GDPR compliance | All three mandatory webhooks implemented and functional. |
| Billing | If paid, Billing API is used correctly. Test charges work. |
| Documentation | Support URL is active. Instructions are clear. |
| Privacy | Privacy policy is accessible and covers data handling practices. |
| App listing | Screenshots are accurate. Description is not misleading. |

## Common Rejection Reasons

### Mandatory Feature Failures

- **Missing GDPR webhooks** -- All three GDPR endpoints (customers/data_request, customers/redact, shop/redact) must be implemented and return 200 status codes. This is the most common rejection reason.
- **Missing app/uninstalled webhook** -- Must clean up sessions and stop background processing on uninstall.
- **Billing API not used** -- Paid apps must use Shopify's Billing API. External payment collection is not allowed.

### Security Issues

- **Unverified webhooks** -- All incoming webhooks must verify HMAC signatures.
- **Exposed API keys** -- Credentials must not be visible in client-side code or public repositories.
- **Missing CSRF protection** -- State-changing operations must be protected.
- **HTTP used instead of HTTPS** -- All endpoints and redirects must use HTTPS.

### UX Problems

- **Not using Polaris components** -- Embedded apps must use Polaris for a consistent admin experience.
- **Broken responsive layout** -- App must function on smaller screens and the Shopify mobile app.
- **Missing loading states** -- Show loading indicators during API calls.
- **Unclear error messages** -- Errors must explain what went wrong and how to fix it.

### Performance Issues

- **Slow page loads** -- Embedded pages must load within 3 seconds.
- **Excessive API calls** -- Inefficient queries that consume too much rate limit budget.
- **No pagination** -- Lists that attempt to load all records at once.

### Listing Issues

- **Misleading screenshots** -- Screenshots must show the actual app UI.
- **Inaccurate description** -- Description must match actual app functionality.
- **Broken support URL** -- Support page must be accessible and functional.

## Billing API Integration

Shopify requires all paid apps to use the Billing API. Direct payment collection (Stripe, PayPal, etc.) is not permitted for apps on the Shopify App Store.

### Recurring Charges (Subscriptions)

```graphql
mutation createSubscription($name: String!, $amount: Decimal!, $interval: AppPricingInterval!, $returnUrl: URL!) {
  appSubscriptionCreate(
    name: $name
    returnUrl: $returnUrl
    test: true
    lineItems: [
      {
        plan: {
          appRecurringPricingDetails: {
            price: { amount: $amount, currencyCode: USD }
            interval: $interval
          }
        }
      }
    ]
  ) {
    appSubscription {
      id
      status
    }
    confirmationUrl
    userErrors { field message }
  }
}
```

Variables:
```json
{
  "name": "Premium Plan",
  "amount": "9.99",
  "interval": "EVERY_30_DAYS",
  "returnUrl": "https://my-app.example.com/billing/callback"
}
```

The `confirmationUrl` is returned to redirect the merchant to Shopify's billing approval page. After approval, the merchant is redirected back to `returnUrl` with a `charge_id` parameter.

### Usage-Based Charges

For metered billing (charge based on usage):

```graphql
mutation createUsageSubscription($name: String!, $cappedAmount: Decimal!, $terms: String!, $returnUrl: URL!) {
  appSubscriptionCreate(
    name: $name
    returnUrl: $returnUrl
    test: true
    lineItems: [
      {
        plan: {
          appUsagePricingDetails: {
            cappedAmount: { amount: $cappedAmount, currencyCode: USD }
            terms: $terms
          }
        }
      }
    ]
  ) {
    appSubscription { id }
    confirmationUrl
    userErrors { field message }
  }
}
```

Record usage:

```graphql
mutation recordUsage($subscriptionLineItemId: ID!, $amount: Decimal!, $description: String!) {
  appUsageRecordCreate(
    subscriptionLineItemId: $subscriptionLineItemId
    price: { amount: $amount, currencyCode: USD }
    description: $description
  ) {
    appUsageRecord { id }
    userErrors { field message }
  }
}
```

### One-Time Charges

```graphql
mutation createOneTimeCharge($name: String!, $amount: Decimal!, $returnUrl: URL!) {
  appPurchaseOneTimeCreate(
    name: $name
    price: { amount: $amount, currencyCode: USD }
    returnUrl: $returnUrl
    test: true
  ) {
    appPurchaseOneTime { id status }
    confirmationUrl
    userErrors { field message }
  }
}
```

### Billing Best Practices

- Always set `test: true` during development. Test charges are not billed.
- Check the subscription status on each request to handle cancellations.
- Provide a free trial period for new users.
- Show clear pricing on the app listing and within the app.
- Handle the `app_subscriptions/update` webhook to react to billing changes.

### Checking Active Subscription

```graphql
query {
  currentAppInstallation {
    activeSubscriptions {
      id
      name
      status
      currentPeriodEnd
      lineItems {
        plan {
          pricingDetails {
            ... on AppRecurringPricing {
              price { amount currencyCode }
              interval
            }
            ... on AppUsagePricing {
              cappedAmount { amount currencyCode }
              balanceUsed { amount currencyCode }
              terms
            }
          }
        }
      }
    }
  }
}
```

### Revenue Share

Shopify takes a revenue share from App Store apps:
- **0%** on the first $1M USD in annual revenue (per Shopify's reduced revenue share program)
- **15%** on revenue above $1M

## App Listing Optimization

### Search and Discovery

- Use relevant keywords in the app title and description
- Select the most accurate categories and subcategories
- Complete all optional listing fields (integrations, requirements, languages)
- Encourage merchants to leave reviews (but never incentivize reviews)

### Conversion Optimization

- Lead with the primary value proposition
- Include a demo video (apps with videos convert significantly better)
- Show before/after screenshots
- Display trust signals (number of installs, average rating, "Built for Shopify" badge)
- Offer a free plan or free trial to reduce friction

### Review Monitoring

- Respond to all reviews within 48 hours
- Address negative reviews with actionable solutions
- Use feedback to prioritize feature development
- Report fake or policy-violating reviews to Shopify

## Built for Shopify Program

The "Built for Shopify" badge is a quality designation for apps that meet Shopify's highest standards.

### Requirements

- Meet all standard app review criteria
- Demonstrate excellent performance (fast load times, efficient API usage)
- Use native Shopify features (App Bridge, Polaris, extension model) where applicable
- Maintain a high merchant satisfaction rating
- Provide excellent support responsiveness
- Follow Shopify's latest recommended practices (embed via App Bridge 4.x, use TOML-based configuration)

### Benefits

- "Built for Shopify" badge on the App Store listing
- Improved search ranking in the App Store
- Eligibility for Shopify-curated collections
- Access to early partner programs and beta features

## Versioning Strategy

### App Versioning

Maintain a clear version history for the app:

```bash
# Deploy with version message
shopify app deploy --message "v2.1.0 - Added checkout extension"
```

### Recommended Versioning Approach

- **Major version** -- Breaking changes, new pricing tiers, removal of features
- **Minor version** -- New features, new extension types, significant improvements
- **Patch version** -- Bug fixes, performance improvements, minor UI updates

### API Version Management

- Track Shopify API versions used by the app
- Update to new API versions within 6 months of release
- Test with the release candidate before the stable version launches
- Subscribe to the Shopify developer changelog for deprecation notices
- Set up automated tests that run against each API version

### Extension Versioning

Extensions are versioned with the app. Each `shopify app deploy` creates a new app version that includes all extension bundles. Extension updates take effect immediately for all merchants after deployment.

### Migration Strategy

When introducing breaking changes:
1. Deploy the new version alongside the old version (feature flags)
2. Notify merchants via the app's dashboard or email
3. Provide a migration period (30-90 days)
4. Remove the old version after the migration period
5. Update the app listing description to reflect changes
