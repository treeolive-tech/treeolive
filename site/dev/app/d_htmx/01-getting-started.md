<!-- ramani: site/dev/app/d_htmx/01-getting-started.md -->

🏠 [Home](README.md) · [Requests and Triggers](02-requests-and-triggers.md) ▶

# 🚀 HTMX: Getting Started

> [!NOTE]
> **Chapter 01 · 🌱 Beginner.** Start here if you have never used HTMX. You need the [Django guide](../b_django/README.md) up to Chapter 04, and no JavaScript at all.

**🎯 What you'll learn**

- What HTMX is, and why the server returns **HTML**, not JSON
- How one HTMX request travels through Django and back
- Install `django-htmx`, load HTMX 4, and set up CSRF once for the whole site
- Write your first `hx-get` and read any `hx-*` attribute
- The HTMX 4 defaults that surprise people

## Contents

- [1. What is HTMX?](#1-what-is-htmx)
  - [1.a The hypermedia idea](#1a-the-hypermedia-idea)
  - [1.b The request cycle](#1b-the-request-cycle)
  - [1.c HTMX or a JSON API?](#1c-htmx-or-a-json-api)
- [2. Setting Up](#2-setting-up)
  - [2.a Install `django-htmx`](#2a-install-django-htmx)
  - [2.b Load HTMX 4](#2b-load-htmx-4)
  - [2.c The base template and CSRF](#2c-the-base-template-and-csrf)
- [3. Your First `hx-get`](#3-your-first-hx-get)
  - [3.a The view and the fragment](#3a-the-view-and-the-fragment)
  - [3.b The page](#3b-the-page)
  - [3.c What just happened](#3c-what-just-happened)
- [4. Reading an `hx-*` Attribute](#4-reading-an-hx--attribute)
- [5. HTMX 4 Defaults to Know](#5-htmx-4-defaults-to-know)
- [6. Debugging from Day One](#6-debugging-from-day-one)
- [7. Checkpoint ✅](#7-checkpoint-)

---

## 1. What is HTMX?

HTMX is a small JavaScript library that lets **any HTML element** make an HTTP request and put the HTML it gets back into the page. You declare this with attributes. You write no JavaScript.

```html
<button hx-get="/wardrobe/fragment/" hx-target="#clothe-list">
  Load my clothes
</button>
```

Read that as: _"when clicked, GET this URL, and put the response inside `#clothe-list`."_

### 1.a The hypermedia idea

A normal link or form already does "request a URL, show the response", but it always **replaces the whole page**. HTMX removes that limit:

|                         | Plain HTML              | HTMX                               |
| ----------------------- | ----------------------- | ---------------------------------- |
| Who can make a request  | Only `<a>` and `<form>` | **Any element**                    |
| Which event triggers it | Only click and submit   | **Any event** (type, hover, load…) |
| Which methods           | Only GET and POST       | GET, POST, PUT, PATCH, DELETE      |
| What gets replaced      | The whole page          | **Any part** of the page           |

That is the whole library. The server still sends HTML, so everything you learned in Django (views, templates, forms, validation, permissions) stays exactly where it was.

### 1.b The request cycle

```mermaid
sequenceDiagram
    participant U as User
    participant H as HTMX (browser)
    participant V as Django View
    U->>H: click, type, submit
    H->>V: fetch() with HX-Request header
    V->>V: query, validate, render a template
    V-->>H: an HTML fragment
    H->>H: swap it into the page
    Note over U,H: no page reload, no JSON, no JS written
```

### 1.c HTMX or a JSON API?

| Question                     | HTMX (HTML over the wire)                          | SPA (JSON API + JS framework)             |
| ---------------------------- | -------------------------------------------------- | ----------------------------------------- |
| Where does rendering happen? | Django templates                                   | The browser                               |
| Where does validation live?  | Django forms and models                            | Duplicated: API **and** client            |
| What do you ship?            | One Django project                                 | A backend, a frontend and an API contract |
| Best for                     | Content sites, dashboards, CRUD, admin-style tools | Highly interactive, offline-first apps    |

> [!TIP]
> If your page is mostly "show data, edit data, filter data", HTMX is usually enough. Reach for a SPA when the browser holds complex state of its own (drawing tools, offline editing).

[↑ Back to Contents](#contents)

---

## 2. Setting Up

Use the `wardrobe-site` project from [Django Chapter 01](../b_django/01-getting-started.md), with the `Clothe` and `Category` models from [Django Chapter 02](../b_django/02-models.md).

### 2.a Install `django-htmx`

`django-htmx` is a small helper package. HTMX works without it, but it gives you `request.htmx` and response helpers that later chapters use.

```bash
uv add django-htmx
```

```python
# config/settings.py
INSTALLED_APPS = [
    # ... Django's apps ...
    "django_htmx",
    "wardrobe",
]

MIDDLEWARE = [
    # ... Django's middleware ...
    "django_htmx.middleware.HtmxMiddleware",     # adds request.htmx
]
```

```python
# anywhere in a view
if request.htmx:            # True only for requests made by HTMX
    ...
```

### 2.b Load HTMX 4

HTMX is one script file. Pin an **exact version** so an upgrade never surprises you.

```html
<script
  src="https://cdn.jsdelivr.net/npm/htmx.org@4.0.2"
  integrity="sha384-6NzMyCdh08UZ4b4M17SJJKQLdDijx4z2IqqKLKD0Q/PzCFQLpFuk3konY0WgqbTy"
  crossorigin="anonymous"
></script>
```

The `integrity` attribute makes the browser refuse the file if it was ever tampered with. For production the HTMX docs recommend **self-hosting**: download [`htmx.min.js`](https://cdn.jsdelivr.net/npm/htmx.org@4.0.2/dist/htmx.min.js) into `wardrobe/static/js/htmx.min.js` and load it with `{% static 'js/htmx.min.js' %}` ([Django Chapter 04 §11.b](../b_django/04-urls-views-and-templates.md#11b-static)).

> [!NOTE]
> `django-htmx` can also render the script tag for you with `{% htmx_script version=4 %}`. At the time of writing it vendors an HTMX 4 **beta** build, so these notes load the released 4.0.2 file directly. Check its [changelog](https://django-htmx.readthedocs.io/en/latest/changelog.html) before switching.

### 2.c The base template and CSRF

Every `hx-post`, `hx-put`, `hx-patch` and `hx-delete` is an unsafe request, so Django demands a CSRF token ([Django Chapter 04 §11.g](../b_django/04-urls-views-and-templates.md#11g-other-useful-tags)). Do it **once**, on `<body>`:

```django-html
{# templates/base.html #}
{% load static %}
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>{% block title %}My Wardrobe{% endblock %}</title>
    <script src="https://cdn.jsdelivr.net/npm/htmx.org@4.0.2" integrity="sha384-6NzMyCdh08UZ4b4M17SJJKQLdDijx4z2IqqKLKD0Q/PzCFQLpFuk3konY0WgqbTy" crossorigin="anonymous"></script>
  </head>
  <body hx-headers:inherited='{"X-CSRFToken": "{{ csrf_token }}"}'>
    <main>{% block content %}{% endblock %}</main>
  </body>
</html>
```

`hx-headers` adds headers to a request, and Django reads the token from `X-CSRFToken`. Every HTMX request made by an element inside `<body>` now carries it.

> [!WARNING]
> The `:inherited` suffix is **required** in HTMX 4. Without it, `hx-headers` applies to `<body>` itself and not to the buttons inside it, so every POST fails with **403 Forbidden**. Inheritance is always explicit in HTMX 4 ([§5](#5-htmx-4-defaults-to-know)).

> [!IMPORTANT]
> The token is rendered into the page. Never serve a page that contains `{{ csrf_token }}` from a shared cache ([Django Chapter 08 §4](../b_django/08-caching-email-and-tasks.md#4-caching-views)).

[↑ Back to Contents](#contents)

---

## 3. Your First `hx-get`

A button loads the wardrobe list into the page without a reload.

### 3.a The view and the fragment

The new view returns a **fragment**: a piece of HTML, not a whole page.

```python
# wardrobe/views.py
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views import View

from .models import Clothe


class HomeView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "wardrobe/home.html")


class ClotheFragmentView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        clothes = Clothe.objects.select_related("category").order_by("type")
        return render(request, "wardrobe/partials/_clothe_list.html", {"clothes": clothes})
```

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_list.html #}
<ul>
  {% for clothe in clothes %}
    <li>{{ clothe.get_type_display }} — {{ clothe.category }}</li>
  {% empty %}
    <li>No items yet.</li>
  {% endfor %}
</ul>
```

```python
# wardrobe/urls.py
urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("fragment/", views.ClotheFragmentView.as_view(), name="fragment"),
]
```

> [!TIP]
> The `_` prefix and the `partials/` folder are the convention from [Django Chapter 04 §15](../b_django/04-urls-views-and-templates.md#15-template-partials): a file that is a piece of a page, never a page.

### 3.b The page

```django-html
{# wardrobe/templates/wardrobe/home.html #}
{% extends "base.html" %}

{% block content %}
  <h1>My Wardrobe</h1>

  <button hx-get="{% url 'wardrobe:fragment' %}" hx-target="#clothe-list">
    Load my clothes
  </button>

  <div id="clothe-list"></div>
{% endblock %}
```

```bash
uv run manage.py runserver      # → http://127.0.0.1:8000/
```

Click the button: the list appears, and the browser never reloads.

### 3.c What just happened

| Step | Who    | What                                                                              |
| ---- | ------ | --------------------------------------------------------------------------------- |
| ①    | HTMX   | Sees `hx-get` on the button, so it listens for `click` (the default for a button) |
| ②    | HTMX   | On click, sends `GET /fragment/` with the header `HX-Request: true`               |
| ③    | Django | Runs `ClotheFragmentView`, renders `_clothe_list.html`                            |
| ④    | HTMX   | Finds `#clothe-list` from `hx-target`                                             |
| ⑤    | HTMX   | Puts the response **inside** it (the default swap is `innerHTML`)                 |

> [!NOTE]
> Open `/wardrobe/fragment/` directly in the browser and you see a bare, unstyled list. That is correct: the URL returns a fragment. [Chapter 03 §7](03-targets-and-swapping.md#7-one-url-two-shapes) shows how one URL can serve both a full page and a fragment.

[↑ Back to Contents](#contents)

---

## 4. Reading an `hx-*` Attribute

Every HTMX behaviour is a sentence built from the same four parts. You will recognise them in every chapter that follows.

```html
<button
  hx-post="/wardrobe/new/"        <!-- WHAT: method + URL -->
  hx-trigger="click"              <!-- WHEN: which event -->
  hx-target="#clothe-list"        <!-- WHERE: which element receives it -->
  hx-swap="beforeend"             <!-- HOW: how it is inserted -->
>
  Add
</button>
```

| Part  | Attributes                                              | Chapter                           |
| ----- | ------------------------------------------------------- | --------------------------------- |
| What  | `hx-get`, `hx-post`, `hx-put`, `hx-patch`, `hx-delete`  | [02](02-requests-and-triggers.md) |
| When  | `hx-trigger`                                            | [02](02-requests-and-triggers.md) |
| Where | `hx-target`, `hx-select`, `hx-swap-oob`, `<hx-partial>` | [03](03-targets-and-swapping.md)  |
| How   | `hx-swap`                                               | [03](03-targets-and-swapping.md)  |

Everything else (`hx-include`, `hx-confirm`, `hx-indicator`, `hx-boost`…) refines one of these four.

[↑ Back to Contents](#contents)

---

## 5. HTMX 4 Defaults to Know

These defaults shape how every example in these notes behaves, so learn them now.

| Default                      | HTMX 4 behaviour                                                           | Where it bites                                       |
| ---------------------------- | -------------------------------------------------------------------------- | ---------------------------------------------------- |
| **Inheritance is explicit**  | An attribute on a parent reaches children only with `:inherited`           | Missing CSRF header, missing `hx-target` on children |
| **Error responses swap**     | Every response swaps **except `204` and `304`**, including `4xx` and `5xx` | A Django error page lands inside your target         |
| **`hx-get` and `hx-delete`** | Do **not** send the enclosing form's fields                                | Add `hx-include="closest form"` when you need them   |
| **Timeout**                  | 60 seconds                                                                 | Slow endpoints fail with `htmx:error`                |
| **Transport**                | The browser's native `fetch()`                                             | Requests are cancelled with `htmx:abort`             |
| **History**                  | Back navigation re-fetches the page from the server                        | [Chapter 07 §3](07-production.md#3-history)          |

```html
<!-- Explicit inheritance: this confirm applies to every hx-delete inside -->
<div hx-confirm:inherited="Are you sure?">
  <button hx-delete="/wardrobe/1/delete/">Delete</button>
  <button hx-delete="/wardrobe/2/delete/">Delete</button>
</div>
```

> [!WARNING]
> **Errors swap now.** If a view raises an exception, Django's error page (or your `500.html`) is swapped into the target. [Chapter 04 §3](04-forms-and-validation.md#3-status-codes-and-hx-status) shows how to control this per status code with `hx-status`. Until then, watch the Network tab ([§6](#6-debugging-from-day-one)).

[↑ Back to Contents](#contents)

---

## 6. Debugging from Day One

1. **Network tab.** Filter by `Fetch/XHR`. Click the request: the **Response** tab shows exactly the HTML HTMX will swap, and **Headers** shows `HX-Request: true`.
2. **Log everything.** While developing, turn on HTMX's own logging with a meta tag in `<head>`:

   ```html
   <meta name="htmx-config" content='{"logAll": true}' />
   ```

   Each internal event now prints to the console. Remove it before deploying.

3. **Check the target.** If nothing visibly happens, the usual culprits are a `hx-target` selector that matches nothing, or a response that is empty.
4. **Read the console.** HTMX 4 reports failures through `console.error`, including a missing target.

| Symptom                                | Likely cause                                             |
| -------------------------------------- | -------------------------------------------------------- |
| Click does nothing                     | HTMX script not loaded, or a typo in the attribute name  |
| `403 Forbidden` on POST                | CSRF header missing: forgot `:inherited` on `hx-headers` |
| A whole page appears inside the target | The view rendered a full template instead of a fragment  |
| Error page appears inside the target   | The view failed, and HTMX 4 swaps error responses        |

[↑ Back to Contents](#contents)

---

## 7. Checkpoint ✅

- [ ] I can explain why HTMX returns HTML and what a _fragment_ is
- [ ] I can trace a request: attribute → `fetch()` → view → fragment → swap
- [ ] I installed `django-htmx`, added the middleware, and loaded a pinned HTMX 4 script
- [ ] I set the CSRF header once on `<body>` with `hx-headers:inherited`
- [ ] I wrote an `hx-get` that loads a fragment into a target
- [ ] I can split any `hx-*` behaviour into _what, when, where, how_
- [ ] I know attributes inherit only with `:inherited`, and that error responses swap
- [ ] I can find the response HTML in the browser's Network tab

**Next →** [Chapter 02: Requests and Triggers](02-requests-and-triggers.md)

🏠 [Home](README.md) · [Requests and Triggers](02-requests-and-triggers.md) ▶
