# Power Pages Liquid Recipes

End-to-end patterns for the work that comes up most.

## 1. Role-gated content

```liquid
{% if user %}
  {% if user | has_role:'Administrators' %}
    <div class="admin-panel">{% include 'Admin Tools' %}</div>
  {% elsif user | has_role:'Customer' %}
    {% include 'Customer Dashboard' %}
  {% else %}
    <p>You don't have access to this area.</p>
  {% endif %}
{% else %}
  <p><a href="{{ '/SignIn' | url }}?returnurl={{ request.path_and_query | url_escape }}">Sign in</a> to view this content.</p>
{% endif %}
```

## 2. Paginated entity list (using the configured list)

```liquid
{% entitylist name:"Knowledge Articles" %}
  <ul class="kb-list">
    {% for article in entitylist.records %}
      <li>
        <a href="{{ article.url }}">{{ article.cr_title }}</a>
        <p>{{ article.cr_summary | strip_html | truncate: 200 }}</p>
      </li>
    {% endfor %}
  </ul>

  {% if entitylist.page_count > 1 %}
    <nav class="pager">
      {% if entitylist.page > 1 %}
        <a href="?page={{ entitylist.page | minus: 1 }}">Previous</a>
      {% endif %}
      <span>Page {{ entitylist.page }} of {{ entitylist.page_count }}</span>
      {% if entitylist.page < entitylist.page_count %}
        <a href="?page={{ entitylist.page | plus: 1 }}">Next</a>
      {% endif %}
    </nav>
  {% endif %}
{% endentitylist %}
```

## 3. Paginated list from FetchXML (when no configured list exists)

```liquid
{% assign page_num = params['page'] | default: 1 | integer %}

{% fetchxml news %}
  <fetch page="{{ page_num }}" count="10" returntotalrecordcount="true">
    <entity name="cr_newsitem">
      <attribute name="cr_title" />
      <attribute name="cr_publishedon" />
      <attribute name="cr_summary" />
      <filter>
        <condition attribute="statecode" operator="eq" value="0" />
        <condition attribute="cr_publishedon" operator="on-or-before" value="{{ now | date:'yyyy-MM-dd' }}" />
      </filter>
      <order attribute="cr_publishedon" descending="true" />
    </entity>
  </fetch>
{% endfetchxml %}

{% assign total = news.results.total_record_count %}
{% assign last_page = total | divided_by: 10 | ceil %}

<ul class="news">
  {% for item in news.results.entities %}
    <li>
      <h3>{{ item.cr_title }}</h3>
      <time>{{ item.cr_publishedon | date:'MMMM d, yyyy' }}</time>
      <p>{{ item.cr_summary }}</p>
    </li>
  {% endfor %}
</ul>

{% if last_page > 1 %}
  <nav>
    {% if page_num > 1 %}<a href="?page={{ page_num | minus:1 }}">Prev</a>{% endif %}
    Page {{ page_num }} / {{ last_page }}
    {% if page_num < last_page %}<a href="?page={{ page_num | plus:1 }}">Next</a>{% endif %}
  </nav>
{% endif %}
```

## 4. Web form embed with return URL

```liquid
{% if user %}
  {% webform name:"Account Application" %}
{% else %}
  <p>Please <a href="{{ '/SignIn' | url }}?returnurl={{ request.path_and_query | url_escape }}">sign in</a> to apply.</p>
{% endif %}
```

## 5. Inline-editable content for portal authors

```liquid
<header>
  <h1>{% editable page 'adx_title' default:page.title %}</h1>
  <div class="lede">
    {% editable snippets['Home Hero Lede'] type:'html' default:'Welcome.' %}
  </div>
</header>
```

## 6. Chart + Power BI embed

```liquid
<section class="dashboard">
  <h2>Monthly orders</h2>
  {% chart id:"00000000-0000-0000-0000-000000000000"
           viewid:"00000000-0000-0000-0000-000000000000" %}

  <h2>Financial summary</h2>
  {% powerbi authentication_type:"AAD"
             path:"https://app.powerbi.com/groups/.../reports/...." %}
</section>
```

## 7. Multilingual via snippets

Snippets are language-aware automatically — no `t` filter needed.

```liquid
<h1>{{ snippets['Home Hero Heading'] }}</h1>
<p>{{ snippets['Home Hero Body'] }}</p>
```

Set up per-language snippet rows in the portal; the right one is selected based on `website.selected_language`.

## 8. Search box + results

```liquid
<form method="get" action="{{ '/search' | url }}">
  <input name="q" value="{{ params.q | h }}" placeholder="Search…" />
  <button type="submit">Search</button>
</form>

{% if params.q %}
  {% searchindex query:params.q, page:params.page, page_size:10 %}
    <ol>
      {% for r in searchindex.results %}
        <li>
          <a href="{{ r.url }}">{{ r.title }}</a>
          <p>{{ r.fragment }}</p>
        </li>
      {% endfor %}
    </ol>
  {% endsearchindex %}
{% endif %}
```

## 9. Template inheritance

```liquid
{# /web-templates/Article Layout.liquid #}
{% extends 'Layout 1 Column' %}

{% block main %}
  <article>
    <h1>{{ page.adx_title }}</h1>
    <time>{{ page.modifiedon | date:'MMMM d, yyyy' }}</time>
    {{ page.adx_copy }}
  </article>
{% endblock %}

{% block sidebar %}
  {% include 'Recent Articles' %}
{% endblock %}
```

## 10. Sign-in / sign-out links

```liquid
{% if user %}
  Hello {{ user.firstname | default: user.fullname }} —
  <a href="{{ '/SignOut' | url }}">Sign out</a>
{% else %}
  <a href="{{ '/SignIn' | url }}?returnurl={{ request.path_and_query | url_escape }}">Sign in</a>
{% endif %}
```
