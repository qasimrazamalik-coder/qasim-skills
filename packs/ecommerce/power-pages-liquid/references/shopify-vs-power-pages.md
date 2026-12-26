# Shopify Liquid → Power Pages Liquid Crib Sheet

This table mirrors `scripts/lib/shopify-patterns.txt` — every row here is also enforced by the PreToolUse hook. Use it as a mental translation guide.

## Tags

| Shopify | Power Pages |
|---|---|
| `{% paginate products by 12 %}...{% endpaginate %}` | `{% entitylist name:"Products" %}` (built-in paging via `entitylist.page`) **or** manual paging using `request.params['page']` + a sliced `for` loop / FetchXML `page` attribute. |
| `{% section 'header' %}` | `{% include 'snippet_or_template_name' %}` |
| `{% sections 'main' %}` | Power Pages has no sections object. Compose with web templates. |
| `{% schema %}...{% endschema %}` | Delete. Theme/page settings are configured in the Power Pages portal, not in Liquid. |
| `{% layout 'theme' %}` | `{% extends 'Layout 1 Column' %}` + `{% block main %}...{% endblock %}` |
| `{% form 'contact' %}` | `{% entityform name:"Contact" %}` (single-step) or `{% webform name:"Contact" %}` (multi-step) |
| `{% style %}.foo{}{% endstyle %}` | Raw `<style>.foo{}</style>` |
| `{% javascript %}...{% endjavascript %}` | Raw `<script>...</script>` |
| `{% render 'snippet' %}` | `{% include 'snippet' %}` |

## Objects

| Shopify | Power Pages |
|---|---|
| `product.title`, `product.price` | Dataverse rows via `{% fetchxml %}` or `{% entitylist %}`. Access fields by logical name: `row.cr_name`. |
| `products[handle]` | `entities['cr_product'][guid]` for single record by GUID; otherwise query. |
| `collection.products` | No collections. Query Dataverse via FetchXML or use an entity list/view. |
| `cart.items` | No cart. Build with Dataverse entities. |
| `customer.first_name`, `customer.email` | `user.firstname`, `user.emailaddress1` (the current portal `contact`). |
| `shop.name`, `shop.url` | `website.name`, `request.url`, `settings['BrandName']`. |
| `linklists.main_menu.links` | `weblinks['Default'].weblinks` |
| `block.settings.title` | No block settings. Snippet params or `{% include ... with %}`. |
| `section.settings.heading` | Same — use snippet params. |

## Filters

| Shopify | Power Pages |
|---|---|
| `{{ 'app.css' \| asset_url }}` | `{{ '/css/app.css' \| url }}` or a raw relative path. |
| `{{ image \| img_url:'large' }}` | Construct the URL directly (Dataverse annotation URL or web file path). |
| `{{ image \| img_tag }}` | Write the `<img>` tag explicitly. |
| `{{ price \| money }}` | Format manually, e.g. `${{ price }}` or `{{ price \| string }}`. |
| `{{ price \| money_with_currency }}` | Same — manual. |
| `{{ weight \| weight_with_unit }}` | Manual. |
| `{{ 'app.css' \| stylesheet_tag }}` | `<link rel="stylesheet" href="{{ '/css/app.css' \| url }}">` |
| `{{ 'app.js' \| script_tag }}` | `<script src="{{ '/js/app.js' \| url }}"></script>` |
| `{{ 'Hello World' \| handleize }}` | No handles. Pages have configured URL slugs. |
| `{% for p in collection.products \| within: 'sale' %}` | No `within`. Filter via FetchXML. |
| `{{ 'cart.title' \| t }}` | `{{ snippets['Cart Title'] }}` (snippets are language-aware automatically). |

## Date format strings

Power Pages uses **.NET** date format strings, not Ruby strftime tokens.

| Shopify (strftime) | Power Pages (.NET) |
|---|---|
| `'%Y-%m-%d'` | `'yyyy-MM-dd'` |
| `'%H:%M'` | `'HH:mm'` |
| `'%B %-d, %Y'` | `'MMMM d, yyyy'` |
| `'%A'` | `'dddd'` |
