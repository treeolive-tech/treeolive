<!-- ramani: site/dev/app/b_django/05-forms-and-crud.md -->
🏠 [Home](README.md) · ◀ [URLs, Views and Templates](04-urls-views-and-templates.md) · [Admin and Authentication](06-admin-and-authentication.md) ▶

# 📝 Django: Forms, CRUD and Pagination

> [!NOTE]
> **Chapter 05 · 🌿 Intermediate.** Forms turn raw browser input into clean Python data. With views, models and templates they make a complete working feature.

**🎯 What you'll learn**

- `Form` vs `ModelForm`, fields and widgets
- Validation: field-level, cross-field, and how it layers with models
- Dynamic choices, and the `ForeignKey` vs `OneToOneField` question
- Rendering and styling forms in templates
- Full Create / Read / Update / Delete with `View` classes, and with generic class-based views
- Flash messages, pagination, and protecting views

## Contents

- [1. What is a Form?](#1-what-is-a-form)
  - [1.a `Form` vs `ModelForm`](#1a-form-vs-modelform)
- [2. Defining a Form](#2-defining-a-form)
  - [2.a Field types](#2a-field-types)
  - [2.b Field options](#2b-field-options)
- [3. ModelForm](#3-modelform)
  - [3.a Auto-generated fields](#3a-auto-generated-fields)
  - [3.b `ForeignKey` vs `OneToOneField`: same field, different validation](#3b-foreignkey-vs-onetoonefield-same-field-different-validation)
  - [3.c Saving](#3c-saving)
- [4. Widgets](#4-widgets)
- [5. Dynamic QuerySet Filtering](#5-dynamic-queryset-filtering)
- [6. Validation](#6-validation)
  - [6.a Field-level: `clean_<fieldname>()`](#6a-field-level-clean_fieldname)
  - [6.b Cross-field: `clean()`](#6b-cross-field-clean)
  - [6.c How form and model validation layer](#6c-how-form-and-model-validation-layer)
- [7. Rendering Forms in Templates](#7-rendering-forms-in-templates)
  - [7.a Quick rendering](#7a-quick-rendering)
  - [7.b Style the input: `attrs` in Python](#7b-style-the-input-attrs-in-python)
  - [7.c Style everything else: manual rendering](#7c-style-everything-else-manual-rendering)
  - [7.d Loop rendering](#7d-loop-rendering)
- [8. Using Forms in Views](#8-using-forms-in-views)
- [9. Built-in Auth Forms](#9-built-in-auth-forms)
- [10. Full CRUD with `View`](#10-full-crud-with-view)
  - [10.a List](#10a-list)
  - [10.b Detail](#10b-detail)
  - [10.c Create](#10c-create)
  - [10.d Update](#10d-update)
  - [10.e Delete](#10e-delete)
- [11. Full CRUD with Generic CBVs](#11-full-crud-with-generic-cbvs)
  - [11.a Default template names](#11a-default-template-names)
  - [11.b The views](#11b-the-views)
- [12. Messages Framework](#12-messages-framework)
  - [12.a Tagging messages](#12a-tagging-messages)
- [13. Pagination](#13-pagination)
  - [13.a The two classes](#13a-the-two-classes)
  - [13.b In a `View`](#13b-in-a-view)
  - [13.c In a generic `ListView`](#13c-in-a-generic-listview)
  - [13.d Template controls](#13d-template-controls)
  - [13.e Numbered links with `…`](#13e-numbered-links-with-)
  - [13.f Pagination checklist](#13f-pagination-checklist)
- [14. Protecting Views](#14-protecting-views)
  - [14.a Require login](#14a-require-login)
  - [14.b Require a permission](#14b-require-a-permission)
  - [14.c Attach the logged-in user to a save](#14c-attach-the-logged-in-user-to-a-save)
  - [14.d Only let owners edit](#14d-only-let-owners-edit)
  - [14.e Role-based access](#14e-role-based-access)
- [15. Checkpoint ✅](#15-checkpoint-)

---

## 1. What is a Form?

Browsers send everything as **text**. A form defines the expected fields, validates the input, converts it to Python types (`"42"` → `int`, `"2024-01-15"` → `date`), and renders the HTML.

```mermaid
flowchart TD
    P[POST data: raw strings] --> F[Django Form]
    F --> V{form.is_valid}
    V -->|True| C[cleaned_data<br/>Python types]
    V -->|False| E[form.errors<br/>show to user]
```

### 1.a `Form` vs `ModelForm`

|          | `forms.Form`                                 | `forms.ModelForm`                 |
| -------- | -------------------------------------------- | --------------------------------- |
| Use when | Not tied to a model (contact, search, login) | Creating/editing a model instance |
| Fields   | You declare them                             | Generated from the model          |
| Saving   | Handle manually                              | `.save()`                         |

[↑ Back to Contents](#contents)

---

## 2. Defining a Form

```python
from django import forms


class ContactForm(forms.Form):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    message = forms.CharField(widget=forms.Textarea)    # no forms.TextField; use Textarea
    subscribe = forms.BooleanField(required=False, initial=False)
```

> [!NOTE]
> A `BooleanField` in a form is **required by default** (it demands the box be ticked). Use `required=False` for optional checkboxes.

### 2.a Field types

```python
name = forms.CharField(max_length=100)
email = forms.EmailField()
age = forms.IntegerField(min_value=0, max_value=150)
price = forms.DecimalField(max_digits=10, decimal_places=2)
start_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
is_active = forms.BooleanField(required=False)
file = forms.FileField()
image = forms.ImageField()

# Static choices: a fixed list you write in code
status = forms.ChoiceField(choices=[("draft", "Draft"), ("published", "Published")])
tags = forms.MultipleChoiceField(choices=[("python", "Python"), ("django", "Django")])

# Dynamic choices: rows from the database
category = forms.ModelChoiceField(queryset=Category.objects.all())
tags = forms.ModelMultipleChoiceField(queryset=Tag.objects.all())
```

### 2.b Field options

```python
name = forms.CharField(
    max_length=100,
    required=True,                 # default True
    label="Full name",
    help_text="As on your ID.",
    initial="Anonymous",           # pre-filled on a blank form
    widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter name"}),
    error_messages={
        "required": "Please provide your name.",
        "max_length": "Name is too long.",
    },
)
```

The `widget` controls the HTML tag and its attributes (`class`, `placeholder`, `rows`, `data-*`). It does **not** style the label, help text or errors; those are separate parts you style in the template ([§7](#7-rendering-forms-in-templates)).

[↑ Back to Contents](#contents)

---

## 3. ModelForm

Generates fields from a model. List which fields to include (never rely on `"__all__"` for forms exposed to users).

```python
class ClotheForm(forms.ModelForm):
    class Meta:
        model = Clothe
        fields = ("type", "description", "image", "category")
        # or: exclude = ("created_at",)
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}
        labels = {"type": "Clothing type"}
        help_texts = {"image": "Optional. Upload a photo of the item."}
```

### 3.a Auto-generated fields

| Model field              | Form field                 | Renders as               |
| ------------------------ | -------------------------- | ------------------------ |
| `CharField`, `TextField` | `CharField`                | `<input>` / `<textarea>` |
| `BooleanField`           | `BooleanField`             | checkbox                 |
| `ForeignKey`             | `ModelChoiceField`         | `<select>`               |
| `OneToOneField`          | `ModelChoiceField`         | `<select>`               |
| `ManyToManyField`        | `ModelMultipleChoiceField` | `<select multiple>`      |

### 3.b `ForeignKey` vs `OneToOneField`: same field, different validation

Both produce a **`ModelChoiceField`** with the same default queryset (every row of the target model). The form field itself does not differ. What differs is the **model**: a `OneToOneField` is `unique=True`, so when the model is validated (`validate_unique()` during `is_valid()`) choosing a target that is already taken fails with _"X with this Y already exists."_

|                       | `ForeignKey`       | `OneToOneField`                            |
| --------------------- | ------------------ | ------------------------------------------ |
| Form field            | `ModelChoiceField` | `ModelChoiceField`                         |
| Options shown         | All rows           | All rows (**including already-used ones**) |
| Picking a used target | Allowed            | Rejected at validation                     |

So a `OneToOneField` doesn't hide used options. To hide them, filter the queryset yourself, as in [§5](#5-dynamic-queryset-filtering).

### 3.c Saving

```python
form = ClotheForm(request.POST, request.FILES)   # FILES needed for uploads
if form.is_valid():
    clothe = form.save()                         # INSERT; returns the instance
```

**`commit=False`**: set fields that aren't in the form (like the logged-in user) before writing:

```python
clothe = form.save(commit=False)
clothe.added_by = request.user
clothe.save()
form.save_m2m()     # REQUIRED with commit=False if the model has ManyToManyFields
```

> [!WARNING]
> `commit=False` skips M2M saving (the row has no primary key yet), so you must call `form.save_m2m()` yourself.

[↑ Back to Contents](#contents)

---

## 4. Widgets

A widget renders a field's HTML. Every field has a default; override only when needed.

| Widget                      | Renders                                                        | Default for                                       |
| --------------------------- | -------------------------------------------------------------- | ------------------------------------------------- |
| `TextInput`                 | `<input type="text">`                                          | `CharField`                                       |
| `NumberInput`               | `<input type="number">`                                        | `IntegerField`, `FloatField`, `DecimalField`      |
| `EmailInput`                | `<input type="email">`                                         | `EmailField`                                      |
| `URLInput`                  | `<input type="url">`                                           | `URLField`                                        |
| `PasswordInput`             | `<input type="password">`                                      | none                                              |
| `HiddenInput`               | `<input type="hidden">`                                        | none                                              |
| `MultipleHiddenInput`       | several hidden inputs                                          | none                                              |
| `SearchInput`               | `<input type="search">`                                        | none                                              |
| `TelInput`                  | `<input type="tel">`                                           | none                                              |
| `ColorInput`                | `<input type="color">`                                         | none                                              |
| `DateInput`                 | `<input type="text">` (set `attrs={"type": "date"}`)           | `DateField`                                       |
| `DateTimeInput`             | `<input type="text">` (set `attrs={"type": "datetime-local"}`) | `DateTimeField`                                   |
| `TimeInput`                 | `<input type="text">` (set `attrs={"type": "time"}`)           | `TimeField`                                       |
| `Textarea`                  | `<textarea>`                                                   | none (use for multiline `CharField`)              |
| `CheckboxInput`             | `<input type="checkbox">`                                      | `BooleanField`                                    |
| `Select`                    | `<select>`                                                     | `ChoiceField`, `ModelChoiceField`                 |
| `NullBooleanSelect`         | select: Unknown / Yes / No                                     | `NullBooleanField`                                |
| `SelectMultiple`            | `<select multiple>`                                            | `MultipleChoiceField`, `ModelMultipleChoiceField` |
| `RadioSelect`               | radio buttons                                                  | none                                              |
| `CheckboxSelectMultiple`    | checkbox list                                                  | none                                              |
| `FileInput`                 | `<input type="file">`                                          | none (plain file input)                           |
| `ClearableFileInput`        | file input + "clear" checkbox                                  | `FileField`, `ImageField`                         |
| `SplitDateTimeWidget`       | date + time inputs                                             | `SplitDateTimeField`                              |
| `SplitHiddenDateTimeWidget` | two hidden inputs                                              | none                                              |
| `SelectDateWidget`          | three selects (day / month / year)                             | none                                              |

```python
class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ("title", "body", "published_at", "status")
        widgets = {
            "body": forms.Textarea(attrs={"rows": 10, "class": "editor"}),
            "published_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "status": forms.RadioSelect,
        }
```

> [!NOTE]
> Native date inputs need `attrs={"type": "date"}`; by default `DateInput` renders `type="text"`.

[↑ Back to Contents](#contents)

---

## 5. Dynamic QuerySet Filtering

Restrict a `ModelChoiceField`'s options **per request**: filter in `__init__`, not in the field declaration (declarations run once at import time).

**Pattern:** `TimeSlot` is the pool; `Appointment` books one. Booked slots disappear from the form.

```python
class TimeSlot(models.Model):
    label = models.CharField(max_length=100)
    date = models.DateField()
    start_time = models.TimeField()

    class Meta:
        ordering = ("date", "start_time")

    def __str__(self) -> str:
        return self.label


class Appointment(models.Model):
    patient_name = models.CharField(max_length=200)
    slot = models.OneToOneField(          # DB guarantees no double-booking
        TimeSlot,
        on_delete=models.PROTECT,
        related_name="appointment",
    )
```

```python
class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ("patient_name", "slot")

    def __init__(self, *args, **kwargs):
        instance = kwargs.get("instance")
        super().__init__(*args, **kwargs)

        if instance and not instance._state.adding:
            # Update: lock the slot. disabled=True also ignores tampered POST values.
            self.fields["slot"].disabled = True
        else:
            # Create: only unbooked slots
            self.fields["slot"].queryset = TimeSlot.objects.filter(
                appointment__isnull=True
            ).order_by("date", "start_time")
```

`appointment__isnull=True` works because `related_name="appointment"` lets Django reverse the join: "slots with no Appointment row".

> [!TIP]
> `disabled=True` is safer than a one-item queryset: the one-item version looks the same but a crafted POST could still change it.

[↑ Back to Contents](#contents)

---

## 6. Validation

### 6.a Field-level: `clean_<fieldname>()`

Raise `forms.ValidationError`; **return the cleaned value**.

```python
class RegistrationForm(forms.Form):
    username = forms.CharField(max_length=50)
    age = forms.IntegerField()

    def clean_username(self) -> str:
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username        # ← always return

    def clean_age(self) -> int:
        age = self.cleaned_data["age"]
        if age < 13:
            raise forms.ValidationError("You must be at least 13 years old.")
        return age
```

### 6.b Cross-field: `clean()`

Call `super().clean()` first. Read with `.get()`, since a field that already failed isn't in `cleaned_data`.

```python
class EventForm(forms.Form):
    start = forms.DateField()
    end = forms.DateField()
    capacity = forms.IntegerField()

    def clean(self) -> dict:
        cleaned_data = super().clean()
        start, end = cleaned_data.get("start"), cleaned_data.get("end")
        capacity = cleaned_data.get("capacity")

        if start and end and end <= start:
            self.add_error("end", "End date must be after start date.")
        if capacity is not None and capacity < 1:
            self.add_error("capacity", "Capacity must be at least 1.")
        return cleaned_data
```

`self.add_error(field, error)` **appends**: calling it twice for one field keeps both messages (unlike overwriting a dict key). `add_error(None, "...")` makes a non-field error. You can also `raise forms.ValidationError({"end": "..."})`, and a dict value may be a string or a list.

### 6.c How form and model validation layer

`forms.ValidationError` **is** `django.core.exceptions.ValidationError`.

| Where raised            | Dict key              | Appears                             |
| ----------------------- | --------------------- | ----------------------------------- |
| Model or form `clean()` | field name            | Next to that field                  |
| Either                  | `None` / plain string | As a non-field error above the form |

Order when `is_valid()` runs on a `ModelForm`:

1. `field.clean()`: type coercion + field validators
2. `form.clean_<fieldname>()`
3. `form.clean()`
4. Model `full_clean()`: `clean_fields()` → `model.clean()` → `validate_unique()`

So a rule on the model's `clean()` fires automatically in the admin and any `ModelForm`. For the strongest guarantee, put the rule in the model (correctness), the form (friendly messages), **and** a `CheckConstraint` (database).

[↑ Back to Contents](#contents)

---

## 7. Rendering Forms in Templates

Each field is four separate parts:

```
┌───────────────────────────────────┐
│  Label           <label>          │
│  Input           <input> etc.     │
│  Help text       plain text       │
│  Error messages  <ul> of errors   │
└───────────────────────────────────┘
```

| Variable                       | Outputs                                  |
| ------------------------------ | ---------------------------------------- |
| `{{ form.name }}`              | The widget HTML                          |
| `{{ form.name.label_tag }}`    | `<label for="id_name">Full name</label>` |
| `{{ form.name.label }}`        | Label text only                          |
| `{{ form.name.id_for_label }}` | `id_name`                                |
| `{{ form.name.help_text }}`    | Help text                                |
| `{{ form.name.errors }}`       | `<ul class="errorlist">…</ul>`           |
| `{{ form.non_field_errors }}`  | Errors not tied to a field               |

### 7.a Quick rendering

```django-html
<form method="post">
  {% csrf_token %}
  {{ form }}            {# one <div> per field (same as form.as_div) #}
  <button type="submit">Save</button>
</form>
```

Alternatives: `form.as_p`, `form.as_ul`, `form.as_table`. Fine for prototypes, but no control over classes or markup.

### 7.b Style the input: `attrs` in Python

`attrs` lands on the `<input>` / `<textarea>` / `<select>` only.

```python
class ContactForm(forms.Form):
    name = forms.CharField(
        label="Full name",
        help_text="As it appears on your ID.",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Jane Doe"}),
    )
```

| Part                     | Controlled by `attrs`?   |
| ------------------------ | ------------------------ |
| Input / widget           | ✅                       |
| Label, help text, errors | ❌ style in the template |

### 7.c Style everything else: manual rendering

```django-html
<form method="post">
  {% csrf_token %}
  {% for error in form.non_field_errors %}
    <div class="alert alert-danger">{{ error }}</div>
  {% endfor %}

  <div class="mb-3">
    <label for="{{ form.name.id_for_label }}" class="form-label">
      {{ form.name.label }}
      {% if form.name.field.required %}
        <span class="text-danger">*</span>
      {% endif %}
    </label>

    {{ form.name }} {# class comes from attrs in Python #}
    {% if form.name.help_text %}
      <div class="form-text text-muted">{{ form.name.help_text }}</div>
    {% endif %}
    {% for error in form.name.errors %}
      <div class="invalid-feedback d-block">{{ error }}</div>
    {% endfor %}
  </div>

  <button type="submit" class="btn btn-primary">Submit</button>
</form>
```

`id_for_label` keeps `<label for>` in sync with the input id, so clicking the label focuses the input.

### 7.d Loop rendering

Consistent markup for every field without writing each one:

```django-html
<form method="post" enctype="multipart/form-data">
  {% csrf_token %}
  {% for field in form %}
    <div class="mb-3{% if field.errors %} has-error{% endif %}">
      <label for="{{ field.id_for_label }}" class="form-label">{{ field.label }}</label>
      {{ field }}
      {% if field.help_text %}
        <div class="form-text">{{ field.help_text }}</div>
      {% endif %}
      {% for error in field.errors %}
        <div class="invalid-feedback d-block">{{ error }}</div>
      {% endfor %}
    </div>
  {% endfor %}
  <button type="submit" class="btn btn-primary">Save</button>
</form>
```

The trade-off: every field gets the same wrapper. For special cases (inline checkbox, hidden field, side-by-side fields) render those manually and loop the rest.

> [!IMPORTANT]
>
> - `enctype="multipart/form-data"` is **required** when the form has a `FileField` / `ImageField`, otherwise files are missing from the POST.
> - `{% csrf_token %}` is **required** in every POST form, or Django answers 403.

[↑ Back to Contents](#contents)

---

## 8. Using Forms in Views

Split GET and POST with `View`. Chapter [§10](#10-full-crud-with-view) builds complete CRUD from these.

| Step         | Create GET | Create POST                   | Update GET           | Update POST                       |
| ------------ | ---------- | ----------------------------- | -------------------- | --------------------------------- |
| ① Get object | none       | none                          | `get_object(pk)`     | `get_object(pk)`                  |
| ② Form       | `Form()`   | `Form(POST, FILES)`           | `Form(instance=obj)` | `Form(POST, FILES, instance=obj)` |
| ③ Return     | render     | valid → redirect, else render | render               | valid → redirect, else render     |

```python
class ClotheUpdateView(View):
    def get_object(self, pk: int) -> Clothe:
        return get_object_or_404(Clothe, pk=pk)

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = self.get_object(pk)
        return render(request, "wardrobe/clothe_form.html",
                      {"form": ClotheForm(instance=clothe), "clothe": clothe})

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = self.get_object(pk)
        form = ClotheForm(request.POST, request.FILES, instance=clothe)
        if form.is_valid():
            form.save()
            return redirect("wardrobe:detail", pk=clothe.pk)
        return render(request, "wardrobe/clothe_form.html", {"form": form, "clothe": clothe})
```

[↑ Back to Contents](#contents)

---

## 9. Built-in Auth Forms

Details in [Chapter 06 §12](06-admin-and-authentication.md#12-how-django-auth-works); the reset email itself is covered in [Chapter 08 §16](08-caching-email-and-tasks.md#16-password-reset-emails).

| Form                 | Purpose                                            |
| -------------------- | -------------------------------------------------- |
| `UserCreationForm`   | Registration: `username`, `password1`, `password2` |
| `AuthenticationForm` | Login (used by `LoginView`)                        |
| `PasswordChangeForm` | Change password while logged in                    |
| `PasswordResetForm`  | Send a reset email                                 |
| `SetPasswordForm`    | Set a new password (reset flow)                    |
| `UserChangeForm`     | Edit a user (used by the admin)                    |

Subclass `UserCreationForm` to add fields such as email:

```python
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


class CustomRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self) -> str:
        email = self.cleaned_data["email"]
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email
```

(If you made `email` `unique=True` on a custom user model, the model validates it for you.)

[↑ Back to Contents](#contents)

---

## 10. Full CRUD with `View`

The five routes (from [Chapter 04](04-urls-views-and-templates.md)): `list`, `detail`, `create`, `update`, `delete`.

```mermaid
flowchart LR
    L[List<br/>GET /] --> D[Detail<br/>GET /pk/]
    L --> C[Create<br/>GET+POST /new/]
    D --> U[Update<br/>GET+POST /pk/edit/]
    D --> X[Delete<br/>GET+POST /pk/delete/]
    C -->|redirect| D
    U -->|redirect| D
    X -->|redirect| L
```

### 10.a List

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views import View

from .models import Clothe


class ClotheListView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        clothes = Clothe.objects.select_related("category").order_by("type")
        return render(request, "wardrobe/clothe_list.html", {"clothes": clothes})
```

```django-html
<!-- wardrobe/clothe_list.html -->
<ul>
  {% for clothe in clothes %}
    <li>
      {{ clothe.get_type_display }} — {{ clothe.category }}
      <a href="{% url 'wardrobe:detail' pk=clothe.pk %}">View</a>
      <a href="{% url 'wardrobe:update' pk=clothe.pk %}">Edit</a>
      <a href="{% url 'wardrobe:delete' pk=clothe.pk %}">Delete</a>
    </li>
  {% empty %}
    <li>No items yet.</li>
  {% endfor %}
</ul>
<a href="{% url 'wardrobe:create' %}">Add item</a>
```

`select_related("category")` fetches clothes and categories in one JOIN, avoiding N+1 ([Chapter 03 §3](03-migrations-and-querysets.md#3-how-querysets-work)).

### 10.b Detail

```python
class ClotheDetailView(View):
    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = get_object_or_404(Clothe, pk=pk)
        return render(request, "wardrobe/clothe_detail.html", {"clothe": clothe})
```

```django-html
<!-- wardrobe/clothe_detail.html -->
<h1>{{ clothe.get_type_display }}</h1>
<p>Category: {{ clothe.category }}</p>
<p>{{ clothe.description }}</p>
{% if clothe.image %}
  <img src="{{ clothe.image.url }}" alt="{{ clothe.get_type_display }}" />
{% endif %}
<a href="{% url 'wardrobe:update' pk=clothe.pk %}">Edit</a>
<a href="{% url 'wardrobe:list' %}">Back to list</a>
```

### 10.c Create

```python
class ClotheCreateView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "wardrobe/clothe_form.html", {"form": ClotheForm()})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if form.is_valid():
            clothe = form.save()
            return redirect("wardrobe:detail", pk=clothe.pk)
        return render(request, "wardrobe/clothe_form.html", {"form": form})
```

```django-html
<!-- wardrobe/clothe_form.html (shared by create and update) -->
<form method="post" enctype="multipart/form-data">
  {% csrf_token %}
  {{ form }}
  <button type="submit">Save</button>
</form>
```

### 10.d Update

```python
class ClotheUpdateView(View):
    def get_object(self, pk: int) -> Clothe:
        return get_object_or_404(Clothe, pk=pk)

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = self.get_object(pk)
        form = ClotheForm(instance=clothe)           # pre-populates the form
        return render(request, "wardrobe/clothe_form.html", {"form": form, "clothe": clothe})

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        clothe = self.get_object(pk)
        form = ClotheForm(request.POST, request.FILES, instance=clothe)
        if form.is_valid():
            form.save()
            return redirect("wardrobe:detail", pk=clothe.pk)
        return render(request, "wardrobe/clothe_form.html", {"form": form, "clothe": clothe})
```

The same template serves create and update; `instance=clothe` is what pre-fills it.

### 10.e Delete

```python
class ClotheDeleteView(View):
    def get_object(self, pk: int) -> Clothe:
        return get_object_or_404(Clothe, pk=pk)

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        return render(request, "wardrobe/clothe_confirm_delete.html", {"clothe": self.get_object(pk)})

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        self.get_object(pk).delete()
        return redirect("wardrobe:list")
```

```django-html
<p>Are you sure you want to delete "{{ clothe.get_type_display }}"?</p>
<form method="post">
  {% csrf_token %}
  <button type="submit">Yes, delete</button>
  <a href="{% url 'wardrobe:detail' pk=clothe.pk %}">Cancel</a>
</form>
```

> [!WARNING]
> Always delete via **POST**, never a bare `<a>` link. GET must not cause side effects; a prefetching browser, a bot or a stray click would delete data.

[↑ Back to Contents](#contents)

---

## 11. Full CRUD with Generic CBVs

Generic views pre-write the boilerplate (queryset, form binding, redirects). They are still `View` subclasses; they just automate the repetitive parts.

### 11.a Default template names

| View                        | Default template                    |
| --------------------------- | ----------------------------------- |
| `ListView`                  | `<app>/<model>_list.html`           |
| `DetailView`                | `<app>/<model>_detail.html`         |
| `CreateView` / `UpdateView` | `<app>/<model>_form.html`           |
| `DeleteView`                | `<app>/<model>_confirm_delete.html` |

Set `template_name` only to deviate from the convention.

### 11.b The views

```python
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import ClotheForm
from .models import Clothe


class ClotheListView(ListView):
    model = Clothe
    context_object_name = "clothes"
    ordering = ("type",)

    def get_queryset(self):
        return super().get_queryset().select_related("category")


class ClotheDetailView(DetailView):
    model = Clothe
    context_object_name = "clothe"


class ClotheCreateView(CreateView):
    model = Clothe
    form_class = ClotheForm
    # If Clothe defines get_absolute_url(), success_url can be omitted.


class ClotheUpdateView(UpdateView):
    model = Clothe
    form_class = ClotheForm


class ClotheDeleteView(DeleteView):
    model = Clothe
    success_url = reverse_lazy("wardrobe:list")
```

The URL table is identical to [Chapter 04 §2](04-urls-views-and-templates.md#2-url-configuration).

> [!NOTE]
> **`reverse_lazy` vs `reverse`:** at class level (`success_url = ...`) you need `reverse_lazy`, because URLs may not be loaded when the class is imported. Inside a method either works.

| Choose…      | When                                                                      |
| ------------ | ------------------------------------------------------------------------- |
| Plain `View` | Custom flow, several forms, non-standard responses, you want full control |
| Generic CBV  | Standard CRUD with little custom logic                                    |

[↑ Back to Contents](#contents)

---

## 12. Messages Framework

After a redirect you can't pass context, so Django stores a **one-time flash message** in the session for the next request.

```python
from django.contrib import messages


class ClotheCreateView(View):
    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Item added to your wardrobe.")
            return redirect("wardrobe:list")
        return render(request, "wardrobe/clothe_form.html", {"form": form})
```

```django-html
<!-- base.html -->
{% if messages %}
  <ul class="messages">
    {% for message in messages %}
      <li class="{{ message.tags }}">{{ message }}</li>
    {% endfor %}
  </ul>
{% endif %}
```

Levels: `messages.debug`, `info`, `success`, `warning`, `error`.

For generic views, add `SuccessMessageMixin` and a `success_message` attribute instead of calling `messages.success` by hand.

### 12.a Tagging messages

`extra_tags` attaches custom tags (e.g. toast vs inline alert):

```python
messages.success(request, "Item saved!", extra_tags="toast")
```

```django-html
<div class="alert {{ message.tags }}">{{ message }}</div>
<!-- class="alert toast success" -->
```

`message.tags` = extra tags + level tag; `message.extra_tags` = extra tags only.

[↑ Back to Contents](#contents)

---

## 13. Pagination

Never render thousands of rows on one page. Pagination slices a QuerySet into pages.

### 13.a The two classes

| Class                           | Role                                                             |
| ------------------------------- | ---------------------------------------------------------------- |
| `Paginator(queryset, per_page)` | Knows the total, page count, how to slice                        |
| `Page`                          | One page: its items plus `number`, `has_next`, `has_previous`, … |

```python
from django.core.paginator import Paginator

paginator = Paginator(Clothe.objects.order_by("type"), 10)    # 10 per page
page_obj = paginator.get_page(request.GET.get("page"))        # lenient: bad number → page 1 / last page
```

> [!IMPORTANT]
> Always **order** the QuerySet. Without `order_by()` (or `Meta.ordering`) the page contents are unpredictable and Django warns with `UnorderedObjectListWarning`.

`get_page()` forgives a missing, non-numeric or out-of-range `?page=`. The stricter `paginator.page(n)` raises `PageNotAnInteger` / `EmptyPage`.

| `page_obj`                                        | Meaning                |
| ------------------------------------------------- | ---------------------- |
| `.number`                                         | Current page number    |
| `.has_next()` / `.has_previous()`                 | Neighbour checks       |
| `.next_page_number()` / `.previous_page_number()` | Neighbour numbers      |
| `.has_other_pages()`                              | More than one page?    |
| `.start_index()` / `.end_index()`                 | 1-based item positions |
| `paginator.num_pages`, `paginator.count`          | Totals                 |

### 13.b In a `View`

```python
from django.core.paginator import Paginator


class ClotheListView(View):
    paginate_by = 10

    def get(self, request: HttpRequest) -> HttpResponse:
        queryset = Clothe.objects.select_related("category").order_by("type")
        paginator = Paginator(queryset, self.paginate_by)
        page_obj = paginator.get_page(request.GET.get("page"))
        return render(request, "wardrobe/clothe_list.html", {
            "page_obj": page_obj,
            "clothes": page_obj,        # iterating a Page yields only that page's items
        })
```

### 13.c In a generic `ListView`

Set one attribute; the view supplies `page_obj`, `paginator`, `is_paginated` and `object_list`.

```python
class ClotheListView(ListView):
    model = Clothe
    paginate_by = 10
    ordering = ("type",)
    context_object_name = "clothes"
```

### 13.d Template controls

```django-html
{% if page_obj.has_other_pages %}
  <nav class="pagination" aria-label="Pagination">
    {% if page_obj.has_previous %}
      <a href="{% querystring page=1 %}">« First</a>
      <a href="{% querystring page=page_obj.previous_page_number %}">‹ Prev</a>
    {% endif %}

    <span>Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}</span>

    {% if page_obj.has_next %}
      <a href="{% querystring page=page_obj.next_page_number %}">Next ›</a>
      <a href="{% querystring page=page_obj.paginator.num_pages %}">Last »</a>
    {% endif %}
  </nav>
{% endif %}
```

> [!TIP]
> `{% querystring page=N %}` rebuilds the **current** query string with only `page` changed, so a search like `?q=shirt&page=2` keeps `q=shirt` when you click Next. (A plain `?page=2` would drop it.)

### 13.e Numbered links with `…`

For many pages, show `1 2 … 7 8 9 … 20`. Templates can't call methods with arguments, so build the range in the view:

```python
class ClotheListView(ListView):
    model = Clothe
    paginate_by = 10
    ordering = ("type",)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_range"] = context["paginator"].get_elided_page_range(
            context["page_obj"].number, on_each_side=2, on_ends=1,
        )
        return context
```

```django-html
{% for p in page_range %}
  {% if p == page_obj.paginator.ELLIPSIS %}
    <span>…</span>
  {% elif p == page_obj.number %}
    <strong>{{ p }}</strong>
  {% else %}
    <a href="{% querystring page=p %}">{{ p }}</a>
  {% endif %}
{% endfor %}
```

### 13.f Pagination checklist

- QuerySet is **ordered**
- Use `select_related` / `prefetch_related` ([Chapter 03 §3](03-migrations-and-querysets.md#3-how-querysets-work)) so each page isn't an N+1
- Use `get_page()` for forgiving input handling
- Keep filters in the URL via `{% querystring %}`

[↑ Back to Contents](#contents)

---

## 14. Protecting Views

Full details in [Chapter 06 §12](06-admin-and-authentication.md#12-how-django-auth-works). Here is where each tool slots into views.

### 14.a Require login

```python
from django.contrib.auth.mixins import LoginRequiredMixin


class ClotheCreateView(LoginRequiredMixin, View):     # mixin FIRST
    def get(self, request: HttpRequest) -> HttpResponse: ...
    def post(self, request: HttpRequest) -> HttpResponse: ...
```

`LoginRequiredMixin` must come **before** `View` (or `CreateView`) in the bases.

### 14.b Require a permission

```python
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin


class ClotheCreateView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "wardrobe.add_clothe"
    raise_exception = True       # 403 instead of redirecting to login
```

### 14.c Attach the logged-in user to a save

The form omits `author` (letting users pick any author is a security hole), so set it after `commit=False`:

```python
class ArticleCreateView(LoginRequiredMixin, View):
    def post(self, request: HttpRequest) -> HttpResponse:
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            form.save_m2m()               # if the model has ManyToManyFields
            return redirect("articles:detail", pk=article.pk)
        return render(request, "articles/article_form.html", {"form": form})
```

### 14.d Only let owners edit

```python
class ArticleUpdateView(LoginRequiredMixin, View):
    def get_object(self, pk: int) -> Article:
        # Filtering by author makes other users' articles a 404
        return get_object_or_404(Article, pk=pk, author=self.request.user)
```

### 14.e Role-based access

```python
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class TeacherDashboardView(LoginRequiredMixin, UserPassesTestMixin, View):
    def test_func(self) -> bool:
        return self.request.user.groups.filter(name="Teachers").exists()

    def get(self, request: HttpRequest) -> HttpResponse: ...
```

[↑ Back to Contents](#contents)

---

## 15. Checkpoint ✅

- [ ] I can choose between `Form` and `ModelForm`
- [ ] I can write `clean_<field>()` and `clean()` and collect several errors with `add_error`
- [ ] I know `ForeignKey` and `OneToOneField` both give a `ModelChoiceField`
- [ ] I can filter choices per request in `__init__`
- [ ] I can render a form by hand, with classes on every part
- [ ] I can build all five CRUD views with `View` and wire their URLs
- [ ] I can do the same with generic CBVs and know when to pick which
- [ ] I can flash a message after a redirect
- [ ] I can paginate in a `View` and a `ListView`, with template controls
- [ ] I know how to restrict a view to logged-in users, permissions, owners and roles

**Next →** [Chapter 06: Admin and Authentication](06-admin-and-authentication.md)

🏠 [Home](README.md) · ◀ [URLs, Views and Templates](04-urls-views-and-templates.md) · [Admin and Authentication](06-admin-and-authentication.md) ▶
