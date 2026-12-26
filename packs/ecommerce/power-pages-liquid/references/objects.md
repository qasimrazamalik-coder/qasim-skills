# Power Pages Liquid Object Reference

## `user`

Current authenticated portal user (a Dataverse `contact` record). `null` if anonymous.

```liquid
{% if user %}
  Hello {{ user.firstname }} {{ user.lastname }}
  {% if user | has_role:'Administrators' %}
    <a href="/admin">Admin</a>
  {% endif %}
{% else %}
  <a href="/SignIn">Sign in</a>
{% endif %}
```

Common attributes: `id`, `fullname`, `firstname`, `lastname`, `emailaddress1`, `mobilephone`, `parentcustomerid`, and any custom contact attributes. Helper: `user.roles` (array of role names).

## `page`

The currently rendered web page (a Dataverse `adx_webpage` row).

- `page.id`, `page.title`, `page.url`
- `page.parent` — parent web page (nullable)
- `page.children` — child web pages
- `page.siblings`
- `page.adx_copy` — main content HTML
- `page.adx_summary` — summary HTML
- `page.breadcrumbs`
- Any custom attribute by logical name.

## `website`

The active website (`adx_website`).

- `website.id`, `website.name`
- `website.selected_language` — current language
- `website.languages` — all enabled languages
- Site settings appear under `settings`, not `website`.

## `request`

Incoming request information.

- `request.url` — full URL
- `request.path` — path only
- `request.path_and_query`
- `request.params['key']` — query string + form params (also alias `params['key']`)

`params['page']` is the conventional pager key.

## `params`

Alias of `request.params`.

```liquid
{% assign page_num = params['page'] | default: 1 | integer %}
```

## `settings`

Site Settings configured in the portal. Keyed by setting name.

```liquid
{% assign brand = settings['BrandName'] | default:'Contoso' %}
```

## `snippets`

Content snippets (HTML content authored in the portal). Keyed by snippet name. Language-aware automatically.

```liquid
{{ snippets['Footer Disclaimer'] }}
{% editable snippets['Footer Disclaimer'] type:'html' %}
```

## `entities`

Dataverse entity accessor. `entities['logicalname'][guid]` fetches a single record.

```liquid
{% assign product = entities['cr_product']['00000000-0000-0000-0000-000000000000'] %}
{{ product.cr_name }}
```

Prefer `{% fetchxml %}` or `{% entitylist %}` for sets — `entities[...][id]` is for single-record lookups by GUID.

## `sitemap`

Hierarchical navigation root.

- `sitemap.root` — root node
- `sitemap.current` — current page's node
- Each node: `title`, `url`, `description`, `children`, `is_sitemap_ancestor`, `is_sitemap_current`

```liquid
<ul>
  {% for node in sitemap.root.children %}
    <li><a href="{{ node.url }}">{{ node.title }}</a></li>
  {% endfor %}
</ul>
```

## `sitemarkers`

Named anchors to specific pages, configured in the portal.

```liquid
<a href="{{ sitemarkers['Profile'].url }}">My Profile</a>
```

## `weblinks`

Configured web link sets (navigation menus).

```liquid
{% assign nav = weblinks['Default'] %}
<nav>
  {% for link in nav.weblinks %}
    <a href="{{ link.url }}">{{ link.name }}</a>
  {% endfor %}
</nav>
```

## `forloop` / `tablerowloop`

Standard Liquid loop helpers: `index`, `index0`, `rindex`, `first`, `last`, `length`.

## `now`

Current server time (DateTime).

```liquid
Year: {{ now | date:'yyyy' }}
```

## Anti-patterns (NOT objects in Power Pages)

`product`, `products`, `collection`, `collections`, `cart`, `customer`, `shop`, `linklists`, `block`, `section`, `template`, `theme`, `shopify`. None of these exist. The hook blocks them.
