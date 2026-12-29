<!-- ramani: site/dev/app/b_django/03-migrations-and-querysets.md -->
🏠 [Home](README.md) · ◀ [Models](02-models.md) · [URLs, Views and Templates](04-urls-views-and-templates.md) ▶

# 🔧 Django: Migrations and QuerySets

> [!NOTE]
> **Chapter 03 · 🌱 Beginner → 🌿 Intermediate.** Models describe your data; migrations apply that description to the database; QuerySets read and write it, in Python instead of SQL.

**🎯 What you'll learn**

- The model → migration → database workflow, and the built-in `manage.py` commands
- How QuerySets work (lazy, chainable, cached); create, read, update, delete; lookups; `Q` and `F`
- Aggregation and annotation; killing N+1 queries; custom managers; transactions
- Data migrations, reversing migrations safely, and JSON fixtures for seeding and testing

## Contents

- [1. Migrations](#1-migrations)
  - [1.a Everyday commands](#1a-everyday-commands)
  - [1.b Best practices](#1b-best-practices)
- [2. Built-in Commands](#2-built-in-commands)
- [3. How QuerySets Work](#3-how-querysets-work)
- [4. Creating Objects](#4-creating-objects)
- [5. Reading Objects](#5-reading-objects)
  - [5.a Lookups](#5a-lookups)
- [6. Ordering and Slicing](#6-ordering-and-slicing)
- [7. Q Objects: OR, AND, NOT](#7-q-objects-or-and-not)
- [8. Updating Objects](#8-updating-objects)
- [9. Deleting Objects](#9-deleting-objects)
- [10. `F()`: Reference a Column's Current Value](#10-f-reference-a-columns-current-value)
- [11. Aggregation and Annotation](#11-aggregation-and-annotation)
- [12. Shaping Output](#12-shaping-output)
- [13. Reducing Database Queries](#13-reducing-database-queries)
  - [13.a The N+1 problem](#13a-the-n1-problem)
  - [13.b `select_related`: SQL JOIN, for single-object relations](#13b-select_related-sql-join-for-single-object-relations)
  - [13.c `prefetch_related`: two bulk queries, for multi-object relations](#13c-prefetch_related-two-bulk-queries-for-multi-object-relations)
  - [13.d `FETCH_PEERS`: lazy N+1 fix](#13d-fetch_peers-lazy-n1-fix)
  - [13.e Partial loading](#13e-partial-loading)
- [14. Managers and Custom QuerySets](#14-managers-and-custom-querysets)
  - [14.a On a normal model](#14a-on-a-normal-model)
  - [14.b On a proxy model](#14b-on-a-proxy-model)
- [15. Transactions](#15-transactions)
- [16. Data Migrations](#16-data-migrations)
- [17. Reversing Migrations](#17-reversing-migrations)
  - [17.a `RunPython.noop`: "nothing to undo"](#17a-runpythonnoop-nothing-to-undo)
- [18. Fixtures](#18-fixtures)
  - [18.a Location](#18a-location)
  - [18.b Format](#18b-format)
  - [18.c Dump and load](#18c-dump-and-load)
  - [18.d In tests](#18d-in-tests)
- [19. Checkpoint ✅](#19-checkpoint-)

---

## 1. Migrations

A migration is a Python file recording one set of schema changes. Every model change (new field, removed field, changed `max_length`, new model) needs one.

```mermaid
flowchart LR
    A[Edit models.py] --> B[makemigrations<br/>writes a migration file]
    B --> C[migrate<br/>runs it on the DB]
    C --> D[(Database in sync)]
```

### 1.a Everyday commands

```bash
uv run manage.py makemigrations                       # generate from model changes
uv run manage.py makemigrations --name add_published_field
uv run manage.py migrate                              # apply pending migrations
uv run manage.py showmigrations                       # list applied / pending
uv run manage.py sqlmigrate wardrobe 0001             # preview the SQL (dry run)
uv run manage.py squashmigrations wardrobe 0001 0010  # merge into one file
```

`squashmigrations wardrobe 0001 0010` creates `0001_squashed_0010.py`. The originals stay, marked as replaced. Delete them once every environment has run the squash.

### 1.b Best practices

- Commit migration files to version control.
- Never edit an **applied** migration in production; generate a new one.
- Review generated migrations before applying them (renames can look like delete + add).
- Exclude `*/migrations/*` from linters like `ruff`; the files are generated.

[↑ Back to Contents](#contents)

---

## 2. Built-in Commands

Run with `uv run manage.py <command>`. List them all with `uv run manage.py help`.

| Command                          | What it does                                                           |
| -------------------------------- | ---------------------------------------------------------------------- |
| `startproject` / `startapp`      | Scaffold a project (`django-admin`) or an app                          |
| `runserver`                      | Development server                                                     |
| `makemigrations`                 | Create migration files                                                 |
| `migrate`                        | Apply or reverse migrations                                            |
| `showmigrations`                 | Migration status                                                       |
| `sqlmigrate app 0001`            | Print a migration's SQL                                                |
| `squashmigrations app 0001 0010` | Merge migrations                                                       |
| `createsuperuser`                | Create an admin account                                                |
| `changepassword <user>`          | Change a user's password                                               |
| `shell`                          | Interactive Python shell with Django loaded (models are auto-imported) |
| `dbshell`                        | Open the database client (`psql`, `sqlite3`…)                          |
| `flush`                          | Delete all data, keep schema                                           |
| `dumpdata` / `loaddata`          | Export / import fixtures                                               |
| `inspectdb`                      | Generate models from an existing database                              |
| `check`                          | Validate project configuration                                         |
| `check --deploy`                 | Production-readiness checklist                                         |
| `collectstatic`                  | Gather static files into `STATIC_ROOT`                                 |
| `test`                           | Run the test suite                                                     |
| `diffsettings`                   | Show settings that differ from defaults                                |
| `sendtestemail`                  | Verify email configuration ([Chapter 08 §9](08-caching-email-and-tasks.md#9-how-django-sends-email))                 |

```bash
uv run manage.py shell
```

```python
>>> Article.objects.create(title="Test", body="Hello")
>>> Article.objects.count()
```

> [!NOTE]
> `flush` is `DELETE FROM` on every table. It does **not** drop tables or undo migrations. `inspectdb > models.py` gives a _starting point_, not production-ready code.

[↑ Back to Contents](#contents)

---

## 3. How QuerySets Work

`Model.objects` is the **manager**. Calling `.filter()` etc. on it returns a **QuerySet**, a description of a query that has not run yet.

```python
qs = Article.objects.filter(is_published=True)   # no SQL yet
qs = qs.order_by("-created_at")                  # still no SQL
for article in qs:                               # SQL runs here
    ...
```

| Property      | Meaning                                                                                         |
| ------------- | ----------------------------------------------------------------------------------------------- |
| **Lazy**      | SQL runs only when results are needed: iteration, `list()`, `len()`, `bool()`, indexing, `repr` |
| **Chainable** | Each method returns a new QuerySet, so you can keep refining                                    |
| **Cached**    | Once evaluated, re-iterating the _same_ object reuses the results                               |

[↑ Back to Contents](#contents)

---

## 4. Creating Objects

```python
article = Article.objects.create(title="Hello", body="World")

# Instantiate first when you need full_clean() (create() skips validators)
article = Article(title="Hello", body="World")
article.full_clean()
article.save()

# Fetch or create. Returns (instance, created)
article, created = Article.objects.get_or_create(
    slug="hello-world",
    defaults={"title": "Hello World", "body": "..."},   # used only on creation
)

article, created = Article.objects.update_or_create(
    slug="hello-world",
    defaults={"title": "Updated", "body": "New body"},
)

# Insert many rows in one query (skips save() and signals)
Article.objects.bulk_create([Article(title=f"Article {i}") for i in range(100)])
```

[↑ Back to Contents](#contents)

---

## 5. Reading Objects

```python
Article.objects.all()
Article.objects.filter(is_published=True, author=request.user)   # AND
Article.objects.exclude(is_published=False)

article = Article.objects.get(pk=1)       # raises DoesNotExist / MultipleObjectsReturned
article = Article.objects.filter(is_published=True).first()   # None if empty
Article.objects.filter(slug="hello").exists()                  # cheap True/False
Article.objects.filter(is_published=True).count()              # cheaper than len(qs)
```

In views, prefer `get_object_or_404(Article, pk=pk)`: it returns a proper 404 instead of a 500 ([Chapter 04](04-urls-views-and-templates.md)).

### 5.a Lookups

`field__lookup` becomes a SQL operator:

```python
# Comparison
Article.objects.filter(view_count__gt=100)      # >
Article.objects.filter(view_count__gte=100)     # >=
Article.objects.filter(view_count__lt=10)
Article.objects.filter(view_count__lte=10)

# Null checks
Article.objects.filter(published_at__isnull=True)

# Strings
Article.objects.filter(title__contains="Django")     # case-sensitive
Article.objects.filter(title__icontains="django")    # case-insensitive
Article.objects.filter(title__startswith="How")
Article.objects.filter(title__istartswith="how")

# Sets and ranges
Article.objects.filter(status__in=["draft", "review"])
Article.objects.filter(price__range=(10, 50))

# Date parts
Article.objects.filter(created_at__year=2024)
Article.objects.filter(created_at__month=6)

# Span relationships with __ (a SQL JOIN)
Article.objects.filter(author__username="kevin")
Article.objects.filter(tags__name__icontains="django")
```

> [!NOTE]
> Don't confuse `__` (JOIN traversal in queries) with the `_id` suffix (reading the raw FK column off an already-loaded object, e.g. `clothe.category_id`).

[↑ Back to Contents](#contents)

---

## 6. Ordering and Slicing

```python
Article.objects.order_by("title")                              # ascending
Article.objects.order_by("-created_at")                        # descending / newest first
Article.objects.order_by("author__last_name", "-created_at")   # multiple
Article.objects.order_by("?")                                  # random; avoid on large tables

Article.objects.all()[:10]       # LIMIT 10
Article.objects.all()[10:20]     # LIMIT 10 OFFSET 10   (negative indexes unsupported)
```

[↑ Back to Contents](#contents)

---

## 7. Q Objects: OR, AND, NOT

Keyword arguments in `.filter()` only express **AND**. Use `Q` for **OR** and **NOT**.

```python
from django.db.models import Q

# OR
Article.objects.filter(Q(title__icontains="django") | Q(title__icontains="python"))

# NOT
Article.objects.filter(~Q(is_published=True))

# Grouping with parentheses
Article.objects.filter(
    Q(is_published=True) & (Q(title__icontains="django") | Q(title__icontains="python"))
)

# Mixing with keyword args: Q objects must come first
Article.objects.filter(
    Q(title__icontains="django") | Q(title__icontains="python"),
    author=request.user,
)
# WHERE (title ILIKE '%django%' OR title ILIKE '%python%') AND author_id = <id>
```

The same `Q` syntax powers `CheckConstraint` ([Chapter 02](02-models.md)).

[↑ Back to Contents](#contents)

---

## 8. Updating Objects

```python
# One instance: runs save(), validators you call yourself via full_clean()
article = Article.objects.get(pk=1)
article.title = "Updated Title"
# article.save()                           # UPDATE whole table
article.save(update_fields=["title"])      # UPDATE only this column (cheaper)

# Whole QuerySet: ONE SQL UPDATE, bypasses save() and therefore signals (pre_save and post_save)
Article.objects.filter(is_published=False).update(is_published=True)

# Many instances, few queries (also bypasses save() and therefore signals)
articles = list(Article.objects.filter(is_published=False))
for article in articles:
    article.is_published = True
Article.objects.bulk_update(articles, ["is_published"])
```

[↑ Back to Contents](#contents)

---

## 9. Deleting Objects

```python
Article.objects.get(pk=1).delete()
Article.objects.filter(is_published=False).delete()
# Returns (total_deleted, {"blog.Article": 3})
```

`on_delete` rules on foreign keys decide what else is deleted ([Chapter 02](02-models.md)).

[↑ Back to Contents](#contents)

---

## 10. `F()`: Reference a Column's Current Value

`F()` makes the **database** do the arithmetic, avoiding a read-modify-write race.

```python
from django.db.models import F

# ❌ Race: two requests read 10, both write 11
article = Article.objects.get(pk=1)
article.view_count += 1
article.save()

# ✅ One atomic UPDATE
Article.objects.filter(pk=1).update(view_count=F("view_count") + 1)

Article.objects.filter(updated_at__gt=F("created_at"))              # compare two columns
Article.objects.annotate(days_live=F("updated_at") - F("created_at"))
```

> [!TIP]
> Rarely will you find yourself using `obj.save()`. If you do, consider whether you can use a form, and therefore `form.save()`, instead (so as not to forget about validators being run via `full_clean()` automatically), or a queryset `update()` with `F()` method if you are updating a column value that depends on another column value or itself in the table.

[↑ Back to Contents](#contents)

---

## 11. Aggregation and Annotation

```python
from django.db.models import Avg, Count, Max, Min, Sum

# aggregate(): collapses the whole QuerySet into one dict
Article.objects.aggregate(total=Count("id"), avg_views=Avg("view_count"), top=Max("view_count"))
# {"total": 42, "avg_views": 150.3, "top": 9800}

# annotate(): adds a computed value to EVERY row
articles = Article.objects.annotate(comment_count=Count("comments"))
for article in articles:
    print(article.title, article.comment_count)

# Filter on annotations
Article.objects.annotate(comment_count=Count("comments")).filter(comment_count__gte=5)
```

Django 6.1 also exposes `BitAnd`, `BitOr`, `BitXor` in `django.db.models`.

[↑ Back to Contents](#contents)

---

## 12. Shaping Output

```python
Article.objects.values("id", "title")                 # list of dicts
Article.objects.values_list("id", "title")            # list of tuples
Article.objects.values_list("id", flat=True)          # flat list (one field only)
Article.objects.filter(tags__name="django").distinct()  # remove duplicates of same row after joins
```

[↑ Back to Contents](#contents)

---

## 13. Reducing Database Queries

### 13.a The N+1 problem

You don't always have to use `all()` when reading a table, especially on those that have relationships. Show 50 articles with each author's name; reading `article.author` in a loop runs **1 query for the list + 50 for authors**. Two tools fix this.

### 13.b `select_related`: SQL JOIN, for single-object relations

Use for `ForeignKey` and `OneToOneField`. One query, related rows merged in.

```python
articles = Article.objects.select_related("author", "category")
for article in articles:
    print(article.author.username)     # no extra query
```

```
Without                          With select_related
Query 1: articles                Query 1: articles JOIN authors JOIN categories
Query 2..51: author each
```

> [!WARNING]
> In Django 6.1, calling `select_related()` with **no arguments** is deprecated. Always name the fields.

### 13.c `prefetch_related`: two bulk queries, for multi-object relations

Use for `ManyToManyField` and reverse `ForeignKey`. A JOIN would duplicate the article row per tag, so Django runs one query for articles, one for all their tags, and matches them in Python.

```python
articles = Article.objects.prefetch_related("tags", "comments")
for article in articles:
    print(article.tags.all())          # no extra query per article
```

```python
# Combining both
Article.objects.select_related("author").prefetch_related("tags", "comments")
```

**Rule of thumb:** `select_related` → one related object; `prefetch_related` → many.

### 13.d `FETCH_PEERS`: lazy N+1 fix

Set it on a QuerySet and Django batch-fetches missing FK/OneToOne fields the first time any is accessed. No upfront declaration:

```python
from django.db import models

books = Book.objects.fetch_mode(models.FETCH_PEERS)
for book in books:
    print(book.author.name)     # first access fetches authors for all books at once
```

It does not cover `ManyToManyField`; keep `prefetch_related()` for M2M.

### 13.e Partial loading

```python
Article.objects.only("id", "title")      # fetch only these; others deferred
Article.objects.defer("body")            # fetch everything except body
```

Touching a deferred field later fires one query **per object**. Guard performance-critical code with `FETCH_RAISE`:

```python
from django.core.exceptions import FieldFetchBlocked
from django.db import models

articles = Article.objects.only("id", "title").fetch_mode(models.FETCH_RAISE)
for article in articles:
    article.title      # fine
    article.body       # raises FieldFetchBlocked
```

[↑ Back to Contents](#contents)

---

## 14. Managers and Custom QuerySets

`Model.objects` is a **manager**. To reuse query logic instead of repeating `.filter(is_published=True)` everywhere, follow a three-step recipe. The same recipe powers proxy models ([Chapter 02 §7.c](02-models.md#7c-proxy-models)); only step 3 changes.

| Step | You write | Name in the example |
| --- | --- | --- |
| **1. Filters** | A `QuerySet` subclass holding chainable methods | `ArticleQuerySet.published()` |
| **2. Manager** | A `Manager` that hands out that QuerySet | `ArticleManager` |
| **3. Attach** | Assign the manager to a model **or** a proxy | `objects = ArticleManager()` |

### 14.a On a normal model

```python
class ArticleQuerySet(models.QuerySet):                       # 1. filters
    def published(self) -> ArticleQuerySet:
        return self.filter(is_published=True)

    def by_author(self, author) -> ArticleQuerySet:
        return self.filter(author=author)


class ArticleManager(models.Manager):                         # 2. manager
    def get_queryset(self) -> ArticleQuerySet:
        return ArticleQuerySet(self.model, using=self._db)

    def published(self) -> ArticleQuerySet:                   # lets you start a chain with Article.objects.published()
        return self.get_queryset().published()


class Article(models.Model):
    title = models.CharField(max_length=200)
    is_published = models.BooleanField(default=False)

    objects = ArticleManager()                                # 3. attach
```

```python
Article.objects.published().by_author(request.user).order_by("-created_at")   # chainable
```

> [!TIP]
> `ArticleQuerySet.as_manager()` generates step 2 for you: `objects = ArticleQuerySet.as_manager()`. Python 3.14 evaluates annotations lazily, so `-> ArticleQuerySet` needs no quotes even inside the class that defines it.

### 14.b On a proxy model

Same filters, same manager; step 3 attaches a **narrowed** manager to a proxy, so the proxy's `objects` *always* means "published":

```python
class PublishedArticleManager(ArticleManager):                # 2. manager (reuses step 1)
    def get_queryset(self) -> ArticleQuerySet:
        return super().get_queryset().published()


class PublishedArticle(Article):                              # 3. attach to a proxy
    objects = PublishedArticleManager()

    class Meta:
        proxy = True
```

```python
Article.objects.all()            # every article
PublishedArticle.objects.all()   # published only, same table, no filter call needed
```

| You want… | Use |
| --- | --- |
| A filter you **choose** to apply | A QuerySet method (`Article.objects.published()`) |
| A model that is **always** filtered, with its own admin or methods | A proxy with a narrowed manager (`PublishedArticle`) |

[↑ Back to Contents](#contents)

---

## 15. Transactions

A transaction makes several writes **all succeed or all roll back**.

```python
from django.db import transaction

with transaction.atomic():
    order = Order.objects.create(user=user)
    for item in cart_items:
        OrderItem.objects.create(order=order, product=item.product, quantity=item.quantity)
    # if anything raises here, the Order and its items are both rolled back
```

- Use `@transaction.atomic` on a function, or wrap a block as above.
- Run side effects (emails, tasks) only after a successful commit: `transaction.on_commit(lambda: send_email(order))` ([Chapter 07](07-signals-and-roles.md)).

[↑ Back to Contents](#contents)

---

## 16. Data Migrations

Use `RunPython` when a structural change needs existing data transformed, or to seed rows every environment must have.

```bash
uv run manage.py makemigrations wardrobe --empty --name seed_default_groups
```

```python
# wardrobe/migrations/0002_seed_default_groups.py
from django.db import migrations


def create_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")       # historical model, not a direct import
    Group.objects.get_or_create(name="Editors")


def delete_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name="Editors").delete()


class Migration(migrations.Migration):
    dependencies = (("wardrobe", "0001_initial"),)
    operations = (
        migrations.RunPython(create_groups, reverse_code=delete_groups),
    )
```

> [!IMPORTANT]
> Inside a migration, always get models with `apps.get_model(...)`. Importing your real model class would use today's code, not the schema as it was at that migration.

[↑ Back to Contents](#contents)

---

## 17. Reversing Migrations

```bash
uv run manage.py migrate wardrobe 0003      # unapply everything after 0003
uv run manage.py migrate wardrobe           # re-apply forward
uv run manage.py migrate wardrobe zero      # unapply ALL of the app's migrations (drops its tables)
```

> [!WARNING]
> `RunPython` and `RunSQL` are **irreversible** unless you supply `reverse_code` / reverse SQL. Django raises an error if you try to reverse past one. Use `migrations.RunPython.noop` as the reverse when there is nothing to undo.

### 17.a `RunPython.noop`: "nothing to undo"

Seeding data is a good case: reversing the migration should still work, but the seeded rows can safely stay.

```python
# wardrobe/migrations/0003_seed_categories.py
from django.db import migrations


def seed_categories(apps, schema_editor):
    Category = apps.get_model("wardrobe", "Category")
    for name in ("Footwear", "Shirts", "Trousers"):
        Category.objects.get_or_create(name=name)      # safe to run twice


class Migration(migrations.Migration):
    dependencies = (("wardrobe", "0002_seed_default_groups"),)
    operations = (
        migrations.RunPython(seed_categories, reverse_code=migrations.RunPython.noop),
    )
```

```bash
uv run manage.py migrate wardrobe 0002     # works: the reverse step does nothing, the rows stay
```

`RunSQL` has the same helper: `migrations.RunSQL(sql, reverse_sql=migrations.RunSQL.noop)`.

[↑ Back to Contents](#contents)

---

## 18. Fixtures

Fixtures are model data serialised as JSON, used to seed a database or provide test data.

### 18.a Location

Django searches each app's `fixtures/` folder:

```
wardrobe/
└── fixtures/
    └── initial_data.json
```

### 18.b Format

```json
[
  {
    "model": "wardrobe.category",
    "pk": 1,
    "fields": {
      "name": "Footwear",
      "active": true,
      "created_at": "2024-01-15T08:00:00Z"
    }
  }
]
```

### 18.c Dump and load

```bash
uv run manage.py dumpdata wardrobe --indent 2 > wardrobe/fixtures/initial_data.json
uv run manage.py dumpdata wardrobe auth --indent 2 > wardrobe/fixtures/full.json
uv run manage.py dumpdata wardrobe --exclude auth.permission --indent 2 > data.json

uv run manage.py loaddata initial_data                          # searches fixtures/ dirs
uv run manage.py loaddata wardrobe/fixtures/initial_data.json   # explicit path
```

### 18.d In tests

```python
from django.test import TestCase


class WardrobeTests(TestCase):
    fixtures = ["wardrobe/fixtures/test_data.json"]

    def test_category_exists(self):
        self.assertTrue(Category.objects.filter(name="Footwear").exists())
```

[↑ Back to Contents](#contents)

---

## 19. Checkpoint ✅

- [ ] I know the flow: edit model → `makemigrations` → `migrate`
- [ ] I know when a QuerySet actually hits the database
- [ ] I can write OR / NOT filters with `Q` and atomic updates with `F`
- [ ] I can spot an N+1 and fix it with `select_related` / `prefetch_related`
- [ ] I can build a custom QuerySet + manager
- [ ] I can write a data migration and reverse a migration
- [ ] I can dump and load a JSON fixture

**Next →** [Chapter 04: URLs, Views and Templates](04-urls-views-and-templates.md)

🏠 [Home](README.md) · ◀ [Models](02-models.md) · [URLs, Views and Templates](04-urls-views-and-templates.md) ▶
