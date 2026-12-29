<!-- ramani: site/dev/app/b_django/07-signals-and-roles.md -->
🏠 [Home](README.md) · ◀ [Admin and Authentication](06-admin-and-authentication.md) · [Caching, Email and Tasks](08-caching-email-and-tasks.md) ▶

# 📡 Django: Signals and Role-Based Users

> [!NOTE]
> **Chapter 07 · 🌳 Advanced.** Signals let one part of your app react to something in another without the two knowing about each other. The capstone then combines models, proxies, signals, admin and auth into role-based users.

**🎯 What you'll learn**

- The signal → receiver pattern and the built-in signals
- Registering receivers properly in `apps.py`
- When to use a signal, `save()`, or `transaction.on_commit`; writing your own signal
- Role-based users with proxy models, groups and profiles

## Contents

- [1. The Core Pattern](#1-the-core-pattern)
- [2. Registering Receivers](#2-registering-receivers)
- [3. Model Signals](#3-model-signals)
  - [3.a `post_save`: after a model is saved](#3a-post_save-after-a-model-is-saved)
  - [3.b `pre_save`: before the SQL runs](#3b-pre_save-before-the-sql-runs)
  - [3.c `pre_delete` / `post_delete`](#3c-pre_delete--post_delete)
  - [3.d `m2m_changed`](#3d-m2m_changed)
  - [3.e `post_migrate`: seed required data](#3e-post_migrate-seed-required-data)
- [4. Side Effects After Commit](#4-side-effects-after-commit)
- [5. Custom Signals](#5-custom-signals)
- [6. `save()` vs Signals](#6-save-vs-signals)
- [7. Signal Gotchas](#7-signal-gotchas)
- [8. Role-Based Users with Proxy Models](#8-role-based-users-with-proxy-models)
  - [8.a The problem](#8a-the-problem)
  - [8.b Step 1: Roles in one place](#8b-step-1-roles-in-one-place)
  - [8.c Step 2: Create the groups on `migrate`](#8c-step-2-create-the-groups-on-migrate)
  - [8.d Step 3: Proxy models and managers](#8d-step-3-proxy-models-and-managers)
  - [8.e Step 4: Profiles](#8e-step-4-profiles)
  - [8.f Step 5: Forms and views](#8f-step-5-forms-and-views)
  - [8.g Step 6: Admin](#8g-step-6-admin)
  - [8.h Step 7: Check roles in code](#8h-step-7-check-roles-in-code)
  - [8.i What to watch out for](#8i-what-to-watch-out-for)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. The Core Pattern

```
Something happens in Django  →  Signal fires  →  Receiver function runs
(model saved, user logged in)                    (create a profile, send an email)
```

| Built-in signal                                          | Fires                                                              |
| -------------------------------------------------------- | ------------------------------------------------------------------ |
| `pre_save` / `post_save`                                 | Before / after `Model.save()`                                      |
| `pre_delete` / `post_delete`                             | Before / after `Model.delete()`                                    |
| `m2m_changed`                                            | When a `ManyToManyField` changes (`add`, `remove`, `set`, `clear`) |
| `post_migrate`                                           | After `migrate` completes                                          |
| `user_logged_in`, `user_logged_out`, `user_login_failed` | Auth events                                                        |
| `request_started` / `request_finished`                   | Request lifecycle                                                  |

[↑ Back to Contents](#contents)

---

## 2. Registering Receivers

Put receivers in `signals.py` and import that module in `AppConfig.ready()`:

```python
# accounts/apps.py
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self) -> None:
        from . import signals  # noqa: F401  (import registers the @receiver decorators)
```

> [!IMPORTANT]
> A receiver that is never imported never runs. The import inside `ready()` is what registers it. `# noqa: F401` silences the linter's "unused import" warning, since the import is intentionally a side effect.

[↑ Back to Contents](#contents)

---

## 3. Model Signals

### 3.a `post_save`: after a model is saved

`created` tells you whether the row is new or updated.

```python
# accounts/signals.py
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserProfile

User = get_user_model()


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs) -> None:
    if created:
        UserProfile.objects.create(user=instance)
```

> [!TIP]
> **Why a signal here and not `save()`?** `User` belongs to Django's auth app. You can't neatly override its `save()`, so a signal keeps the profile logic in your own app.

### 3.b `pre_save`: before the SQL runs

The row isn't written yet, so you can read the **previous** value from the DB:

```python
@receiver(pre_save, sender=Article)
def track_status_change(sender, instance, **kwargs) -> None:
    if instance._state.adding:
        return                                       # creation, nothing to compare
    previous = Article.objects.filter(pk=instance.pk).first()
    if previous and not previous.is_published and instance.is_published:
        ...                                          # transitioning draft → published
```

### 3.c `pre_delete` / `post_delete`

```python
@receiver(pre_delete, sender=Article)
def log_article_deletion(sender, instance, **kwargs) -> None:
    DeletionLog.objects.create(model_name="Article", object_id=instance.pk, title=instance.title)


@receiver(post_delete, sender=UserProfile)
def delete_avatar_file(sender, instance, **kwargs) -> None:
    if instance.avatar:
        instance.avatar.delete(save=False)           # remove the file from storage
```

In `post_delete` the instance still exists in memory with its old `pk`, but the row is gone.

### 3.d `m2m_changed`

The sender is the **through table**. Check `action`:

| `action`                     | When            |
| ---------------------------- | --------------- |
| `pre_add` / `post_add`       | Around adding   |
| `pre_remove` / `post_remove` | Around removing |
| `pre_clear` / `post_clear`   | Around clearing |

```python
@receiver(m2m_changed, sender=Article.tags.through)
def enforce_tag_limit(sender, instance, action, pk_set, raw=False, **kwargs) -> None:
    if raw:                      # fixture loading (loaddata): skip business rules
        return
    if action == "pre_add" and instance.tags.count() + len(pk_set) > 5:
        raise ValueError("An article cannot have more than 5 tags.")
```

### 3.e `post_migrate`: seed required data

```python
@receiver(post_migrate)
def create_default_categories(sender, app_config, **kwargs) -> None:
    if app_config.name != "wardrobe":      # guard: runs once per app
        return
    for label in ClotheType.labels:
        Category.objects.get_or_create(name=label)
```

[↑ Back to Contents](#contents)

---

## 4. Side Effects After Commit

If a receiver sends an email or queues a task, it may fire **inside a transaction that later rolls back**. Defer it until the data is really committed:

```python
from django.db import transaction


@receiver(post_save, sender=Order)
def notify_customer(sender, instance, created, **kwargs) -> None:
    if created:
        transaction.on_commit(lambda: send_order_email(instance.pk))
```

See [Chapter 08 §9](08-caching-email-and-tasks.md#9-how-django-sends-email) for sending email.

Pass the `pk` (not the instance) to background jobs and re-fetch inside them.

[↑ Back to Contents](#contents)

---

## 5. Custom Signals

```python
# articles/signals.py
from django.dispatch import Signal

article_published = Signal()          # providing_args is no longer used; document args instead
```

```python
# fire it
article_published.send(sender=Article, instance=article)

# react to it
@receiver(article_published)
def push_to_social(sender, instance, **kwargs) -> None: ...
```

[↑ Back to Contents](#contents)

---

## 6. `save()` vs Signals

| Situation                                                           | Use                | Why                                                          |
| ------------------------------------------------------------------- | ------------------ | ------------------------------------------------------------ |
| Logic **intrinsic** to this model (slug, normalised email, total)   | `save()` override  | Explicit, visible, easy to trace                             |
| Side effect on a **different** model (Profile when User is created) | `post_save` signal | Decoupled, original model stays light                        |
| Must run on `bulk_create` / `QuerySet.update`                       | Neither works      | Both bypass `save()` and signals; handle in the calling code |

[↑ Back to Contents](#contents)

---

## 7. Signal Gotchas

- **Bulk operations skip signals.** `bulk_create`, `bulk_update` and `QuerySet.update()` don't fire per-row `pre_save` / `post_save`.
- **Infinite loops.** Saving the same model inside its own `post_save` re-triggers the signal. Guard with `created`, or use `QuerySet.update()`.
- **Hidden flow.** Signals make control flow harder to trace. Don't use them for logic that belongs in one obvious place.
- **Duplicate registration.** If a receiver runs twice, add `dispatch_uid="unique-string"` to `@receiver(...)`.
- **Order isn't guaranteed.** Don't depend on the order two receivers run.

[↑ Back to Contents](#contents)

---

## 8. Role-Based Users with Proxy Models

### 8.a The problem

A school platform has **Teachers** and **Pupils**. Both log in; roles, permissions and admin sections differ. A `role` field forces `if user.role == "teacher"` everywhere and one giant admin list. **Proxy models + Groups** are cleaner.

> **Core idea:** a proxy model is a Python class that pretends to be a different model while sharing its parent's table.

```
Database table: accounts_user
┌────┬──────────┬──────────────┐
│ id │ username │ groups       │
├────┼──────────┼──────────────┤
│  1 │ ms_smith │ ["Teachers"] │
│  2 │ tommy    │ ["Pupils"]   │
│  3 │ mr_jones │ ["Teachers"] │
└────┴──────────┴──────────────┘
Teacher.objects.all() → group "Teachers" → [ms_smith, mr_jones]
Pupil.objects.all()   → group "Pupils"   → [tommy]
```

### 8.b Step 1: Roles in one place

```python
# accounts/models.py
from django.db import models


class Role(models.TextChoices):
    TEACHER = "Teachers", "Teachers"
    PUPIL = "Pupils", "Pupils"
```

### 8.c Step 2: Create the groups on `migrate`

```python
# accounts/apps.py
from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_user_groups(sender, **kwargs) -> None:
    from django.contrib.auth.models import Group
    from django.db.utils import OperationalError, ProgrammingError

    from .models import Role

    for role in Role.values:
        try:
            Group.objects.get_or_create(name=role)
        except (OperationalError, ProgrammingError):
            pass        # auth_group doesn't exist yet (very first migrate)


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self) -> None:
        post_migrate.connect(create_user_groups, sender=self)
        from . import signals  # noqa: F401
```

`get_or_create` makes this **additive**: reversing migrations won't delete groups. Use a data migration with `reverse_code` if you need that.

### 8.d Step 3: Proxy models and managers

```python
# accounts/models.py
from django.contrib.auth.models import AbstractUser, Group


class User(AbstractUser):
    @property
    def is_teacher(self) -> bool:
        return self.groups.filter(name=Role.TEACHER.value).exists()

    @property
    def is_pupil(self) -> bool:
        return self.groups.filter(name=Role.PUPIL.value).exists()

    @property
    def profile(self):
        if self.is_teacher:
            return TeacherProfile.objects.filter(user_id=self.pk).first()
        if self.is_pupil:
            return PupilProfile.objects.filter(user_id=self.pk).first()
        return None


class TeacherManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(groups__name=Role.TEACHER.value).distinct()


class PupilManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(groups__name=Role.PUPIL.value).distinct()


class RoleUserMixin:
    role: str

    def save(self, *args, **kwargs) -> None:
        super().save(*args, **kwargs)
        group, _ = Group.objects.get_or_create(name=self.role)
        self.groups.add(group)


class Teacher(RoleUserMixin, User):
    role = Role.TEACHER.value
    objects = TeacherManager()

    class Meta:
        proxy = True
        verbose_name = "Teacher"
        verbose_name_plural = "Teachers"


class Pupil(RoleUserMixin, User):
    role = Role.PUPIL.value
    objects = PupilManager()

    class Meta:
        proxy = True
        verbose_name = "Pupil"
        verbose_name_plural = "Pupils"
```

`.distinct()` stops duplicate rows from the groups JOIN. `get_or_create` for the group is safe even if `post_migrate` hasn't run (e.g. in tests).

### 8.e Step 4: Profiles

Each role gets a `OneToOneField` profile for role-specific data. Because the proxies share the parent table, the key physically points at the user table.

```python
class TeacherProfile(models.Model):
    user = models.OneToOneField(Teacher, on_delete=models.CASCADE, related_name="teacher_profile")
    employee_number = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=100, blank=True)

    def __str__(self) -> str:
        return f"TeacherProfile: {self.user.get_full_name() or self.user.username}"


class PupilProfile(models.Model):
    user = models.OneToOneField(Pupil, on_delete=models.CASCADE, related_name="pupil_profile")
    admission_number = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
```

Auto-create them with signals ([§1](#1-the-core-pattern)):

```python
# accounts/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Pupil, PupilProfile, Teacher, TeacherProfile


@receiver(post_save, sender=Teacher)
def create_teacher_profile(sender, instance, created, **kwargs) -> None:
    if created:
        TeacherProfile.objects.get_or_create(user=instance)


@receiver(post_save, sender=Pupil)
def create_pupil_profile(sender, instance, created, **kwargs) -> None:
    if created:
        PupilProfile.objects.get_or_create(user=instance)
```

`sender=Teacher` fires when a `Teacher` instance is saved (e.g. by the registration form). Saves via the session layer (password change, `is_active`) use `sender=User`, which correctly doesn't touch profiles.

Read a profile: `request.user.profile` (property) or `TeacherProfile.objects.get(user_id=request.user.pk)`. In templates: `{{ user.profile.department }}`.

### 8.f Step 5: Forms and views

```python
# accounts/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Pupil, Teacher


class TeacherCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Teacher
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def clean_email(self) -> str:
        email = self.cleaned_data["email"]
        if Teacher.objects.filter(email=email).exists():
            raise forms.ValidationError("A teacher with this email already exists.")
        return email


class PupilCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Pupil
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")
```

```python
# accounts/views.py
from django.contrib.auth import login
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views import View

from .forms import PupilCreationForm, TeacherCreationForm


class RegisterTeacherView(View):
    template_name = "accounts/register_teacher.html"
    form_class = TeacherCreationForm

    def get(self, request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated:
            return redirect("home")
        return render(request, self.template_name, {"form": self.form_class()})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = self.form_class(request.POST)
        if form.is_valid():
            user = form.save()        # Teacher.save() → group → post_save → profile
            login(request, user)
            return redirect("home")
        return render(request, self.template_name, {"form": form})


class RegisterPupilView(RegisterTeacherView):
    template_name = "accounts/register_pupil.html"
    form_class = PupilCreationForm
```

```python
# accounts/urls.py
urlpatterns = [
    path("register/teacher/", views.RegisterTeacherView.as_view(), name="register_teacher"),
    path("register/pupil/", views.RegisterPupilView.as_view(), name="register_pupil"),
]
```

### 8.g Step 6: Admin

```python
# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group

from .models import Pupil, PupilProfile, Role, Teacher, TeacherProfile, User


class TeacherProfileInline(admin.StackedInline):
    model = TeacherProfile
    can_delete = False
    verbose_name_plural = "Profile"


class PupilProfileInline(admin.StackedInline):
    model = PupilProfile
    can_delete = False
    verbose_name_plural = "Profile"


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Catch-all for every user."""


@admin.register(Teacher)
class TeacherAdmin(UserAdmin):
    inlines = (TeacherProfileInline,)
    list_display = ("username", "first_name", "last_name", "email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("username", "first_name", "last_name", "email")
    ordering = ("last_name", "first_name")

    def save_model(self, request, obj, form, change) -> None:
        super().save_model(request, obj, form, change)
        group, _ = Group.objects.get_or_create(name=Role.TEACHER.value)
        obj.groups.add(group)      # the admin add-form saves a plain User, so assign the group here


@admin.register(Pupil)
class PupilAdmin(UserAdmin):
    inlines = (PupilProfileInline,)
    list_display = ("username", "first_name", "last_name", "email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("username", "first_name", "last_name", "email")
    ordering = ("last_name", "first_name")

    def save_model(self, request, obj, form, change) -> None:
        super().save_model(request, obj, form, change)
        group, _ = Group.objects.get_or_create(name=Role.PUPIL.value)
        obj.groups.add(group)
```

Each proxy's default manager (`TeacherManager`, `PupilManager`) already filters the admin list, so no `get_queryset` override is needed. `save_model` is still required because the admin's add form builds a plain `User`, bypassing `RoleUserMixin.save()`. The sidebar shows **Users**, **Teachers** and **Pupils**.

### 8.h Step 7: Check roles in code

```python
request.user.is_teacher                                   # property from Step 3
request.user.groups.filter(name=Role.TEACHER.value).exists()
```

```django-html
{% if user.is_teacher %}
  <a href="{% url 'teacher_dashboard' %}">My Classes</a>
{% endif %}
```

```python
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class PupilListView(LoginRequiredMixin, UserPassesTestMixin, View):
    """Only teachers can list pupils."""

    def test_func(self) -> bool:
        return self.request.user.is_teacher

    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, "accounts/pupil_list.html", {"pupils": Pupil.objects.all()})
```

Decorator alternative: `@method_decorator([login_required, user_passes_test(is_teacher, login_url="/forbidden/")], name="dispatch")`. Decorators in the list apply outside-in, like stacked `@decorators`.

### 8.i What to watch out for

| Gotcha                                  | Detail                                                                                                               |
| --------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `request.user` is always a plain `User` | `isinstance(request.user, Teacher)` is `False` even for teachers. Use group checks or `is_teacher`                   |
| Profile access                          | `request.user.teacher_profile` raises `AttributeError` (the accessor lives on `Teacher`). Use `request.user.profile` |
| `post_migrate` is additive              | Rollbacks never delete groups (see Step 2)                                                                           |
| Manager uses a JOIN                     | `.distinct()` prevents duplicates                                                                                    |
| Proxy migrations                        | Create no table, only register content types (needed for permissions/admin). Expected                                |
| One role per user                       | The pattern assumes exactly one role group. For multi-role users prefer a role field or a profile model              |

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can write a `post_save` receiver and register it via `from . import signals`
- [ ] I know why side effects belong in `transaction.on_commit`
- [ ] I know which operations bypass signals
- [ ] I can decide between a signal and a `save()` override
- [ ] I can explain why `request.user` is never a `Teacher`
- [ ] I can build roles with proxy models, groups and profiles

**Next →** [Chapter 08: Caching, Email and Tasks](08-caching-email-and-tasks.md)

🏠 [Home](README.md) · ◀ [Admin and Authentication](06-admin-and-authentication.md) · [Caching, Email and Tasks](08-caching-email-and-tasks.md) ▶
