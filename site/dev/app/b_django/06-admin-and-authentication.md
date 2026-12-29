<!-- ramani: site/dev/app/b_django/06-admin-and-authentication.md -->
🏠 [Home](README.md) · ◀ [Forms and CRUD](05-forms-and-crud.md) · [Signals and Roles](07-signals-and-roles.md) ▶

# 🛠️ Django: Admin and Authentication

> [!NOTE]
> **Chapter 06 · 🌿 Intermediate → 🌳 Advanced.** A ready-made back-office for your data, then the system that decides who is logging in and what they may do.

**🎯 What you'll learn**

- Enable the admin and create a superuser; register models and customise the list and detail pages
- Inlines, actions, computed columns, permission hooks and site branding
- The `User` model and how to customise it
- Login, logout and registration (built-in and custom); protecting views; permissions; password management

## Contents

- [1. What the Admin Is](#1-what-the-admin-is)
- [2. Enable and Log In](#2-enable-and-log-in)
- [3. Registering Models](#3-registering-models)
- [4. The List Page](#4-the-list-page)
  - [4.a Computed columns: `@admin.display`](#4a-computed-columns-admindisplay)
- [5. The Detail (Add/Change) Page](#5-the-detail-addchange-page)
- [6. Inlines: Edit Related Rows on One Page](#6-inlines-edit-related-rows-on-one-page)
- [7. Actions: Bulk Operations](#7-actions-bulk-operations)
- [8. Hooks: Customising Behaviour](#8-hooks-customising-behaviour)
- [9. Branding the Site](#9-branding-the-site)
- [10. Admin and Auth](#10-admin-and-auth)
- [11. Admin Gotchas](#11-admin-gotchas)
- [12. How Django Auth Works](#12-how-django-auth-works)
- [13. The User Model](#13-the-user-model)
- [14. Custom User Model](#14-custom-user-model)
  - [14.a `USERNAME_FIELD` and `REQUIRED_FIELDS`](#14a-username_field-and-required_fields)
- [15. Login and Logout](#15-login-and-logout)
  - [15.a Built-in views](#15a-built-in-views)
  - [15.b Custom login view](#15b-custom-login-view)
- [16. Registration](#16-registration)
- [17. Protecting Views](#17-protecting-views)
  - [17.a `LoginRequiredMixin` (preferred)](#17a-loginrequiredmixin-preferred)
  - [17.b `login_required` with `method_decorator`](#17b-login_required-with-method_decorator)
  - [17.c Manual check](#17c-manual-check)
- [18. Permissions](#18-permissions)
  - [18.a Built-in permissions](#18a-built-in-permissions)
  - [18.b Enforce them](#18b-enforce-them)
  - [18.c Custom permissions](#18c-custom-permissions)
- [19. The `request.user` Object](#19-the-requestuser-object)
- [20. Password Management](#20-password-management)
- [21. Checkpoint ✅](#21-checkpoint-)

---

## 1. What the Admin Is

A ready-made back-office built **from your models**. It is for trusted staff managing data, not a public-facing UI. It uses `ModelForm`s internally, so your validators and `clean()` rules run ([Chapter 02](02-models.md)).

```mermaid
flowchart LR
    M[Model] --> R[admin.register]
    R --> MA[ModelAdmin<br/>your customisation]
    MA --> UI[List page · Add · Change · Delete · Actions]
```

[↑ Back to Contents](#contents)

---

## 2. Enable and Log In

Already scaffolded by `startproject`:

```python
# settings.py: INSTALLED_APPS includes "django.contrib.admin"
# config/urls.py
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
]
```

```bash
uv run manage.py migrate
uv run manage.py createsuperuser
uv run manage.py runserver        # → http://127.0.0.1:8000/admin/
```

> [!IMPORTANT]
> Only users with `is_staff=True` can enter the admin; what they can _do_ depends on their permissions ([§18](#18-permissions)).

[↑ Back to Contents](#contents)

---

## 3. Registering Models

```python
# wardrobe/admin.py
from django.contrib import admin

from .models import Category, Clothe

admin.site.register(Category)                 # default options
```

With customisation, use the decorator:

```python
@admin.register(Clothe)
class ClotheAdmin(admin.ModelAdmin):
    ...
```

Registering a model that is already registered raises `AlreadyRegistered`.

[↑ Back to Contents](#contents)

---

## 4. The List Page

```python
@admin.register(Clothe)
class ClotheAdmin(admin.ModelAdmin):
    list_display = ("__str__", "type", "category", "is_archived", "created_at")
    list_display_links = ("__str__",)
    list_filter = ("type", "category", "is_archived", "created_at")
    search_fields = ("description", "category__name")      # __ spans relations
    ordering = ("-created_at",)
    date_hierarchy = "created_at"
    list_editable = ("is_archived",)                       # edit inline; not a link column
    list_per_page = 25
    list_select_related = ("category",)                    # avoid N+1 in the list
    empty_value_display = "-"
```

| Option                | Effect                                                            |
| --------------------- | ----------------------------------------------------------------- |
| `list_display`        | Columns. Accepts fields, model methods/properties, admin methods  |
| `list_display_links`  | Which columns link to the edit page                               |
| `list_filter`         | Right-hand sidebar filters                                        |
| `search_fields`       | Search box; `^name` starts-with, `=name` exact                    |
| `date_hierarchy`      | Date drill-down bar                                               |
| `list_editable`       | Edit fields directly in the list (must not also be a link column) |
| `list_select_related` | `select_related` for the list queries                             |

### 4.a Computed columns: `@admin.display`

```python
@admin.register(Clothe)
class ClotheAdmin(admin.ModelAdmin):
    list_display = ("__str__", "category_name", "has_image")

    @admin.display(description="Category", ordering="category__name")
    def category_name(self, obj: Clothe) -> str:
        return obj.category.name

    @admin.display(description="Photo?", boolean=True)
    def has_image(self, obj: Clothe) -> bool:
        return bool(obj.image)
```

`ordering=` makes the column sortable (it needs a real DB field path); `boolean=True` shows ✅/❌ icons.

[↑ Back to Contents](#contents)

---

## 5. The Detail (Add/Change) Page

```python
@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    fieldsets = (
        (None, {"fields": ("title", "slug", "body")}),
        ("Publishing", {"fields": ("is_published", "published_at"), "classes": ("collapse",)}),
        ("Relations", {"fields": ("author", "tags")}),
    )
    readonly_fields = ("created_at", "updated_at")
    prepopulated_fields = {"slug": ("title",)}      # slug auto-fills from title as you type
    autocomplete_fields = ("author",)               # search-as-you-type FK picker
    filter_horizontal = ("tags",)                   # two-pane M2M picker
```

| Option                                  | Effect                                                                      |
| --------------------------------------- | --------------------------------------------------------------------------- |
| `fields`                                | Simple ordered list of fields (use _or_ `fieldsets`)                        |
| `fieldsets`                             | Group fields in titled sections; `"classes": ("collapse",)` folds a section |
| `readonly_fields`                       | Display-only, can include methods; needed to show `auto_now_add` fields     |
| `prepopulated_fields`                   | JS auto-slug (works with a `SlugField`)                                     |
| `autocomplete_fields`                   | Needs `search_fields` on the _related_ model's admin                        |
| `raw_id_fields`                         | Plain ID box + lookup popup, for huge tables                                |
| `filter_horizontal` / `filter_vertical` | Nicer M2M widget                                                            |

> [!NOTE]
> `auto_now` / `auto_now_add` fields are `editable=False`, so they are hidden from the form unless listed in `readonly_fields`.

[↑ Back to Contents](#contents)

---

## 6. Inlines: Edit Related Rows on One Page

```python
class ClotheInline(admin.TabularInline):        # StackedInline = vertical layout
    model = Clothe
    extra = 1                                   # blank rows offered
    min_num = 0
    fields = ("type", "description")
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    inlines = (ClotheInline,)
```

The inline's model needs a `ForeignKey` to the parent. Use `StackedInline` for models with many fields ([Chapter 07 §8](07-signals-and-roles.md#8-role-based-users-with-proxy-models) uses one for profiles).

[↑ Back to Contents](#contents)

---

## 7. Actions: Bulk Operations

```python
from django.contrib import admin, messages


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    actions = ("make_published",)

    @admin.action(description="Mark selected articles as published", permissions=("change",))
    def make_published(self, request, queryset) -> None:
        updated = queryset.update(is_published=True)
        self.message_user(request, f"{updated} article(s) published.", messages.SUCCESS)
```

> [!WARNING]
> `queryset.update()` **bypasses `save()` and signals** ([Chapter 07](07-signals-and-roles.md)). If you need them, loop and call `.save()` instead.

`permissions=("change",)` hides the action from users without that model permission.

[↑ Back to Contents](#contents)

---

## 8. Hooks: Customising Behaviour

Override these `ModelAdmin` methods:

```python
@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs if request.user.is_superuser else qs.filter(author=request.user)

    def save_model(self, request, obj, form, change) -> None:
        if not change:                      # change=False means creating
            obj.author = request.user
        super().save_model(request, obj, form, change)

    def get_readonly_fields(self, request, obj=None):
        return ("slug",) if obj else ()     # slug locked after creation

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "category":
            kwargs["queryset"] = Category.objects.filter(active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def has_delete_permission(self, request, obj=None) -> bool:
        return request.user.is_superuser
```

| Hook                                                    | Use for                                   |
| ------------------------------------------------------- | ----------------------------------------- |
| `get_queryset`                                          | Limit which rows a user sees              |
| `save_model` / `delete_model`                           | Set fields or side effects on save/delete |
| `get_readonly_fields`, `get_fields`, `get_list_display` | Per-request / per-object layouts          |
| `formfield_for_foreignkey` / `_manytomany`              | Filter dropdown choices                   |
| `has_add/change/delete/view_permission`                 | Fine-grained access                       |

[↑ Back to Contents](#contents)

---

## 9. Branding the Site

```python
# config/urls.py (or admin.py)
admin.site.site_header = "Wardrobe Admin"
admin.site.site_title = "Wardrobe"
admin.site.index_title = "Manage your wardrobe"
```

[↑ Back to Contents](#contents)

---

## 10. Admin and Auth

- Users, Groups and permissions live in the admin too; `UserAdmin` is the base to extend for custom user models ([§14](#14-custom-user-model)).
- Admin access = `is_staff` + model permissions (`add_`, `change_`, `delete_`, `view_`). Superusers have all of them.
- Each admin action is recorded in the **History** link on the object page.

[↑ Back to Contents](#contents)

---

## 11. Admin Gotchas

- The admin shows **every row** a user may view. Without `list_select_related` or `list_display` care, large lists can fire many queries.
- Admin edits run validators and `clean()` (through the ModelForm) but **bulk actions don't**.
- Don't expose the admin to customers; build proper views ([Chapter 05 §10](05-forms-and-crud.md#10-full-crud-with-view)).
- Put `ModelAdmin` code in `admin.py`; Django auto-discovers it.

[↑ Back to Contents](#contents)

---

## 12. How Django Auth Works

- **Authentication**: proving identity (login)
- **Authorisation**: deciding what an identity may do (permissions)

The session ID lives in a cookie; the session data lives in the database. On every request Django loads the user and exposes it as `request.user`.

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as Django
    B->>D: POST /login/ (username, password)
    D->>D: authenticate() then login()
    D-->>B: Set-Cookie: sessionid
    B->>D: GET /profile/ (cookie)
    D->>D: load session → request.user
    D-->>B: page for that user
```

[↑ Back to Contents](#contents)

---

## 13. The User Model

Always reference the user model through `get_user_model()` so your code works with custom users:

```python
from django.contrib.auth import get_user_model

User = get_user_model()
```

```python
user.username
user.email
user.first_name, user.last_name
user.password          # hashed; never read as plain text
user.is_active         # False disables login
user.is_staff          # may enter the admin
user.is_superuser      # all permissions
user.date_joined
user.last_login
```

[↑ Back to Contents](#contents)

---

## 14. Custom User Model

> [!WARNING]
> Set this up **before the first migration**. Changing later is very painful. Even if you need nothing extra today, start with a custom user.

```python
# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
```

```python
# settings.py
AUTH_USER_MODEL = "accounts.User"
```

```python
# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Profile", {"fields": ("bio", "avatar")}),)
```

### 14.a `USERNAME_FIELD` and `REQUIRED_FIELDS`

| Attribute         | Purpose                                    | Default      |
| ----------------- | ------------------------------------------ | ------------ |
| `USERNAME_FIELD`  | Field used to identify a user at login     | `"username"` |
| `REQUIRED_FIELDS` | Extra fields `createsuperuser` prompts for | `["email"]`  |

```python
class User(AbstractUser):
    email = models.EmailField(unique=True)      # must be unique if it is USERNAME_FIELD
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]
```

- **Does `username` disappear?** No. `AbstractUser` defines it as a real column. To drop it, extend `AbstractBaseUser` + `PermissionsMixin` and define everything yourself.
- **Does `UserCreationForm` follow `USERNAME_FIELD`?** No. Its `Meta.fields` defaults to `("username",)`; set it yourself: `fields = ("email", "password1", "password2")`.
- **Does it use `REQUIRED_FIELDS`?** No. That only affects the `createsuperuser` prompt.
- **Edit-profile form:** `UserChangeForm` (used by the admin). It includes a read-only password hash unless you list `fields`:

```python
from django.contrib.auth.forms import UserChangeForm


class ProfileEditForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = ("first_name", "last_name", "email")
```

[↑ Back to Contents](#contents)

---

## 15. Login and Logout

### 15.a Built-in views

```python
# urls.py
from django.contrib.auth import views as auth_views
from django.urls import path

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
```

```python
# settings.py
LOGIN_URL = "login"             # where @login_required / LoginRequiredMixin send anonymous users
LOGIN_REDIRECT_URL = "home"     # after login (if no ?next=)
LOGOUT_REDIRECT_URL = "login"   # after logout
```

#### `LoginView`: what `{{ form.as_p }}` gives you

`LoginView` uses **`AuthenticationForm`**, which has exactly two fields:

| Field      | Widget         | Notes                                              |
| ---------- | -------------- | -------------------------------------------------- |
| `username` | text input     | Label follows your `USERNAME_FIELD` (e.g. "Email") |
| `password` | password input |                                                    |

Wrong credentials produce a **non-field error** ("Please enter a correct username and password. Note that both fields may be case-sensitive."), shown via `form.non_field_errors`. There is **no** "remember me" field. The view also puts `next` in the context; the hidden `next` input is **not** part of the form, so add it if you hand-write the template:

```django-html
<!-- accounts/login.html -->
<form method="post">
  {% csrf_token %}
  {{ form.as_p }}
  <input type="hidden" name="next" value="{{ next }}" />
  <button type="submit">Log in</button>
</form>
```

Useful `LoginView` options: `redirect_authenticated_user = True`, `next_page`, `authentication_form` (swap in your own subclass).

#### `LogoutView`: no form, and **POST only**

`LogoutView` has **no form and no fields**. Since Django 5.0 it accepts **POST only** (a GET link no longer logs out, because GET must not change state). A logout "link" must be a small form:

```django-html
<form method="post" action="{% url 'logout' %}">
  {% csrf_token %}
  <button type="submit">Log out</button>
</form>
```

After logout it redirects to `LOGOUT_REDIRECT_URL` (or `next_page`); with neither set it renders `registration/logged_out.html`.

### 15.b Custom login view

When you need more control:

```python
from django.contrib.auth import authenticate, login, logout
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View


class LoginView(View):
    template_name = "accounts/login.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated:
            return redirect("home")
        return render(request, self.template_name)

    def post(self, request: HttpRequest) -> HttpResponse:
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(request, username=username, password=password)
        if user is None:
            return render(request, self.template_name, {"error": "Invalid username or password."})

        login(request, user)
        next_url = request.POST.get("next") or request.GET.get("next") or ""
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect("home")


class LogoutView(View):
    def post(self, request: HttpRequest) -> HttpResponse:
        logout(request)
        return redirect("login")
```

> [!WARNING]
> Never redirect to an unchecked `?next=` value: that is an **open-redirect** vulnerability. `url_has_allowed_host_and_scheme` makes sure it stays on your site.

[↑ Back to Contents](#contents)

---

## 16. Registration

```python
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views import View


class RegisterView(View):
    template_name = "accounts/register.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated:
            return redirect("home")
        return render(request, self.template_name, {"form": UserCreationForm()})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)               # log in immediately
            return redirect("home")
        return render(request, self.template_name, {"form": form})
```

For email or extra fields, subclass the form ([Chapter 05 §9](05-forms-and-crud.md#9-built-in-auth-forms)).

[↑ Back to Contents](#contents)

---

## 17. Protecting Views

### 17.a `LoginRequiredMixin` (preferred)

```python
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View


class ClotheCreateView(LoginRequiredMixin, View):     # mixin FIRST in the bases
    login_url = "/login/"                             # optional override
    redirect_field_name = "next"

    def get(self, request: HttpRequest) -> HttpResponse: ...
    def post(self, request: HttpRequest) -> HttpResponse: ...
```

### 17.b `login_required` with `method_decorator`

Decorators are built for functions. For a class, apply them to `dispatch` so one decorator covers every HTTP method:

```python
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator


@method_decorator(login_required, name="dispatch")
class ClotheCreateView(View):
    ...

@method_decorator(login_required(login_url="/accounts/login/"), name="dispatch")
class ClotheDeleteView(View):
    ...
```

### 17.c Manual check

```python
class ClotheCreateView(View):
    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        if not request.user.is_authenticated:
            return redirect("login")
        return super().dispatch(request, *args, **kwargs)
```

[↑ Back to Contents](#contents)

---

## 18. Permissions

### 18.a Built-in permissions

Django auto-creates four per model: `add_<model>`, `change_<model>`, `delete_<model>`, `view_<model>`.

```python
request.user.has_perm("wardrobe.add_clothe")
request.user.has_perms(["wardrobe.add_clothe", "wardrobe.change_clothe"])
```

```django-html
{% if perms.wardrobe.add_clothe %}
  <a href="{% url 'wardrobe:create' %}">Add item</a>
{% endif %}
```

### 18.b Enforce them

```python
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin


class ClotheCreateView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "wardrobe.add_clothe"
    raise_exception = True            # 403 instead of redirecting to login
```

Decorator form: `@method_decorator(permission_required("wardrobe.add_clothe", raise_exception=True), name="dispatch")`.

### 18.c Custom permissions

```python
class Clothe(models.Model):
    ...

    class Meta:
        permissions = (
            ("can_archive_clothe", "Can archive clothing items"),
            ("can_export_wardrobe", "Can export wardrobe to CSV"),
        )
```

```python
request.user.has_perm("wardrobe.can_archive_clothe")
```

[↑ Back to Contents](#contents)

---

## 19. The `request.user` Object

```python
user = request.user

user.is_authenticated    # True for logged-in users
user.is_anonymous
user.is_active, user.is_staff, user.is_superuser
user.username, user.email
user.get_full_name()     # "Ada Lovelace"
user.get_short_name()    # "Ada"
user.has_perm("app.codename")
user.has_module_perms("wardrobe")     # any permission in the app
```

In templates `user` comes from the `auth` context processor:

```django-html
{% if user.is_authenticated %}
  Hello, {{ user.username }}!
  <form method="post" action="{% url 'logout' %}">
    {% csrf_token %}
    <button>Log out</button>
  </form>
{% else %}
  <a href="{% url 'login' %}">Log in</a>
{% endif %}
```

[↑ Back to Contents](#contents)

---

## 20. Password Management

```python
from django.contrib.auth import update_session_auth_hash

user.set_password("new_secure_password")
user.save()
update_session_auth_hash(request, user)     # keep the user logged in after the change
```

Built-in change / reset flow:

```python
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("password/change/", auth_views.PasswordChangeView.as_view(), name="password_change"),
    path("password/change/done/", auth_views.PasswordChangeDoneView.as_view(), name="password_change_done"),
    path("password/reset/", auth_views.PasswordResetView.as_view(), name="password_reset"),
    path("password/reset/done/", auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("password/reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("password/reset/complete/", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
]
```

These need templates named after the view (e.g. `registration/password_reset_form.html`); override `template_name` to change the path. Reset emails need working email settings ([Chapter 08 §16](08-caching-email-and-tasks.md#16-password-reset-emails)).

[↑ Back to Contents](#contents)

---

## 21. Checkpoint ✅

- [ ] I can enable the admin and create a superuser
- [ ] I can customise `list_display`, filters, search and ordering
- [ ] I can group fields with `fieldsets` and edit children with an inline
- [ ] I can write a bulk action and a computed column
- [ ] I know which hooks restrict what a user can see and do
- [ ] I can set up login, logout (POST!) and registration
- [ ] I know which fields `AuthenticationForm` provides and that `LogoutView` has none
- [ ] I can protect a view with mixins, permissions or `UserPassesTestMixin`

**Next →** [Chapter 07: Signals and Role-Based Users](07-signals-and-roles.md)

🏠 [Home](README.md) · ◀ [Forms and CRUD](05-forms-and-crud.md) · [Signals and Roles](07-signals-and-roles.md) ▶
