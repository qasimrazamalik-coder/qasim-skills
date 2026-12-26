# BigCommerce App Marketplace Publishing

## App Marketplace Overview

The BigCommerce App Marketplace is the primary distribution channel for BigCommerce apps. Merchants browse, install, and manage apps through the Marketplace, which is accessible from the BigCommerce admin panel. Apps listed in the Marketplace benefit from organic discovery, BigCommerce's trust signal, and streamlined installation.

Publishing to the Marketplace requires passing a review process that validates technical quality, security, user experience, and content standards.

## App Submission Process

### Step 1: Complete Development

Before submitting, verify the app meets all technical requirements (detailed below). Test the complete installation, usage, and uninstallation flow on a sandbox store. Ensure all OAuth scopes are correct and all lifecycle callbacks (auth, load, uninstall) function properly.

### Step 2: Create the App Listing

In the BigCommerce Developer Portal, navigate to the app and complete the "App Marketplace" section:

**Required listing information:**

| Field | Requirements |
|-------|-------------|
| App Name | Clear, descriptive name. Must not include "BigCommerce" unless approved. Maximum 64 characters. |
| Summary | One-sentence description of the app's value proposition. Maximum 128 characters. |
| Description | Detailed description of features, benefits, and use cases. Minimum 200 characters. Supports Markdown formatting. |
| Category | Primary category (e.g., Marketing, Shipping, Payments, Analytics, Accounting, Inventory). Select the most relevant category. |
| Icon | 350x350 PNG or JPG. Must be the app's own branding, not BigCommerce's logo. |
| Screenshots | 3-5 screenshots showing the app in action. Recommended 1280x720 or higher. Show the app's value, not just settings pages. |
| Price | Free, one-time fee, or recurring subscription. Specify pricing tiers if applicable. |
| Support URL | Public URL where merchants can find documentation and contact support. |
| Privacy Policy URL | URL to the app's privacy policy. Required for apps that access customer data. |
| Terms of Service URL | URL to the app's terms of service. |

**Optional listing information:**

- Video URL -- A demo or walkthrough video hosted on YouTube or Vimeo.
- Integration details -- Describe integrations with other platforms or services.
- Case studies -- Links to merchant success stories or case studies.

### Step 3: Submit for Review

Click "Submit for Review" in the Developer Portal. The BigCommerce team reviews the app within 5-10 business days (timelines may vary). The app must be in a publicly accessible, production-ready state during review.

### Step 4: Review Process

The BigCommerce review team evaluates:

1. **Installation flow** -- Install the app and verify OAuth scopes are appropriate. Confirm the app loads correctly in the admin panel.
2. **Functionality** -- Test core features described in the listing. Verify the app delivers on its stated value proposition.
3. **Uninstallation** -- Uninstall the app and verify data cleanup. Check that no orphaned scripts, webhooks, or widgets remain.
4. **User experience** -- Evaluate the app panel UI. Check for BigDesign consistency, responsive layout, clear navigation, and error handling.
5. **Performance** -- Verify the app does not degrade store performance. Check script load times for storefront-injected scripts.
6. **Security** -- Verify OAuth token handling, webhook verification, HTTPS enforcement, and data protection.
7. **Listing quality** -- Review the app name, description, screenshots, and icon for accuracy and professionalism.

### Step 5: Address Feedback

If the review team requests changes, they provide specific feedback. Address each item and resubmit. Common feedback categories:

- Scope reduction -- The app requests scopes it does not use.
- UI inconsistencies -- The app panel does not match BigDesign guidelines.
- Missing error handling -- The app does not handle API errors gracefully.
- Incomplete uninstall -- The app leaves artifacts after uninstallation.
- Listing improvements -- Screenshots do not demonstrate value, or description is too vague.

### Step 6: Approval and Publication

Once approved, the app appears in the BigCommerce App Marketplace. Merchants can discover and install it immediately. Monitor installation metrics and merchant feedback through the Developer Portal.

## Technical Requirements

### Authentication and Security

- Implement the complete OAuth 2.0 flow (auth callback, token exchange, token storage).
- Verify JWT signatures on all load and uninstall callbacks.
- Store access tokens encrypted at rest.
- Never expose access tokens in client-side code, logs, or error messages.
- Use HTTPS for all callback URLs and API endpoints.
- Request only the minimum required OAuth scopes.

### Lifecycle Callbacks

- **Auth callback** must successfully exchange the authorization code and provision the store within 30 seconds.
- **Load callback** must verify the JWT, identify the store, and render the app UI within 5 seconds.
- **Uninstall callback** must clean up all store-specific data:
  - Delete stored access tokens and store metadata.
  - Remove registered webhooks.
  - Remove injected scripts (set `auto_uninstall: true` on all scripts).
  - Remove created widgets and placements.
  - Cancel background jobs for the store.

