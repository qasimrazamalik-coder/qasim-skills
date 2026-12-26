# Shopify facts that shape a migration

Checked against shopify.dev and help.shopify.com in December 2026 (Admin API 2026-10).
Limits change: re-read the linked page before relying on a number, and read your own
store's values with `scripts/audit_store.py`. Lines marked **Field note** come from doing
a migration, not from the docs.

## API

- **Versions.** Quarterly releases, each supported at least 12 months. 2026-10 is the
  latest stable at the time of writing. Pin one for the whole migration.
  [Versioning](https://shopify.dev/docs/api/usage/versioning)
- **GraphQL, not REST.** The REST Admin API is legacy. Everything a migration needs
  (markets, translations, metafield definitions, bulk operations) is in GraphQL, and some
  of it only there. [REST Admin API](https://shopify.dev/docs/api/admin-rest)
- **Authentication.** Admin-created custom apps (static `shpat_` token) can no longer be
  created. Apps from the Dev Dashboard use the client credentials grant:
  `POST https://{shop}.myshopify.com/admin/oauth/access_token` with `client_id`,
  `client_secret`, `grant_type=client_credentials`. The token lasts 24 hours and it only
  works when the app and the store are in the same organization.
  [Client credentials grant](https://shopify.dev/docs/apps/build/authentication-authorization/client-credentials-grant)
- **Rate limits.** Points restored per second: Standard 100, Advanced 200, Plus 1,000,
  Enterprise 2,000. One query can cost at most 1,000 points. A throttled query returns
  **HTTP 200** with `errors[].extensions.code = "THROTTLED"`; every response carries
  `extensions.cost.throttleStatus { maximumAvailable currentlyAvailable restoreRate }`.
  [Rate limits](https://shopify.dev/docs/apps/build/apis/graphql-admin/rate-limits)
  **Field note:** sleeping a blind exponential backoff on THROTTLED is how parallel loads
  lose writes. Wait `(requestedQueryCost − currentlyAvailable) / restoreRate`, and keep
  one shared bucket for all threads.
- **Pagination and counts.** 250 objects per page. Pagination stops at **25,000 objects**
  per connection. `productsCount`, `collectionsCount`, `pagesCount`, `urlRedirectsCount`
  stop at 10,000 unless you pass `limit: null`. Array inputs take at most 250 items.
  [Pagination](https://shopify.dev/docs/api/usage/pagination-graphql) ·
  [Limits](https://shopify.dev/docs/api/usage/limits)
  For big catalogs read with bulk operations, or look up by handle
  (`productByIdentifier`, `collectionByIdentifier`).

## Catalog

- **Variants and options.** The default is 2,048 variants per product. The real numbers
  for a store are in `shop.resourceLimits { maxProductVariants maxProductOptions }`.
  [ShopResourceLimits](https://shopify.dev/docs/api/admin-graphql/latest/objects/ShopResourceLimits)
- **`productSet` replaces list fields.** For `variants`, `metafields` and `collections`,
  whatever you don't send is deleted. Other fields you omit stay as they are.
  [productSet](https://shopify.dev/docs/api/admin-graphql/latest/mutations/productSet)
  **Field note:** after go-live rehearsals the merchant's team edits products in Shopify.
  A delta that re-sends products with `productSet` erases their metafields. Send partial
  updates with `productUpdate`, `productVariantsBulkUpdate` and `metafieldsSet`.
- **Metafields as smart-collection conditions.** The definition needs the
  `smartCollectionCondition` capability (`useAsCollectionCondition` is deprecated), and
  each metafield rule in `CollectionRuleInput` needs `conditionObjectId` = the metafield
  definition's id.
  [CollectionRuleInput](https://shopify.dev/docs/api/admin-graphql/latest/input-objects/CollectionRuleInput)
  **Field note:** without `conditionObjectId` the error says *"The metafield definition
  does not exist or is not configured for smart collections"*, which sends you to check the
  definition. The definition is fine; the rule is missing the id.
- **Field note:** deleting a metafield definition with `deleteAllAssociatedMetafields`
  also deletes the translations of those values.

## Translations

- `translationsRegister` (needs `write_translations`), at most 250 translations per call;
  read with `translatableResources(resourceType:)`.
  [translationsRegister](https://shopify.dev/docs/api/admin-graphql/latest/mutations/translationsRegister)
- **Field note:** when verifying, compare only where the translation differs from the base
  value. Translators skip values identical to the base and Shopify serves the base, so a
  naive comparison reports false failures.
- **Field note:** some fields have no language (video ids, codes, measurements). Don't
  flag or delete them as "untranslated".

## Redirects

- **100,000** URL redirects on non-Plus plans, **20,000,000** on Plus.
  [URL redirects](https://help.shopify.com/en/manual/online-store/menus-and-links/url-redirect)
- CSV import header: `Redirect from,Redirect to`. Importing a path that already exists
  updates it.
- A redirect is a **path**, with no host. All domains of the shop share the table: if two
  old domains used the same path for different pages, only one rule fits.
  `build_redirect_map.py` writes those to `conflicts.csv`.
- A Magento store with years of history can have more URLs than the non-Plus limit. Options: trim
  by clicks (most legacy redirects get none), or serve the map from an edge worker in
  front of the store (Cloudflare Workers, Fastly, etc.), which also has no ceiling and
  keeps the map versioned in your repo.

## Search & Discovery filters

From [Filters](https://help.shopify.com/en/manual/online-store/search-and-discovery/filters):

- At most **25 filters** per store.
- At most **100 values shown per filter**; the rest are hidden.
- Collections with **more than 5,000 products show no filters**. Search results with more
  than 100,000 products show no filters. Counts use the first 1,000 results.

**Field note:** a filter only shows the values present in the collection being viewed. A
filter with hundreds of values store-wide can be fine everywhere except in the one collection that
holds more than 100 of them. Count values per collection before cutting any.

**Field note:** a site-search app is not a filter app. If Magento filtered categories with
a layered-navigation extension, check what replaces it in Shopify before you promise it.

## Store setup

- **Field note:** get the store's country, currency and weight unit right before loading
  anything. Changing the country of an existing store is not a simple setting.
- **Field note:** if a CDN/proxy like Cloudflare sits in front, don't turn on "Always Use
  HTTPS" for the Shopify hostnames: it can break Shopify's certificate renewal. Use a
  redirect rule that leaves `/.well-known/acme-challenge/` alone.
