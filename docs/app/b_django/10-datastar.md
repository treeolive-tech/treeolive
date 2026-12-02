<!-- ramani: docs/app/b_django/10-datastar.md -->
🏠 [Home](README.md) · ◀ [Commands, Checks and CLI](09-commands-checks-and-cli.md)

# ⚡ Django: Datastar

> [!NOTE]
> **Chapter 10 · 🌳 Advanced.** Reactive, SPA-feeling pages while your logic, templates and validation stay in Python.

**🎯 What you'll learn**

- What Datastar is and how a request/response cycle works
- Signals and the `data-*` attributes that drive the page
- Streaming SSE responses from Django `View`s
- Live search and inline create / update / delete
- CSRF with Datastar requests

## Contents

- [1. What is Datastar?](#1-what-is-datastar)
  - [1.a How it works](#1a-how-it-works)
- [2. Setup](#2-setup)
- [3. Core Concepts](#3-core-concepts)
  - [3.a Signals: reactive variables](#3a-signals-reactive-variables)
  - [3.b The attributes you'll use](#3b-the-attributes-youll-use)
  - [3.c Actions: `@get`, `@post`, `@put`, `@patch`, `@delete`](#3c-actions-get-post-put-patch-delete)
- [4. The Server Side: SSE from Django](#4-the-server-side-sse-from-django)
  - [4.a Event format](#4a-event-format)
  - [4.b Helpers](#4b-helpers)
  - [4.c Rules of thumb](#4c-rules-of-thumb)
- [5. CRUD Patterns](#5-crud-patterns)
  - [5.a Live search](#5a-live-search)
  - [5.b Inline create](#5b-inline-create)
  - [5.c Inline update](#5c-inline-update)
  - [5.d Inline delete](#5d-inline-delete)
- [6. CSRF](#6-csrf)
- [7. Gotchas Summary](#7-gotchas-summary)
- [8. Checkpoint ✅](#8-checkpoint-)

---

## 1. What is Datastar?

Datastar is a small (~14 kB) JavaScript library. You declare behaviour in HTML attributes; the server answers with a stream of events (SSE) that **patch HTML or signals** into the page.

It sits between plain Django templates (full page reloads) and a SPA (React/Vue plus a separate API): SPA-like interactivity, with logic and rendering still in Django.

> [!WARNING]
> Datastar changed syntax between beta releases and v1. These notes use the **v1 syntax** (`@get(...)`, `data-on:click`, `datastar-patch-elements`). If something doesn't work, check the [reference](https://data-star.dev/reference) for your version.

### 1.a How it works

```mermaid
sequenceDiagram
    participant U as User
    participant D as Datastar (browser)
    participant V as Django View
    U->>D: click / type / submit
    D->>D: read data-* attributes and current signals
    D->>V: fetch (GET or POST) with signals
    V-->>D: text/event-stream (SSE events)
    D->>D: patch DOM and update signals
    Note over U,D: page updates, no reload
```

[↑ Back to Contents](#contents)

---

## 2. Setup

```html
<!-- base.html -->
<head>
  <script
    type="module"
    src="https://cdn.jsdelivr.net/gh/starfederation/datastar@v1.0.2/bundles/datastar.js"
  ></script>
</head>
```

Pin a current v1.x release from the Datastar docs, or self-host the file in `static/js/`. No npm, no build step.

[↑ Back to Contents](#contents)

---

## 3. Core Concepts

### 3.a Signals: reactive variables

Declare with `data-signals`; read with a `$` prefix.

```html
<div data-signals="{query: '', count: 0, loading: false}">…</div>
```

When a signal changes, every element that references it updates.

### 3.b The attributes you'll use

| Attribute         | Purpose                           | Example                            |
| ----------------- | --------------------------------- | ---------------------------------- |
| `data-signals`    | Declare signals                   | `data-signals="{query: ''}"`       |
| `data-bind:name`  | Two-way bind an input to a signal | `<input data-bind:query>`          |
| `data-text`       | Show a value as text              | `<span data-text="$count"></span>` |
| `data-show`       | Show/hide on a condition          | `<div data-show="$loading">`       |
| `data-class:name` | Toggle a CSS class                | `data-class:active="$isActive"`    |
| `data-attr:name`  | Set an attribute                  | `data-attr:disabled="$loading"`    |
| `data-on:event`   | Run an expression on an event     | `data-on:click="@get('/x/')"`      |

### 3.c Actions: `@get`, `@post`, `@put`, `@patch`, `@delete`

```html
<input
  data-bind:query
  data-on:input__debounce.300ms="@get('/wardrobe/search/')"
/>
<button data-on:click="@post('/wardrobe/items/')">Add item</button>
<button data-on:click="confirm('Delete?') && @delete('/wardrobe/42/delete/')">
  Delete
</button>
```

- **Signals are sent with every request**: in the `datastar` query parameter (JSON) for `GET`, as a JSON body for the other methods.
- `__debounce.300ms` waits 300 ms after the last event.
- The response is an SSE stream that patches the page.

[↑ Back to Contents](#contents)

---

## 4. The Server Side: SSE from Django

### 4.a Event format

Two events cover almost everything. Each event ends with a **blank line**.

**Patch HTML**: elements are matched by `id` and morphed in place:

```
event: datastar-patch-elements
data: elements <div id="results">…new HTML…</div>
```

Optionally target with `selector` and a `mode`:

```
event: datastar-patch-elements
data: selector #results
data: mode inner
data: elements <p>New children</p>
```

| `mode`               | Effect                                        |
| -------------------- | --------------------------------------------- |
| _(default)_          | Morph the element matched by `id`             |
| `inner`              | Replace the target's children                 |
| `outer` / `replace`  | Replace the target itself                     |
| `append` / `prepend` | Add inside the target at the end / start      |
| `before` / `after`   | Add next to the target                        |
| `remove`             | Delete the target (no `elements` line needed) |

**Patch signals**:

```
event: datastar-patch-signals
data: signals {loading: false, count: 3}
```

### 4.b Helpers

Multi-line HTML needs **each line** prefixed with `data: elements `.

```python
# wardrobe/sse.py
import json

from django.http import StreamingHttpResponse


def patch_elements(html: str = "", *, selector: str | None = None, mode: str | None = None) -> str:
    lines = ["event: datastar-patch-elements"]
    if selector:
        lines.append(f"data: selector {selector}")
    if mode:
        lines.append(f"data: mode {mode}")
    lines.extend(f"data: elements {line}" for line in html.splitlines())
    return "\n".join(lines) + "\n\n"


def patch_signals(signals: dict) -> str:
    return f"event: datastar-patch-signals\ndata: signals {json.dumps(signals)}\n\n"


def read_signals(request) -> dict:
    """Datastar sends signals as ?datastar=<json> on GET, and as a JSON body otherwise."""
    if request.method == "GET":
        return json.loads(request.GET.get("datastar", "{}"))
    return json.loads(request.body or b"{}")


class SSEResponse(StreamingHttpResponse):
    def __init__(self, events, **kwargs) -> None:
        super().__init__(events, content_type="text/event-stream", **kwargs)
        self["Cache-Control"] = "no-cache"
        self["X-Accel-Buffering"] = "no"          # stop nginx buffering the stream
```

> [!TIP]
> An official Python SDK (`datastar-py`) provides these helpers, including Django support. See the Datastar docs.

### 4.c Rules of thumb

| Rule                                                                    | Why                                                          |
| ----------------------------------------------------------------------- | ------------------------------------------------------------ |
| `selector` / `id` must exist in the DOM when the response arrives       | Otherwise Datastar silently does nothing                     |
| Use `render_to_string(...)` inside the generator, not `render()`        | `render()` returns an `HttpResponse`                         |
| Render **small partials** (`_name.html`), not full pages                | Smaller payloads, simpler patches                            |
| Set `Content-Type: text/event-stream`                                   | Browsers won't treat it as SSE otherwise                     |
| Disable response buffering (GZip middleware, proxies) for SSE endpoints | Buffering delays or blocks the stream                        |
| Yield at least one event                                                | An empty stream can trigger client retries                   |
| Short one-shot responses are fine on WSGI                               | A long-lived stream holds a worker; use ASGI/async for those |

[↑ Back to Contents](#contents)

---

## 5. CRUD Patterns

Partial template `wardrobe/_clothe_list.html` used by all patterns:

```django-html
{% for clothe in clothes %}
  <div class="clothe-item" id="clothe-{{ clothe.pk }}">
    <span>{{ clothe.get_type_display }}</span>
    <span>{{ clothe.category }}</span>
    <button data-on:click="@get('/wardrobe/{{ clothe.pk }}/edit-form/')">
      Edit
    </button>
    <button
      data-on:click="confirm('Delete?') && @delete('/wardrobe/{{ clothe.pk }}/delete/', {headers: {'X-CSRFToken': '{{ csrf_token }}'}})"
    >
      Delete
    </button>
  </div>
{% empty %}
  <p>No items found.</p>
{% endfor %}
```

### 5.a Live search

```django-html
<div data-signals="{query: '', loading: false, count: 0}">
  <input
    type="text"
    data-bind:query
    data-on:input__debounce.300ms="$loading = true; @get('/wardrobe/search/')"
    placeholder="Search your wardrobe..."
  />
  <span data-text="$count + ' items'"></span>
  <div data-show="$loading">Searching…</div>

  <div id="clothe-results">
    {% include "wardrobe/_clothe_list.html" %}
  </div>
</div>
```

```python
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.views import View

from .models import Clothe
from .sse import SSEResponse, patch_elements, patch_signals, read_signals


class ClotheSearchView(View):
    def get(self, request: HttpRequest) -> SSEResponse:
        query = read_signals(request).get("query", "").strip()
        clothes = Clothe.objects.filter(description__icontains=query).select_related("category")

        def stream():
            html = render_to_string("wardrobe/_clothe_list.html", {"clothes": clothes}, request=request)
            yield patch_signals({"loading": False, "count": clothes.count()})
            yield patch_elements(html, selector="#clothe-results", mode="inner")

        return SSEResponse(stream())
```

### 5.b Inline create

Use `contentType: 'form'` so Datastar sends the form's fields as a normal form POST. That includes the hidden `csrfmiddlewaretoken`, and your `ModelForm` works unchanged.

```django-html
<div id="clothe-create-form">
  <form
    data-on:submit__prevent="@post('/wardrobe/create/', {contentType: 'form'})"
  >
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Add item</button>
  </form>
</div>
<div id="clothe-results">
  {% include "wardrobe/_clothe_list.html" %}
</div>
```

```python
class ClotheCreateAPIView(View):
    def post(self, request: HttpRequest) -> SSEResponse:
        form = ClotheForm(request.POST, request.FILES)

        def stream():
            if form.is_valid():
                form.save()
                clothes = Clothe.objects.select_related("category")
                list_html = render_to_string("wardrobe/_clothe_list.html", {"clothes": clothes}, request=request)
                form_html = render_to_string("wardrobe/_clothe_form.html", {"form": ClotheForm()}, request=request)
                yield patch_elements(list_html, selector="#clothe-results", mode="inner")
                yield patch_elements(form_html, selector="#clothe-create-form", mode="inner")
            else:   # redisplay with errors
                form_html = render_to_string("wardrobe/_clothe_form.html", {"form": form}, request=request)
                yield patch_elements(form_html, selector="#clothe-create-form", mode="inner")

        return SSEResponse(stream())
```

### 5.c Inline update

"Edit" fetches a form fragment and swaps it into the row.

```python
class ClotheEditFormView(View):
    def get(self, request: HttpRequest, pk: int) -> SSEResponse:
        clothe = get_object_or_404(Clothe, pk=pk)

        def stream():
            html = render_to_string(
                "wardrobe/_clothe_edit_form.html",
                {"form": ClotheForm(instance=clothe), "clothe": clothe},
                request=request,
            )
            yield patch_elements(html)           # matched by id="clothe-<pk>"

        return SSEResponse(stream())


class ClotheUpdateAPIView(View):
    def post(self, request: HttpRequest, pk: int) -> SSEResponse:
        clothe = get_object_or_404(Clothe, pk=pk)
        form = ClotheForm(request.POST, request.FILES, instance=clothe)

        def stream():
            if form.is_valid():
                form.save()
                html = render_to_string("wardrobe/_clothe_item.html", {"clothe": clothe}, request=request)
            else:
                html = render_to_string(
                    "wardrobe/_clothe_edit_form.html", {"form": form, "clothe": clothe}, request=request
                )
            yield patch_elements(html)

        return SSEResponse(stream())
```

```django-html
<!-- wardrobe/_clothe_edit_form.html -->
<div id="clothe-{{ clothe.pk }}">
  <form
    data-on:submit__prevent="@post('/wardrobe/{{ clothe.pk }}/update/', {contentType: 'form'})"
  >
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Save</button>
    <button type="button" data-on:click="@get('/wardrobe/{{ clothe.pk }}/')">
      Cancel
    </button>
  </form>
</div>
```

(`_clothe_item.html` renders one row with `id="clothe-{{ clothe.pk }}"`; the Cancel URL should return that fragment.)

### 5.d Inline delete

```python
class ClotheDeleteAPIView(View):
    def delete(self, request: HttpRequest, pk: int) -> SSEResponse:
        clothe = get_object_or_404(Clothe, pk=pk)
        clothe.delete()

        def stream():
            yield patch_elements(selector=f"#clothe-{pk}", mode="remove")

        return SSEResponse(stream())
```

[↑ Back to Contents](#contents)

---

## 6. CSRF

Django rejects unsafe requests (POST/PUT/PATCH/DELETE) without a CSRF token. Pick one approach:

| Approach                                    | Use when               | How                                                                                              |
| ------------------------------------------- | ---------------------- | ------------------------------------------------------------------------------------------------ |
| **Form + `contentType: 'form'`** (simplest) | A real `<form>`        | `{% csrf_token %}` inside the form; Datastar sends the hidden field                              |
| **Request header**                          | Buttons / JSON actions | `@post('/x/', {headers: {'X-CSRFToken': '{{ csrf_token }}'}})`                                   |
| **Global header**                           | Many actions on a page | Render the token once (e.g. a `<meta>` tag or a signal) and reuse it in every action's `headers` |

```django-html
<button
  data-on:click="@delete('/wardrobe/42/delete/', {headers: {'X-CSRFToken': '{{ csrf_token }}'}})"
>
  Delete
</button>
```

[↑ Back to Contents](#contents)

---

## 7. Gotchas Summary

- Fragment `id`s must be **stable and present** in the DOM.
- Match your **signal names** between `data-signals`, `$name`, and `read_signals(request)["name"]`.
- Condition checks run in the browser (`$loading`); **authorisation** and validation must still be enforced in Django.
- Protect these endpoints like any view: `LoginRequiredMixin`, permission checks, ownership filters ([Chapter 06 §12](06-admin-and-authentication.md#12-how-django-auth-works)).
- Keep full pages and `_partial` templates separate.

[↑ Back to Contents](#contents)

---

## 8. Checkpoint ✅

- [ ] I can explain the click → fetch → SSE → patch cycle
- [ ] I can declare signals and bind them to inputs
- [ ] I can write a `View` that returns an `SSEResponse` with `patch_elements`/`patch_signals`
- [ ] I can build live search and inline create/update/delete
- [ ] I know three ways to send a CSRF token

**🎓 You've finished the course. Go build something.**

[⬅️ Back to Home](README.md)

🏠 [Home](README.md) · ◀ [Commands, Checks and CLI](09-commands-checks-and-cli.md)
