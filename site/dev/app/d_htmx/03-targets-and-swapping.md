<!-- ramani: site/dev/app/d_htmx/03-targets-and-swapping.md -->

🏠 [Home](README.md) · ◀ [Requests and Triggers](02-requests-and-triggers.md) · [Forms and Validation](04-forms-and-validation.md) ▶

# 🧲 HTMX: Targets and Swapping

> [!NOTE]
> **Chapter 03 · 🌱 Beginner → 🌿 Intermediate.** The _where_ and the _how_: which element receives the response, and how the new HTML is put there. Then, how Django renders the right fragment.

**🎯 What you'll learn**

- `hx-target` and the extended selectors (`closest`, `next`, `find`…)
- Every `hx-swap` style, including morphing, plus swap modifiers
- `hx-select` and `hx-select-oob` to pick a slice of the response
- Updating several places from one response: `hx-swap-oob` and `<hx-partial>`
- Serving one URL as a full page **and** a fragment with Django template partials
- Keeping state across swaps with `hx-preserve`

## Contents

- [1. How a Swap Works](#1-how-a-swap-works)
- [2. Choosing the Target](#2-choosing-the-target)
- [3. Swap Styles](#3-swap-styles)
- [4. Swap Modifiers](#4-swap-modifiers)
- [5. Selecting Part of the Response](#5-selecting-part-of-the-response)
- [6. Multi-Target Updates](#6-multi-target-updates)
  - [6.a Out-of-band swaps](#6a-out-of-band-swaps)
  - [6.b `<hx-partial>`](#6b-hx-partial)
  - [6.c Which one?](#6c-which-one)
- [7. One URL, Two Shapes](#7-one-url-two-shapes)
  - [7.a Separate partial files](#7a-separate-partial-files)
  - [7.b Native template partials](#7b-native-template-partials)
  - [7.c Choosing by request](#7c-choosing-by-request)
- [8. Keeping State: Morphing and `hx-preserve`](#8-keeping-state-morphing-and-hx-preserve)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. How a Swap Works

A response arrives. HTMX needs two answers before it can put it in the page:

```mermaid
flowchart LR
    R[📄 HTML response] --> T{Where?<br/>hx-target}
    T --> S{How?<br/>hx-swap}
    S --> D[🧩 Updated page]
```

| Question | Attribute   | Default                                  |
| -------- | ----------- | ---------------------------------------- |
| Where?   | `hx-target` | The element that made the request        |
| How?     | `hx-swap`   | `innerHTML`: put the response **inside** |

> [!NOTE]
> Every response is swapped **except `204 No Content` and `304 Not Modified`**. If your view has nothing to show, return `204` and the page stays exactly as it was.

[↑ Back to Contents](#contents)

---

## 2. Choosing the Target

`hx-target` takes a CSS selector, or an **extended selector** that is relative to the element:

| Selector              | Matches                              |
| --------------------- | ------------------------------------ |
| `#results`            | The element with that id (plain CSS) |
| `this`                | The element itself (the default)     |
| `closest <selector>`  | The nearest ancestor that matches    |
| `find <selector>`     | The first descendant that matches    |
| `next` / `previous`   | The next / previous sibling          |
| `next <selector>`     | The first match after this element   |
| `previous <selector>` | The first match before this element  |
| `body`                | The document body                    |

Relative selectors save you from inventing an `id` for every row:

```django-html
<ul id="clothe-list">
  {% for clothe in clothes %}
    <li>
      {{ clothe }}
      <button hx-get="{% url 'wardrobe:edit_form' pk=clothe.pk %}"
              hx-target="closest li"
              hx-swap="outerHTML">Edit</button>
    </li>
  {% endfor %}
</ul>
```

`closest li` finds _this_ row, whichever row the button is in. No ids, no loops of unique names.

### Inheriting a target

To share one target among many children, hoist it with `:inherited` ([Chapter 01 §5](01-getting-started.md#5-htmx-4-defaults-to-know)):

```html
<nav hx-target:inherited="#content">
  <a hx-get="/wardrobe/">Wardrobe</a>
  <a hx-get="/categories/">Categories</a>
</nav>
<main id="content"></main>
```

[↑ Back to Contents](#contents)

---

## 3. Swap Styles

```mermaid
flowchart TD
    subgraph Target[🎯 target element]
        direction TB
        BB[before] --- AB[prepend ↓ first child]
        AB --- C[existing children]
        C --- BE[append ↑ last child]
        BE --- AE[after]
    end
```

| `hx-swap`                   | Effect                                                                                                 |
| --------------------------- | ------------------------------------------------------------------------------------------------------ |
| `innerHTML` (default)       | Replace the target's **children** with the response                                                    |
| `outerHTML`                 | Replace the **target itself**                                                                          |
| `prepend` (`afterbegin`)    | Insert at the **start** inside the target                                                              |
| `append` (`beforeend`)      | Insert at the **end** inside the target                                                                |
| `before` (`beforebegin`)    | Insert **before** the target, as a sibling                                                             |
| `after` (`afterend`)        | Insert **after** the target, as a sibling                                                              |
| `delete`                    | Remove the target, whatever the response says                                                          |
| `none`                      | Swap nothing (headers and out-of-band swaps still run)                                                 |
| `textContent`               | Set the target's text; the response is **not** parsed as HTML                                          |
| `innerMorph` / `outerMorph` | Merge into the existing DOM, keeping focus and state ([§8](#8-keeping-state-morphing-and-hx-preserve)) |
| `outerSync`                 | Morph the target's attributes, then replace its children                                               |

Pick the style by asking _"what should the response replace?"_:

| You want to…                          | Use                                   |
| ------------------------------------- | ------------------------------------- |
| Refresh a panel's contents            | `innerHTML` (default)                 |
| Replace a row with its edited version | `outerHTML` on `closest tr`           |
| Add a new row to a table              | `beforeend` / `append` on the `tbody` |
| Remove a row                          | `delete` on `closest tr`              |
| Show a number or plain text safely    | `textContent`                         |

```html
<!-- Add: new rows go to the end of the table body -->
<form hx-post="/wardrobe/new/" hx-target="#rows" hx-swap="append">…</form>

<!-- Delete: remove the row, whatever the response is -->
<button hx-delete="/wardrobe/7/delete/" hx-target="closest tr" hx-swap="delete">
  Delete
</button>
```

> [!WARNING]
> `hx-swap="delete"` still needs a response that **swaps**. A `204` is never swapped, so nothing would be deleted. Return `HttpResponse("")` with status 200 for a delete button.

[↑ Back to Contents](#contents)

---

## 4. Swap Modifiers

Add options after the style, separated by spaces:

```html
<div hx-get="/wardrobe/fragment/" hx-swap="innerHTML swap:100ms settle:200ms">
  …
</div>
```

| Modifier                  | Effect                                                       |
| ------------------------- | ------------------------------------------------------------ |
| `swap:<time>`             | Delay the swap                                               |
| `settle:<time>`           | Delay the settle phase that follows it (default `1ms`)       |
| `transition:true`         | Use the browser's View Transitions for this swap             |
| `scroll:top` / `bottom`   | Scroll the **target** to its top or bottom                   |
| `show:top` / `bottom`     | Scroll so the top or bottom of the target is visible         |
| `showTarget:<selector>`   | Apply `show` to a different element                          |
| `scrollTarget:<selector>` | Apply `scroll` to a different element                        |
| `ignoreTitle:true`        | Ignore a `<title>` in the response                           |
| `strip:true`              | Drop the response's outer element and keep only its children |
| `focusScroll:true`        | Scroll the focused element into view                         |
| `swapEmpty:true`          | Swap even when the response body is empty                    |

```html
<!-- New chat messages appear at the bottom and the log scrolls to show them -->
<form hx-post="/messages/new/" hx-target="#log" hx-swap="append scroll:bottom">
  …
</form>
```

HTMX adds classes while swapping: `htmx-added`, `htmx-swapping` and `htmx-settling`. Use them in CSS to animate content in and out:

```css
.htmx-added {
  opacity: 0;
}
li {
  transition: opacity 200ms ease-in;
}
```

> [!TIP]
> View Transitions are off by default. Turn them on for everything with `<meta name="htmx-config" content='{"transitions": true}'>`, or per element with `transition:true`. The browser's default is a 250 ms cross-fade, so you will usually style your own.

[↑ Back to Contents](#contents)

---

## 5. Selecting Part of the Response

Sometimes the server returns more than you want. `hx-select` takes a CSS selector and swaps in **only that part**:

```html
<button hx-get="/wardrobe/7/" hx-target="#panel" hx-select="#clothe-detail">
  Show details
</button>
```

The server can return a whole page, and only `#clothe-detail` is used. That makes `hx-select` handy for pages that Django already renders in full ([§7](#7-one-url-two-shapes)).

`hx-select-oob` picks extra elements and swaps each over the element with the **same `id`** already on the page:

```html
<button
  hx-get="/wardrobe/"
  hx-target="#main"
  hx-select="#main-content"
  hx-select-oob="#alert,#sidebar"
>
  Refresh
</button>
```

The server can also decide: the `HX-Reselect` response header overrides the `hx-select` on the triggering element ([Chapter 06 §5](06-headers-and-events.md#5-steering-the-swap-from-the-server)).

[↑ Back to Contents](#contents)

---

## 6. Multi-Target Updates

One action often changes several places: add an item and update the counter, show a message and reset a form. HTMX has two tools for this.

### 6.a Out-of-band swaps

Mark an element in the response with `hx-swap-oob`. HTMX finds the element with the **same `id`** in the page and swaps it:

```django-html
{# response to "add clothe" #}
<li id="clothe-{{ clothe.pk }}">{{ clothe }}</li>             {# the main swap #}

<span id="total" hx-swap-oob="true">{{ total }} items</span>   {# swaps #total elsewhere #}
```

Give `hx-swap-oob` a swap style to append instead of replace:

```html
<div id="notifications" hx-swap-oob="beforeend"><p>Saved!</p></div>
```

> [!NOTE]
> A response that contains **only** OOB elements leaves the main target untouched. Add `swapEmpty:true` to the triggering element's `hx-swap` if you want the main target cleared anyway.

### 6.b `<hx-partial>`

HTMX 4 adds a clearer tool. A `<hx-partial>` carries its **own target and swap style**, so it is not tied to an `id` match:

```django-html
{# response to "add clothe" #}
<hx-partial hx-target="#clothe-list" hx-swap="beforeend">
  <li>{{ clothe }}</li>
</hx-partial>

<hx-partial hx-target="#total">
  <span>{{ total }} items</span>
</hx-partial>
```

| Attribute   | Meaning                                               |
| ----------- | ----------------------------------------------------- |
| `hx-target` | CSS selector of where the content goes                |
| `id`        | Shorthand: `<hx-partial id="total">` targets `#total` |
| `hx-swap`   | Optional swap style, `innerHTML` if omitted           |

A response made **only** of partials leaves the main target alone. A response can mix a main swap, partials and OOB elements. The main swap runs first, then the rest, in document order.

> [!TIP]
> Use the equivalent `<template hx type="partial" hx-target="#total">…</template>` form when the content is a table row or cell (a browser drops a stray `<tr>` inside an ordinary element), or when your template engine strips unknown tags. Django's template language leaves `<hx-partial>` alone.

### 6.c Which one?

|            | `hx-swap-oob`                    | `<hx-partial>`                            |
| ---------- | -------------------------------- | ----------------------------------------- |
| Targets by | Matching `id` on the page        | Any CSS selector                          |
| Content    | One element replaces one element | Anything, even several top-level elements |
| Swap style | `true` or a style                | Any `hx-swap` value                       |
| Best for   | Simple "refresh this widget"     | Anything that needs explicit control      |

[↑ Back to Contents](#contents)

---

## 7. One URL, Two Shapes

A good page URL works in two ways: a **direct visit** needs the full page, and an **HTMX request** needs only the fragment. Never build two URLs for the same content.

```mermaid
flowchart TD
    R([Request to /wardrobe/]) --> Q{request.htmx?}
    Q -->|no: browser visit| F[Full page<br/>base.html + list]
    Q -->|yes: HTMX| P[Fragment only<br/>the list]
```

### 7.a Separate partial files

Split the page into a full template and a partial that it includes ([Django Chapter 04 §15.a](../b_django/04-urls-views-and-templates.md#15a-include)):

```django-html
{# wardrobe/clothe_list.html #}
{% extends "base.html" %}
{% block content %}
  <h1>My Wardrobe</h1>
  <div id="clothe-list">
    {% include "wardrobe/partials/_clothe_list.html" %}
  </div>
{% endblock %}
```

### 7.b Native template partials

Django's native partials keep both shapes in **one file** ([Django Chapter 04 §15.b](../b_django/04-urls-views-and-templates.md#15b-native-partials)):

```django-html
{# wardrobe/clothe_list.html #}
{% extends "base.html" %}

{% block content %}
  <h1>My Wardrobe</h1>
  <div id="clothe-list">
    {% partialdef clothe-rows inline %}
      <ul>
        {% for clothe in clothes %}
          <li>{{ clothe.get_type_display }} — {{ clothe.category }}</li>
        {% empty %}
          <li>No items yet.</li>
        {% endfor %}
      </ul>
    {% endpartialdef %}
  </div>
{% endblock %}
```

`inline` renders the partial in place on a full-page render, and `clothe_list.html#clothe-rows` renders **just** the partial.

### 7.c Choosing by request

`request.htmx` comes from the `django-htmx` middleware ([Chapter 01 §2.a](01-getting-started.md#2a-install-django-htmx)):

```python
class ClotheListView(View):
    template_name = "wardrobe/clothe_list.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        clothes = Clothe.objects.select_related("category").order_by("type")
        template = self.template_name
        if request.htmx:
            template += "#clothe-rows"               # fragment only
        return render(request, template, {"clothes": clothes})
```

> [!IMPORTANT]
> The same URL now returns **different HTML depending on a header**. Tell caches about it with `Vary: HX-Request` ([Chapter 07 §4](07-production.md#4-caching)), and remember browser **history restores** need the full page ([Chapter 07 §3](07-production.md#3-history)).

### A mixin to avoid repeating it

```python
class PartialTemplateMixin:
    template_name: str
    partial_name: str

    def render_page(self, request: HttpRequest, context: dict) -> HttpResponse:
        template = self.template_name
        if request.htmx:
            template += f"#{self.partial_name}"
        return render(request, template, context)
```

```python
class ClotheListView(PartialTemplateMixin, View):
    template_name = "wardrobe/clothe_list.html"
    partial_name = "clothe-rows"

    def get(self, request: HttpRequest) -> HttpResponse:
        return self.render_page(request, {"clothes": Clothe.objects.order_by("type")})
```

> [!TIP]
> Prefer **`hx-select`** when you only need one slice of a page that already exists in full. Prefer **partials** when the fragment is cheaper to render than the page, such as skipping the navbar queries.

[↑ Back to Contents](#contents)

---

## 8. Keeping State: Morphing and `hx-preserve`

A normal swap **replaces** DOM nodes, so a focused input loses focus, a playing video restarts and a half-typed value disappears. Two tools prevent that.

**Morphing** merges the new HTML into the existing nodes instead of replacing them:

```html
<div
  id="live-panel"
  hx-get="/wardrobe/panel/"
  hx-trigger="every 10s"
  hx-swap="innerMorph"
>
  …
</div>
```

| Style        | Merges                             |
| ------------ | ---------------------------------- |
| `innerMorph` | The target's children              |
| `outerMorph` | The target itself and its children |

Morphing matches elements by `id`, so give repeated items stable ids (`id="clothe-{{ clothe.pk }}"`).

Fine-tune it with attributes:

| Attribute                | Effect                                            |
| ------------------------ | ------------------------------------------------- |
| `hx-morph-skip`          | This element is left completely untouched         |
| `hx-morph-skip-children` | Its attributes update, its children are preserved |

**`hx-preserve`** keeps one element exactly as it is while an ancestor is replaced. Match it by `id`:

```html
<div id="results">
  <video id="player" hx-preserve></video>
</div>
```

The response must contain an element with the same `id`; HTMX keeps the live one.

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can target an element with an id, `this`, `closest`, `next` and `find`
- [ ] I can pick the right `hx-swap` style for add, replace, refresh and delete
- [ ] I know why a delete button must return `200`, not `204`
- [ ] I can use `scroll`, `show` and `transition` modifiers
- [ ] I can extract part of a response with `hx-select`
- [ ] I can update several places with `hx-swap-oob` and with `<hx-partial>`
- [ ] I can serve a full page and a fragment from one URL with `request.htmx` and `{% partialdef %}`
- [ ] I can keep focus and state with morph swaps and `hx-preserve`

**Next →** [Chapter 04: Forms and Validation](04-forms-and-validation.md)

🏠 [Home](README.md) · ◀ [Requests and Triggers](02-requests-and-triggers.md) · [Forms and Validation](04-forms-and-validation.md) ▶