### Performance

- App panel UI must load within 5 seconds on a standard connection.
- Storefront-injected scripts must not exceed 100KB (minified and gzipped).
- Scripts must load asynchronously (`async` or `defer`) to avoid blocking page rendering.
- API calls from the app panel should not block the UI. Use loading indicators for operations that take more than 1 second.

### User Experience

- Use the BigDesign component library for the app panel UI.
- Provide clear onboarding instructions for first-time users.
- Display meaningful error messages when operations fail.
- Include a help/documentation link accessible from the app panel.
- Support responsive layouts for the admin panel iframe (minimum width: 768px).

### Data Handling

- Comply with GDPR, CCPA, and other applicable privacy regulations.
- Provide a data deletion mechanism when the merchant uninstalls the app.
- Never sell or share merchant data without explicit consent.
- Document data collection and usage in the privacy policy.

### Multi-Store Support

- Support multiple stores from a single app instance.
- Isolate store data -- one store's configuration must not affect another.
- Handle per-store rate limits independently.

## App Listing Optimization

### Title and Description

Write the app title and description for merchants, not developers. Focus on business outcomes:

- **Weak:** "REST API integration for order synchronization"
- **Strong:** "Automatically sync orders to your ERP -- eliminate manual data entry"

Include relevant keywords naturally: "shipping automation," "inventory sync," "abandoned cart recovery." Avoid keyword stuffing.

### Screenshots

Screenshots are the most influential listing element after the app name. Follow these guidelines:

1. **Show the value, not the setup.** Lead with screenshots of the app delivering results (a dashboard with insights, a completed sync, a customer-facing widget), not settings pages.
2. **Use real data.** Populate the screenshots with realistic store data, not lorem ipsum placeholders.
3. **Add captions.** Overlay brief captions explaining what each screenshot shows.
4. **Show the BigCommerce context.** Include the BigCommerce admin panel frame in at least one screenshot to show integration.
5. **Include mobile views.** If the app has a storefront component, show how it looks on mobile devices.

### Pricing Strategy

- **Free apps** drive the highest installation volume. Monetize through upsells, premium tiers, or external subscriptions.
- **Freemium** (free tier with paid upgrades) balances volume with revenue. Clearly communicate what is free vs. paid.
- **Paid apps** must demonstrate clear ROI in the listing. Include pricing on the listing page -- merchants distrust "Contact for pricing."
- **Free trial** (time-limited or feature-limited) lets merchants evaluate before committing. 14-day trials are the most common.

### Reviews and Ratings

After installation, prompt merchants to leave a review (but not immediately -- wait until they have used the app long enough to form an opinion). Respond to negative reviews professionally and promptly. Reviews significantly influence installation decisions.

## Partner Program

BigCommerce offers a partner program with tiered benefits for app developers.

### Partner Tiers

| Tier | Requirements | Benefits |
|------|-------------|----------|
| **Technology Partner** | Published app in the Marketplace. | Marketplace listing, developer resources, partner directory. |
| **Elite Technology Partner** | High-performing app with significant merchant adoption, revenue contribution, and quality metrics. | Featured placement in Marketplace, co-marketing opportunities, dedicated partner manager, early access to APIs and features. |

### Revenue Share

BigCommerce takes a revenue share on paid app subscriptions processed through the Marketplace. The percentage depends on the partner tier and agreement. Discuss revenue share terms with the BigCommerce partner team before setting prices.

### Partner Resources

- **Partner Portal** -- Access installation analytics, merchant feedback, revenue reports, and support tickets.
- **Developer Documentation** -- Comprehensive API reference, guides, and tutorials at `developer.bigcommerce.com`.
- **Community Forum** -- Developer community for questions, best practices, and announcements.
- **Sandbox Stores** -- Free sandbox stores for development and testing.
- **Partner Slack** -- Invite-only Slack workspace for partners to connect with BigCommerce engineers.
- **Beta Programs** -- Early access to new APIs, features, and platform changes.

## Post-Publication Maintenance

After publishing, maintain the app to retain merchants and grow installations:

- **Monitor webhook health.** Check the Developer Portal for deactivated webhooks and delivery failures.
- **Track API deprecations.** BigCommerce announces API deprecations in the changelog and developer blog. Update the app before deprecated endpoints are removed.
- **Respond to support requests.** BigCommerce may route merchant support requests through the partner portal. Respond within the SLA defined in the partner agreement.
- **Update the listing.** Refresh screenshots, description, and feature list when the app adds new capabilities.
- **Test with platform updates.** BigCommerce releases platform updates regularly. Test the app on sandbox stores after each major update to catch breaking changes early.
- **Maintain security.** Rotate API keys and webhook secrets periodically. Patch dependencies with known vulnerabilities. Monitor for unauthorized access to stored merchant data.
