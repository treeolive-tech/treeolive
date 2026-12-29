<!-- ramani: site/dev/app/d_htmx/05-common-patterns.md -->

🏠 [Home](README.md) · ◀ [Forms and Validation](04-forms-and-validation.md) · [Headers and Events](06-headers-and-events.md) ▶

# 🧩 HTMX: Common Patterns

> [!NOTE]
> **Chapter 05 · 🌿 Intermediate.** Recipes you will build again and again. Each one combines the _what, when, where, how_ you already know.

**🎯 What you'll learn**

- Live search that keeps a shareable URL
- Pagination and infinite scroll that reuse one template
- Modals, tabs and dependent dropdowns
- Bulk actions on selected rows
- A reusable recipe for turning any page feature into an HTMX one

## Contents

- [1. The Recipe](#1-the-recipe)
- [2. Live Search](#2-live-search)
- [3. Pagination](#3-pagination)
- [4. Infinite Scroll](#4-infinite-scroll)
- [5. Modals](#5-modals)
- [6. Tabs](#6-tabs)
- [7. Dependent Dropdowns](#7-dependent-dropdowns)
- [8. Bulk Actions](#8-bulk-actions)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. The Recipe

Every pattern below follows the same four steps. Use them for features that are not in this chapter too.

```mermaid
flowchart LR
    A[1. Build it as a normal<br/>Django page] --> B[2. Mark the part that changes<br/>as a partial]
    B --> C[3. Add hx- attributes:<br/>what, when, where, how]
    C --> D[4. Return the partial<br/>when request.htmx]
```

> [!TIP]
> Build the plain Django version first. If a feature works without HTMX, adding HTMX is a small, safe upgrade, and the page still works for crawlers and for browsers where JavaScript fails.

[↑ Back to Contents](#contents)

---

## 2. Live Search

**Goal:** filter the wardrobe as the user types, without a reload, and keep the URL shareable (`/wardrobe/search/?q=shirt`).

```django-html
{# wardrobe/templates/wardrobe/clothe_search.html #}
{% extends "base.html" %}

{% block content %}
  <h1>Search</h1>

  <input type="search" name="q" value="{{ query }}" placeholder="Search your wardrobe…"
         hx-get="{% url 'wardrobe:search' %}"
         hx-trigger="input changed delay:500ms, search"
         hx-target="#results"
         hx-push-url="true"
         hx-indicator="#search-spinner">
  <span id="search-spinner" class="htmx-indicator">Searching…</span>

  <div id="results">
    {% partialdef results inline %}
      <ul>
        {% for clothe in clothes %}
          <li>{{ clothe.get_type_display }} — {{ clothe.category }}</li>
        {% empty %}
          <li>No matches.</li>
        {% endfor %}
      </ul>
    {% endpartialdef %}
  </div>
{% endblock %}
```

```python
# wardrobe/views.py
class ClotheSearchView(View):
    template_name = "wardrobe/clothe_search.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        query = request.GET.get("q", "").strip()
        clothes = Clothe.objects.select_related("category").order_by("type")
        if query:
            clothes = clothes.filter(description__icontains=query)

        template = self.template_name
        if request.htmx and not request.htmx.history_restore_request:
            template += "#results"                     # fragment only
        return render(request, template, {"clothes": clothes, "query": query})
```

| Piece                           | Why                                                                                |
| ------------------------------- | ---------------------------------------------------------------------------------- |
| `input changed delay:500ms`     | Wait for a pause in typing, and skip requests when the text did not change         |
| `search`                        | Also fire on Enter or the clear button                                             |
| `name="q"`                      | An input sends its own `name=value`, so `?q=…` is built for you                    |
| `hx-push-url="true"`            | Puts the search URL in the address bar and history                                 |
| `value="{{ query }}"`           | A direct visit to `?q=shirt` shows the term in the box                             |
| `history_restore_request` check | Back/forward needs the **full** page ([Chapter 07 §3](07-production.md#3-history)) |

> [!IMPORTANT]
> Because `hx-push-url` creates URLs people can bookmark and paste, every one of them **must** return a full page when opened directly. That is exactly what the "one URL, two shapes" view does ([Chapter 03 §7](03-targets-and-swapping.md#7-one-url-two-shapes)).

[↑ Back to Contents](#contents)

---

## 3. Pagination

**Goal:** next/previous links that swap only the results, and keep the search term.

```python
from django.core.paginator import Paginator


class ClotheListView(View):
    template_name = "wardrobe/clothe_list.html"
    paginate_by = 10

    def get(self, request: HttpRequest) -> HttpResponse:
        queryset = Clothe.objects.select_related("category").order_by("type", "pk")
        page_obj = Paginator(queryset, self.paginate_by).get_page(request.GET.get("page"))

        template = self.template_name
        if request.htmx and not request.htmx.history_restore_request:
            template += "#results"
        return render(request, template, {"page_obj": page_obj})
```

```django-html
{# wardrobe/templates/wardrobe/clothe_list.html #}
{% extends "base.html" %}

{% block content %}
  <div id="results">
    {% partialdef results inline %}
      <ul>
        {% for clothe in page_obj %}
          <li>{{ clothe }}</li>
        {% endfor %}
      </ul>

      {% if page_obj.has_other_pages %}
        <nav aria-label="Pagination">
          {% if page_obj.has_previous %}
            <a href="{% querystring page=page_obj.previous_page_number %}"
               hx-get="{% querystring page=page_obj.previous_page_number %}"
               hx-target="#results" hx-push-url="true">‹ Prev</a>
          {% endif %}
          <span>Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}</span>
          {% if page_obj.has_next %}
            <a href="{% querystring page=page_obj.next_page_number %}"
               hx-get="{% querystring page=page_obj.next_page_number %}"
               hx-target="#results" hx-push-url="true">Next ›</a>
          {% endif %}
        </nav>
      {% endif %}
    {% endpartialdef %}
  </div>
{% endblock %}
```

Each link carries **both** an `href` and an `hx-get`. With JavaScript, HTMX swaps just `#results`. Without it, the browser follows the normal link. `{% querystring %}` rebuilds the current query string with only `page` changed, so `?q=shirt&page=2` keeps `q=shirt` ([Django Chapter 05 §13.d](../b_django/05-forms-and-crud.md#13d-template-controls)).

> [!TIP]
> Many links with the same attributes? Hoist them: put `hx-target:inherited="#results"` and `hx-push-url:inherited="true"` on the `<nav>`, and keep only `hx-get` on each link.

[↑ Back to Contents](#contents)

---

## 4. Infinite Scroll

**Goal:** load the next page of rows when the user reaches the bottom of the table.

The trick: the **last row** carries the trigger. When it scrolls into view it fetches the next page and inserts the new rows after itself. The new last row carries the next trigger.

```django-html
{# wardrobe/templates/wardrobe/clothe_table.html #}
{% extends "base.html" %}

{% block content %}
  <table>
    <tbody id="rows">
      {% partialdef rows inline %}
        {% for clothe in page_obj %}
          <tr id="clothe-{{ clothe.pk }}"
              {% if forloop.last and page_obj.has_next %}
                hx-get="{% querystring page=page_obj.next_page_number %}"
                hx-trigger="revealed"
                hx-swap="afterend"
              {% endif %}>
            <td>{{ clothe.get_type_display }}</td>
            <td>{{ clothe.category }}</td>
          </tr>
        {% endfor %}
      {% endpartialdef %}
    </tbody>
  </table>
{% endblock %}
```

```python
class ClotheTableView(View):
    template_name = "wardrobe/clothe_table.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        queryset = Clothe.objects.select_related("category").order_by("type", "pk")
        page_obj = Paginator(queryset, 20).get_page(request.GET.get("page"))

        template = self.template_name
        if request.htmx and not request.htmx.history_restore_request:
            template += "#rows"                       # rows only
        return render(request, template, {"page_obj": page_obj})
```

| Piece                                | Role                                                               |
| ------------------------------------ | ------------------------------------------------------------------ |
| `revealed`                           | Fires **once**, when the row first enters the viewport             |
| `hx-swap="afterend"`                 | Inserts the response after the last row, keeping the existing rows |
| `forloop.last and page_obj.has_next` | No trigger on the final page, so scrolling ends cleanly            |

> [!WARNING]
> Always order the queryset with a unique tie-breaker (`order_by("type", "pk")`). Without it, rows can repeat or vanish between pages.

[↑ Back to Contents](#contents)

---

## 5. Modals

**Goal:** open a "new item" form in a dialog; invalid input redisplays the dialog; success closes it and adds the row.

```django-html
{# in base.html, once #}
<div id="modal"></div>

{# anywhere #}
<button hx-get="{% url 'wardrobe:new_modal' %}" hx-target="#modal">New item</button>
```

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_modal.html #}
<dialog open>
  <h2>New item</h2>
  <form hx-post="{% url 'wardrobe:new_modal' %}"
        hx-target="#modal"
        hx-swap="innerHTML swapEmpty:true"
        hx-disable="find button">
    {{ form.as_div }}
    <button type="submit">Save</button>
    <button type="button" hx-on:click="this.closest('dialog').remove()">Cancel</button>
  </form>
</dialog>
```

```python
class ClotheModalView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "wardrobe/partials/_clothe_modal.html", {"form": ClotheForm()})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if not form.is_valid():                       # redisplay the dialog with errors
            return render(request, "wardrobe/partials/_clothe_modal.html", {"form": form}, status=422)
        clothe = form.save()
        return render(request, "wardrobe/partials/_clothe_added.html", {"clothe": clothe})
```

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_added.html #}
<template hx type="partial" hx-target="#rows" hx-swap="beforeend">
  {% include "wardrobe/partials/_clothe_row.html" %}
</template>
```

The main response is **empty**, so `#modal` is cleared and the dialog disappears. The partial adds the row. A response made only of partials skips the main swap, so `swapEmpty:true` on the form tells HTMX to run it anyway.

> [!NOTE]
> `<dialog open>` shows a plain, non-blocking dialog and needs no JavaScript. For a true modal with a dimmed backdrop, call `showModal()` on the element after it loads; the [HTMX patterns page](https://four.htmx.org/patterns) has worked examples.

[↑ Back to Contents](#contents)

---

## 6. Tabs

**Goal:** switch panels without a reload, highlight the active tab, and make each tab linkable.

The server returns the **panel** as the main content and the **tab bar** as a partial, so one response updates both.

```python
# wardrobe/views.py
class ClotheTabView(View):
    template_name = "wardrobe/clothe_tabs.html"

    def get(self, request: HttpRequest, name: str) -> HttpResponse:
        if name not in ClotheType.values:                 # allow-list the URL value
            raise Http404
        context = {
            "clothes": Clothe.objects.filter(type=name).select_related("category"),
            "tabs": ClotheType.choices,
            "active": name,
        }
        template = self.template_name
        if request.htmx and not request.htmx.history_restore_request:
            template = "wardrobe/partials/_tab_response.html"
        return render(request, template, context)
```

```django-html
{# wardrobe/templates/wardrobe/partials/_tab_bar.html #}
<nav id="tabs">
  {% for value, label in tabs %}
    <button hx-get="{% url 'wardrobe:tab' name=value %}"
            hx-target="#tab-panel"
            hx-push-url="true"
            {% if value == active %}aria-current="page" class="active"{% endif %}>
      {{ label }}
    </button>
  {% endfor %}
</nav>
```

```django-html
{# wardrobe/templates/wardrobe/partials/_tab_response.html #}
{% include "wardrobe/partials/_tab_panel.html" %}

<hx-partial hx-target="#tabs" hx-swap="outerHTML">
  {% include "wardrobe/partials/_tab_bar.html" %}
</hx-partial>
```

```django-html
{# wardrobe/templates/wardrobe/clothe_tabs.html : the full page for direct visits #}
{% extends "base.html" %}
{% block content %}
  {% include "wardrobe/partials/_tab_bar.html" %}
  <div id="tab-panel">{% include "wardrobe/partials/_tab_panel.html" %}</div>
{% endblock %}
```

`_tab_panel.html` is the list of `clothes`. Every tab URL works on its own, so it can be bookmarked, and the back button works.

[↑ Back to Contents](#contents)

---

## 7. Dependent Dropdowns

**Goal:** choosing a category fills the second dropdown with that category's items.

```django-html
<select name="category"
        hx-get="{% url 'wardrobe:clothe_options' %}"
        hx-trigger="change"
        hx-target="#clothe-select"
        hx-swap="outerHTML">
  <option value="">Choose a category…</option>
  {% for category in categories %}
    <option value="{{ category.pk }}">{{ category.name }}</option>
  {% endfor %}
</select>

{% include "wardrobe/partials/_clothe_select.html" %}
```

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_select.html #}
<select id="clothe-select" name="clothe">
  {% for clothe in clothes %}
    <option value="{{ clothe.pk }}">{{ clothe }}</option>
  {% empty %}
    <option value="">Pick a category first</option>
  {% endfor %}
</select>
```

```python
class ClotheOptionsView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        category_id = request.GET.get("category", "")
        clothes = Clothe.objects.none()
        if category_id.isdigit():                          # query values are strings
            clothes = Clothe.objects.filter(category_id=category_id)
        return render(request, "wardrobe/partials/_clothe_select.html", {"clothes": clothes})
```

The `<select name="category">` sends its own value as `?category=3`. The response is the **whole second `<select>`**, replaced with `outerHTML`, which is more reliable than injecting `<option>` tags.

[↑ Back to Contents](#contents)

---

## 8. Bulk Actions

**Goal:** tick several rows, then archive them all with one request.

```django-html
<form id="bulk">
  <table>
    <tbody id="rows">
      {% for clothe in clothes %}
        <tr>
          <td><input type="checkbox" name="ids" value="{{ clothe.pk }}"></td>
          <td>{{ clothe }}</td>
        </tr>
      {% endfor %}
    </tbody>
  </table>

  <button hx-post="{% url 'wardrobe:bulk_archive' %}"
          hx-target="#rows"
          hx-swap="innerHTML"
          hx-confirm="Archive the selected items?">
    Archive selected
  </button>
</form>
```

A `POST` from a button inside a form sends **all** the form's fields. Every ticked checkbox contributes `ids=<pk>`.

```python
class ClotheBulkArchiveView(View):
    def post(self, request: HttpRequest) -> HttpResponse:
        ids = [value for value in request.POST.getlist("ids") if value.isdigit()]
        Clothe.objects.filter(pk__in=ids, is_archived=False).update(is_archived=True)
        clothes = Clothe.objects.filter(is_archived=False)
        return render(request, "wardrobe/partials/_bulk_rows.html", {"clothes": clothes})
```

> [!WARNING]
> `QuerySet.update()` skips `save()` and signals ([Django Chapter 03 §8](../b_django/03-migrations-and-querysets.md#8-updating-objects)). Also check that the user may archive **each** of these rows (for example, filter by owner), because the ids come straight from the browser.

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can follow the four-step recipe: plain page, partial, attributes, `request.htmx`
- [ ] I can build live search with `delay`, `changed` and a shareable URL via `hx-push-url`
- [ ] I can paginate with links that work with and without JavaScript
- [ ] I can build infinite scroll with `revealed` on the last row and `afterend`
- [ ] I can open a modal, redisplay it on error and close it on success
- [ ] I can update a tab bar and a panel in one response
- [ ] I can fill a dropdown from another dropdown
- [ ] I can send many checked rows in one request with a form and `getlist`

**Next →** [Chapter 06: Headers and Events](06-headers-and-events.md)

🏠 [Home](README.md) · ◀ [Forms and Validation](04-forms-and-validation.md) · [Headers and Events](06-headers-and-events.md) ▶
