<!-- ramani: site/dev/app/d_htmx/06-headers-and-events.md -->

🏠 [Home](README.md) · ◀ [Common Patterns](05-common-patterns.md) · [Production](07-production.md) ▶

# 📡 HTMX: Headers and Events

> [!NOTE]
> **Chapter 06 · 🌳 Advanced.** Until now the page told the server what to do. Here the **server steers the page**: it can change where a response lands, fire events, and show messages.

**🎯 What you'll learn**

- The headers HTMX sends, and how Django reads them
- The headers Django can send back to change the swap, the URL and the page
- Triggering client-side events from a view, and listening for them
- Reacting to HTMX's own lifecycle events (errors, new content)
- Django's messages framework with fragments
- The small scripting tools that sit beside HTMX

## Contents

- [1. Request Headers](#1-request-headers)
- [2. Reading Them in Django](#2-reading-them-in-django)
- [3. Response Headers](#3-response-headers)
- [4. Triggering Client Events from the Server](#4-triggering-client-events-from-the-server)
- [5. Steering the Swap from the Server](#5-steering-the-swap-from-the-server)
- [6. Reacting to Lifecycle Events](#6-reacting-to-lifecycle-events)
- [7. Django Messages with HTMX](#7-django-messages-with-htmx)
- [8. Scripting Around HTMX](#8-scripting-around-htmx)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. Request Headers

Every HTMX request announces itself with headers, so the server can tell what is happening.

| Header                       | Value                                                                                                   |
| ---------------------------- | ------------------------------------------------------------------------------------------------------- |
| `HX-Request`                 | Always `"true"`                                                                                         |
| `HX-Request-Type`            | `"partial"` for a targeted swap, `"full"` for a body-level or `hx-select` request                       |
| `HX-Source`                  | The element that made the request, as `tag#id` (for example `button#save`)                              |
| `HX-Target`                  | The target element, as `tag#id` (for example `div#results`)                                             |
| `HX-Boosted`                 | Present when the request came from an `hx-boost` element ([Chapter 07 §2](07-production.md#2-boosting)) |
| `HX-Current-URL`             | The browser's current URL                                                                               |
| `HX-History-Restore-Request` | Present when the browser is restoring a page from history                                               |

[↑ Back to Contents](#contents)

---

## 2. Reading Them in Django

`django-htmx`'s middleware puts the common ones on `request.htmx`. Anything else is a normal header lookup:

```python
def get(self, request: HttpRequest) -> HttpResponse:
    if request.htmx:                                  # HX-Request is "true"
        ...
    request.htmx.boosted                              # HX-Boosted
    request.htmx.current_url                          # HX-Current-URL
    request.htmx.history_restore_request              # HX-History-Restore-Request

    request.headers.get("HX-Request-Type")            # "partial" or "full"
    request.headers.get("HX-Target")                  # "div#results"
    request.headers.get("HX-Source")                  # "button#save"
```

`request.htmx` is **falsy** on ordinary requests, so `if request.htmx:` is safe everywhere.

A common use is one view serving several widgets, deciding what to render from the target:

```python
class ClotheListView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        template = "wardrobe/clothe_list.html"
        if request.htmx and request.headers.get("HX-Target") == "div#results":
            template += "#results"
        return render(request, template, {"clothes": Clothe.objects.all()})
```

> [!WARNING]
> Headers come from the browser and can be forged. Use them to choose **what HTML to render**, never to decide **who is allowed** to do something. Authorisation belongs in Django ([Chapter 07 §5](07-production.md#5-authentication-and-permissions)).

[↑ Back to Contents](#contents)

---

## 3. Response Headers

A view can set these on its response. They **override** the attributes on the triggering element.

| Header           | Effect                                             | `django-htmx` helper         |
| ---------------- | -------------------------------------------------- | ---------------------------- |
| `HX-Trigger`     | Fire client-side events                            | `trigger_client_event()`     |
| `HX-Retarget`    | A CSS selector: swap into a different element      | `retarget()`                 |
| `HX-Reswap`      | A different swap style                             | `reswap()`                   |
| `HX-Reselect`    | A CSS selector: use only that part of the response | `reselect()`                 |
| `HX-Push-Url`    | Push a URL into history                            | `push_url()`                 |
| `HX-Replace-Url` | Replace the current URL                            | `replace_url()`              |
| `HX-Redirect`    | Navigate the browser to a URL (full load)          | `HttpResponseClientRedirect` |
| `HX-Location`    | Navigate without a full reload                     | `HttpResponseLocation`       |
| `HX-Refresh`     | Reload the current page                            | `HttpResponseClientRefresh`  |

The helpers live in `django_htmx.http`. You can always set a header by hand: `response["HX-Retarget"] = "#errors"`.

[↑ Back to Contents](#contents)

---

## 4. Triggering Client Events from the Server

`HX-Trigger` lets the server announce "something happened" without knowing which parts of the page care. Elements that care listen for the event.

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as Django
    B->>D: POST /wardrobe/new/
    D-->>B: 200 + HX-Trigger: clothe-saved
    B->>B: event "clothe-saved" bubbles to body
    B->>D: GET /wardrobe/summary/ (a listener refreshes itself)
```

**Send** the event from a view. A plain name works, and JSON carries values:

```python
import json


class ClotheCreateView(View):
    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, "wardrobe/partials/_clothe_form.html", {"form": form}, status=422)
        clothe = form.save()

        response = render(request, "wardrobe/partials/_clothe_created.html", {"form": ClotheForm(), "clothe": clothe})
        response["HX-Trigger"] = json.dumps({"clothe-saved": {"id": clothe.pk}})
        return response
```

**Listen** with `hx-trigger`. Add `from:body`, because the event bubbles up to the body:

```django-html
{# A summary that refreshes whenever any item is saved, anywhere on the page #}
<div id="summary"
     hx-get="{% url 'wardrobe:summary' %}"
     hx-trigger="load, clothe-saved from:body">
  Loading…
</div>
```

A plain JavaScript listener works too, and `event.detail` carries the values you sent:

```javascript
document.body.addEventListener("clothe-saved", (event) => {
  console.log("saved item", event.detail.id);
});
```

| Without events                                                               | With `HX-Trigger`                 |
| ---------------------------------------------------------------------------- | --------------------------------- |
| The save view must know and re-render the summary, the count and the sidebar | The save view announces one event |
| Every new widget means editing the view                                      | New widgets just listen           |

> [!TIP]
> `django-htmx` can build the header for you: `trigger_client_event(response, "clothe-saved", {"id": clothe.pk})`. It sets the same `HX-Trigger` header.

[↑ Back to Contents](#contents)

---

## 5. Steering the Swap from the Server

Sometimes only the view knows where a response belongs. A validation error might need a different spot than a success.

```python
from django_htmx.http import reselect, reswap, retarget


class ClotheQuickAddView(View):
    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST)
        if not form.is_valid():
            response = render(request, "wardrobe/partials/_form_errors.html", {"form": form}, status=422)
            retarget(response, "#form-errors")          # HX-Retarget
            reswap(response, "innerHTML")               # HX-Reswap
            return response
        ...
```

The trigger element can stay simple (`hx-target="#rows" hx-swap="beforeend"`), and the server **overrides** it only when needed.

`HX-Reselect` plays the same role as `hx-select`, so the server can return a full page and name the slice it wants:

```python
response = render(request, "wardrobe/clothe_list.html", context)
reselect(response, "#clothe-list")
```

URL control follows the same idea:

```python
from django_htmx.http import push_url, replace_url

push_url(response, f"{request.path}?tab={name}")        # adds a history entry
replace_url(response, request.path)                     # changes the URL without one
```

> [!NOTE]
> Use `hx-status` ([Chapter 04 §3](04-forms-and-validation.md#3-status-codes-and-hx-status)) when the **page** knows the rule ("422 goes to the errors box"). Use response headers when the **server** knows it ("this particular response goes elsewhere").

[↑ Back to Contents](#contents)

---

## 6. Reacting to Lifecycle Events

HTMX fires DOM events as it works. They are named **`htmx:<phase>:<action>`**, for example `htmx:after:init` or `htmx:response:error`. Listen on `document.body`:

```javascript
document.body.addEventListener("htmx:response:error", () => {
  showToast("Something went wrong. Please try again.");
});
```

`htmx:response:error` fires for `4xx` and `5xx` responses, which makes it the right place for a global "something failed" notice, especially when you set `hx-status:5xx="swap:none"` so that the error page is not swapped in ([Chapter 04 §3](04-forms-and-validation.md#3-status-codes-and-hx-status)).

| Event                 | Use it to                                               |
| --------------------- | ------------------------------------------------------- |
| `htmx:response:error` | Show a toast for failed requests                        |
| `htmx:after:init`     | Set up an element after HTMX processes it               |
| `htmx:config:request` | Adjust a request just before it is sent                 |
| `htmx:abort`          | _Send_ it to an element to cancel its in-flight request |

The full list is in the [events reference](https://four.htmx.org/reference/events).

**Third-party widgets** (date pickers, charts) must be set up on content that HTMX inserts later. `htmx.onLoad` runs a callback for every new piece of content:

```javascript
htmx.onLoad((content) => {
  content.querySelectorAll(".datepicker").forEach((el) => new Datepicker(el));
});
```

> [!TIP]
> Turn on `htmx.config.logAll = true` while developing and every event is printed to the console, which is the quickest way to learn their names ([Chapter 01 §6](01-getting-started.md#6-debugging-from-day-one)).

[↑ Back to Contents](#contents)

---

## 7. Django Messages with HTMX

The messages framework ([Django Chapter 05 §12](../b_django/05-forms-and-crud.md#12-messages-framework)) stores a message for the **next page**. An HTMX response has no next page, so render the messages into the fragment instead.

```django-html
{# wardrobe/templates/partials/_messages.html #}
{% for message in messages %}
  <p class="{{ message.tags }}">{{ message }}</p>
{% endfor %}
```

```django-html
{# base.html: shown on full page loads #}
<div id="messages">{% include "partials/_messages.html" %}</div>
```

```django-html
{# partials/_messages_oob.html: appended to any HTMX response #}
<hx-partial hx-target="#messages">
  {% include "partials/_messages.html" %}
</hx-partial>
```

```django-html
{# wardrobe/partials/_clothe_created.html #}
{% include "wardrobe/partials/_clothe_form.html" %}
<template hx type="partial" hx-target="#rows" hx-swap="beforeend">
  {% include "wardrobe/partials/_clothe_row.html" %}
</template>
{% include "partials/_messages_oob.html" %}
```

```python
from django.contrib import messages

clothe = form.save()
messages.success(request, "Item added to your wardrobe.")
return render(request, "wardrobe/partials/_clothe_created.html", {...})
```

> [!WARNING]
> Messages are removed **only when they are rendered**. If a view adds a message but its response does not include the messages partial, the message waits and appears on a later, unrelated page. Include `_messages_oob.html` in every HTMX response that calls `messages.*`.

[↑ Back to Contents](#contents)

---

## 8. Scripting Around HTMX

HTMX covers server round trips. For small bits of **client-only** behaviour you have a few tools, from lightest to heaviest:

| Tool              | Use for                            | Example                                                                |
| ----------------- | ---------------------------------- | ---------------------------------------------------------------------- |
| `hx-on:<event>`   | One-line handlers on an element    | `<button hx-on:click="this.closest('dialog').remove()">`               |
| The `htmx` object | Calling HTMX from your own code    | `htmx.ajax(…)`, `htmx.trigger(el, "name")`, `htmx.process(el)`         |
| Alpine.js         | Reactive state: toggles, dropdowns | Works beside HTMX; add the `hx-alpine-compat` extension                |
| `hx-live`         | HTMX's own DOM-oriented reactivity | Ships as an extension ([Chapter 07 §7](07-production.md#7-extensions)) |

> [!IMPORTANT]
> `hx-on:*`, `js:` prefixes and trigger filters rely on `eval()`. They do not work under a strict Content Security Policy unless you use the `hx-csp` extension ([Chapter 07 §6](07-production.md#6-security)).

If you insert HTML yourself (not through HTMX) call `htmx.process(element)` so its `hx-*` attributes become active.

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can name the request headers HTMX sends and read them in Django
- [ ] I know headers can be forged, so I use them for rendering, never for authorisation
- [ ] I can fire an event from a view with `HX-Trigger` and listen with `from:body`
- [ ] I can override the target, swap style and selection with `HX-Retarget`, `HX-Reswap` and `HX-Reselect`
- [ ] I can change the URL with `HX-Push-Url` and `HX-Replace-Url`
- [ ] I can listen for `htmx:response:error` and initialise widgets with `htmx.onLoad`
- [ ] I can show Django messages inside a fragment and avoid stale messages
- [ ] I know when to reach for `hx-on`, Alpine or `hx-live`

**Next →** [Chapter 07: Production](07-production.md)

🏠 [Home](README.md) · ◀ [Common Patterns](05-common-patterns.md) · [Production](07-production.md) ▶
