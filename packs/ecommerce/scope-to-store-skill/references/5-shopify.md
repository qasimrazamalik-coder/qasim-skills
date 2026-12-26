# Stage 5: Port into the Shopify theme

Target: the approved mockup, pixel and behaviour, inside the client's theme. Works for Dawn, Impact or any Online Store 2.0 theme, free or paid.

## Access
Use **Shopify CLI** (Node 22.12+): `npm i -g @shopify/cli`. It signs in through the browser with the user's own account, or takes a Theme Access app password in `SHOPIFY_CLI_THEME_TOKEN`. Writing theme files straight through the Admin API needs a separate exemption from Shopify, so do not build the workflow on it.

```bash
shopify theme list --store <store>.myshopify.com
shopify theme pull --store <store>.myshopify.com --theme <id> --path theme
```

## Protect first
- Work in a **private** git repo. Never publish a paid theme's code.
- Commit the untouched theme export, then branch.
- Never use `--live`, `--allow-live` or `--publish`.

## Upload to an unpublished theme
First time (creates a new unpublished copy, editor settings included):
```bash
shopify theme push --path theme --unpublished --theme "Redesign preview" --nodelete
```
Updates (keeps what was changed in the theme editor on the preview):
```bash
shopify theme push --path theme --theme <previewId> --nodelete --ignore "templates/*.json" --ignore "sections/*.json" --ignore "config/settings_data.json"
```
A **new** JSON template or section group added later is skipped by those ignores: push it once with `--only "templates/<name>.json"`.
Without `--nodelete`, the push removes remote files that are missing locally.
Run `shopify theme check --path theme` before pushing, and `shopify theme dev --path theme` for live local preview.

## Learn the theme before editing
Read `layout/theme.liquid`, header and footer section groups, `config/settings_schema.json`, the product and collection sections, cart drawer, how CSS/JS are loaded, variant and cart events, app blocks and app embeds. Write ten lines on how it works.

## Port as a namespaced layer
- One prefix for everything (for example `x-`): `assets/x.css`, `x-*.js`, `sections/x-*.liquid`, `snippets/x-*.liquid`, alternate templates.
- Keep the theme's own cart, checkout, app blocks and analytics working.
- Scope CSS so theme and layer do not leak into each other.
- Output the mockup's data shape from Liquid. For large catalogues use an alternate template (`collection.x-catalog.liquid`, `{% layout none %}`, paginate by 50, fetch `?view=x-catalog&page=N`, cache in `sessionStorage`).
- Every visible text, image and link comes from a section or block setting; fallback only when blank.
- Real sizes, stock and compare-at prices only. Cart uses `/cart/add.js` and `/cart.js`.
- Keep SEO: canonical, structured data, one H1, internal links, existing URLs (301 anything that moves).

## Not from theme code
Discounts, menus, pages, redirects, shipping and apps are store changes. List them, show a dry run, apply only after approval.

## Verify on the preview
Open `https://<domain>/?preview_theme_id=<id>` and compare page by page with the mockup. Then [qa.md](qa.md): a real add to cart, every filter, checkout handoff, each changed setting in the theme editor.

**Gate:** publishing is the merchant's decision. Give the preview link and the open items.
