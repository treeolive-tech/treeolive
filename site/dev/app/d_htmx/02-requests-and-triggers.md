<!-- ramani: site/dev/app/d_htmx/02-requests-and-triggers.md -->

🏠 [Home](README.md) · ◀ [Getting Started](01-getting-started.md) · [Targets and Swapping](03-targets-and-swapping.md) ▶

# 🎯 HTMX: Requests and Triggers

> [!NOTE]
> **Chapter 02 · 🌱 Beginner.** The _what_ and the _when_: which request an element sends, which event sends it, and what travels with it.

**🎯 What you'll learn**

- The request attributes and how each lands in a Django `View`
- `hx-trigger`: defaults, events, modifiers, filters and special events
- Polling and lazy loading
- What a request carries: values, `hx-include`, `hx-vals`, `hx-headers`
- Feedback while waiting: indicators, `hx-disable`, `hx-confirm`
- Coordinating requests with `hx-sync`, and setting timeouts

## Contents

- [1. The Request Attributes](#1-the-request-attributes)
  - [1.a Verbs and Django views](#1a-verbs-and-django-views)
  - [1.b `hx-action` and `hx-method`](#1b-hx-action-and-hx-method)
  - [1.c The PUT and PATCH trap](#1c-the-put-and-patch-trap)
  - [1.d Build URLs with `{% url %}`](#1d-build-urls-with--url-)
- [2. Triggers](#2-triggers)
  - [2.a Default triggers](#2a-default-triggers)
  - [2.b Trigger modifiers](#2b-trigger-modifiers)
  - [2.c Several triggers](#2c-several-triggers)
  - [2.d Trigger filters](#2d-trigger-filters)
  - [2.e Special events](#2e-special-events)
  - [2.f Listening somewhere else](#2f-listening-somewhere-else)
- [3. Polling](#3-polling)
- [4. What a Request Carries](#4-what-a-request-carries)
  - [4.a Values](#4a-values)
  - [4.b `hx-include`](#4b-hx-include)
  - [4.c `hx-vals`](#4c-hx-vals)
  - [4.d `hx-headers`](#4d-hx-headers)
- [5. Feedback While Waiting](#5-feedback-while-waiting)
  - [5.a Indicators](#5a-indicators)
  - [5.b `hx-disable`](#5b-hx-disable)
  - [5.c `hx-confirm`](#5c-hx-confirm)
- [6. Coordinating Requests with `hx-sync`](#6-coordinating-requests-with-hx-sync)
- [7. Timeouts](#7-timeouts)
- [8. Putting It Together: a Wear Counter](#8-putting-it-together-a-wear-counter)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. The Request Attributes

Put one of these on any element and it becomes a request-maker:

| Attribute   | HTTP method | Use for                                  |
| ----------- | ----------- | ---------------------------------------- |
| `hx-get`    | `GET`       | Reading: load a list, a form, a detail   |
| `hx-post`   | `POST`      | Creating or any action with side effects |
| `hx-put`    | `PUT`       | Replacing a resource                     |
| `hx-patch`  | `PATCH`     | Partially updating a resource            |
| `hx-delete` | `DELETE`    | Deleting a resource                      |

### 1.a Verbs and Django views

A `View` dispatches to the method named after the verb ([Django Chapter 04 §3](../b_django/04-urls-views-and-templates.md#3-writing-views-with-view)), so the attribute and the method line up one to one:

```html
<button hx-delete="/wardrobe/7/delete/">Delete</button>
```

```python
class ClotheDeleteView(View):
    def delete(self, request: HttpRequest, pk: int) -> HttpResponse:
        ...
```

> [!IMPORTANT]
> `GET` must never change data. Anything that creates, edits or deletes uses `POST`, `PUT`, `PATCH` or `DELETE`, exactly as in plain Django ([Django Chapter 05 §10.e](../b_django/05-forms-and-crud.md#10e-delete)).

HTMX 4 also knows `hx-query`, which sends the non-standard `QUERY` method. Django's `View` does not dispatch `QUERY` by default, so these notes stick to `hx-get` for searches.

### 1.b `hx-action` and `hx-method`

HTMX 4 adds an alternative spelling that mirrors a form's `action` and `method`:

```html
<button hx-action="/wardrobe/fragment/" hx-method="GET">Load</button>
```

It is identical to `hx-get="/wardrobe/fragment/"`. Its real value is on a `<form>`: put `action` and `method` on the form for browsers without JavaScript, and `hx-action` / `hx-method` only when HTMX should use something different.

### 1.c The PUT and PATCH trap

HTMX sends `PUT` and `PATCH` bodies as form data, but **Django only parses form data into `request.POST` for `POST` requests**. On a `PUT`, `request.POST` is empty.

```python
from django.http import QueryDict


class ClotheUpdateView(View):
    def put(self, request: HttpRequest, pk: int) -> HttpResponse:
        data = QueryDict(request.body)          # parse it yourself
        form = ClotheForm(data, instance=get_object_or_404(Clothe, pk=pk))
        ...
```

> [!TIP]
> Use `hx-post` for every form-based create **and** update, like a normal Django form. It keeps `request.POST`, `request.FILES` and your `ModelForm` working unchanged. Save `hx-delete` for deletes, which carry no body.

### 1.d Build URLs with `{% url %}`

Never hard-code paths in attributes. Reverse them, so renaming a route updates every button ([Django Chapter 04 §2.b](../b_django/04-urls-views-and-templates.md#2b-reversing-urls)):

```django-html
<button hx-get="{% url 'wardrobe:detail' pk=clothe.pk %}">Details</button>
```

[↑ Back to Contents](#contents)

---

## 2. Triggers

`hx-trigger` says **which event** fires the request. Without it, HTMX picks the natural event for the element.

### 2.a Default triggers

| Element                             | Default event |
| ----------------------------------- | ------------- |
| `<input>`, `<textarea>`, `<select>` | `change`      |
| `<form>`                            | `submit`      |
| Everything else                     | `click`       |

Override it with any DOM event name:

```html
<div hx-post="/wardrobe/hover/" hx-trigger="mouseenter">Hover me</div>
<input name="q" hx-get="/wardrobe/search/" hx-trigger="input" />
<!-- every keystroke -->
```

### 2.b Trigger modifiers

Add modifiers after the event name, separated by spaces:

| Modifier                    | Effect                                                                       |
| --------------------------- | ---------------------------------------------------------------------------- |
| `once`                      | Fire only the first time                                                     |
| `changed`                   | Only if the element's value changed since the last request                   |
| `delay:<time>`              | Wait this long after the **last** event; each new event resets the countdown |
| `throttle:<time>`           | First event fires now, then ignore the rest until the time passes            |
| `from:<selector>`           | Listen on a different element                                                |
| `target:<selector>`         | Only fire if the event came from a matching child                            |
| `prevent` / `stop` / `halt` | `preventDefault()`, `stopPropagation()`, or both                             |
| `capture`, `passive`        | Advanced listener options                                                    |

Times are written `500ms`, `1s`, `2m`.

```html
<!-- Search 500 ms after the user stops typing, and only if the text changed -->
<input
  name="q"
  hx-get="/wardrobe/search/"
  hx-trigger="input changed delay:500ms"
/>
```

> [!TIP]
> `delay` is **debounce** (wait for a pause) and `throttle` is **rate limiting** (at most one per interval). Use `delay` for search boxes and `throttle` for scroll or resize handlers.

### 2.c Several triggers

Separate triggers with commas. Each can have its own modifiers:

```html
<input
  name="q"
  hx-get="/wardrobe/search/"
  hx-trigger="input changed delay:500ms, search"
/>
```

`search` fires when the user presses Enter or clicks the clear button of a `type="search"` input.

### 2.d Trigger filters

A JavaScript condition in square brackets cancels the trigger when it returns `false`:

```html
<button hx-get="/wardrobe/export/" hx-trigger="click[shiftKey]">
  Shift-click to export
</button>
<input name="q" hx-get="/wardrobe/search/" hx-trigger="keyup[key=='Enter']" />
```

Names like `shiftKey` and `key` are read from the event first. Filters use `eval()`, so they do not work under a strict Content Security Policy ([Chapter 07 §6](07-production.md#6-security)).

### 2.e Special events

HTMX adds three events that are not DOM events:

| Event       | Fires                                          | Typical use                  |
| ----------- | ---------------------------------------------- | ---------------------------- |
| `load`      | Once, when the element appears in the page     | Lazy-load a section          |
| `revealed`  | Once, when the element first scrolls into view | Infinite scroll, lazy images |
| `intersect` | Whenever the element enters the viewport       | Visibility effects           |

```django-html
{# Load the recent-activity panel after the page is shown #}
<section hx-get="{% url 'wardrobe:recent' %}" hx-trigger="load">
  Loading…
</section>
```

`intersect` takes options: `root:<selector>`, `rootMargin:<margin>` and `threshold:<0 to 1>`. Add `once` to fire a single time.

### 2.f Listening somewhere else

`from:` listens on another element. Wrap selectors that contain spaces or commas in **quotes**:

```html
<!-- Refresh the list when ANY element dispatches "clothe-saved" on the body -->
<div hx-get="/wardrobe/fragment/" hx-trigger="clothe-saved from:body">…</div>

<!-- Submit a form from a button elsewhere on the page -->
<div hx-post="/wardrobe/save/" hx-trigger="click from:'closest form'">…</div>
```

Custom event names like `clothe-saved` can come from your JavaScript or, more usefully, from the **server** ([Chapter 06 §4](06-headers-and-events.md#4-triggering-client-events-from-the-server)).

[↑ Back to Contents](#contents)

---

## 3. Polling

Add `every <time>` to ask the server repeatedly:

```html
<div hx-get="/wardrobe/status/" hx-trigger="every 5s">Checking…</div>
```

To **stop** polling, use _load polling_: the fragment replaces itself, and the server decides whether the replacement polls again.

```django-html
{# wardrobe/partials/_export_status.html #}
{% if job.is_done %}
  <p>Export ready: <a href="{{ job.url }}">download</a></p>
{% else %}
  <div hx-get="{% url 'wardrobe:export_status' pk=job.pk %}"
       hx-trigger="load delay:2s"
       hx-swap="outerHTML">
    Working… {{ job.percent }}%
  </div>
{% endif %}
```

When the job finishes, the server returns the "ready" branch, which has no `hx-get`, so polling ends by itself.

> [!NOTE]
> Polling suits slow-changing data. For live updates pushed by the server, use streaming ([Chapter 07 §7](07-production.md#7-extensions)).

[↑ Back to Contents](#contents)

---

## 4. What a Request Carries

### 4.a Values

HTMX decides what to send by simple rules:

| Element making the request           | Values sent                            |
| ------------------------------------ | -------------------------------------- |
| An input with a `name`               | Its own value                          |
| A `<form>`                           | Every field inside it                  |
| Any element, on `POST`/`PUT`/`PATCH` | The fields of its enclosing form       |
| Any element, on `GET`/`DELETE`       | Only its own value, **not** the form's |

```html
<form>
  <input name="email" value="ada@example.com" />
  <button hx-post="/signup/">Sign up</button>
  <!-- sends email=ada@example.com -->
</form>
```

On the Django side these arrive in `request.POST` (or `request.GET` for `GET`), exactly like a normal form ([Django Chapter 04 §4.a](../b_django/04-urls-views-and-templates.md#4a-query-parameters-with-requestget)).

### 4.b `hx-include`

Pull in values from **other** elements. It takes an extended selector:

```html
<!-- A filter bar outside the form still joins the request -->
<select name="category">
  …
</select>

<button
  hx-get="/wardrobe/search/"
  hx-include="[name='category']"
  hx-target="#results"
>
  Search
</button>

<!-- Send the whole enclosing form on a GET or DELETE -->
<button hx-delete="/wardrobe/7/delete/" hx-include="closest form">
  Delete
</button>
```

### 4.c `hx-vals`

Add fixed or computed values that are not in any input. Use JSON for fixed values and the `js:` prefix for computed ones:

```html
<button hx-post="/wardrobe/rate/" hx-vals='{"stars": 5}'>★★★★★</button>
<button hx-post="/wardrobe/save/" hx-vals="js:{scrollY: window.scrollY}">
  Save
</button>
```

> [!WARNING]
> Values from `hx-vals` and inputs are **user-controlled**. A user can edit the HTML. Validate them in Django like any other input, and never trust a hidden `price` or `is_admin` field.

### 4.d `hx-headers`

Add HTTP headers. You already used it for CSRF in [Chapter 01 §2.c](01-getting-started.md#2c-the-base-template-and-csrf):

```html
<div hx-get="/wardrobe/data/" hx-headers='{"X-Widget-Id": "42"}'>Load</div>
```

In Django, a header named `X-Widget-Id` is read as `request.headers["X-Widget-Id"]`.

[↑ Back to Contents](#contents)

---

## 5. Feedback While Waiting

A request takes time. Tell the user something is happening.

### 5.a Indicators

While a request runs, HTMX adds the class `htmx-request` to the requesting element. Any child with the class `htmx-indicator` is **invisible normally and visible during the request**:

```html
<button hx-get="/wardrobe/fragment/" hx-target="#clothe-list">
  Load
  <span class="htmx-indicator">Loading…</span>
</button>
```

Point `hx-indicator` at an element elsewhere with an extended selector:

```html
<input
  name="q"
  hx-get="/wardrobe/search/"
  hx-trigger="input changed delay:500ms"
  hx-target="#results"
  hx-indicator="#spinner"
/>
<img
  id="spinner"
  class="htmx-indicator"
  src="/static/img/spinner.gif"
  alt="Searching…"
/>
```

If you prefer `display` over opacity, write your own CSS:

```css
.htmx-indicator {
  display: none;
}
.htmx-request .htmx-indicator,
.htmx-request.htmx-indicator {
  display: inline;
}
```

### 5.b `hx-disable`

Disable elements for the duration of a request so users cannot double-submit. The value is an extended selector:

```html
<button hx-post="/wardrobe/new/" hx-disable="this">Save</button>

<fieldset>
  <input name="description" />
  <button hx-post="/wardrobe/new/" hx-disable="closest fieldset">Save</button>
</fieldset>
```

### 5.c `hx-confirm`

Ask before a request goes out. Cancel means no request:

```html
<button hx-delete="/wardrobe/7/delete/" hx-confirm="Delete this item?">
  Delete
</button>
```

Hoist one message to a parent with `:inherited`:

```html
<table hx-confirm:inherited="Delete this item?">
  <!-- every hx-delete inside asks first -->
</table>
```

[↑ Back to Contents](#contents)

---

## 6. Coordinating Requests with `hx-sync`

Two requests can race. A form's submit might overlap with a field's validation request. `hx-sync` declares who wins:

```html
<form hx-post="/wardrobe/new/" hx-sync="this:replace">
  <input
    name="description"
    hx-post="/wardrobe/validate/"
    hx-trigger="change"
    hx-sync="closest form"
  />
  <button type="submit">Save</button>
</form>
```

Read it as: _the input syncs with its form, and the form's `replace` strategy aborts an in-flight field validation when the form submits._

| Value            | Meaning                                                    |
| ---------------- | ---------------------------------------------------------- |
| `this:replace`   | A new request aborts any request in flight on this element |
| `this:queue all` | Queue every request and run them one after another         |

You can also cancel manually by firing the `htmx:abort` event on an element:

```html
<button onclick="htmx.trigger('#save-button', 'htmx:abort')">Cancel</button>
```

[↑ Back to Contents](#contents)

---

## 7. Timeouts

HTMX cancels a request after **60 seconds**. Change one request with `hx-config`:

```html
<button hx-post="/wardrobe/export/" hx-config="timeout:5m">
  Export (slow)
</button>
```

Or change the default for the whole site with a `<meta>` tag in `<head>`:

```html
<meta name="htmx-config" content='{"defaultTimeout": 30000}' />
```

> [!TIP]
> Your web server has its own timeout too (for example gunicorn's). Keep HTMX's timeout **shorter**, so the user sees a clean failure instead of a hung page.

[↑ Back to Contents](#contents)

---

## 8. Putting It Together: a Wear Counter

A button counts how many times you wore an item. It uses a verb, a default trigger, a target, an atomic update, an indicator and `hx-disable`.

Add the field and migrate ([Django Chapter 03 §1](../b_django/03-migrations-and-querysets.md#1-migrations)):

```python
# wardrobe/models.py
class Clothe(models.Model):
    ...
    times_worn = models.PositiveIntegerField(default=0)
```

```bash
uv run manage.py makemigrations && uv run manage.py migrate
```

```python
# wardrobe/views.py
from django.db.models import F
from django.shortcuts import get_object_or_404


class ClotheWearView(View):
    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        Clothe.objects.filter(pk=pk).update(times_worn=F("times_worn") + 1)   # atomic, no race
        clothe = get_object_or_404(Clothe, pk=pk)
        return render(request, "wardrobe/partials/_wear_button.html", {"clothe": clothe})
```

```python
# wardrobe/urls.py
path("<int:pk>/wear/", views.ClotheWearView.as_view(), name="wear"),
```

```django-html
{# wardrobe/templates/wardrobe/partials/_wear_button.html #}
<button hx-post="{% url 'wardrobe:wear' pk=clothe.pk %}"
        hx-swap="outerHTML"
        hx-disable="this">
  Wear ({{ clothe.times_worn }})
  <span class="htmx-indicator">…</span>
</button>
```

Include it in each list row:

```django-html
<li>
  {{ clothe.get_type_display }} — {{ clothe.category }}
  {% include "wardrobe/partials/_wear_button.html" %}
</li>
```

| Attribute             | Role                                                 |
| --------------------- | ---------------------------------------------------- |
| `hx-post`             | **What**: an action with a side effect               |
| _(no `hx-trigger`)_   | **When**: a button's default, `click`                |
| _(no `hx-target`)_    | **Where**: the button itself                         |
| `hx-swap="outerHTML"` | **How**: replace the whole button with the fresh one |
| `hx-disable="this"`   | No double clicks while the request runs              |

The response is the new button, already showing the new count, so there is nothing to reconcile in the browser.

> [!NOTE]
> The counter uses `F("times_worn") + 1` so two simultaneous clicks both count ([Django Chapter 03 §10](../b_django/03-migrations-and-querysets.md#10-f-reference-a-columns-current-value)).

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can match `hx-get/post/put/patch/delete` to Django `View` methods
- [ ] I know why forms use `hx-post` for updates, not `hx-put`
- [ ] I know the default trigger of inputs, forms and other elements
- [ ] I can debounce a search box with `input changed delay:500ms`
- [ ] I can use `load`, `revealed` and `every` for lazy loading and polling
- [ ] I can add values with `hx-include` and `hx-vals`, and headers with `hx-headers`
- [ ] I can show an indicator, disable a button while busy, and ask for confirmation
- [ ] I can resolve a race between two requests with `hx-sync`
- [ ] I can change a request's timeout

**Next →** [Chapter 03: Targets and Swapping](03-targets-and-swapping.md)

🏠 [Home](README.md) · ◀ [Getting Started](01-getting-started.md) · [Targets and Swapping](03-targets-and-swapping.md) ▶
