<!-- ramani: site/dev/app/b_django/01-getting-started.md -->
🏠 [Home](README.md) · [Models](02-models.md) ▶

# 🚀 Django: Getting Started

> [!NOTE]
> **Chapter 01 · 🌱 Beginner.** Start here if you have never touched Django. No prior knowledge assumed beyond basic Python.

**🎯 What you'll learn**

- What Django is and how a request travels through it
- The difference between a _project_ and an _app_
- How to scaffold, configure and run a Django site
- The conventions every later chapter follows

## Contents

- [1. What is Django?](#1-what-is-django)
  - [1.a The request lifecycle](#1a-the-request-lifecycle)
  - [1.b MTV, Django's flavour of MVC](#1b-mtv-djangos-flavour-of-mvc)
- [2. Setting Up](#2-setting-up)
  - [2.a Install with `uv`](#2a-install-with-uv)
  - [2.b Project vs app](#2b-project-vs-app)
  - [2.c Create a project and an app](#2c-create-a-project-and-an-app)
  - [2.d Register the app](#2d-register-the-app)
  - [2.e Three names that are easy to confuse](#2e-three-names-that-are-easy-to-confuse)
  - [2.f Optional: apps in a subfolder](#2f-optional-apps-in-a-subfolder)
- [3. Settings Essentials](#3-settings-essentials)
- [4. Hello, Django: Your First Page](#4-hello-django-your-first-page)
- [5. Conventions Used in These Notes](#5-conventions-used-in-these-notes)
- [6. Checkpoint ✅](#6-checkpoint-)

---

## 1. What is Django?

Django is a "batteries-included" Python web framework. It ships an ORM (database layer), URL routing, templating, forms, authentication, an admin panel, security protections (CSRF, XSS, SQL-injection safe queries) and more, so you write your _application_, not the plumbing.

> [!IMPORTANT]
> These notes target **Python 3.14+** and **Django 6.1+**, and use [`uv`](https://docs.astral.sh/uv/) for everything. Always check the [release notes](https://docs.djangoproject.com/en/stable/releases/) for the Python versions your Django version supports.

### 1.a The request lifecycle

Every page you will ever build follows the same loop:

```mermaid
flowchart LR
    B([🌐 Browser]) -->|HTTP request| U[urls.py<br/>URL dispatcher]
    U -->|matches a pattern| V[views.py<br/>View]
    V <-->|queries| M[(models.py<br/>Database)]
    V -->|context dict| T[Template<br/>*.html]
    T -->|rendered HTML| R[HttpResponse]
    R --> B
```

| Step                | Who does it        | Covered in                                                     |
| ------------------- | ------------------ | -------------------------------------------------------------- |
| Match URL to a view | `urls.py`          | [Chapter 04](04-urls-views-and-templates.md)                             |
| Fetch / save data   | Models + QuerySets | [Chapter 02](02-models.md), [Chapter 03 §3](03-migrations-and-querysets.md#3-how-querysets-work) |
| Validate user input | Forms              | [Chapter 05](05-forms-and-crud.md)                                      |
| Build the HTML      | Templates          | [Chapter 04 §8](04-urls-views-and-templates.md#8-how-templates-work)                                  |

### 1.b MTV, Django's flavour of MVC

| Classic MVC | Django       | Job                                    |
| ----------- | ------------ | -------------------------------------- |
| Model       | **Model**    | Data and business rules                |
| View        | **Template** | What the user sees                     |
| Controller  | **View**     | Receives a request, returns a response |

> [!TIP]
> The word _view_ trips everyone up. In Django a **view is Python code** (the controller); the **template is the HTML**.

[↑ Back to Contents](#contents)

---

## 2. Setting Up

### 2.a Install with `uv`

```bash
uv init wardrobe-site --python 3.14   # new project with its own pinned Python
cd wardrobe-site
uv add "django>=6.1"                  # records the dependency and installs it
uv run django-admin --version
```

### 2.b Project vs app

| Term        | What it is                                                       | Example                  |
| ----------- | ---------------------------------------------------------------- | ------------------------ |
| **Project** | The whole site: settings, root URLs, deployment config           | `config/`                |
| **App**     | One self-contained feature with its own models, views, templates | `wardrobe/`, `accounts/` |

A project contains many apps. A well-made app can be dropped into another project.

### 2.c Create a project and an app

> [!TIP]
> `uv run <command>` runs the command inside the project's environment, so you never activate a virtualenv. Every `manage.py` command in these notes is written as `uv run manage.py <command>`.

```bash
uv run django-admin startproject config .      # the trailing dot avoids a nested folder
uv run manage.py startapp wardrobe
```

```
.
├── manage.py                 # command-line entry point
├── config/                   # the project package
│   ├── settings.py           # all configuration
│   ├── urls.py               # root URL table
│   ├── asgi.py               # async server entry point
│   └── wsgi.py               # sync server entry point
└── wardrobe/                 # your app
    ├── migrations/           # database change history
    ├── admin.py              # admin registrations
    ├── apps.py               # app configuration
    ├── models.py             # data layer
    ├── views.py              # request handlers
    └── tests.py
```

You will add `urls.py`, `forms.py`, `signals.py`, and `templates/wardrobe/` as the app grows.

### 2.d Register the app

```python
# config/settings.py
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "wardrobe",                     # ← your app
]
```

> [!WARNING]
> An unregistered app is invisible to Django: no migrations, no admin, no template lookup.

### 2.e Three names that are easy to confuse

> [!NOTE]
> If you followed [§2.c](#2c-create-a-project-and-an-app), your `apps.py` says `name = "wardrobe"`. **That is correct, keep it.** The `"app.wardrobe"` below is for a `wardrobe` app installed inside an `app/` folder ([§2.f](#2f-optional-apps-in-a-subfolder)).

| Name              | Where     | Purpose                                     | App at root (§2.c) | App in `app/` (§2.f) |
| ----------------- | --------- | ------------------------------------------- | ------------------ | -------------------- |
| `AppConfig.name`  | `apps.py` | Python import path                          | `"wardrobe"`       | `"app.wardrobe"`     |
| `AppConfig.label` | `apps.py` | Short id for migrations, admin, permissions | `"wardrobe"`       | `"wardrobe"`         |
| `app_name`        | `urls.py` | URL namespace for `reverse()` / `{% url %}` | `"wardrobe"`       | `"wardrobe"`         |

`label` defaults to the last segment of `name`, so you rarely need to set it.

```python
# app/wardrobe/apps.py  (subfolder layout)
from django.apps import AppConfig


class WardrobeConfig(AppConfig):
    name = "app.wardrobe"     # must match the INSTALLED_APPS entry
    label = "wardrobe"        # optional, already the default
```

### 2.f Optional: apps in a subfolder

Use this **instead of** the `startapp` command in §2.c to keep your apps together in one folder. If `wardrobe` already exists, Django refuses to create it again.

```bash
uv run manage.py startapp wardrobe app/wardrobe   # app name, then destination folder
touch app/__init__.py                             # makes app/ a Python package
```

```
.
├── manage.py
├── config/
└── app/
    ├── __init__.py           # ← you add this
    └── wardrobe/
        ├── migrations/
        ├── apps.py
        └── ...               # same files as in §2.c
```

Django does only part of the job:

| Task                                                                       | Who does it                                       |
| -------------------------------------------------------------------------- | ------------------------------------------------- |
| Create `app/` and `app/wardrobe/`                                          | ✅ Django (6.0+), so no `mkdir` or `cd` is needed |
| Add `app/__init__.py`                                                      | ✍️ You                                            |
| Change `name` in `apps.py` from `"wardrobe"` to `"app.wardrobe"`           | ✍️ You                                            |
| Add `"app.wardrobe"` (not `"wardrobe"`) to `INSTALLED_APPS` ([§2.d](#2d-register-the-app)) | ✍️ You                            |

> [!WARNING]
>
> - **Old `name`:** you get `ImproperlyConfigured: Cannot import 'wardrobe'. Check that 'app.wardrobe.apps.WardrobeConfig.name' is correct.`
> - **No `app/__init__.py`:** `check` still passes, but a plain `uv run manage.py test` won't find the app's tests.
> - **Short destination:** `startapp wardrobe app` puts the app's files directly in `app/`. End the path with `/wardrobe`.

> [!TIP]
> The rest of these notes keep apps at the root. With the subfolder layout, import paths gain the `app.` prefix, for example `include("app.wardrobe.urls")`. The label stays `wardrobe`, so migration commands don't change.

[↑ Back to Contents](#contents)

---

## 3. Settings Essentials

`config/settings.py` is plain Python. The settings you meet first:

| Setting                           | Purpose                                  | Note                                             |
| --------------------------------- | ---------------------------------------- | ------------------------------------------------ |
| `SECRET_KEY`                      | Cryptographic signing                    | Never commit the real one; load from environment |
| `DEBUG`                           | Detailed error pages                     | `False` in production, always                    |
| `ALLOWED_HOSTS`                   | Hostnames Django will serve              | Required when `DEBUG = False`                    |
| `INSTALLED_APPS`                  | Enabled apps                             | See above                                        |
| `DATABASES`                       | Database connection                      | SQLite by default                                |
| `TEMPLATES`                       | Template engine config                   | [Chapter 04 §8](04-urls-views-and-templates.md#8-how-templates-work)                    |
| `STATIC_URL`, `STATIC_ROOT`       | CSS/JS/images                            | `collectstatic` gathers into `STATIC_ROOT`       |
| `MEDIA_URL`, `MEDIA_ROOT`         | User uploads (`ImageField`, `FileField`) | Separate from static files                       |
| `TIME_ZONE`, `USE_TZ`             | Time handling                            | Keep `USE_TZ = True`                             |
| `MAILERS`, `DEFAULT_FROM_EMAIL`   | How email is sent, and from whom         | [Chapter 08 §9](08-caching-email-and-tasks.md#9-how-django-sends-email)                        |
| `AUTH_USER_MODEL`                 | Custom user model                        | [Chapter 06 §14](06-admin-and-authentication.md#14-custom-user-model)               |
| `LOGIN_URL`, `LOGIN_REDIRECT_URL` | Auth redirects                           | [Chapter 06 §15](06-admin-and-authentication.md#15-login-and-logout)               |

```python
# config/settings.py
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
```

[↑ Back to Contents](#contents)

---

## 4. Hello, Django: Your First Page

Five small files make a working page. This is the template for everything that follows.

**① View**: `wardrobe/views.py`

```python
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views import View


class HomeView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "wardrobe/home.html", {"name": "Ada"})
```

**② App URLs**: `wardrobe/urls.py`

```python
from django.urls import path

from . import views

app_name = "wardrobe"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
]
```

**③ Root URLs**: `config/urls.py`

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("wardrobe.urls")),
]
```

**④ Template**: `wardrobe/templates/wardrobe/home.html`

```django-html
<h1>Hello, {{ name }}!</h1>
```

**⑤ Run it**

```bash
uv run manage.py migrate        # create Django's built-in tables
uv run manage.py runserver      # → http://127.0.0.1:8000/
```

[↑ Back to Contents](#contents)

---

## 5. Conventions Used in These Notes

| Convention                                                                                               | Why                                                                             |
| -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| **Python 3.14+**, Django **6.1+** only                                                                                     | No legacy workarounds                                                           |
| Views are `django.views.View` subclasses with `get()`/`post()`/…                                         | One consistent style; generic views (`ListView`…) used only when taught as such |
| Class attributes like `fields`, `list_display`, `ordering` are **tuples**                                | Satisfies `ruff` rule `RUF012` (mutable class attributes)                       |
| Running examples: `Clothe` / `Category` (wardrobe), `Article` / `Tag` (blog), `Teacher` / `Pupil` (auth) | Familiar domains, no distractions                                               |
| Type hints on views and methods                                                                          | Better editor help                                                              |

> [!TIP]
> If `ruff` still flags a dict class attribute such as `widgets = {...}`, annotate it with `typing.ClassVar` or ignore `RUF012` for those files. Also exclude `*/migrations/*` from linting, since those files are generated.

[↑ Back to Contents](#contents)

---

## 6. Checkpoint ✅

- [ ] I can explain _project_ vs _app_
- [ ] I can trace a request: URL → view → template → response
- [ ] I ran `startproject`, `startapp`, `migrate`, `runserver`
- [ ] I know that `AppConfig.name`, `label` and `app_name` are three different things

**Next →** [Chapter 02: Models](02-models.md)

🏠 [Home](README.md) · [Models](02-models.md) ▶
