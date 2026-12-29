<!-- ramani: site/dev/app/b_django/02-models.md -->
🏠 [Home](README.md) · ◀ [Getting Started](01-getting-started.md) · [Migrations and QuerySets](03-migrations-and-querysets.md) ▶

# 🧱 Django: Models

> [!NOTE]
> **Chapter 02 · 🌱 Beginner.** Models are the foundation. Forms, admin, views and auth all build on them.

**🎯 What you'll learn**

- Define models, pick field types and options
- Relate models with `ForeignKey`, `ManyToManyField`, `OneToOneField`
- Add business logic with methods, `save()`, `clean()` and validators
- Understand `id` vs `pk`, UUID keys, JSON defaults

## Contents

- [1. What is a Model?](#1-what-is-a-model)
  - [1.a Defining a model](#1a-defining-a-model)
  - [1.b How models connect to everything else](#1b-how-models-connect-to-everything-else)
- [2. Field Types](#2-field-types)
  - [2.a UUIDField](#2a-uuidfield)
  - [2.b JSONField](#2b-jsonfield)
- [3. Field Options](#3-field-options)
  - [3.a `null` vs `blank`](#3a-null-vs-blank)
- [4. Choices](#4-choices)
- [5. Relationships](#5-relationships)
  - [5.a ForeignKey (one-to-many)](#5a-foreignkey-one-to-many)
  - [5.b ManyToManyField](#5b-manytomanyfield)
  - [5.c Extra data on the link: `through=`](#5c-extra-data-on-the-link-through)
  - [5.d OneToOneField](#5d-onetoonefield)
  - [5.e Self-referential ForeignKey](#5e-self-referential-foreignkey)
- [6. Primary Keys: `id` vs `pk`](#6-primary-keys-id-vs-pk)
- [7. The `Meta` Class](#7-the-meta-class)
  - [7.a Common options](#7a-common-options)
  - [7.b Abstract base classes](#7b-abstract-base-classes)
  - [7.c Proxy models](#7c-proxy-models)
  - [7.d Which kind of inheritance?](#7d-which-kind-of-inheritance)
- [8. Properties and Methods](#8-properties-and-methods)
  - [8.a Properties](#8a-properties)
  - [8.b Methods](#8b-methods)
  - [8.c `save()`](#8c-save)
  - [8.d `clean()`](#8d-clean)
  - [8.e `clean()` or `save()`?](#8e-clean-or-save)
- [9. Validators](#9-validators)
  - [9.a When validators run](#9a-when-validators-run)
  - [9.b Validators vs `CheckConstraint`](#9b-validators-vs-checkconstraint)
  - [9.c Built-in validators](#9c-built-in-validators)
  - [9.d Custom validators](#9d-custom-validators)
  - [9.e Validating letter case](#9e-validating-letter-case)
- [10. Checkpoint ✅](#10-checkpoint-)

---

## 1. What is a Model?

A model is a Python class that maps to a database table. Each attribute is a column, each instance is a row. Django writes the SQL.

```
Model class      →  Database table
Field/Attribute  →  Column
Instance         →  Row
```

### 1.a Defining a model

```python
from django.db import models


class Article(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField()
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.title
```

> [!TIP]
> Always define `__str__`. It controls how the object appears in the shell, the admin and form dropdowns.

After defining or changing a model, create and apply a migration ([Chapter 03](03-migrations-and-querysets.md)).

### 1.b How models connect to everything else

```mermaid
flowchart TD
    M[Model] --> F[ModelForm<br/>Ch 07]
    M --> A[ModelAdmin<br/>Ch 10]
    M --> Q[QuerySet API<br/>Ch 04]
    M --> AU[Auth and proxy models<br/>Ch 11]
    Q --> V[Views<br/>Ch 05 and 08]
```

[↑ Back to Contents](#contents)

---

## 2. Field Types

```python
# Text
title = models.CharField(max_length=200)                  # short text; max_length required
slug = models.SlugField(max_length=200, unique=True)      # URL-friendly; always unique
bio = models.TextField()                                  # long text
email = models.EmailField()                               # validated, max_length=254
url = models.URLField()

# Integers
age = models.IntegerField()                               # any integer
small_num = models.SmallIntegerField()                    # -32768 to 32767
big_num = models.BigIntegerField()
count = models.PositiveIntegerField()                     # 0 and above
small_count = models.PositiveSmallIntegerField()
large_count = models.PositiveBigIntegerField()

# Decimals and floats
price = models.DecimalField(max_digits=10, decimal_places=2)   # exact; use for money
ratio = models.FloatField()                                    # approximate; fine for ratios

# Booleans: always give a default
is_active = models.BooleanField(default=True)
is_featured = models.BooleanField(default=False)

# Dates and times
birthday = models.DateField()
created_at = models.DateTimeField(auto_now_add=True)     # set once, on creation
updated_at = models.DateTimeField(auto_now=True)         # refreshed on every save()

# Files (ImageField needs: uv add pillow)
avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
document = models.FileField(upload_to="docs/")

# UUID and JSON: see below
```

> [!NOTE]
> Since Django 6.1, `max_digits` and `decimal_places` are optional on PostgreSQL and SQLite, but keep them for money so values are bounded and portable. Never use `FloatField` for money.

### 2.a UUIDField

Use a UUID primary key to avoid exposing sequential integers in URLs (`/orders/1/`, `/orders/2/`…).

```python
import uuid

id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
```

- `primary_key=True` already implies `unique=True` and not-null.
- Pass the **callable** `uuid.uuid7`, never `uuid.uuid7()`; otherwise every row gets the same value.

### 2.b JSONField

| Store…                                     | Use            | Example value                    |
| ------------------------------------------ | -------------- | -------------------------------- |
| An ordered collection of items             | `default=list` | `["red", "cotton"]`              |
| Named keys / settings / free-form metadata | `default=dict` | `{"theme": "dark", "size": "M"}` |

```python
tags = models.JSONField(default=list, blank=True)       # ["a", "b"]
metadata = models.JSONField(default=dict, blank=True)   # {"key": "value"}
```

> [!WARNING]
> Always pass the callable (`list`, `dict`), never a literal (`default={}`). A literal is one shared mutable object, so every new row would share and mutate the same dict. Django's system check flags it.

Prefer real columns or relations for data you filter on often; use `JSONField` for flexible, rarely-queried data.

[↑ Back to Contents](#contents)

---

## 3. Field Options

Options that apply to almost any field:

```python
# Defaults: used when no value is supplied
score = models.IntegerField(default=0)
is_active = models.BooleanField(default=True)
is_published = models.BooleanField(default=False)
tags = models.JSONField(default=list)           # callable, not list()

# Uniqueness
username = models.CharField(max_length=50, unique=True)
slug = models.SlugField(unique=True)

# Editable: False hides the field from forms and admin
total = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

# Indexing: faster filtering and ordering
email = models.EmailField(db_index=True)

# Human-facing text
bio = models.TextField(blank=True, help_text="A short bio about yourself.")
created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date created")
```

### 3.a `null` vs `blank`

`blank` is a **form-layer** rule ("may this be empty in a form?"). `null` is a **database-layer** rule ("may the column store NULL?").

| Situation                                         | Use                                       |
| ------------------------------------------------- | ----------------------------------------- |
| Text fields (`CharField`, `TextField`)            | `blank=True` only. Store `""`, not `NULL` |
| Non-text fields (`IntegerField`, `DateField`, FK) | `null=True, blank=True`                   |
| Required                                          | neither                                   |

[↑ Back to Contents](#contents)

---

## 4. Choices

For a fixed set of values, use a `TextChoices` class instead of scattering raw strings.

```python
class Grade(models.TextChoices):
    PP1 = "pp1", "PP1"
    PP2 = "pp2", "PP2"
    GRADE_1 = "grade_1", "Grade 1"
    GRADE_2 = "grade_2", "Grade 2"
    GRADE_3 = "grade_3", "Grade 3"
    GRADE_4 = "grade_4", "Grade 4"
    GRADE_5 = "grade_5", "Grade 5"
    GRADE_6 = "grade_6", "Grade 6"
    GRADE_7 = "grade_7", "Grade 7"
    GRADE_8 = "grade_8", "Grade 8"
    GRADE_9 = "grade_9", "Grade 9"
    GRADE_10 = "grade_10", "Grade 10"
    GRADE_11 = "grade_11", "Grade 11"
    GRADE_12 = "grade_12", "Grade 12"

    @property
    def description(self) -> str:
        match self:
            case Grade.PP1 | Grade.PP2:
                return "Pre-primary education."
            case grade if int(grade.value.removeprefix("grade_")) <= 3:
                return "Lower primary."
            case grade if int(grade.value.removeprefix("grade_")) <= 6:
                return "Upper primary."
            case grade if int(grade.value.removeprefix("grade_")) <= 9:
                return "Junior school."
            case _:
                return "Senior school."

    @classmethod
    def max_grade(cls) -> int:
        return max(
            int(grade.value.removeprefix("grade_"))
            for grade in cls
            if grade.value.startswith("grade_")
        )


class Learner(models.Model):
    grade = models.CharField(max_length=8, choices=Grade.choices)
```

```python
Grade.choices               # [('pp1', 'PP1'), ('pp2', 'PP2'), ...]
Grade.values                # ['pp1', 'pp2', 'grade_1', ...]
Grade.labels                # ['PP1', 'PP2', 'Grade 1', ...]

learner.grade               # 'grade_7'  (stored value)
learner.get_grade_display() # 'Grade 7' (human label)
Grade.GRADE_7.description   # 'Junior school.'
Grade.max_grade()           # 12
```

> [!NOTE]
> `@property` computes a value for a choice member, while `@classmethod` computes a value for the choices class.

[↑ Back to Contents](#contents)

---

## 5. Relationships

Models rarely live alone. Query across relations with `select_related` / `prefetch_related` ([Chapter 03 §3](03-migrations-and-querysets.md#3-how-querysets-work)).

### 5.a ForeignKey (one-to-many)

One `Category` has many `Clothe` rows; each `Clothe` has one `Category`.

```mermaid
erDiagram
  CATEGORY ||--o{ CLOTHE : "category"
  CATEGORY {
    int id PK
    string name
  }
  CLOTHE {
    int id PK
    int category_id FK
  }
```

```python
class Category(models.Model):
    name = models.CharField(max_length=100)


class Clothe(models.Model):
    category = models.ForeignKey(
        Category,
        related_name="clothes",    # category.clothes.all()
        on_delete=models.CASCADE,  # delete clothes with their category
    )
```

| `on_delete`      | Behaviour                                                                 |
| ---------------- | ------------------------------------------------------------------------- |
| `CASCADE`        | Delete related rows too                                                   |
| `PROTECT`        | Block deletion while related rows exist                                   |
| `SET_NULL`       | Set FK to `NULL` (needs `null=True`)                                      |
| `SET_DEFAULT`    | Set FK to the field default (needs `default=`)                            |
| `DO_NOTHING`     | Leave the DB alone (risky: orphaned rows)                                 |
| `DB_CASCADE`     | Database-level cascade: faster, but no `pre_delete`/`post_delete` signals |
| `DB_SET_NULL`    | Database-level `SET NULL`                                                 |
| `DB_SET_DEFAULT` | Database-level `SET DEFAULT` (needs `db_default=`)                        |

```python
clothe.category        # Category instance (may query)
clothe.category_id     # raw key, no query
category.clothes.all() # reverse access via related_name
Clothe.objects.filter(category_id=some_id)   # no need to load the Category
```

### 5.b ManyToManyField

An `Article` has many `Tag`s and a `Tag` has many `Article`s.

```python
class Tag(models.Model):
    name = models.CharField(max_length=50)


class Article(models.Model):
    tags = models.ManyToManyField(Tag, related_name="articles", blank=True)
```

```python
article.tags.add(tag)
article.tags.remove(tag)
article.tags.set([tag1, tag2])    # replace all
article.tags.all()
tag.articles.all()                # reverse
```

### 5.c Extra data on the link: `through=`

By default Django hides a junction table with only two IDs. Use `through=` when the **relationship itself** carries data (when Alice joined, her role).

```python
class Membership(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    group = models.ForeignKey(Group, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)
    role = models.CharField(max_length=50, default="member")


class Group(models.Model):
    members = models.ManyToManyField(User, through=Membership)
```

> [!WARNING]
> With `through=`, `.add()` / `.remove()` shortcuts are unavailable. Create or delete `Membership` rows directly:
> `Membership.objects.create(user=alice, group=chess_club, role="president")`

### 5.d OneToOneField

Each `UserProfile` ↔ exactly one `User`. Used to extend another model without touching it.

```python
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    bio = models.TextField(blank=True)
```

A `OneToOneField` is a `ForeignKey` with `unique=True`. The database guarantees no two profiles share a user.

### 5.e Self-referential ForeignKey

Trees: categories with sub-categories, comment threads, org charts.

```python
class Category(models.Model):
    name = models.CharField(max_length=100)
    parent = models.ForeignKey(
        "self",                        # "self" avoids forward-reference issues
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="children",
    )
```

[↑ Back to Contents](#contents)

---

## 6. Primary Keys: `id` vs `pk`

Every model gets a primary key. If you do not declare one, Django adds `id = BigAutoField(primary_key=True)`.

|                | `id`                                                  | `pk`                                                          |
| -------------- | ----------------------------------------------------- | ------------------------------------------------------------- |
| What it is     | The **name** of the auto-created field                | A **built-in alias** for _whichever field_ is the primary key |
| Always exists? | Only if a field is actually named `id`                | Yes, on every model                                           |
| `filter(...)`  | `filter(id=1)` works only if the field is called `id` | `filter(pk=1)` always works                                   |

On a default model they return the same value. They differ when you choose a custom key:

```python
class Country(models.Model):
    code = models.CharField(max_length=2, primary_key=True)   # no "id" field exists

country.pk    # "KE"
country.id    # AttributeError
```

**Rule of thumb:** use `pk` in generic or reusable code (generic views, signals, mixins, URLs). Use `id` only when you specifically mean the `id` column.

**Other details**

- **`pk` is `None` before the first save** for auto-increment keys. A `UUIDField` default is assigned at instantiation, so `pk` is _not_ `None` before saving. To test "is this a new object?" use `obj._state.adding`, not `if obj.pk`.
- **FK attribute.** `clothe.category_id` is the raw key stored in the row (no query). `clothe.category.pk` loads the `Category` first if it is not cached.

**Is this a new object?** Ask `_state.adding`. It is `True` until the instance is saved or loaded from the database, whatever kind of key the model uses:

```python
article = Article(title="Hello")
article._state.adding       # True: not saved yet

article.save()
article._state.adding       # False

Article.objects.get(pk=article.pk)._state.adding    # False: loaded from the DB
```

With the UUID key from [§2.a](#2a-uuidfield), `obj.pk` is already set on a brand-new instance, so `if obj.pk` wrongly says "existing"; `_state.adding` stays correct.

[↑ Back to Contents](#contents)

---

## 7. The `Meta` Class

`Meta` holds **table-level** options.

### 7.a Common options

```python
class Article(models.Model):
    title = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "article"
        verbose_name_plural = "articles"
        indexes = (models.Index(fields=["title"]),)
        constraints = (
            models.UniqueConstraint(fields=["title", "author"], name="unique_title_per_author"),
            models.CheckConstraint(condition=models.Q(price__gte=0), name="price_non_negative"),
        )
        permissions = (("can_publish", "Can publish articles"),)   # see Chapter 06
```

| Option               | Notes                                                                     |
| -------------------- | ------------------------------------------------------------------------- |
| `ordering`           | Default sort. `-` = descending (newest first). Unset = undefined order    |
| `db_table`           | Default is `{app_label}_{model_name}`, e.g. `blog_article`                |
| `abstract` / `proxy` | Inheritance styles, see §7.b to §7.d                                      |
| `constraints`        | Rules the **database** enforces                                           |
| `UniqueConstraint`   | Preferred over the older `unique_together`                                |

> [!NOTE]
> `models.Q(price__gte=0)` is a reusable database condition (`WHERE price >= 0`). The full `Q` toolkit (OR, NOT) is in [Chapter 03 §7](03-migrations-and-querysets.md#7-q-objects-or-and-not).

### 7.b Abstract base classes

An abstract model is a **template of fields and methods** that other models inherit. It has no table of its own; each child gets its own copy of the fields.

```python
class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True              # the only required line
        ordering = ("-created_at",)


class Article(TimeStampedModel):     # table has title + created_at + updated_at
    title = models.CharField(max_length=200)


class Clothe(TimeStampedModel):      # its own table, same two columns
    description = models.TextField()
```

- You cannot create, query or migrate `TimeStampedModel` itself; only its children.
- A child inherits the parent's `Meta` unless it declares its own. To extend it: `class Meta(TimeStampedModel.Meta): ordering = ("title",)`. Django sets `abstract = False` on children automatically.
- Methods, properties and managers are inherited too.
- A `ForeignKey` in an abstract model needs a unique reverse name per child: `related_name="%(app_label)s_%(class)s_set"`.

### 7.c Proxy models

A proxy is a subclass that shares its parent's table. No new table; only Python behaviour (manager, methods, admin) changes.

```python
class PublishedArticleManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_published=True)


class PublishedArticle(Article):
    objects = PublishedArticleManager()

    class Meta:
        proxy = True     # the only required line
        ordering = ("-created_at",)
```

Same recipe as [Chapter 03 §14](03-migrations-and-querysets.md#14-managers-and-custom-querysets): a manager decides which rows `objects` starts from, and you attach it to a model (here, a proxy). Proxies also power the role-based `Teacher`/`Pupil` pattern in [Chapter 07 §8](07-signals-and-roles.md#8-role-based-users-with-proxy-models).

### 7.d Which kind of inheritance?

| | Abstract base | Proxy | Multi-table (concrete parent) |
| --- | --- | --- | --- |
| Declared with | `abstract = True` on the parent | `proxy = True` on the child | nothing special |
| Own table? | Child only (parent has none) | **No**, shares the parent's | Yes, parent **and** child (linked by a hidden `OneToOneField`) |
| Adds new fields? | Yes | **No** | Yes |
| Use it to | Share fields/methods (timestamps, soft-delete) | Change behaviour, manager or admin of the same rows | Rarely; prefer abstract or an explicit `OneToOneField` |

[↑ Back to Contents](#contents)

---

## 8. Properties and Methods

### 8.a Properties

A `@property` is derived data. It lives on the Python object and has no column.

```python
from django.utils import timezone


class Event(models.Model):
    start = models.DateTimeField()
    end = models.DateTimeField()

    @property
    def duration_minutes(self) -> int:
        return int((self.end - self.start).total_seconds() // 60)

    @property
    def is_past(self) -> bool:
        return self.end < timezone.now()
```

You cannot `.filter()` on a property. For database-side computed values use `annotate()` ([Chapter 03 §3](03-migrations-and-querysets.md#3-how-querysets-work)).

### 8.b Methods

```python
from django.urls import reverse


class Article(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    is_published = models.BooleanField(default=False)

    def get_absolute_url(self) -> str:
        return reverse("articles:detail", kwargs={"slug": self.slug})

    def publish(self) -> None:
        self.is_published = True
        self.save(update_fields=["is_published"])   # UPDATE only that column

    def __str__(self) -> str:
        return self.title
```

`get_absolute_url()` adds "View on site" in the admin and is the default redirect target of `CreateView`/`UpdateView`.

> [!TIP]
> **Method or property?** Descriptions (computed from the object's own fields) → property. Actions i.e **do**s and **get**s , side effects, arguments → method.
> `publish` is a **do** action hence a method.

### 8.c `save()`

Override `save()` to run logic on **every write**. Always call `super().save(*args, **kwargs)` **last**, since that call writes to the DB.

```python
from django.utils.text import slugify


class Article(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs) -> None:
        if not self.slug:                  # only when the slug is empty
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
```

```python
# Normalising
self.email = self.email.lower()

# Derived field
self.total = self.subtotal * (1 + self.tax_rate)
```

> [!WARNING]
> `bulk_create()`, `bulk_update()` and `QuerySet.update()` **bypass `save()`** (and signals). Put critical rules in a `CheckConstraint` as a backstop.

### 8.d `clean()`

Override `clean()` for **cross-field validation**. It runs from `full_clean()`, which `ModelForm`s and the admin call. It does **not** run on a bare `.save()` or `objects.create()`. Always call `super().clean()`.

```python
from django.core.exceptions import ValidationError


class Event(models.Model):
    start = models.DateTimeField()
    end = models.DateTimeField()

    def clean(self) -> None:
        super().clean()
        if self.end and self.start and self.end <= self.start:
            raise ValidationError({"end": "End time must be after start time."})
```

A plain string (`ValidationError("message")`) is a non-field error shown above the form.

**Several errors on one field**

> [!WARNING]
> Assigning to the same key **overwrites** the earlier message: `errors["body"] = "A"` then `errors["body"] = "B"` leaves only `"B"`.

A `ValidationError` dict accepts a string **or a list** of messages per field, so collect lists with `setdefault`:

```python
class Post(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField()

    def clean(self) -> None:
        super().clean()
        errors: dict[str, list[str] | str] = {}

        if len(self.body) < 50:
            errors.setdefault("body", []).append("Body must be at least 50 characters.")
        if self.title and self.title.lower() in self.body.lower():
            errors.setdefault("body", []).append("Body must not just repeat the title.")
        if "spam" in self.body.lower():
            errors.setdefault("body", []).append("Body contains a banned word.")

        if errors:
            raise ValidationError(errors)    # {"body": [msg1, msg2, msg3]}
```

`setdefault("body", [])` returns the existing list if the key exists, otherwise creates it, so every `append` accumulates instead of replacing.

**Querying the DB inside `clean()`**: `self.pk` may be `None` on a new object, so exclude it safely:

```python
conflict = Talk.objects.filter(slot=self.slot).exclude(pk=self.pk).exists()
```

### 8.e `clean()` or `save()`?

| Situation                     | Use                                  | Why                                        |
| ----------------------------- | ------------------------------------ | ------------------------------------------ |
| Cross-field validation        | `clean()`                            | Forms and admin surface the error to users |
| Computed field, slug          | `save()`                             | Guaranteed on every write                  |
| Normalising (lowercase email) | `save()`                             | Guaranteed on every write                  |
| Side effect on another model  | Signal ([Chapter 07](07-signals-and-roles.md)) | Keeps the model decoupled                  |

Never write to the database in `clean()`; keep it to validation.

[↑ Back to Contents](#contents)

---

## 9. Validators

Validators are callables attached to a field that raise `ValidationError` on bad values.

### 9.a When validators run

Validators are **Python/form-layer**. They only run through `full_clean()`.

| Path                                  | Validators run? |
| ------------------------------------- | --------------- |
| `ModelForm.is_valid()`                | ✅              |
| Django admin                          | ✅              |
| `instance.full_clean()`               | ✅              |
| `instance.save()`                     | ❌              |
| `Model.objects.create(...)`           | ❌              |
| `QuerySet.update()` / `bulk_create()` | ❌              |

In scripts, call `full_clean()` yourself before `save()`. It runs, in order: `clean_fields()` → `clean()` → `validate_unique()`.

### 9.b Validators vs `CheckConstraint`

|                        | Validator               | `CheckConstraint`  |
| ---------------------- | ----------------------- | ------------------ |
| Enforced by            | Python                  | The database       |
| Bypassed by `.save()`? | Yes                     | No                 |
| Best for               | Friendly error messages | Absolute integrity |

Use **both**:

```python
class Product(models.Model):
    quantity = models.IntegerField(validators=[MinValueValidator(1)])

    class Meta:
        constraints = (
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="product_quantity_positive"),
        )
```

### 9.c Built-in validators

```python
from django.core.validators import (
    MinValueValidator, MaxValueValidator, MinLengthValidator, MaxLengthValidator,
    RegexValidator, FileExtensionValidator, ProhibitNullCharactersValidator,
    DecimalValidator, validate_slug, validate_email, validate_ipv46_address,
)

rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
username = models.CharField(max_length=50, validators=[MinLengthValidator(3)])
phone = models.CharField(
    max_length=20,
    validators=[RegexValidator(r"^\+?[\d\s\-]+$", "Enter a valid phone number.")],
)
avatar = models.FileField(upload_to="avatars/", validators=[FileExtensionValidator(["jpg", "jpeg", "png"])])
```

### 9.d Custom validators

A function that raises on failure and returns silently on success:

```python
from django.core.exceptions import ValidationError


def validate_even(value: int) -> None:
    if value % 2 != 0:
        raise ValidationError(f"{value} is not an even number.")


class Article(models.Model):
    word_count = models.IntegerField(validators=[validate_even])


def validate_lowercase(value: str) -> None:
    if value != value.lower():
        raise ValidationError("Must be lowercase.", code="not_lowercase")


def validate_uppercase(value: str) -> None:
    if value != value.upper():
        raise ValidationError("Must be UPPERCASE.", code="not_uppercase")


def validate_capitalized(value: str) -> None:
    if value != value.capitalize():
        raise ValidationError("Must start with a capital letter followed by lowercase.", code="not_capitalized")


def validate_title_case(value: str) -> None:
    if not value.istitle():
        raise ValidationError("Must be Title Case.", code="not_title_case")


class Clothe(models.Model):
    sku = models.CharField(max_length=20, validators=[validate_uppercase])
    nickname = models.CharField(max_length=50, validators=[validate_lowercase])
```

Validators see **one field's value only**. For cross-field rules use `clean()`.

> [!TIP]
> Comparing against `value.lower()` is more reliable than `value.islower()`, which returns `False` for strings with no letters (like `"123"`). If rejecting is too strict, **normalise instead**: `self.sku = self.sku.upper()` in `save()`, or `clean_sku()` in a form.

[↑ Back to Contents](#contents)

---

## 10. Checkpoint ✅

- [ ] I can map a model class to a table and explain `blank` vs `null`
- [ ] I know why `pk` is safer than `id` in generic code
- [ ] I can model one-to-many, many-to-many (with `through`) and one-to-one
- [ ] I can choose between an abstract model and a proxy model
- [ ] I know validators do **not** run on `.save()`

**Next →** [Chapter 03: Migrations and QuerySets](03-migrations-and-querysets.md)

🏠 [Home](README.md) · ◀ [Getting Started](01-getting-started.md) · [Migrations and QuerySets](03-migrations-and-querysets.md) ▶
