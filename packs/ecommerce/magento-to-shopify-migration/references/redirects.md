# Redirects that keep the SEO

## The rule

**No URL with traffic ends in a 404**, and no redirect lands on a page that doesn't exist
or is empty. A product you don't migrate still gets a 301.

## The fallback ladder

From the most specific target to the least, for a URL whose page won't exist:

1. **Live product** → `/products/<handle>`.
2. **Dead child of a configurable** → the live parent. The visitor wanted that item in
   another size or colour; the parent still sells it.
3. **Dead product** → the deepest category it belonged to that will exist **and still
   has live products**. Depth comes from the category `level`, not from the id (ids of
   categories created later, like a Sale tree, are higher without being deeper). Skip
   categories whose collection won't be created or will be empty: a redirect to an empty
   collection is a soft 404.
4. **Category not migrated** → nearest ancestor collection with live products.
5. **Legacy custom redirect** → follow its target through the map until it reaches one
   of the above. Repeat in rounds: each resolved rule can resolve the ones that point at
   it.
6. **Nothing left** → the home of that market.

`build_redirect_map.py` applies this ladder and labels every rule with its `kind`, so you
can count how many fell to each step.

## Per store view, per market

- Build the map **per store view**. Magento store views have translated URL keys, and the
  same slug can mean different products in two stores.
- Targets go to the store view's **market prefix** in Shopify (`/fr/products/…` if French
  is a subfolder, nothing if it has its own domain). Set it in `stores.json`:

```json
{
  "1": {"code": "en", "source_prefix": "",    "target_prefix": "",    "host": "www.example.com"},
  "2": {"code": "fr", "source_prefix": "/fr", "target_prefix": "/fr", "host": "www.example.com"},
  "3": {"code": "de", "source_prefix": "",    "target_prefix": "",    "host": "www.example.de"}
}
```

- Shopify's redirect table is **path-only** and shared by every domain of the shop. Rules
  whose path means different things on two old domains go to `conflicts.csv`: those need
  an edge worker (or one Shopify store per domain).

## Verify by clicks, then by destination

1. **Click-weighted coverage** (`coverage_report.py --gsc`). Export Search Console pages
   per property (the API gives more than the UI's top 1,000). Target ≥99 % of clicks on a
   real target. The URLs without a rule, grouped by kind, tell you which enumerator to fix.
2. **What to stop worrying about.** Legacy redirects that fall back to the home look
   alarming in raw counts. Weighted by clicks they're usually close to zero. Measure, and
   if so, stop investing there.
3. **Orphan targets** (`coverage_report.py --existing`, then `check_destinations.py`
   against the store). Verifying only the source ("do I have a rule for this URL?") misses
   the worst case: a rule pointing at a collection nobody is going to create. On the day,
   that's a 404 at the end of a 301, which also wastes crawl budget.
4. **Live, after DNS** (`check_redirects_live.py`): old URL → hops → final page 200 on the
   expected path. Rehearse first on a test hostname with `--rewrite-host`.

## Things that aren't redirects

- **Paths that stay on the old origin** (a blog, a help center): route them, don't
  redirect them. Pass them as `--keep` to the coverage report.
- **Files** (PDF manuals, size charts) indexed under Magento media paths: serve them from
  their new location at the same path if you can.
- **Search Console:** submit the new sitemaps. Don't use "Change of address" when the
  domains stay the same.

## After go-live

Log the old paths that 404 (CDN analytics or the edge worker), sort by hits, and add rules
for anything with real traffic. Do it hourly on day one, then daily for a week. Compare
Search Console clicks per property against the four weeks before.
