# Power Pages Liquid Filter Reference

Power Pages Liquid is **DotLiquid**-based. Most standard Ruby Liquid filters are available, but the semantics occasionally differ, and Power Pages adds a few of its own. Shopify's commerce filters (`money`, `asset_url`, `img_url`, etc.) do **not** exist here — the plugin's hook blocks them.

## Power Pages-specific filters

### `has_role`

Boolean check for a user's role membership.

```liquid
{% if user | has_role:'Administrators' %}
  <a href="/admin">Admin</a>
{% endif %}
```

### `liquid`

Renders a string as Liquid. Use sparingly (auth-author content).

```liquid
{{ snippets['Banner'] | liquid }}
```

### `url`

Resolves a site-relative URL, honoring language and base path.

```liquid
<a href="{{ '/about' | url }}">About</a>
```

### `url_escape`

URL-encodes a string for safe inclusion in URLs.

```liquid
<a href="/search?q={{ params.q | url_escape }}">Search</a>
```

### `xml_escape` / `escape` / `h`

HTML/XML-escape output. `h` is an alias for `escape`.

```liquid
<title>{{ page.title | h }}</title>
```

### Type coercion: `boolean`, `integer`, `decimal`, `string`

DotLiquid-specific. Useful when reading `request.params`.

```liquid
{% assign n = params['page'] | default:1 | integer %}
```

## Standard Liquid filters (work as expected)

String: `append`, `prepend`, `capitalize`, `upcase`, `downcase`, `strip`, `lstrip`, `rstrip`, `truncate`, `truncatewords`, `replace`, `replace_first`, `remove`, `remove_first`, `split`, `newline_to_br`, `strip_html`, `strip_newlines`, `escape`, `escape_once`.

Math: `plus`, `minus`, `times`, `divided_by`, `modulo`, `round`, `ceil`, `floor`, `abs`, `at_least`, `at_most`.

Array: `size`, `first`, `last`, `join`, `sort`, `sort_natural`, `reverse`, `uniq`, `where`, `map`, `compact`, `concat`, `slice`.

Date: `date` — accepts .NET format strings (e.g., `'yyyy-MM-dd'`, `'g'`, `'F'`) **not** Ruby strftime tokens.

```liquid
{{ now | date:'yyyy-MM-dd HH:mm' }}
{{ record.createdon | date:'F' }}
```

Misc: `default`, `json` (serialize to JSON).

## Shopify filters that do NOT exist here

Blocked by the hook. Replacements:

| Shopify filter | Power Pages equivalent |
|---|---|
| `asset_url`, `asset_img_url`, `img_url` | Site-relative path or `\| url` |
| `img_tag` | Write `<img>` explicitly |
| `money`, `money_with_currency`, `money_without_currency`, `money_without_trailing_zeros` | Format manually (`\| string`, arithmetic) |
| `weight_with_unit` | Format manually |
| `stylesheet_tag`, `script_tag` | Raw `<link>` / `<script>` tags |
| `handleize`, `handle` | No handles — pages have configured URL slugs |
| `within` | No collection context |
| `t` (Shopify translation) | `snippets['Name']` (language-aware) |
