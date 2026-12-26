# Power Pages Liquid Tag Reference

Standard Liquid control-flow tags (`if`, `unless`, `case`, `for`, `tablerow`, `cycle`, `assign`, `capture`, `increment`, `decrement`, `comment`, `raw`, `include`) work as in Ruby Liquid. The tags below are Power Pages-specific.

## `{% entitylist %}`

Renders a configured Dataverse Entity List (a portal record viewer with filters, search, sort, paging).

```liquid
{% entitylist name:"Active Products" %}
  {% for item in entitylist.records %}
    <h2>{{ item.cr_name }}</h2>
    <p>{{ item.cr_description }}</p>
  {% endfor %}

  {% if entitylist.page > 1 %}
    <a href="?page={{ entitylist.page | minus: 1 }}">Previous</a>
  {% endif %}
  {% if entitylist.page < entitylist.page_count %}
    <a href="?page={{ entitylist.page | plus: 1 }}">Next</a>
  {% endif %}
{% endentitylist %}
```

Available on `entitylist`: `name`, `records`, `total_records`, `page`, `page_size`, `page_count`, `filter`, `search`, `sort_expression`.

## `{% entityview %}`

Renders a Dataverse view by name or ID. Lower-level than `entitylist`.

```liquid
{% entityview logical_name:"cr_product", name:"Active Products" %}
  {% for record in entityview.records %}
    <li>{{ record.cr_name }}</li>
  {% endfor %}
{% endentityview %}
```

## `{% entityform %}`

Renders a single-step entity form configured in Power Pages.

```liquid
{% entityform name:"Edit Profile" %}
```

## `{% webform %}`

Renders a multi-step web form configured in Power Pages.

```liquid
{% webform name:"Account Application" %}
```

## `{% include %}`

Includes a content snippet or another web template. Replaces Shopify's `{% render %}` and `{% section %}`.

```liquid
{% include 'Header' %}
{% include 'product-card' with product: item %}
```

## `{% extends %}` + `{% block %}`

DotLiquid template inheritance. Replaces Shopify's `{% layout %}`.

```liquid
{# Child template #}
{% extends 'Layout 1 Column' %}

{% block main %}
  <h1>{{ page.title }}</h1>
  {{ page.adx_copy }}
{% endblock %}
```

## `{% fetchxml %}`

Runs a FetchXML query against Dataverse. Results are exposed as the assigned variable.

```liquid
{% fetchxml products %}
  <fetch>
    <entity name="cr_product">
      <attribute name="cr_name" />
      <attribute name="cr_price" />
      <filter>
        <condition attribute="statecode" operator="eq" value="0" />
      </filter>
      <order attribute="cr_name" descending="false" />
    </entity>
  </fetch>
{% endfetchxml %}

<ul>
  {% for row in products.results.entities %}
    <li>{{ row.cr_name }} — ${{ row.cr_price }}</li>
  {% endfor %}
</ul>
```

`products.results.entities` is the row array. Also available: `products.results.total_record_count`, `products.results.more_records`.

## `{% chart %}`

Embed a Dataverse chart.

```liquid
{% chart id:"00000000-0000-0000-0000-000000000000" viewid:"00000000-0000-0000-0000-000000000000" %}
```

## `{% powerbi %}`

Embed a Power BI report or dashboard.

```liquid
{% powerbi authentication_type:"AAD" path:"https://app.powerbi.com/groups/.../reports/..." %}
```

## `{% editable %}`

Marks a value as inline-editable for users with portal editing rights.

```liquid
{% editable page 'adx_title' default:"Untitled" %}
{% editable snippets['Footer Text'] type:'html' %}
```

## `{% searchindex %}`

Lucene-backed portal search.

```liquid
{% searchindex query:request.params.q, page:request.params.page, page_size:10 %}
  {% for result in searchindex.results %}
    <a href="{{ result.url }}">{{ result.title }}</a>
    <p>{{ result.fragment }}</p>
  {% endfor %}
{% endsearchindex %}
```

## `{% rating %}`, `{% poll %}`, `{% ad %}`

Specialty embed tags for Dataverse-configured rating widgets, polls, and ads:

```liquid
{% rating entity:"cr_article", id:article_id %}
{% poll name:"Customer Satisfaction" %}
{% ad placement:"home-banner" %}
```

## `{% redirect %}`

Server-side redirect from inside a Liquid template (uncommon; usually configured at the page level).

```liquid
{% redirect to:'/login' %}
```

## `{% substitution %}` and `{% outputcache %}`

Lower-level rendering controls. Rarely needed; document only when a task calls for them.
