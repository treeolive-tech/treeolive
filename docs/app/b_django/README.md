<!-- ramani: docs/app/b_django/README.md -->
⬅️ [Back to Learning Home](../../README.md)

<div align="center">

# 🌿 Learn Django

**From "what is a view?" to roles, signals and reactive UIs, one chapter at a time.**

![Django](https://img.shields.io/badge/Django-6.1%2B-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)
![Chapters](https://img.shields.io/badge/Chapters-10-blue)
![Level](https://img.shields.io/badge/Level-Beginner%20%E2%86%92%20Advanced-success)

</div>

---

## 🗺️ Learning Path

Read in order. Each chapter builds on the ones before it.

```mermaid
flowchart LR
    subgraph F[🌱 Foundations]
        A[01 Getting Started] --> B[02 Models] --> C[03 Migrations and QuerySets] --> D[04 URLs, Views and Templates]
    end
    subgraph B2[🌿 Building Features]
        E[05 Forms, CRUD and Pagination] --> G[06 Admin and Authentication]
    end
    subgraph M[🌳 Mastery]
        H[07 Signals and Roles] --> I[08 Caching, Email and Tasks] --> J[09 Commands, Checks and CLI] --> K[10 Datastar]
    end
    D --> E
    G --> H
```

| Stage                                | You can…                                                                                                                                       |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 🌱 **Foundations** (01–04)           | Scaffold a project, define data, migrate, query it efficiently, route a URL and render a page                                                  |
| 🌿 **Building features** (05–06)     | Handle user input, build full CRUD with pagination, run an admin, log users in and control what they may do                                    |
| 🌳 **Mastery** (07–10)               | Decouple with signals, build roles, cache, send email, run background tasks, write commands and checks, ship a standalone CLI, build reactive pages with Datastar |

---

## 📚 Contents

| #   | Chapter                                                          | Level | Key topics                                                                                                                       |
| --- | ---------------------------------------------------------------- | ----- | -------------------------------------------------------------------------------------------------------------------------------- |
| 01  | [Getting Started](01-getting-started.md)                         | 🌱    | MTV, project vs app, settings, first page                                                                                        |
| 02  | [Models](02-models.md)                                           | 🌱    | Fields, options, choices, `pk` vs `id`, relationships, `Meta`, `save()`/`clean()`, validators                                    |
| 03  | [Migrations and QuerySets](03-migrations-and-querysets.md)       | 🌱🌿  | Migrations, built-in commands, CRUD via ORM, lookups, `Q`/`F`, aggregation, N+1, managers, transactions, data migrations, JSON fixtures |
| 04  | [URLs, Views and Templates](04-urls-views-and-templates.md)      | 🌱    | `path()`, converters, `View` classes, request/response, JSON, context, inheritance, tags, filters, custom tags, partials         |
| 05  | [Forms, CRUD and Pagination](05-forms-and-crud.md)               | 🌿    | `Form`/`ModelForm`, widgets, validation, dynamic choices, CRUD with `View` and generic CBVs, messages, pagination, protecting views |
| 06  | [Admin and Authentication](06-admin-and-authentication.md)       | 🌿🌳  | `ModelAdmin`, inlines, actions, hooks, custom user, login/logout, permissions, passwords                                         |
| 07  | [Signals and Role-Based Users](07-signals-and-roles.md)          | 🌳    | `post_save`, `m2m_changed`, `on_commit`, custom signals, proxy-model roles, groups, profiles                                     |
| 08  | [Caching, Email and Tasks](08-caching-email-and-tasks.md)        | 🌳    | `CACHES`, `cache_page`, invalidation, `MAILERS`, `send_mail`, HTML email, `@task`, `enqueue`, results                            |
| 09  | [Commands, System Checks and CLI](09-commands-checks-and-cli.md) | 🌳    | Custom commands, `call_command`, `check --deploy`, custom checks, minimal settings, colors, `uv` packaging                      |
| 10  | [Datastar](10-datastar.md)                                       | 🌳    | Signals, SSE views, live search, inline CRUD, CSRF                                                                               |

---

## 🧭 How to Use These Notes

- **Boxes:** > [!NOTE] background, > [!TIP] shortcuts, > [!WARNING] pitfalls, > [!IMPORTANT] must-knows.
- **Every chapter** starts with _What you'll learn_ and a _Contents_ list, and ends with a ✅ _Checkpoint_ you can use to self-test.
- **Run the code.** Keep a scratch project open (`startproject` in [Chapter 01](01-getting-started.md)) and type the examples.
- **Running examples:** `Clothe`/`Category` (wardrobe), `Article`/`Tag` (blog), `Teacher`/`Pupil` (auth).

## 📏 Conventions

All commands use [`uv`](https://docs.astral.sh/uv/): `uv add <package>`, `uv run manage.py <command>`.

| Convention                                                          | Why                                                                      |
| ------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| **Python 3.14+**, Django **6.1+**                                   | No legacy workarounds                                                    |
| Views are `django.views.View` classes                               | One consistent style; generic CBVs shown when the topic is generic views |
| Tuples for class attributes (`fields`, `list_display`, `ordering`…) | Keeps `ruff` (`RUF012`) happy                                            |

---

## 🔗 Official References

- [Django documentation](https://docs.djangoproject.com/en/stable/)
- [Django release notes](https://docs.djangoproject.com/en/stable/releases/)
- [Datastar](https://data-star.dev/)
