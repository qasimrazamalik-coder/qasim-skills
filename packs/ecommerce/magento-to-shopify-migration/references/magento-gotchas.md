# Magento data traps

Things in a Magento 2 database that look simple and aren't. Each one cost a real
migration time or data. Applies to Magento Open Source and Adobe Commerce unless noted.

## The dump

Take the catalog tables, not the whole database. A starting list:

```
store store_group store_website core_config_data
eav_entity_type eav_attribute eav_attribute_label eav_attribute_option eav_attribute_option_value
catalog_eav_attribute
catalog_product_entity catalog_product_entity_varchar catalog_product_entity_int
catalog_product_entity_decimal catalog_product_entity_text catalog_product_entity_datetime
catalog_product_entity_media_gallery catalog_product_entity_media_gallery_value
catalog_product_entity_media_gallery_value_to_entity
catalog_product_website catalog_product_relation
catalog_product_super_attribute catalog_product_super_link
cataloginventory_stock_item
catalog_category_entity catalog_category_entity_varchar catalog_category_entity_int
catalog_category_entity_text catalog_category_product
cms_page cms_page_store cms_block cms_block_store
url_rewrite
```

Add the tables of your layered-navigation / SEO extensions, reviews, and anything the
merchant sells through. Tables that are easy to forget:

- `eav_attribute_label`: attribute names **per store view**. Without it every language
  shows the admin label ("Color" in the French store).
- `catalog_product_entity_datetime`: `special_from_date` / `special_to_date`. Without it
  an expired or future `special_price` looks like a live discount.
- `catalog_category_entity_text`: category descriptions and meta descriptions. Measure it
  there, not in `_varchar`, or you'll conclude the store has no category SEO text.
- `cms_*`: content pages are often where the evergreen organic traffic is (buying guides,
  size charts).

Run it with `set -o pipefail`, check the file size (`mysqldump | gzip` returns gzip's exit
code: a failed dump leaves a 20-byte file and exit 0), and compare the SHA-256 on the
server and on your machine. Name each dump by date and extract it into its own folder.

## EAV

- **Resolve IDs by code, never assume them.** `catalog_category` is entity type 3 and
  `catalog_product` is 4 in the textbook, not in every install. Look them up in
  `eav_entity_type` by `entity_type_code`, then the attribute in `eav_attribute` by
  `attribute_code` + `entity_type_id`. If the lookup fails, stop: a `None` attribute id
  turns a filter off silently and every category picks up a random varchar
  (`meta_title`, `url_path`...) as its URL key.
- **Scopes.** `store_id = 0` is the default value; a row for a store view overrides it.
  Read the override first, fall back to 0.
- **Adobe Commerce with content staging** links EAV values by `row_id`, not `entity_id`,
  and keeps several rows per entity (one per scheduled version). Map `row_id` → the
  current version before reading values.
- **Option labels** per store view live in `eav_attribute_option_value`; the id alone means
  nothing.

## URLs and handles

- **`url_key` is unique per level** of the category tree; a Shopify handle is global.
  Mirror trees (Sale, Outlet, Gifts) repeat the same keys under another parent. Detect
  collisions before creating collections (`handles.py`).
- Keep **one handle normaliser** for the whole pipeline. Two of them produce
  `brand_name` and `brand-name` as two collections of the same brand.
- The **source** slug (Magento, indexed by Google) is never normalised; the **target**
  handle (Shopify) always is.
- Translated `url_key`s per store view: the source path differs by store, the Shopify
  handle is one per product (plus optional translated handles).

## `url_rewrite`

- `entity_type` is `product`, `category`, `cms-page` or `custom`. `store_id = 0` rows are
  admin scope: ignore them.
- Products have one row per category path too (`kitchen/mugs/red-mug.html`): all of them
  redirect to the same product.
- `custom` rows with `redirect_type = 0` are internal rewrites, and their `target_path`
  can be `catalog/product/view/id/123`: resolve the id.
- `custom` rows with 301/302 are years of manual redirects pointing at Magento paths,
  often at other redirects. Follow the chain through your own map
  (`build_redirect_map.py` does several rounds).
- **Layered-navigation SEO landings** (from third-party extensions) are generated on the
  fly: not in `url_rewrite`, often not in the sitemap. Enumerate them from the extension's
  option tables plus Search Console. Check the URL separator against the live site before
  generating thousands of URLs (some use `_`, not `-`), and check which attribute types
  really have root-level pages (often only brands).
- `/catalog/product/view/id/…` and `/catalog/category/view/id/…` URLs can be indexed too.

## Stock, visibility, prices

- **Sellable ≠ `is_in_stock`.** A product with stock management off sells regardless of
  quantity. Effective setting: if `use_config_manage_stock = 1`, take
  `cataloginventory/item_options/manage_stock` from `core_config_data`; otherwise the row's
  `manage_stock`. A configurable is sellable if any child is.
- Magento can hide out-of-stock products from listings and still serve their page with a
  200 ("Display Out of Stock Products"). Shopify shows every active product in its
  collections unless you build that rule. Decide it explicitly.
- Children with visibility "Not visible individually" sometimes have URL rewrites and
  traffic. Redirect them to the parent, not to a category.
- **Catalog price rules** aren't in the product tables: the indexer computes them into
  `catalogrule_product_price`. Export them on the same day as the dump or prices won't
  match.
- Tier prices and customer-group prices need a plan of their own (B2B catalogs, discount
  apps, or not migrated): decide before loading.

## Content and media

- **CMS triage.** Not every CMS page should exist in Shopify: the 404 page, the old home,
  thank-you pages, expired campaigns. Redirect those to a real page instead of creating
  them.
- CMS pages, blocks and category descriptions carry absolute links to the old domain.
  Rewrite them with the same 301 map (`rewrite_internal_links.py`); leave the ones the map
  can't resolve as they are.
- **Media:** verify downloads by SHA-256, not by size. A failed and resumed download can
  have the right size and broken bytes.
- PDFs and files under `/media/` can rank in search. Serve them from their new home; don't
  redirect them to a page.

## Fresh dumps

- Between two dumps a simple product can become a variant of another: its handle
  disappears and every rule that pointed at it now points at nothing. Diff the handles of
  each new export against the previous one, then re-run `coverage_report.py --existing`
  and `check_destinations.py`.
