# FetchXML Cookbook for Power Pages Liquid

FetchXML is Dataverse's XML query language. Inside Liquid templates it lives in `{% fetchxml var %}...{% endfetchxml %}` blocks; results are exposed on `var.results.entities`.

## 1. Simple list with filter and sort

```liquid
{% fetchxml products %}
  <fetch>
    <entity name="cr_product">
      <attribute name="cr_name" />
      <attribute name="cr_price" />
      <attribute name="cr_category" />
      <filter type="and">
        <condition attribute="statecode" operator="eq" value="0" />
        <condition attribute="cr_published" operator="eq" value="1" />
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

## 2. Server-side paging

`page` and `count` attributes on `<fetch>` enable Dataverse paging. Use `request.params['page']` for the page number.

```liquid
{% assign current_page = params['page'] | default:1 | integer %}

{% fetchxml products %}
  <fetch page="{{ current_page }}" count="20" returntotalrecordcount="true">
    <entity name="cr_product">
      <attribute name="cr_name" />
      <order attribute="cr_name" />
    </entity>
  </fetch>
{% endfetchxml %}

{% for row in products.results.entities %}
  <p>{{ row.cr_name }}</p>
{% endfor %}

{% assign total = products.results.total_record_count %}
{% assign last_page = total | divided_by: 20 | ceil %}

{% if current_page > 1 %}
  <a href="?page={{ current_page | minus:1 }}">Previous</a>
{% endif %}
{% if current_page < last_page %}
  <a href="?page={{ current_page | plus:1 }}">Next</a>
{% endif %}
```

## 3. Filter by parameter (search box)

```liquid
{% assign q = params['q'] %}

{% fetchxml hits %}
  <fetch count="25">
    <entity name="cr_article">
      <attribute name="cr_title" />
      <attribute name="cr_summary" />
      <filter>
        {% if q %}
          <condition attribute="cr_title" operator="like" value="%{{ q | xml_escape }}%" />
        {% endif %}
        <condition attribute="statecode" operator="eq" value="0" />
      </filter>
    </entity>
  </fetch>
{% endfetchxml %}
```

Always `xml_escape` user input that lands inside FetchXML to avoid breaking the query.

## 4. Link / join to a related table

```liquid
{% fetchxml orders %}
  <fetch>
    <entity name="cr_order">
      <attribute name="cr_ordernumber" />
      <attribute name="cr_total" />
      <link-entity name="contact" from="contactid" to="cr_customerid" alias="c">
        <attribute name="fullname" />
        <attribute name="emailaddress1" />
      </link-entity>
      <filter>
        <condition attribute="cr_customerid" operator="eq" value="{{ user.id }}" />
      </filter>
    </entity>
  </fetch>
{% endfetchxml %}

{% for row in orders.results.entities %}
  <p>{{ row.cr_ordernumber }} — {{ row['c.fullname'] }}</p>
{% endfor %}
```

Linked-entity attributes are accessed by alias dot notation: `row['c.fullname']`.

## 5. Aggregate (count, sum)

```liquid
{% fetchxml stats %}
  <fetch aggregate="true">
    <entity name="cr_order">
      <attribute name="cr_total" alias="grand_total" aggregate="sum" />
      <attribute name="cr_orderid" alias="order_count" aggregate="count" />
      <filter>
        <condition attribute="statecode" operator="eq" value="0" />
      </filter>
    </entity>
  </fetch>
{% endfetchxml %}

{% assign row = stats.results.entities[0] %}
Total: {{ row.grand_total }}, Count: {{ row.order_count }}
```

## 6. Current-user-scoped query

Always pass `user.id` as the filter value, never trust client-side values.

```liquid
{% if user %}
  {% fetchxml mine %}
    <fetch>
      <entity name="cr_application">
        <attribute name="cr_name" />
        <filter>
          <condition attribute="cr_owner" operator="eq" value="{{ user.id }}" />
        </filter>
      </entity>
    </fetch>
  {% endfetchxml %}
{% endif %}
```

## Notes

- `entities[0]` after `.results` returns the first row when not iterating.
- `products.results.more_records` (boolean) tells you if there's another page beyond `count`.
- For lookup fields, the GUID is on the attribute itself; related display name is on `.name` (e.g., `row.cr_categoryid.name`).
- Use `{% entityview %}` or `{% entitylist %}` when a portal admin has already configured the view — it inherits filters, sorts, and security automatically.
