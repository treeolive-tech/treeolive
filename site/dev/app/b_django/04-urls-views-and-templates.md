<!-- ramani: site/dev/app/b_django/04-urls-views-and-templates.md -->
🏠 [Home](README.md) · ◀ [Migrations and QuerySets](03-migrations-and-querysets.md) · [Forms and CRUD](05-forms-and-crud.md) ▶

# 🧭 Django: URLs, Views and Templates

> [!NOTE]
> **Chapter 04 · 🌱 Beginner.** URLs decide _which_ code runs, views are that code, and templates turn its data into HTML (kept "dumb": display logic only).

**🎯 What you'll learn**

- Route URLs with `path()`, converters, `include()` and namespaces
- Write views as `django.views.View` classes; read the request; build responses (HTML, JSON, redirects, errors)
- How templates find data (context) and files; inheritance, tags, filters
- Custom tags and filters, and native template partials

## Contents

- [1. How Views Work](#1-how-views-work)
- [2. URL Configuration](#2-url-configuration)
  - [2.a Path converters](#2a-path-converters)
  - [2.b Reversing URLs](#2b-reversing-urls)
- [3. Writing Views with `View`](#3-writing-views-with-view)
- [4. HttpRequest](#4-httprequest)
  - [4.a Query parameters with `request.GET`](#4a-query-parameters-with-requestget)
  - [4.b Path parameters or query parameters?](#4b-path-parameters-or-query-parameters)
- [5. HttpResponse](#5-httpresponse)
  - [5.a Returning JSON](#5a-returning-json)
- [6. Shortcuts](#6-shortcuts)
- [7. Error Pages](#7-error-pages)
- [8. How Templates Work](#8-how-templates-work)
- [9. Context](#9-context)
  - [9.a Available everywhere (context processors)](#9a-available-everywhere-context-processors)
  - [9.b Writing a context processor](#9b-writing-a-context-processor)
- [10. Template Inheritance](#10-template-inheritance)
  - [10.a `block.super`](#10a-blocksuper)
- [11. Built-in Tags](#11-built-in-tags)
  - [11.a `url`](#11a-url)
  - [11.b `static`](#11b-static)
  - [11.c `if` / `elif` / `else`](#11c-if--elif--else)
  - [11.d `for`](#11d-for)
  - [11.e `with`](#11e-with)
  - [11.f `include`](#11f-include)
  - [11.g Other useful tags](#11g-other-useful-tags)
- [12. Built-in Filters](#12-built-in-filters)
- [13. Custom Template Tags and Filters](#13-custom-template-tags-and-filters)
  - [13.a Setup](#13a-setup)
  - [13.b `simple_tag`](#13b-simple_tag)
  - [13.c `inclusion_tag`](#13c-inclusion_tag)
  - [13.d Access the context: `takes_context=True`](#13d-access-the-context-takes_contexttrue)
  - [13.e Custom filters](#13e-custom-filters)
- [14. Context Processors vs Tags](#14-context-processors-vs-tags)
- [15. Template Partials](#15-template-partials)
  - [15.a `include`](#15a-include)
  - [15.b Native partials](#15b-native-partials)
- [16. Checkpoint ✅](#16-checkpoint-)

---

## 1. How Views Work

A view is a callable that receives an `HttpRequest` and returns an `HttpResponse`. That is the entire contract.

```
Browser → URL dispatcher (urls.py) → View (views.py) → Template → HttpResponse → Browser
```

A view pulls from the other layers:

| Imports…  | To…                        | See                                                                                              |
| --------- | -------------------------- | ------------------------------------------------------------------------------------------------ |
| Models    | query the database         | [Chapter 02](02-models.md), [Chapter 03 §3](03-migrations-and-querysets.md#3-how-querysets-work) |
| Forms     | validate POST data         | [Chapter 05](05-forms-and-crud.md)                                                               |
| Templates | render HTML via `render()` | [§8](#8-how-templates-work)                                                                      |
| Auth      | restrict access            | [Chapter 06 §12](06-admin-and-authentication.md#12-how-django-auth-works)                        |

[↑ Back to Contents](#contents)

---

## 2. URL Configuration

`urls.py` maps URL patterns to views. Django tries patterns **in order** and uses the first match.

```python
# wardrobe/urls.py
from django.urls import path

from . import views

app_name = "wardrobe"      # namespace: reverse("wardrobe:list")

urlpatterns = [
    # C: Create
    path("new/", views.ClotheCreateView.as_view(), name="create"),
    # R: Read
    path("", views.ClotheListView.as_view(), name="list"),
    path("<int:pk>/", views.ClotheDetailView.as_view(), name="detail"),
    # U: Update
    path("<int:pk>/edit/", views.ClotheUpdateView.as_view(), name="update"),
    # D: Delete
    path("<int:pk>/delete/", views.ClotheDeleteView.as_view(), name="delete"),
]
```

```python
# config/urls.py
from django.urls import include, path

urlpatterns = [
    path("wardrobe/", include("wardrobe.urls")),
]
```

### 2.a Path converters

| Converter     | Matches                        | Example                  |
| ------------- | ------------------------------ | ------------------------ |
| `<int:pk>`    | digits → `int`                 | `/clothes/42/`           |
| `<str:name>`  | any non-empty text without `/` | `/brand/nike/`           |
| `<slug:slug>` | letters, digits, `-`, `_`      | `/articles/hello-world/` |
| `<uuid:id>`   | a UUID → `uuid.UUID`           | `/orders/9f1c.../`       |
| `<path:rest>` | any text including `/`         | `/files/a/b/c.txt`       |

For patterns converters can't express, use `re_path()`.

### 2.b Reversing URLs

Never hard-code paths. Reverse by name so renaming a pattern updates every link.

```python
from django.urls import reverse

reverse("wardrobe:detail", kwargs={"pk": 42})     # '/wardrobe/42/'
```

```django-html
<a href="{% url 'wardrobe:detail' pk=clothe.pk %}">View</a>
```

[↑ Back to Contents](#contents)

---

## 3. Writing Views with `View`

The base `View` dispatches to methods named after the HTTP verb. No `if request.method == "POST"` branching.

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views import View

from .forms import ClotheForm


class ClotheCreateView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "wardrobe/clothe_form.html", {"form": ClotheForm()})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("wardrobe:list")
        return render(request, "wardrobe/clothe_form.html", {"form": form})
```

Wire it with `.as_view()`: `path("new/", ClotheCreateView.as_view(), name="create")`.

**Useful facts**

- URL kwargs arrive as method arguments: `def get(self, request, pk)`; they are also in `self.kwargs`.
- Supported methods: `get`, `post`, `put`, `patch`, `delete`, `head`, `options`. An unsupported verb returns **405 Method Not Allowed** automatically.
- Restrict allowed methods with `http_method_names = ("get", "post")`.
- Use `self.request` anywhere inside the class.
- Put shared logic in helper methods, such as `get_object()`:

```python
class ClotheDetailView(View):
    def get_object(self, pk: int) -> Clothe:
        return get_object_or_404(Clothe, pk=pk)

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        return render(request, "wardrobe/clothe_detail.html", {"clothe": self.get_object(pk)})
```

> [!TIP]
> GET and POST are separate method calls with no shared state, so an object fetched in `get()` is gone in `post()`. Fetch it again (a tiny `get_object()` helper keeps that tidy).

[↑ Back to Contents](#contents)

---

## 4. HttpRequest

```python
request.method        # "GET", "POST", ...
request.GET           # query string (?q=hello): QueryDict
request.POST          # form data: QueryDict
request.FILES         # uploaded files
request.body          # raw bytes (e.g. JSON payloads)
request.user          # logged-in user or AnonymousUser
request.session       # dict that persists across requests
request.headers       # e.g. request.headers["Accept"]
request.META          # full WSGI environment
request.path          # "/wardrobe/42/"
request.get_host()    # "example.com"
request.is_secure()   # True on HTTPS
```

> [!NOTE]
> `request.is_ajax()` no longer exists. Check headers instead:
>
> ```python
> if request.headers.get("Accept") == "application/json": ...
> if request.headers.get("HX-Request"): ...      # HTMX
> ```

### 4.a Query parameters with `request.GET`

Anything after the `?` in a URL lands in `request.GET`, a read-only `QueryDict` (a dict that can hold several values per key). The URL pattern does **not** mention them.

```
/wardrobe/search/?q=shirt&type=upper_topwear&category=1&category=3&page=2
```

```python
class ClotheSearchView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        query = request.GET.get("q", "").strip()         # missing key → default, never KeyError
        clothe_type = request.GET.get("type", "")
        category_ids = request.GET.getlist("category")   # ?category=1&category=3 → ["1", "3"]

        clothes = Clothe.objects.select_related("category")
        if query:
            clothes = clothes.filter(description__icontains=query)
        if clothe_type in ClotheType.values:             # validate against known values
            clothes = clothes.filter(type=clothe_type)
        if category_ids:
            clothes = clothes.filter(category_id__in=[c for c in category_ids if c.isdigit()])

        return render(request, "wardrobe/clothe_search.html", {
            "clothes": clothes,
            "query": query,
        })
```

```html
<form method="get" action="{% url 'wardrobe:search' %}">
  <input type="search" name="q" value="{{ query }}" placeholder="Search…" />
  <button type="submit">Search</button>
</form>
```

| Rule                                                          | Why                                                                           |
| ------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Always use `.get("key", default)`                             | `request.GET["key"]` raises `MultiValueDictKeyError` (a 400/500) when missing |
| Everything arrives as a **string**                            | Convert (`int(...)`) and handle `ValueError` yourself                         |
| `.get()` returns the **last** value, `.getlist()` returns all | Repeated keys are normal for checkboxes and multi-selects                     |
| Validate before trusting                                      | `?type=` and `?category=` come straight from the user                         |
| `request.GET.urlencode()`                                     | Rebuilds the query string, handy for links                                    |

Parsing a number safely:

```python
try:
    page = int(request.GET.get("page", "1"))
except ValueError:
    page = 1
```

### 4.b Path parameters or query parameters?

|             | Path parameter                             | Query parameter                                     |
| ----------- | ------------------------------------------ | --------------------------------------------------- |
| Looks like  | `/wardrobe/42/`                            | `/wardrobe/?q=shirt`                                |
| Declared in | `urls.py` (`<int:pk>`)                     | Nowhere; read from `request.GET`                    |
| Arrives as  | Method argument (`get(self, request, pk)`) | `request.GET`                                       |
| Use for     | **Which** resource (identity)              | **How** to show a list (search, filter, sort, page) |
| Optional?   | No: the URL won't match without it         | Yes                                                 |

[↑ Back to Contents](#contents)

---

## 5. HttpResponse

```python
from django.http import (
    HttpResponse, HttpResponseNotFound, HttpResponseForbidden, HttpResponseRedirect,
)

HttpResponse("Hello")
HttpResponse(content, status=201)
HttpResponseNotFound("Not found")          # 404
HttpResponseForbidden()                    # 403
HttpResponseRedirect("/somewhere/")        # 302
```

### 5.a Returning JSON

```python
from django.http import HttpRequest, JsonResponse
from django.views import View


class ClotheListAPIView(View):
    def get(self, request: HttpRequest) -> JsonResponse:
        clothes = list(Clothe.objects.values("id", "type", "description"))
        return JsonResponse({"clothes": clothes})
        # then in wherever you'll fetch the json, you can use a for loop
        # to access individual clothe objects.


# A list at the top level needs safe=False
JsonResponse(clothes, safe=False)

# Custom status
JsonResponse({"error": "Not found"}, status=404)
```

`JsonResponse` sets `Content-Type: application/json` and serialises the dict.

[↑ Back to Contents](#contents)

---

## 6. Shortcuts

```python
from django.shortcuts import get_list_or_404, get_object_or_404, redirect, render

render(request, "template.html", {"key": value})     # HttpResponse from a template

redirect("wardrobe:list")                            # by URL name
redirect("wardrobe:detail", pk=42)
redirect("/absolute/url/")

clothe = get_object_or_404(Clothe, pk=pk)            # Http404 if missing
clothes = get_list_or_404(Clothe, category=category) # Http404 if empty
```

|           | `Model.objects.get()`              | `get_object_or_404`                      |
| --------- | ---------------------------------- | ---------------------------------------- |
| Not found | `DoesNotExist`, uncaught = **500** | `Http404`, Django shows a proper **404** |

Always use `get_object_or_404` for lookups driven by user input (URL params, query strings).

[↑ Back to Contents](#contents)

---

## 7. Error Pages

Create `404.html`, `500.html`, `403.html` in a project-level `templates/` folder. Django uses them automatically when `DEBUG = False`. Raise errors from views with `raise Http404("Not found")` or `raise PermissionDenied`.

[↑ Back to Contents](#contents)

---

## 8. How Templates Work

A template is HTML with placeholders and a little logic. The view passes a **context** dict; the engine fills the blanks and returns a string.

```
View builds context  →  Template engine renders  →  HTML string  →  HttpResponse
{"article": <Article>}      article.html + context
```

The engine searches, in order:

1. `TEMPLATES[0]["DIRS"]`: project-level templates
2. Each app's `templates/` folder (when `APP_DIRS` is `True`)

```python
# settings.py
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
```

> [!IMPORTANT]
> **Convention:** `<app>/templates/<app>/<name>.html`, referenced as `"wardrobe/clothe_list.html"`. The extra app-named folder prevents two apps' `clothe_list.html` from colliding.

[↑ Back to Contents](#contents)

---

## 9. Context

```python
class ClotheListView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "wardrobe/clothe_list.html", {
            "clothes": Clothe.objects.select_related("category"),
            "page_title": "My Wardrobe",
        })
```

```django-html
<h1>{{ page_title }}</h1>
{% for clothe in clothes %}
  <p>{{ clothe.type }} — {{ clothe.category.name }}</p>
{% endfor %}
```

```django-html
{{ value }} <!-- HTML-escaped output -->
{{ value|lower }} <!-- filter -->
{{ value|truncatechars:80 }} <!-- filter with argument -->
{{ clothe.category.name }} <!-- dots traverse relations -->
{{ clothe.get_type_display }} <!-- methods are called, no parentheses -->
```

> [!WARNING]
> **Auto-escaping:** `<`, `>`, `&`, `"` in `{{ }}` become HTML entities, which prevents XSS. Use `|safe` or `format_html` only for content you control.

> [!NOTE]
> Templates cannot call methods **with arguments**. Compute such values in the view or a custom tag.

### 9.a Available everywhere (context processors)

| Variable         | Source     | Meaning                                                                       |
| ---------------- | ---------- | ----------------------------------------------------------------------------- |
| `{{ user }}`     | `auth`     | Current user or `AnonymousUser`                                               |
| `{{ perms }}`    | `auth`     | Permission lookups (`perms.app.add_model`)                                    |
| `{{ messages }}` | `messages` | Flash messages ([Chapter 05 §12](05-forms-and-crud.md#12-messages-framework)) |
| `{{ request }}`  | `request`  | The `HttpRequest`                                                             |
| `{{ debug }}`    | `debug`    | `True` if `DEBUG = True`                                                      |

### 9.b Writing a context processor

A callable that takes `request`, returns a dict merged into **every** template.

```python
# wardrobe/context_processors.py
from django.http import HttpRequest

from .models import Category


def navigation(request: HttpRequest) -> dict:
    return {"nav_categories": Category.objects.order_by("name")}
```

Register in `context_processors`: `"wardrobe.context_processors.navigation"`.

> [!TIP]
> Context processors run on **every** request. Keep them cheap; cache expensive queries.

[↑ Back to Contents](#contents)

---

## 10. Template Inheritance

Define a layout once; children fill named `{% block %}` slots.

```django-html
<!-- templates/base.html -->
{% load static %}
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>
      {% block title %}
        My Site
      {% endblock %}
    </title>
    <link rel="stylesheet" href="{% static 'css/main.css' %}" />
    {% block extra_css %}
    {% endblock %}
  </head>
  <body>
    <nav>
      {% block nav %}
      {% endblock %}
    </nav>
    <main>
      {% block content %}
      {% endblock %}
    </main>
    <footer>
      {% block footer %}
      {% endblock %}
    </footer>
    {% block extra_js %}
    {% endblock %}
  </body>
</html>
```

```django-html
{% extends 'base.html' %}

{% block title %}
  My Wardrobe
{% endblock %}

{% block content %}
  <h1>Clothes</h1>
{% endblock %}
```

### 10.a `block.super`

Extend a parent block instead of replacing it:

```django-html
{% block extra_css %}
  {{ block.super }} {# keeps the parent's CSS #}
  <link rel="stylesheet" href="{% static 'css/wardrobe.css' %}" />
{% endblock %}
```

**Rules:** `{% extends %}` must be the first tag. Blocks can nest. Name closing tags for readability: `{% endblock content %}`.

[↑ Back to Contents](#contents)

---

## 11. Built-in Tags

### 11.a `url`

```django-html
<a href="{% url 'wardrobe:list' %}">All clothes</a>
<a href="{% url 'wardrobe:detail' pk=clothe.pk %}">View</a>
{% url 'wardrobe:detail' clothe.pk as clothe_url %} {# store in a variable #}
```

### 11.b `static`

```django-html
{% load static %}
<link rel="stylesheet" href="{% static 'css/main.css' %}" />
<img src="{% static 'images/logo.png' %}" alt="Logo" />
```

### 11.c `if` / `elif` / `else`

Operators: `and`, `or`, `not`, `==`, `!=`, `<`, `>`, `<=`, `>=`, `in`, `not in`, `is`, `is not`.

```django-html
{% if clothe.image %}
  <img src="{{ clothe.image.url }}" alt="preview" />
{% elif clothe.placeholder %}
  <img src="{{ clothe.placeholder.url }}" alt="placeholder" />
{% else %}
  <span>No image</span>
{% endif %} {% if user.is_authenticated %}
  Hello, {{ user.username }}!
{% endif %}
{% if perms.wardrobe.add_clothe %}
  <a href="{% url 'wardrobe:create' %}">Add</a>
{% endif %}
```

### 11.d `for`

```django-html
{% for clothe in clothes %}
  <li>{{ forloop.counter }}. {{ clothe.type }}</li>
{% empty %}
  <li>No items found.</li>
{% endfor %}
```

| `forloop.`             | Value                         |
| ---------------------- | ----------------------------- |
| `counter` / `counter0` | 1-indexed / 0-indexed count   |
| `revcounter`           | count from the end            |
| `first` / `last`       | `True` on first / last pass   |
| `length`               | total items in the loop       |
| `parentloop`           | enclosing loop (nested loops) |

### 11.e `with`

```django-html
{% with total=clothes.count %}
  <p>You have {{ total }} item{{ total|pluralize }}.</p>
{% endwith %}
```

### 11.f `include`

Renders another template inline; see [Partials](#15-template-partials).

### 11.g Other useful tags

```django-html
{% comment %} Ignored by the engine. {% endcomment %}
{# single-line comment #}

{% verbatim %}{{ not processed by Django }}{% endverbatim %}   {# for Vue/Alpine/Handlebars syntax #}

{% csrf_token %}          {# REQUIRED in every POST form; missing token = 403 #}
{% load wardrobe_tags %}  {# load a custom tag library before using its tags #}
{% now "Y-m-d" %}
{% querystring page=2 %}  {# current query string with one param changed; see Chapter 05 #}
```

[↑ Back to Contents](#contents)

---

## 12. Built-in Filters

`{{ value|filter }}` or `{{ value|filter:arg }}`.

```django-html
{# Strings #}
{{ description|truncatechars:100 }} {{ description|truncatewords:20 }}
{{ name|lower }} {{ name|upper }} {{ name|title }} {{ name|capfirst }} {{ name|slugify }}
{{ value|default:"N/A" }}             {# if falsy #}
{{ value|default_if_none:"N/A" }}     {# only if None #}

{# Numbers #}
{{ price|floatformat:2 }}             {# 1500.00 #}
{{ price|floatformat:"-2" }}          {# 1500 or 1500.50 #}
{{ count|pluralize }} {{ count|pluralize:"y,ies" }}

{# Dates #}
{{ created_at|date:"d M Y" }} {{ created_at|timesince }} {{ created_at|timeuntil }}

{# Lists #}
{{ items|length }} {{ items|first }} {{ items|last }} {{ tag_list|join:", " }}

{# HTML #}
{{ html|safe }}          {# disables escaping: trusted content only #}
{{ value|linebreaks }} {{ value|linebreaksbr }} {{ value|striptags }}
{{ value|wordcount }} {{ value|yesno:"yes,no,maybe" }}
```

[↑ Back to Contents](#contents)

---

## 13. Custom Template Tags and Filters

Move logic out of templates and into testable Python.

### 13.a Setup

```
wardrobe/
└── templatetags/
    ├── __init__.py
    └── wardrobe_tags.py        # {% load wardrobe_tags %}
```

### 13.b `simple_tag`

Returns a value into the template.

```python
# wardrobe/templatetags/wardrobe_tags.py
from django import template

from ..models import Clothe

register = template.Library()


@register.simple_tag
def total_clothes() -> int:
    return Clothe.objects.count()
```

```django-html
{% load wardrobe_tags %}
<p>
  Total:{% total_clothes %}
</p>
{% total_clothes as wardrobe_count %}
<p>{{ wardrobe_count }} items</p>
```

### 13.c `inclusion_tag`

Renders a sub-template. Ideal for cards, sidebars, navbars.

```python
@register.inclusion_tag("wardrobe/tags/_clothe_card.html")
def clothe_card(clothe: Clothe, show_price: bool = False) -> dict:
    return {"clothe": clothe, "show_price": show_price}
```

```django-html
{% clothe_card clothe %}
{% clothe_card clothe show_price=True %}
```

### 13.d Access the context: `takes_context=True`

The first parameter must be named `context`.

```python
from django.urls import NoReverseMatch, reverse


@register.simple_tag(takes_context=True)
def active_nav(context: dict, url_name: str) -> str:
    request = context["request"]
    try:
        return "active" if request.path == reverse(url_name) else ""
    except NoReverseMatch:
        return ""
```

```django-html
<li class="nav-item {% active_nav 'wardrobe:list' %}">…</li>
```

### 13.e Custom filters

```python
from django.utils.html import format_html


@register.filter(name="currency")
def currency(value: float, symbol: str = "KES") -> str:
    try:
        return f"{symbol} {float(value):,.2f}"
    except (ValueError, TypeError):
        return str(value)


@register.filter(name="badge", is_safe=True)
def badge(value: str, css_class: str = "badge-primary") -> str:
    return format_html('<span class="badge {}">{}</span>', css_class, value)
```

```django-html
{{ clothe.price|currency }}        {# KES 1,500.00 #}
{{ clothe.price|currency:"USD" }}
{{ clothe.type|badge:"badge-success" }}
```

> [!IMPORTANT]
> Build HTML in tags and filters with `format_html`, never string concatenation. It escapes user-supplied values for you.

[↑ Back to Contents](#contents)

---

## 14. Context Processors vs Tags

| Need                                                | Use               |
| --------------------------------------------------- | ----------------- |
| Same data on **every** page (nav, site name)        | Context processor |
| Data only where you ask for it, or taking arguments | `simple_tag`      |
| A reusable HTML fragment with its own query         | `inclusion_tag`   |

[↑ Back to Contents](#contents)

---

## 15. Template Partials

### 15.a `include`

Context passes through automatically.

```django-html
{% include "wardrobe/partials/_clothe_card.html" %}
{% include "wardrobe/partials/_clothe_card.html" with show_price=True %}
{% include "wardrobe/partials/_clothe_card.html" with clothe=featured only %}   {# isolated #}
{% include template_name %}                                                      {# dynamic #}
```

Prefix partial filenames with `_` (`_clothe_card.html`) to mark them as non-pages.

### 15.b Native partials

Define a named fragment **inside** a template with `{% partialdef %}` and render it with `{% partial %}`.

```django-html
{# wardrobe/clothe_list.html #}
{% partialdef clothe-row %}
  <tr>
    <td>{{ clothe.type }}</td>
    <td>{{ clothe.category.name }}</td>
  </tr>
{% endpartialdef %}

<table>
  <tbody>
    {% for clothe in clothes %}
      {% partial clothe-row %}
    {% endfor %}
  </tbody>
</table>
```

**Inline**: define _and_ render at that spot, reuse later:

```django-html
{% partialdef clothe-row inline %}
  <tr>
    <td>{{ clothe.type }}</td>
  </tr>
{% endpartialdef %}
```

**Render a single partial from a view** with `template#partial-name`, perfect for HTMX-style responses:

```python
class ClotheListView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        template = "wardrobe/clothe_list.html"
        if request.headers.get("HX-Request"):
            template += "#clothe-row"
        return render(request, template, {"clothes": Clothe.objects.all()})
```

```django-html
{% include 'wardrobe/clothe_list.html#clothe-row' %}
```

> [!TIP]
> Partials are the building block of reactive pages: a view returns just a fragment and the browser swaps it in. The [HTMX guide](../d_htmx/README.md) builds on exactly this.

| Tool                                 | Best for                                                  |
| ------------------------------------ | --------------------------------------------------------- |
| `{% include %}`                      | A fragment in its **own file**, shared between templates  |
| `{% partialdef %}` / `{% partial %}` | Fragments **in the same file**; partial-only responses    |
| `inclusion_tag`                      | Fragments needing **Python logic** to build their context |

[↑ Back to Contents](#contents)

---

## 16. Checkpoint ✅

- [ ] I can add a route with a converter and reverse it by name
- [ ] I write views as `View` subclasses with `get()` / `post()`
- [ ] I know what `render`, `redirect` and `get_object_or_404` return
- [ ] I can return JSON from a view
- [ ] I know where Django looks for templates and why the `<app>/templates/<app>/` rule exists
- [ ] I can build a base layout and extend it
- [ ] I can use `if`, `for`, `url`, `static`, filters
- [ ] I can write a custom tag, filter and use a partial

**Next →** [Chapter 05: Forms, CRUD and Pagination](05-forms-and-crud.md)

🏠 [Home](README.md) · ◀ [Migrations and QuerySets](03-migrations-and-querysets.md) · [Forms and CRUD](05-forms-and-crud.md) ▶
