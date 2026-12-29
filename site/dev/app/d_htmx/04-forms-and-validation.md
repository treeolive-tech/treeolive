<!-- ramani: site/dev/app/d_htmx/04-forms-and-validation.md -->

🏠 [Home](README.md) · ◀ [Targets and Swapping](03-targets-and-swapping.md) · [Common Patterns](05-common-patterns.md) ▶

# 📝 HTMX: Forms and Validation

> [!NOTE]
> **Chapter 04 · 🌿 Intermediate.** Your Django forms, models and validation stay exactly where they are. HTMX only changes how the result reaches the page.

**🎯 What you'll learn**

- Submit a `ModelForm` without a page reload, and redisplay it with errors
- Use status codes (`422`) and `hx-status` so errors and successes land in the right place
- What to return after a successful save: a row, several partials, or a redirect
- Browser validation, `hx-validate`, and validating one field as the user types
- Full Create / Read / Update / Delete on a table
- File uploads, and the Django traps that bite HTMX forms

## Contents

- [1. The Form Cycle](#1-the-form-cycle)
- [2. Submitting a `ModelForm`](#2-submitting-a-modelform)
  - [2.a The form fragment](#2a-the-form-fragment)
  - [2.b The view](#2b-the-view)
- [3. Status Codes and `hx-status`](#3-status-codes-and-hx-status)
- [4. After a Successful Save](#4-after-a-successful-save)
  - [4.a Return a row and a fresh form](#4a-return-a-row-and-a-fresh-form)
  - [4.b Redirect the browser](#4b-redirect-the-browser)
- [5. Validation Layers](#5-validation-layers)
  - [5.a Browser validation](#5a-browser-validation)
  - [5.b Validating one field live](#5b-validating-one-field-live)
- [6. Full CRUD on a Table](#6-full-crud-on-a-table)
  - [6.a Routes](#6a-routes)
  - [6.b Page and row templates](#6b-page-and-row-templates)
  - [6.c Create, read, update, delete views](#6c-create-read-update-delete-views)
- [7. File Uploads](#7-file-uploads)
- [8. Django Traps](#8-django-traps)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. The Form Cycle

It is the cycle from [Django Chapter 05](../b_django/05-forms-and-crud.md), with one change: the response is a fragment, not a page.

```mermaid
flowchart TD
    S[Submit: hx-post] --> V{form.is_valid}
    V -->|invalid| E[Re-render the form with errors<br/>status 422]
    V -->|valid| OK[Save, then return what changed<br/>status 200]
    E --> SW1[HTMX swaps the form in place]
    OK --> SW2[HTMX swaps a row, a list or redirects]
```

> [!IMPORTANT]
> Validation still lives in Django: field validators, `clean()`, `clean_<field>()` and model constraints ([Django Chapter 05 §6](../b_django/05-forms-and-crud.md#6-validation)). Never rewrite those rules in JavaScript.

[↑ Back to Contents](#contents)

---

## 2. Submitting a `ModelForm`

### 2.a The form fragment

The form is a **partial**, so the same file renders the first time and every time it is redisplayed with errors:

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_form.html #}
<form id="clothe-form"
      hx-post="{% url 'wardrobe:create' %}"
      hx-target="this"
      hx-swap="outerHTML"
      hx-disable="find button">
  {{ form.as_div }}
  <button type="submit">Add item</button>
</form>
```

- `hx-target="this"` with `outerHTML` means the form **replaces itself** with whatever comes back: the same form with errors, or a fresh empty one.
- `hx-disable="find button"` disables the form's button while the request runs, so it cannot be double-submitted.
- The CSRF token already travels in the header you set on `<body>` ([Chapter 01 §2.c](01-getting-started.md#2c-the-base-template-and-csrf)), so no `{% csrf_token %}` is needed. Add one only if you want the form to also work without JavaScript.

### 2.b The view

```python
# wardrobe/views.py
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views import View

from .forms import ClotheForm


class ClotheCreateView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "wardrobe/partials/_clothe_form.html", {"form": ClotheForm()})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(
                request, "wardrobe/partials/_clothe_form.html", {"form": form}, status=422
            )
        clothe = form.save()
        return render(
            request,
            "wardrobe/partials/_clothe_created.html",
            {"form": ClotheForm(), "clothe": clothe},
        )
```

The invalid branch returns the **same template** with the bound form, so Django's error messages render exactly as before.

> [!NOTE]
> **Why `422`?** It means "the request was understood, but the data is invalid". Any status except `204` and `304` is swapped in HTMX 4, so the form still updates. The real benefit is that you can now react to failure separately from success ([§3](#3-status-codes-and-hx-status)), and monitoring tools see a failed submit as a failure.

[↑ Back to Contents](#contents)

---

## 3. Status Codes and `hx-status`

HTMX swaps every response except `204` and `304`. Use `hx-status` to change what happens **per status code**:

```html
<form
  hx-post="/wardrobe/new/"
  hx-target="this"
  hx-swap="outerHTML"
  hx-status:5xx="swap:none"
>
  …
</form>
```

Here a `5xx` leaves the form untouched instead of swapping an error page into it. Successes and `422` still swap as usual.

The value is a list of `key:value` settings:

| Key           | Meaning                                               |
| ------------- | ----------------------------------------------------- |
| `swap:`       | The swap style to use, or `none` to skip the swap     |
| `target:`     | A different target for this status                    |
| `select:`     | A different `hx-select` for this status               |
| `push:`       | Whether to push the URL into history (`true`/`false`) |
| `replace:`    | Whether to replace the URL in history                 |
| `transition:` | Whether to use a view transition                      |

HTMX tests the **most specific** pattern first: an exact code (`422`), then a two-digit wildcard (`50x`), then a one-digit wildcard (`5xx`).

A typical split sends validation errors into one place and server errors into another:

```html
<form
  hx-post="/wardrobe/new/"
  hx-target="#result"
  hx-status:422="target:#validation-errors"
  hx-status:5xx="target:#server-error"
>
  <input name="description" />
  <button>Submit</button>
</form>

<div id="result"></div>
<div id="validation-errors"></div>
<div id="server-error"></div>
```

> [!WARNING]
> **Server errors are swapped by default.** If a view raises an exception, Django's `500.html` (or the debug page) lands in your target. Set `hx-status:5xx="swap:none"` on forms and actions where a broken page inside the layout would be worse than showing nothing, and tell the user with an event handler ([Chapter 06 §6](06-headers-and-events.md#6-reacting-to-lifecycle-events)).

To change the default for the **whole site**, set `noSwap` in a meta tag. This stops every `4xx` and `5xx` from swapping:

```html
<meta name="htmx-config" content='{"noSwap": [204, 304, "4xx", "5xx"]}' />
```

You would then need `hx-status:422="swap:outerHTML"` on forms so that validation errors still show.

[↑ Back to Contents](#contents)

---

## 4. After a Successful Save

### 4.a Return a row and a fresh form

A success usually changes **two places**: the list gets a new row and the form resets. Return the fresh form as the main content, and the row as a partial ([Chapter 03 §6.b](03-targets-and-swapping.md#6b-hx-partial)):

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_created.html #}
{% include "wardrobe/partials/_clothe_form.html" %}

<template hx type="partial" hx-target="#rows" hx-swap="beforeend">
  {% include "wardrobe/partials/_clothe_row.html" %}
</template>
```

The form (main content) replaces itself with a **blank** `ClotheForm()`. The partial appends the new row to `#rows`. One response, two updates, no JavaScript.

> [!NOTE]
> A `<tr>` is only valid inside a table, and a browser's HTML parser **drops** a stray `<tr>` that sits inside an ordinary element. The `<template hx type="partial">` form keeps table rows intact, so use it for rows and cells. Everywhere else `<hx-partial>` is equivalent.

### 4.b Redirect the browser

Sometimes a save should leave the page, for example after creating a record you want to open.

> [!WARNING]
> **Do not use Django's `redirect()` here.** The browser's `fetch()` follows the `302` silently and HTMX swaps the **whole destination page** into your target. Send HTMX a redirect it understands instead.

```python
from django.urls import reverse
from django_htmx.http import HttpResponseClientRedirect, HttpResponseLocation


class ClotheCreateView(View):
    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, "wardrobe/partials/_clothe_form.html", {"form": form}, status=422)
        clothe = form.save()
        url = reverse("wardrobe:detail", kwargs={"pk": clothe.pk})
        return HttpResponseClientRedirect(url)       # full page navigation
```

| Response                     | Header        | Effect                                                     |
| ---------------------------- | ------------- | ---------------------------------------------------------- |
| `HttpResponseClientRedirect` | `HX-Redirect` | A normal, full browser navigation to the URL               |
| `HttpResponseLocation`       | `HX-Location` | A boosted navigation: swaps the page without a full reload |
| `HttpResponseClientRefresh`  | `HX-Refresh`  | Reload the current page                                    |

[↑ Back to Contents](#contents)

---

## 5. Validation Layers

Validation happens in three places. Use all three, and trust only the last.

| Layer         | Where             | Catches                      | Trusted?                |
| ------------- | ----------------- | ---------------------------- | ----------------------- |
| 1. Browser    | HTML attributes   | Empty or malformed input     | ❌ a user can bypass it |
| 2. Live check | Django, per field | Problems while typing        | ❌ advisory only        |
| 3. Submit     | Django, full form | Everything, plus constraints | ✅ the authority        |

### 5.a Browser validation

A form's HTMX request is **not sent** if a validatable input is invalid, so the browser's own messages appear first. Django's `ModelForm` already adds `required`, `maxlength`, `type="email"` and similar attributes to the inputs it renders.

Elements that are not forms skip validation. Turn it on with `hx-validate`:

```html
<div>
  <input name="description" required />
  <button
    hx-post="/wardrobe/quick/"
    hx-include="previous input"
    hx-validate="true"
  >
    Save
  </button>
</div>
```

### 5.b Validating one field live

Check a field as soon as the user leaves it. The server returns only that field's error messages.

```django-html
{# in the form #}
<div>
  {{ form.description.label_tag }}
  <input type="text" name="description" id="id_description" required
         hx-post="{% url 'wardrobe:validate_field' field='description' %}"
         hx-trigger="change"
         hx-target="next .field-errors"
         hx-sync="closest form:replace">
  <div class="field-errors"></div>
</div>
```

```python
# wardrobe/views.py
from django.http import Http404


class ClotheFieldValidateView(View):
    def post(self, request: HttpRequest, field: str) -> HttpResponse:
        if field not in ClotheForm.base_fields:        # allow-list: never trust the URL
            raise Http404
        form = ClotheForm(request.POST)
        errors = form[field].errors                    # runs validation, reads one field
        return render(request, "wardrobe/partials/_field_errors.html", {"errors": errors})
```

```django-html
{# wardrobe/templates/wardrobe/partials/_field_errors.html #}
{% for error in errors %}
  <p class="error">{{ error }}</p>
{% endfor %}
```

```python
# wardrobe/urls.py
path("validate/<str:field>/", views.ClotheFieldValidateView.as_view(), name="validate_field"),
```

Because the input sits inside the form, a `POST` from it includes **all** the form's fields, so cross-field rules still work. `hx-sync="closest form:replace"` cancels an in-flight check if the form is submitted ([Chapter 02 §6](02-requests-and-triggers.md#6-coordinating-requests-with-hx-sync)).

> [!TIP]
> A live check is a convenience. The final `form.is_valid()` on submit is what protects your data, so a skipped or spoofed live check is harmless.

[↑ Back to Contents](#contents)

---

## 6. Full CRUD on a Table

Everything from this chapter and the last, in one feature: a wardrobe table where you add, edit in place and delete rows without leaving the page.

```mermaid
flowchart LR
    L[List page<br/>GET /] --> C[Create<br/>POST /new/ → append row]
    L --> U[Update<br/>GET edit → form row, POST → row]
    L --> D[Delete<br/>DELETE → remove row]
```

### 6.a Routes

```python
# wardrobe/urls.py
from django.urls import path

from . import views

app_name = "wardrobe"

urlpatterns = [
    path("", views.ClotheListView.as_view(), name="list"),
    path("new/", views.ClotheCreateView.as_view(), name="create"),
    path("<int:pk>/", views.ClotheRowView.as_view(), name="row"),
    path("<int:pk>/edit/", views.ClotheEditView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.ClotheDeleteView.as_view(), name="delete"),
]
```

### 6.b Page and row templates

```django-html
{# wardrobe/templates/wardrobe/clothe_list.html #}
{% extends "base.html" %}

{% block content %}
  <h1>My Wardrobe</h1>

  {% include "wardrobe/partials/_clothe_form.html" %}

  <table>
    <thead><tr><th>Type</th><th>Category</th><th></th></tr></thead>
    <tbody id="rows">
      {% for clothe in clothes %}
        {% include "wardrobe/partials/_clothe_row.html" %}
      {% endfor %}
    </tbody>
  </table>
{% endblock %}
```

The **display row**. Every row has a stable `id`, and actions use relative targets:

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_row.html #}
<tr id="clothe-{{ clothe.pk }}">
  <td>{{ clothe.get_type_display }}</td>
  <td>{{ clothe.category }}</td>
  <td>
    <button hx-get="{% url 'wardrobe:edit' pk=clothe.pk %}"
            hx-target="closest tr"
            hx-swap="outerHTML">Edit</button>

    <button hx-delete="{% url 'wardrobe:delete' pk=clothe.pk %}"
            hx-confirm="Delete this item?"
            hx-target="closest tr"
            hx-swap="delete">Delete</button>
  </td>
</tr>
```

The **edit row** is the same `<tr>` turned into a form. Save swaps it back to a display row, Cancel fetches the display row:

```django-html
{# wardrobe/templates/wardrobe/partials/_clothe_row_form.html #}
<tr id="clothe-{{ clothe.pk }}">
  <td colspan="3">
    <form hx-post="{% url 'wardrobe:edit' pk=clothe.pk %}"
          hx-target="closest tr"
          hx-swap="outerHTML"
          hx-disable="find button">
      {{ form.as_div }}
      <button type="submit">Save</button>
      <button type="button"
              hx-get="{% url 'wardrobe:row' pk=clothe.pk %}"
              hx-target="closest tr"
              hx-swap="outerHTML">Cancel</button>
    </form>
  </td>
</tr>
```

> [!TIP]
> Two forms on one page produce duplicate `id="id_description"` attributes, which breaks label clicks. Give each edit form its own prefix for ids: `ClotheForm(instance=clothe, auto_id=f"id_{clothe.pk}_%s")`.

### 6.c Create, read, update, delete views

```python
from django.shortcuts import get_object_or_404


class ClotheListView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        clothes = Clothe.objects.select_related("category").order_by("type")
        return render(request, "wardrobe/clothe_list.html", {"clothes": clothes, "form": ClotheForm()})


class ClotheRowView(View):                      # Read: also the target of "Cancel"
    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = get_object_or_404(Clothe, pk=pk)
        return render(request, "wardrobe/partials/_clothe_row.html", {"clothe": clothe})


class ClotheEditView(View):                     # Update
    def get_object(self, pk: int) -> Clothe:
        return get_object_or_404(Clothe, pk=pk)

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = self.get_object(pk)
        form = ClotheForm(instance=clothe, auto_id=f"id_{pk}_%s")
        return render(request, "wardrobe/partials/_clothe_row_form.html", {"form": form, "clothe": clothe})

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = self.get_object(pk)
        form = ClotheForm(request.POST, request.FILES, instance=clothe, auto_id=f"id_{pk}_%s")
        if not form.is_valid():
            return render(
                request, "wardrobe/partials/_clothe_row_form.html",
                {"form": form, "clothe": clothe}, status=422,
            )
        form.save()
        return render(request, "wardrobe/partials/_clothe_row.html", {"clothe": clothe})


class ClotheDeleteView(View):                   # Delete
    def delete(self, request: HttpRequest, pk: int) -> HttpResponse:
        get_object_or_404(Clothe, pk=pk).delete()
        return HttpResponse("")                 # 200, so hx-swap="delete" removes the row
```

> [!WARNING]
> Return `HttpResponse("")` (status 200) from the delete view, **not** `204`. HTMX never swaps a `204`, so `hx-swap="delete"` would do nothing and the row would stay.

Create is the view from [§2.b](#2b-the-view). It returns `_clothe_created.html`, which appends the row to `#rows`.

[↑ Back to Contents](#contents)

---

## 7. File Uploads

HTMX sends forms as `application/x-www-form-urlencoded`, which cannot carry files. Add `hx-encoding="multipart/form-data"` and Django fills `request.FILES` as usual ([Django Chapter 05 §7](../b_django/05-forms-and-crud.md#7-rendering-forms-in-templates)):

```django-html
<form hx-post="{% url 'wardrobe:create' %}"
      hx-encoding="multipart/form-data"
      hx-target="this"
      hx-swap="outerHTML">
  {{ form.as_div }}
  <button type="submit">Add item</button>
</form>
```

The view already passes `request.FILES` to the form (`ClotheForm(request.POST, request.FILES)`), so an `ImageField` works with no further change.

[↑ Back to Contents](#contents)

---

## 8. Django Traps

| Trap                                                 | What goes wrong                                         | Do this instead                                                                                             |
| ---------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `return redirect(...)` after a valid `POST`          | The whole destination page is swapped into the target   | Return a fragment, or `HttpResponseClientRedirect`                                                          |
| `hx-put` / `hx-patch` with a `ModelForm`             | `request.POST` is empty on those methods                | Use `hx-post` for forms ([Chapter 02 §1.c](02-requests-and-triggers.md#1c-the-put-and-patch-trap))          |
| Delete view returns `204`                            | `hx-swap="delete"` never runs                           | Return `HttpResponse("")` with status 200                                                                   |
| Missing CSRF header                                  | `403 Forbidden` on every unsafe request                 | `hx-headers:inherited` on `<body>` ([Chapter 01 §2.c](01-getting-started.md#2c-the-base-template-and-csrf)) |
| Invalid form returns `200` and success returns `200` | You cannot tell them apart in HTMX or in logs           | Return `422` for invalid forms                                                                              |
| Duplicate `id`s from several forms                   | Label clicks and `hx-target="#…"` hit the wrong element | A distinct `auto_id` or form `prefix` per form                                                              |
| Trusting a hidden field                              | Users can edit any value before it is sent              | Validate and authorise on the server, every time                                                            |

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can submit a `ModelForm` with `hx-post`, `hx-target="this"` and `hx-swap="outerHTML"`
- [ ] I redisplay an invalid form with status `422` using the same partial
- [ ] I can route `422` and `5xx` responses differently with `hx-status`
- [ ] I can return a fresh form and a new row together with `<hx-partial>`
- [ ] I know why `redirect()` is wrong and when to use `HttpResponseClientRedirect`
- [ ] I can validate a single field live and cancel stale checks with `hx-sync`
- [ ] I can build create, edit-in-place and delete on a table
- [ ] I can upload files with `hx-encoding="multipart/form-data"`
- [ ] I can name the common Django traps and their fixes

**Next →** [Chapter 05: Common Patterns](05-common-patterns.md)

🏠 [Home](README.md) · ◀ [Targets and Swapping](03-targets-and-swapping.md) · [Common Patterns](05-common-patterns.md) ▶
