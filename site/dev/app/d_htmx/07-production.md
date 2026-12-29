<!-- ramani: site/dev/app/d_htmx/07-production.md -->

🏠 [Home](README.md) · ◀ [Headers and Events](06-headers-and-events.md)

# 🚀 HTMX: Production

> [!NOTE]
> **Chapter 07 · 🌳 Advanced.** Everything that separates a working demo from a site you can ship: navigation, history, caching, auth, security, extensions, tests and a launch checklist.

**🎯 What you'll learn**

- Pin and self-host HTMX safely
- Boost whole-site navigation, and the one rule that keeps boosted pages working
- Browser history, back-button behaviour and shareable URLs
- Caching fragments correctly with `Vary`
- Authentication and permissions for HTMX endpoints
- Security: escaping, CSP and what HTMX adds to your attack surface
- Extensions, including streaming with Server-Sent Events
- Testing HTMX views, accessibility, and a final checklist

## Contents

- [1. Pinning and Self-Hosting](#1-pinning-and-self-hosting)
- [2. Boosting](#2-boosting)
- [3. History](#3-history)
- [4. Caching](#4-caching)
- [5. Authentication and Permissions](#5-authentication-and-permissions)
- [6. Security](#6-security)
- [7. Extensions](#7-extensions)
  - [7.a Loading an extension](#7a-loading-an-extension)
  - [7.b What ships with HTMX](#7b-what-ships-with-htmx)
  - [7.c Streaming with Server-Sent Events](#7c-streaming-with-server-sent-events)
- [8. Testing](#8-testing)
- [9. Accessibility and Experience](#9-accessibility-and-experience)
- [10. Launch Checklist](#10-launch-checklist)
- [11. Checkpoint ✅](#11-checkpoint-)

---

## 1. Pinning and Self-Hosting

A script from a CDN runs with full power on your pages, so treat it like any dependency.

1. **Pin** an exact version (`4.0.2`), never a floating tag.
2. **Self-host** in production: the HTMX docs recommend it. Download the file and serve it from Django's static files.
3. If you do use a CDN, keep the **`integrity`** attribute so the browser rejects a modified file ([Chapter 01 §2.b](01-getting-started.md#2b-load-htmx-4)).

```bash
curl -L -o wardrobe/static/js/htmx.min.js https://cdn.jsdelivr.net/npm/htmx.org@4.0.2/dist/htmx.min.js
```

```django-html
{% load static %}
<script src="{% static 'js/htmx.min.js' %}"></script>
```

HTMX also ships a bundle called `htmax.js` that includes most of the useful extensions in a single file, if you would rather not load them one by one.

> [!TIP]
> Upgrading is deliberate: change the pinned version in one place, run your tests, and read the release notes. Never let a build pull "latest".

[↑ Back to Contents](#contents)

---

## 2. Boosting

`hx-boost` upgrades ordinary links and forms to `fetch()` requests that swap the page **body**, so navigation feels instant without you changing a single view.

```django-html
<body hx-boost:inherited="true"
      hx-headers:inherited='{"X-CSRFToken": "{{ csrf_token }}"}'>
  <nav>
    <a href="{% url 'wardrobe:list' %}">Wardrobe</a>
    <a href="{% url 'categories:list' %}">Categories</a>
  </nav>
  <main>{% block content %}{% endblock %}</main>
</body>
```

Every link and form inside `<body>` is now boosted. Opt one out with `hx-boost="false"`, for example a file download or an external link.

| Good to know                      | Detail                                                                                              |
| --------------------------------- | --------------------------------------------------------------------------------------------------- |
| Graceful fallback                 | Without JavaScript, links and forms work normally                                                   |
| Server returns **full pages**     | HTMX takes the body out of the response                                                             |
| Django `redirect()` works         | A boosted form `POST` can end in `redirect()`, exactly as before                                    |
| JavaScript state is **not** reset | Scripts are not re-run per navigation. Avoid top-level `let` and `const` that redefine on each page |
| `<head>` is not updated           | Use the `hx-head` extension to merge new `<link>` and `<script>` tags if pages differ               |

### The rule that keeps boosting working

A boosted request carries `HX-Request: true`, so `request.htmx` is truthy. If a view returns a **fragment** whenever `request.htmx` is true ([Chapter 03 §7](03-targets-and-swapping.md#7-one-url-two-shapes)), a boosted navigation would receive a fragment and wreck the page.

HTMX tells you the difference: `HX-Request-Type` is `"partial"` for targeted swaps and `"full"` for body-level requests such as boosted navigation. Put the rule in **one helper**:

```python
# wardrobe/htmx_utils.py
from django.http import HttpRequest


def wants_fragment(request: HttpRequest) -> bool:
    """True only when HTMX wants a piece of a page, not a whole one."""
    return bool(request.htmx) and request.headers.get("HX-Request-Type") == "partial"
```

```python
from .htmx_utils import wants_fragment

template = "wardrobe/clothe_list.html"
if wants_fragment(request):
    template += "#results"
```

Use `wants_fragment()` instead of `request.htmx` for every "one URL, two shapes" view once you turn boosting on.

[↑ Back to Contents](#contents)

---

## 3. History

`hx-push-url="true"` puts the request's URL in the address bar and the history stack. `hx-replace-url="true"` changes the URL without adding an entry. The server can do the same with `HX-Push-Url` and `HX-Replace-Url` ([Chapter 06 §5](06-headers-and-events.md#5-steering-the-swap-from-the-server)).

```html
<a hx-get="/wardrobe/?type=tops" hx-target="#results" hx-push-url="true"
  >Tops</a
>
```

**On back or forward, HTMX asks the server for the full page** and swaps it in. It does not keep copies of your page in the browser.

> [!IMPORTANT]
> Every URL you push **must return a full page** when requested. People will paste it into a new tab, and the back button will request it again.

| Option                | What it does                                                                             |
| --------------------- | ---------------------------------------------------------------------------------------- |
| `hx-history-elt`      | Restore only inside this element instead of the whole body                               |
| `htmx.config.history` | `true` (default), `"reload"` for a full browser reload, or `false` to switch history off |
| `hx-history-cache`    | An extension that restores pages from local storage instead of the server                |

```django-html
<main hx-history-elt>
  {% block content %}{% endblock %}
</main>
```

Django can recognise a history restore, which sends `HX-History-Restore-Request`:

```python
request.htmx.history_restore_request       # True when the browser is restoring a page
```

Return the **full page** in that case. `wants_fragment()` already does ([§2](#2-boosting)), because a restore is a body-level request.

[↑ Back to Contents](#contents)

---

## 4. Caching

A fragment and its full page share one URL, so a cache could store one and serve it for the other. Tell caches that the response **varies** by the HTMX headers:

```python
from django.utils.decorators import method_decorator
from django.views.decorators.vary import vary_on_headers


@method_decorator(vary_on_headers("HX-Request", "HX-Request-Type"), name="dispatch")
class ClotheListView(View):
    ...
```

This adds `Vary: HX-Request, HX-Request-Type`, so browsers and proxies key the cache by URL **and** those headers ([Django Chapter 08 §4](../b_django/08-caching-email-and-tasks.md#4-caching-views)).

| Rule                                             | Why                                                                                            |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| Always add `Vary` to views with two shapes       | Otherwise users get a bare fragment as a page, or a page inside a panel                        |
| Never cache a page containing `{{ csrf_token }}` | The token is personal ([Chapter 01 §2.c](01-getting-started.md#2c-the-base-template-and-csrf)) |
| Mark personal fragments `private`                | `@cache_control(private=True)` keeps them out of shared caches                                 |
| Prefer `Last-Modified` or ETags for cheap reuse  | The browser revalidates automatically on repeat requests                                       |

For **polling** (`hx-trigger="every 5s"`), the `hx-ptag` extension lets the server skip the response when nothing has changed ([§7.b](#7b-what-ships-with-htmx)).

[↑ Back to Contents](#contents)

---

## 5. Authentication and Permissions

Every HTMX endpoint is just a URL. Anyone can call it directly with a browser, a script or `curl`, so **protect each one**, including fragments and delete endpoints, exactly as you would a full page ([Django Chapter 05 §14](../b_django/05-forms-and-crud.md#14-protecting-views)).

```python
class ClotheDeleteView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "wardrobe.delete_clothe"
    raise_exception = True
```

### The expired-session trap

When a session expires, Django's `LoginRequiredMixin` answers with a `302` to the login page. The browser follows it silently and HTMX swaps the **entire login page into your target**.

Return an HTMX redirect instead:

```python
# wardrobe/mixins.py
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import redirect_to_login
from django_htmx.http import HttpResponseClientRedirect


class HtmxLoginRequiredMixin(LoginRequiredMixin):
    def handle_no_permission(self):
        if self.request.htmx and not self.request.user.is_authenticated:
            next_url = self.request.htmx.current_url_abs_path or "/"
            login = redirect_to_login(next_url)                 # builds the login URL with ?next=
            return HttpResponseClientRedirect(login.url)        # HX-Redirect: a real navigation
        return super().handle_no_permission()
```

Use it in place of `LoginRequiredMixin` everywhere. A logged-out user clicking any HTMX control is sent to the login page and returned afterwards.

### Forbidden and missing

A `403` or `404` fragment is swapped like any other response. Decide what the user should see:

```html
<!-- Show a small notice instead of the error page when an action is not allowed -->
<button
  hx-delete="/wardrobe/7/delete/"
  hx-target="closest tr"
  hx-swap="delete"
  hx-status:403="target:#notice"
>
  Delete
</button>
```

### Ownership

Filter by owner so other users' ids are simply "not found":

```python
clothe = get_object_or_404(Clothe, pk=pk, owner=request.user)     # when the model has an owner
```

[↑ Back to Contents](#contents)

---

## 6. Security

HTMX lets HTML describe behaviour. That is its strength, and it means **injected HTML can inject behaviour**.

| Rule                                  | How                                                                                                                                                           |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Escape all user content**           | Django's autoescape does this. Never use `\|safe` or `mark_safe` on user input ([Django Chapter 04 §9](../b_django/04-urls-views-and-templates.md#9-context)) |
| **Fence off raw HTML you must show**  | Wrap it in `hx-ignore`; HTMX then ignores every `hx-*` attribute inside                                                                                       |
| **Send CSRF on every unsafe request** | `hx-headers:inherited` on `<body>` ([Chapter 01 §2.c](01-getting-started.md#2c-the-base-template-and-csrf))                                                   |
| **Authorise on the server**           | Hidden fields, `hx-vals` and headers are all user-editable                                                                                                    |
| **Allow-list values from URLs**       | `if field not in ClotheForm.base_fields: raise Http404`                                                                                                       |
| **Pin and self-host the script**      | [§1](#1-pinning-and-self-hosting)                                                                                                                             |

```django-html
{# User-written HTML (for example a rich-text bio) must never activate hx-* attributes #}
<div hx-ignore>
  {{ profile.bio_html|safe }}
</div>
```

If an attacker can inject `<button hx-post="/delete-everything/">`, `hx-ignore` stops it from doing anything. Cleaning the HTML (removing `hx-*` and `data-hx-*` attributes and `<script>` tags) is still the first defence.

### Same origin by default

HTMX only sends requests to **your own origin**: `htmx.config.mode` defaults to `"same-origin"`, and `hx-config` cannot widen it, so injected markup cannot point a request at another site. Only change it if you genuinely need cross-origin calls, and then lock down reachable hosts with a CSP `connect-src` directive.

### Content Security Policy

Set the policy as an **HTTP header** (Django's `django-csp` package does this), not a `<meta>` tag. Be aware that some HTMX features use `eval()`:

| Feature using `eval()`                      | Alternative                                     |
| ------------------------------------------- | ----------------------------------------------- |
| Trigger filters (`click[shiftKey]`)         | Move the condition to the server or to a script |
| `hx-on:*` attributes                        | A regular event listener in a script file       |
| Values starting with `js:` or `javascript:` | A fixed JSON value, or computed server-side     |

If you avoid those, you do not need `unsafe-eval`. If you need them under a strict CSP, the **`hx-csp` extension** gates HTMX behind a per-request nonce and removes the need for `unsafe-eval`.

[↑ Back to Contents](#contents)

---

## 7. Extensions

### 7.a Loading an extension

Extensions are separate scripts. Include them **after** the core file:

```html
<script src="{% static 'js/htmx.min.js' %}"></script>
<script src="{% static 'js/ext/hx-sse.js' %}"></script>
```

Download each from the same release as the core file (`dist/ext/…`) so versions match, and self-host them the same way ([§1](#1-pinning-and-self-hosting)).

### 7.b What ships with HTMX

| Extension                 | Adds                                                |
| ------------------------- | --------------------------------------------------- |
| `hx-sse`                  | Streaming updates with Server-Sent Events           |
| `hx-ws`                   | WebSockets, for two-way messages                    |
| `hx-multipart`            | Streaming with `multipart/mixed` responses          |
| `hx-preload`              | Preload a link on hover, so the click feels instant |
| `hx-head`                 | Merge `<head>` tags during boosted navigation       |
| `hx-pending`              | Show custom content while a request is running      |
| `hx-prompt`               | Ask for input before sending a request              |
| `hx-browser-indicator`    | Show the browser tab's loading spinner              |
| `hx-ptag`                 | Skip unchanged polls                                |
| `hx-download`             | Download files from a response                      |
| `hx-targets`, `hx-upsert` | Extra swap abilities                                |
| `hx-live`                 | HTMX's own reactive scripting                       |
| `hx-alpine-compat`        | Run beside Alpine.js without conflicts              |
| `hx-history-cache`        | Restore history from local storage                  |
| `hx-csp`                  | Strict Content Security Policy support              |

### 7.c Streaming with Server-Sent Events

Use SSE when the server should **push** several updates from one request, such as progress messages or live output.

```django-html
<button hx-post="{% url 'wardrobe:generate' %}"
        hx-target="next output"
        hx-swap="append">
  Start laundry report
</button>
<output></output>
```

With the `hx-sse` extension loaded, each event the server sends is appended to the `<output>` as it arrives:

```python
import asyncio

from django.http import HttpRequest, StreamingHttpResponse
from django.views import View


class GenerateReportView(View):
    async def post(self, request: HttpRequest) -> StreamingHttpResponse:
        async def events():
            for step in ("Sorting…", "Washing…", "Drying…", "Done."):
                yield f"data: <p>{step}</p>\n\n"          # each event ends with a blank line
                await asyncio.sleep(1)

        response = StreamingHttpResponse(events(), content_type="text/event-stream")
        response["Cache-Control"] = "no-cache"
        return response
```

> [!WARNING]
> A stream holds a connection open for its whole life. Serve streaming views with **ASGI** (for example `uvicorn config.asgi:application`) so they do not tie up a worker, and escape any user data you put into an event.

Check the [`hx-sse` reference](https://four.htmx.org/extensions/hx-sse) for named events and connection options. HTMX recommends SSE as the default streaming choice, WebSockets only when the browser must send messages too.

[↑ Back to Contents](#contents)

---

## 8. Testing

Django's test client can send the HTMX headers, so you test fragments and full pages the way a browser would ([Django Chapter 08 §19](../b_django/08-caching-email-and-tasks.md#19-testing-email)).

```python
# wardrobe/tests/test_htmx.py
import json

from django.test import TestCase
from django.urls import reverse

from wardrobe.models import Category, Clothe

HTMX = {"HX-Request": "true", "HX-Request-Type": "partial"}


class ClotheViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Shirts")
        cls.clothe = Clothe.objects.create(type="upper_topwear", description="Blue", category=cls.category)

    def test_direct_visit_returns_full_page(self):
        response = self.client.get(reverse("wardrobe:list"))
        self.assertContains(response, "<html")

    def test_htmx_request_returns_fragment_only(self):
        response = self.client.get(reverse("wardrobe:list"), headers=HTMX)
        self.assertNotContains(response, "<html")

    def test_invalid_form_returns_422(self):
        response = self.client.post(reverse("wardrobe:create"), {}, headers=HTMX)
        self.assertEqual(response.status_code, 422)

    def test_delete_returns_200_not_204(self):
        response = self.client.delete(reverse("wardrobe:delete", kwargs={"pk": self.clothe.pk}), headers=HTMX)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Clothe.objects.filter(pk=self.clothe.pk).exists())

    def test_save_fires_event(self):
        data = {"type": "upper_topwear", "description": "Red", "category": self.category.pk}
        response = self.client.post(reverse("wardrobe:create"), data, headers=HTMX)
        self.assertIn("clothe-saved", json.loads(response["HX-Trigger"]))
```

| Test                                           | Catches                                               |
| ---------------------------------------------- | ----------------------------------------------------- |
| Full page **and** fragment from the same URL   | A view that forgot a shape                            |
| Status codes (`422`, `200` for delete)         | A wrong status that silently breaks the swap          |
| Response headers (`HX-Trigger`, `HX-Redirect`) | Server-driven behaviour regressions                   |
| Anonymous request gets `HX-Redirect`           | An expired session swapping a login page into a panel |

Browser behaviour (the swap itself) is best covered by one or two end-to-end tests with a tool like Playwright.

[↑ Back to Contents](#contents)

---

## 9. Accessibility and Experience

HTMX pages are ordinary HTML pages, so ordinary accessibility rules apply:

- Use **semantic elements**: `<button>` for actions, `<a href>` for navigation, real `<label>`s for fields. A clickable `<div>` is invisible to keyboards.
- Make updates **announced**. Mark regions that change on their own with `aria-live`:

  ```django-html
  <div id="messages" aria-live="polite">{% include "partials/_messages.html" %}</div>
  ```

- Keep **focus** sensible after a swap. Morph swaps ([Chapter 03 §8](03-targets-and-swapping.md#8-keeping-state-morphing-and-hx-preserve)) preserve it, and `focusScroll:true` scrolls to it.
- Show **progress** (`htmx-indicator`) and **disable** buttons while busy ([Chapter 02 §5](02-requests-and-triggers.md#5-feedback-while-waiting)).
- Prefer **progressive enhancement**: give links an `href` and forms an `action`, with `hx-*` layered on top.
- Keep animations short, under about 100 ms, and optional.

> [!TIP]
> Keep your web server's request timeout longer than HTMX's (`60s` by default), or set HTMX's shorter, so users see a clean failure instead of a hung page ([Chapter 02 §7](02-requests-and-triggers.md#7-timeouts)).

[↑ Back to Contents](#contents)

---

## 10. Launch Checklist

| Area          | Check                                                                                 |
| ------------- | ------------------------------------------------------------------------------------- |
| Script        | Pinned, self-hosted (or SRI), extensions match the core version                       |
| CSRF          | `hx-headers:inherited` on `<body>`; no personal token in any shared cache             |
| Views         | One URL, two shapes via `wants_fragment()`; `Vary` set                                |
| Forms         | Invalid → `422` with the same partial; success returns a fragment or an HTMX redirect |
| Redirects     | No bare `redirect()` after an HTMX `POST` (except boosted forms)                      |
| Auth          | Every endpoint protected; `HtmxLoginRequiredMixin` for expired sessions               |
| Errors        | `hx-status:5xx` or a global `htmx:response:error` handler; custom `500.html` is sane  |
| History       | Every pushed URL returns a full page                                                  |
| Security      | No `\|safe` on user input; `hx-ignore` around raw HTML; CSP header set                |
| Streaming     | Served by ASGI; escaped output                                                        |
| Tests         | Full page, fragment, status codes, headers and anonymous access are covered           |
| Accessibility | Semantic elements, `aria-live` on changing regions, visible focus                     |

### Common mistakes

| Mistake                                   | Fix                                                         |
| ----------------------------------------- | ----------------------------------------------------------- |
| Fragment returned to a boosted navigation | Branch on `wants_fragment()`, not `request.htmx`            |
| Login page appears inside a panel         | `HtmxLoginRequiredMixin`                                    |
| Delete button does nothing                | Return `200`, not `204`, with `hx-swap="delete"`            |
| Back button shows a fragment              | The URL must return a full page; set `Vary`                 |
| Children ignore a parent's `hx-target`    | Add `:inherited` to the parent attribute                    |
| New widgets stay dead after a swap        | Initialise them in `htmx.onLoad`                            |
| Message shows up on the wrong page        | Render the messages partial in every response that adds one |

[↑ Back to Contents](#contents)

---

## 11. Checkpoint ✅

- [ ] I pin, self-host and verify the HTMX script
- [ ] I can boost navigation and I know why `wants_fragment()` replaces `request.htmx`
- [ ] I can push URLs and I make sure each one returns a full page
- [ ] I can add `Vary` so fragments and pages never get mixed in a cache
- [ ] I protect every endpoint and handle expired sessions with `HX-Redirect`
- [ ] I escape user content, use `hx-ignore` for raw HTML and know what needs `eval()`
- [ ] I can load an extension and stream updates with SSE
- [ ] I can test full pages, fragments, status codes and headers
- [ ] I can run through the launch checklist

**🎓 You've finished the course. Go build something.**

[⬅️ Back to Home](README.md)

🏠 [Home](README.md) · ◀ [Headers and Events](06-headers-and-events.md)
