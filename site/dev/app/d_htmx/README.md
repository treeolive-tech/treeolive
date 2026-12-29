<!-- ramani: site/dev/app/d_htmx/README.md -->

⬅️ [Back to Learning Home](../../README.md)

<div align="center">

# ⚡ Learn HTMX with Django

**From "what is hypermedia?" to boosted navigation, streaming and production habits, one chapter at a time.**

![HTMX](https://img.shields.io/badge/HTMX-4.0-3D72D7)
![Django](https://img.shields.io/badge/Django-6.1%2B-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)
![Chapters](https://img.shields.io/badge/Chapters-7-blue)
![Level](https://img.shields.io/badge/Level-Beginner%20%E2%86%92%20Advanced-success)

</div>

---

## 🗺️ Learning Path

Read in order. Each chapter builds on the ones before it, and all of them build on the [Django guide](../b_django/README.md).

```mermaid
flowchart LR
    subgraph F[🌱 Foundations]
        A[01 Getting Started] --> B[02 Requests and Triggers] --> C[03 Targets and Swapping]
    end
    subgraph B2[🌿 Building Features]
        D[04 Forms and Validation] --> E[05 Common Patterns]
    end
    subgraph M[🌳 Mastery]
        G[06 Headers and Events] --> H[07 Production]
    end
    C --> D
    E --> G
```

| Stage                            | You can…                                                                                                                                         |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| 🌱 **Foundations** (01–03)       | Explain the hypermedia idea, wire HTMX into Django, fire requests from any element, and choose exactly where and how the response lands          |
| 🌿 **Building features** (04–05) | Validate forms inline, build full CRUD without page reloads, and write the classic patterns: live search, click-to-edit, infinite scroll, modals |
| 🌳 **Mastery** (06–07)           | Talk to the browser with headers and events, boost whole-site navigation, handle history, caching, auth, security and tests                      |

---

## 📚 Contents

| #   | Chapter                                              | Level | Key topics                                                                                                 |
| --- | ---------------------------------------------------- | ----- | ---------------------------------------------------------------------------------------------------------- |
| 01  | [Getting Started](01-getting-started.md)             | 🌱    | Hypermedia, the request cycle, `django-htmx`, loading HTMX 4, CSRF, your first `hx-get`                    |
| 02  | [Requests and Triggers](02-requests-and-triggers.md) | 🌱    | `hx-get/post/put/patch/delete`, `hx-trigger` and modifiers, `hx-include`, `hx-vals`, indicators, `hx-sync` |
| 03  | [Targets and Swapping](03-targets-and-swapping.md)   | 🌱🌿  | `hx-target`, `hx-swap`, morphing, `hx-select`, out-of-band swaps, `<hx-partial>`, Django template partials |
| 04  | [Forms and Validation](04-forms-and-validation.md)   | 🌿    | Inline errors, `hx-status`, redirects, CRUD with `ModelForm`, `hx-validate`, file uploads                  |
| 05  | [Common Patterns](05-common-patterns.md)             | 🌿    | Live search, click-to-edit, infinite scroll, pagination, modals, tabs, polling, lazy loading               |
| 06  | [Headers and Events](06-headers-and-events.md)       | 🌳    | `request.htmx`, `HX-Trigger`, `HX-Retarget`, `HX-Reswap`, client events, Django messages                   |
| 07  | [Production](07-production.md)                       | 🌳    | `hx-boost`, history, caching and `Vary`, auth, security, testing, extensions (SSE), checklist              |

---

## 🧭 How to Use These Notes

- **Boxes:** > [!NOTE] background, > [!TIP] shortcuts, > [!WARNING] pitfalls, > [!IMPORTANT] must-knows.
- **Every chapter** starts with _What you'll learn_ and a _Contents_ list, and ends with a ✅ _Checkpoint_ you can use to self-test.
- **Run the code.** Keep the `wardrobe-site` project from [Django Chapter 01](../b_django/01-getting-started.md) open and type the examples.
- **Running examples:** `Clothe` / `Category` (wardrobe), the same models as the Django guide.

## 📏 Conventions

All commands use [`uv`](https://docs.astral.sh/uv/): `uv add <package>`, `uv run manage.py <command>`.

| Convention                                                | Why                                                    |
| --------------------------------------------------------- | ------------------------------------------------------ |
| **HTMX 4.0.2**, pinned to an exact version                | Every example behaves the same on every machine        |
| **Python 3.14+**, Django **6.1+**                         | Same baseline as the rest of the notes                 |
| Inheritance is always explicit: `hx-target:inherited="…"` | HTMX 4 no longer inherits attributes implicitly        |
| Views are `django.views.View` classes                     | One consistent style across every guide                |
| Partial templates start with `_` (`_clothe_row.html`)     | Marks fragments that are never rendered as whole pages |
| Tuples for class attributes                               | Keeps `ruff` (`RUF012`) happy                          |

---

## 🔗 Official References

- [HTMX documentation](https://four.htmx.org/docs)
- [HTMX patterns](https://four.htmx.org/patterns) (worked examples)
- [HTMX reference](https://four.htmx.org/reference) (every attribute, header, event and config key)
- [`django-htmx`](https://django-htmx.readthedocs.io/)
