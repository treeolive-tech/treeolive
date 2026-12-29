<!-- ramani: site/dev/app/b_django/08-caching-email-and-tasks.md -->
🏠 [Home](README.md) · ◀ [Signals and Roles](07-signals-and-roles.md) · [Commands, Checks and CLI](09-commands-checks-and-cli.md) ▶

# 🧊 Django: Caching, Email and Tasks

> [!NOTE]
> **Chapter 08 · 🌳 Advanced.** Make the app fast and talkative: remember the result of slow work, send email, then move slow work out of the request.

**🎯 What you'll learn**

- How a cache works, which backend to pick, and the low-level, view and fragment APIs; invalidation
- Configure email with `MAILERS`; send single, bulk, HTML and attached messages; password reset emails
- Send safely, in the background, and test it all
- Django's tasks framework: configure a backend, define, enqueue and read results; the transaction trap

## Contents

- [1. What is a Cache?](#1-what-is-a-cache)
- [2. Cache Setup](#2-cache-setup)
- [3. The Low-Level API](#3-the-low-level-api)
- [4. Caching Views](#4-caching-views)
- [5. Caching Template Fragments](#5-caching-template-fragments)
- [6. Site-Wide Cache](#6-site-wide-cache)
- [7. Invalidation](#7-invalidation)
- [8. Caching Gotchas](#8-caching-gotchas)
- [9. How Django Sends Email](#9-how-django-sends-email)
- [10. Configure `MAILERS`](#10-configure-mailers)
  - [10.a Backends](#10a-backends)
  - [10.b SMTP options](#10b-smtp-options)
  - [10.c Multiple mailers](#10c-multiple-mailers)
  - [10.d Send a test email](#10d-send-a-test-email)
- [11. `send_mail`](#11-send_mail)
- [12. HTML Email from Templates](#12-html-email-from-templates)
- [13. `EmailMessage` and Attachments](#13-emailmessage-and-attachments)
- [14. Sending Many Messages](#14-sending-many-messages)
- [15. Emailing Admins and Managers](#15-emailing-admins-and-managers)
- [16. Password Reset Emails](#16-password-reset-emails)
- [17. Sending Safely](#17-sending-safely)
  - [17.a A contact form](#17a-a-contact-form)
  - [17.b Handling failures](#17b-handling-failures)
- [18. Send After Commit, in the Background](#18-send-after-commit-in-the-background)
- [19. Testing Email](#19-testing-email)
- [20. What is the Tasks Framework?](#20-what-is-the-tasks-framework)
- [21. Configure a Backend](#21-configure-a-backend)
- [22. Define a Task](#22-define-a-task)
- [23. Enqueue a Task](#23-enqueue-a-task)
- [24. Read the Result](#24-read-the-result)
- [25. Testing Tasks](#25-testing-tasks)
- [26. Task, Signal or Command?](#26-task-signal-or-command)
- [27. Checkpoint ✅](#27-checkpoint-)

---

## 1. What is a Cache?

A cache is fast, temporary storage for the result of slow work (a heavy query, a rendered page). Check the cache first; only do the work on a **miss**.

```mermaid
flowchart LR
    R([Request]) --> C{In cache?}
    C -->|hit| F[Return cached value]
    C -->|miss| W[Do the slow work]
    W --> S[Store in cache]
    S --> F
```

> [!IMPORTANT]
> A cache is a **copy**. It can be stale or disappear at any time, so your code must work without it. Never keep the only copy of anything in the cache.

[↑ Back to Contents](#contents)

---

## 2. Cache Setup

Configure caches in `settings.py`. `default` is the one `django.core.cache.cache` uses.

```python
# Development: in-process memory (the default if CACHES is not set)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "wardrobe-dev",
    }
}

# Production: Redis (uv add redis)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": "redis://127.0.0.1:6379",
        "KEY_PREFIX": "wardrobe",     # keeps several sites on one Redis apart
        "TIMEOUT": 300,               # default lifetime in seconds
    }
}
```

| Backend | Shared between processes? | Use for |
| --- | --- | --- |
| `locmem.LocMemCache` | ❌ one copy **per process** | Development, tests |
| `redis.RedisCache` | ✅ | Production (needs `redis`) |
| `memcached.PyMemcacheCache` | ✅ | Production (needs `pymemcache`) |
| `db.DatabaseCache` | ✅ | When you have nothing else (`uv run manage.py createcachetable`) |
| `filebased.FileBasedCache` | ✅ on one machine | Simple single-server setups |
| `dummy.DummyCache` | n/a | Turn caching **off** without changing code |

[↑ Back to Contents](#contents)

---

## 3. The Low-Level API

```python
from django.core.cache import cache

cache.set("greeting", "hello", timeout=60)     # store for 60 s
cache.get("greeting")                          # "hello" (or None after it expires)
cache.get("missing", "fallback")               # default for a miss
cache.add("lock", 1, timeout=10)               # only stores if the key is new → returns True/False
cache.delete("greeting")

cache.get_or_set("category_counts", compute_counts, timeout=600)   # miss → call compute_counts(), store, return

cache.set_many({"a": 1, "b": 2})
cache.get_many(["a", "b"])                     # {"a": 1, "b": 2}
cache.incr("page_hits")                        # atomic counter (key must exist)
cache.clear()                                  # wipes EVERYTHING in this cache
```

| `timeout` | Meaning |
| --- | --- |
| `300` | 300 seconds |
| `None` | Never expires |
| `0` | Do not cache |
| *(omitted)* | The backend's `TIMEOUT` (default 300) |

A real example: category counts shown in the navbar.

```python
from django.core.cache import cache
from django.db.models import Count


def category_counts() -> list[dict]:
    def compute() -> list[dict]:
        return list(Category.objects.annotate(total=Count("clothes")).values("name", "total"))

    return cache.get_or_set("wardrobe:category_counts", compute, timeout=600)
```

**Key naming:** use a prefix and the identifying value, e.g. `f"wardrobe:clothe:{pk}"`. Keys are strings; keep them short and without spaces.

> [!TIP]
> `cache.get()` returns `None` on a miss **and** when `None` was stored. To cache "no result", store a sentinel such as `False` or an empty list.

There is an async API too (`await cache.aget(...)`, `aset`, `adelete`) for async views.

[↑ Back to Contents](#contents)

---

## 4. Caching Views

`cache_page` caches the whole response, keyed by URL. With class-based views, decorate `dispatch`:

```python
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import cache_page


@method_decorator(cache_page(60 * 15), name="dispatch")     # 15 minutes
class ClotheListView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        ...
```

Or cache in the URLconf: `path("", cache_page(60 * 15)(ClotheListView.as_view()), name="list")`.

> [!WARNING]
> A cached page is served to **everyone** who requests that URL. Never cache a page that shows user-specific content (name in the navbar, a CSRF token, a cart) unless you vary it: `vary_on_cookie` caches one copy per session, which usually defeats the purpose. Prefer fragment or low-level caching for personal pages.

```python
from django.views.decorators.vary import vary_on_headers

@method_decorator(vary_on_headers("Accept-Language"), name="dispatch")    # one copy per language
```

[↑ Back to Contents](#contents)

---

## 5. Caching Template Fragments

Cache just the expensive part of a page. Everything outside the block stays dynamic.

```html
{% load cache %}

{% cache 600 category_sidebar %}
  <ul>
    {% for category in nav_categories %}
      <li>{{ category.name }}</li>
    {% endfor %}
  </ul>
{% endcache %}

{% cache 600 clothe_card clothe.pk clothe.updated_at %}    {# extra arguments become part of the key #}
  ...
{% endcache %}
```

Including `updated_at` in the key means an edited object gets a **new key**, so stale copies are simply never read again.

[↑ Back to Contents](#contents)

---

## 6. Site-Wide Cache

Middleware can cache every `GET` and `HEAD` response. It is rarely right for apps with logins; use it for mostly-static public sites.

```python
MIDDLEWARE = [
    "django.middleware.cache.UpdateCacheMiddleware",       # FIRST
    # ... other middleware ...
    "django.middleware.cache.FetchFromCacheMiddleware",    # LAST
]
CACHE_MIDDLEWARE_SECONDS = 600
```

[↑ Back to Contents](#contents)

---

## 7. Invalidation

> "There are only two hard things in computer science: cache invalidation and naming things."

| Strategy | How | Trade-off |
| --- | --- | --- |
| **Expire** | Short `timeout`; accept slightly stale data | Simplest, usually enough |
| **Delete on change** | Delete the key when the data changes | Fresh, but you must remember every write path |
| **Versioned keys** | Put a changing value in the key (`updated_at`, a version number) | Old entries are never read; they expire on their own |

Delete on change with a signal ([Chapter 07](07-signals-and-roles.md)):

```python
# wardrobe/signals.py
from django.core.cache import cache
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Category


@receiver([post_save, post_delete], sender=Category)
def clear_category_cache(sender, **kwargs) -> None:
    transaction.on_commit(lambda: cache.delete("wardrobe:category_counts"))   # only after the data is committed
```

> [!WARNING]
> `QuerySet.update()` and `bulk_create()` don't fire signals ([Chapter 07](07-signals-and-roles.md)), so they won't clear the cache. Delete the key yourself after bulk writes.

[↑ Back to Contents](#contents)

---

## 8. Caching Gotchas

- **`LocMemCache` is per process.** Under several workers each has its own copy; use Redis or Memcached in production.
- **Values are pickled.** Cache simple data (dicts, lists, numbers) rather than live QuerySets or model instances you will mutate. A QuerySet is evaluated when pickled.
- **Stampede.** When a hot key expires, many requests recompute it at once. Use `cache.add()` as a lock or add jitter to timeouts for very hot keys.
- **Measure first.** Cache what is slow *and* read often. Fix N+1 queries ([Chapter 03 §3](03-migrations-and-querysets.md#3-how-querysets-work)) before reaching for a cache.
- **Tests:** use `DummyCache` or call `cache.clear()` in `setUp` so tests don't leak into each other.

[↑ Back to Contents](#contents)

---

## 9. How Django Sends Email

Your code builds a message. A **mailer** (a named entry in `MAILERS`) picks the **backend** that delivers it.

```mermaid
flowchart LR
    C[send_mail or<br/>EmailMessage] --> M[Mailer<br/>MAILERS alias]
    M --> B{Backend}
    B -->|smtp| S[(Mail server)]
    B -->|console / file| D[Terminal or file]
    B -->|locmem| T[mail.outbox in tests]
```

Everything lives in `django.core.mail`.

> [!IMPORTANT]
> All email delivery is configured in one setting: `MAILERS`.

[↑ Back to Contents](#contents)

---

## 10. Configure `MAILERS`

A new Django 6.1 project prints email to the terminal:

```python
# config/settings.py
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    }
}

DEFAULT_FROM_EMAIL = "Wardrobe <no-reply@example.com>"
```

For real delivery, use SMTP and read credentials from the environment:

```python
# production settings
import os

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": os.environ["SMTP_HOST"],
            "use_tls": True,                           # port defaults to 587
            "username": os.environ["SMTP_USERNAME"],
            "password": os.environ["SMTP_PASSWORD"],
            "timeout": 10,
        },
    }
}
```

> [!WARNING]
> Never commit SMTP passwords or API keys. Treat them like `SECRET_KEY`.

### 10.a Backends

Paths start with `django.core.mail.backends.`

| Backend | What it does | Use for |
| --- | --- | --- |
| `smtp.EmailBackend` | Sends through an SMTP server | Production |
| `console.EmailBackend` | Prints the message | Development |
| `filebased.EmailBackend` | Writes to files; needs `"file_path"` in `OPTIONS` | Inspecting output |
| `locmem.EmailBackend` | Stores messages in `mail.outbox` | Tests |
| `dummy.EmailBackend` | Does nothing | Switching email off |

Third-party backends can connect to an email provider's API; see the [Community Ecosystem](https://www.djangoproject.com/community/ecosystem/) page.

> [!TIP]
> `check --deploy` reports `mail.E001` if the `default` mailer uses a development-only backend ([Chapter 09 §3](09-commands-checks-and-cli.md#3-what-are-system-checks)).

### 10.b SMTP options

| Option | Notes |
| --- | --- |
| `host` | Required |
| `port` | Defaults to `587` with TLS, `465` with SSL, `25` with neither |
| `username`, `password` | SMTP login |
| `use_tls` / `use_ssl` | Set **one**: explicit TLS or implicit TLS |
| `timeout` | Seconds. Set it, because by default a stuck server can block indefinitely |
| `ssl_certfile`, `ssl_keyfile` | Client certificate, if the server requires one |

> [!NOTE]
> The SMTP `username` is a login, not the sender. The "From" address comes from `from_email` or `DEFAULT_FROM_EMAIL`. Your provider usually requires that address or domain to be verified.

### 10.c Multiple mailers

Different kinds of email can go different ways. Choose one with `using=`; without it, Django uses `"default"`.

```python
MAILERS = {
    "default": {...},          # your transactional mail
    "newsletters": {...},      # another server or provider
}
```

```python
send_mail("Weekly picks", "...", None, ["ada@example.com"], using="newsletters")
```

An unknown alias raises `MailerDoesNotExist`.

### 10.d Send a test email

```bash
uv run manage.py sendtestemail you@example.com
uv run manage.py sendtestemail you@example.com --using newsletters
```

To exercise real SMTP locally without delivering anything, run a debugging server in a second terminal:

```bash
uvx --from "aiosmtpd>=1.4.5" aiosmtpd -n -l localhost:8025
```

Then use the SMTP backend with `"OPTIONS": {"host": "localhost", "port": 8025}`.

[↑ Back to Contents](#contents)

---

## 11. `send_mail`

The shortcut for one message.

```python
from django.core.mail import send_mail

sent = send_mail(
    subject="Welcome",
    message="Your wardrobe is ready.",
    from_email=None,                        # None → DEFAULT_FROM_EMAIL
    recipient_list=["ada@example.com"],     # always a list
)
```

| Argument | Notes |
| --- | --- |
| `subject`, `message` | Strings; `message` is the plain-text body |
| `from_email` | Required argument, but may be `None` |
| `recipient_list` | Everyone listed sees the others in "To" |
| `html_message=` | Optional HTML version, sent alongside the text |
| `using=` | Optional `MAILERS` alias |

It returns `1` if the message was sent, otherwise `0`.

> [!NOTE]
> "Sent" means the backend accepted it, **not** that it reached the inbox. A mistyped address usually bounces later.

[↑ Back to Contents](#contents)

---

## 12. HTML Email from Templates

Send **both** plain text and HTML. The mail client shows what it supports.

```django-html
{# wardrobe/templates/wardrobe/emails/new_item.txt #}
{% autoescape off %}
Hi {{ name }},

{{ clothe }} was added to your wardrobe.
View it: {{ url }}
{% endautoescape %}
```

```django-html
{# wardrobe/templates/wardrobe/emails/new_item.html #}
<p>Hi {{ name }},</p>
<p><strong>{{ clothe }}</strong> was added to your wardrobe.</p>
<p><a href="{{ url }}">View it</a></p>
```

```python
# wardrobe/emails.py
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from .models import Clothe


def send_new_item_message(clothe: Clothe, to: str, name: str, url: str) -> int:
    context = {"clothe": clothe, "name": name, "url": url}
    message = EmailMultiAlternatives(
        subject="New item added",
        body=render_to_string("wardrobe/emails/new_item.txt", context),
        to=[to],
    )
    message.attach_alternative(
        render_to_string("wardrobe/emails/new_item.html", context), "text/html"
    )
    return message.send()
```

- **Links must be absolute.** In a view, use `request.build_absolute_uri(clothe.get_absolute_url())`.
- **Turn autoescaping off only in `.txt` templates**, so `Tom's` doesn't arrive as `Tom&#x27;s`. Keep it on for HTML.
- **Keep the HTML simple.** Mail clients support much less CSS than browsers, so prefer inline styles.

[↑ Back to Contents](#contents)

---

## 13. `EmailMessage` and Attachments

`send_mail` covers the basics. For CC, BCC, reply-to, headers or attachments, use `EmailMessage`. `EmailMultiAlternatives` is its subclass, so it supports all of these too.

```python
from django.core.mail import EmailMessage

message = EmailMessage(
    subject="Your wardrobe report",
    body="The report is attached.",
    from_email=None,
    to=["ada@example.com"],
    cc=["grace@example.com"],
    bcc=["audit@example.com"],             # hidden from other recipients
    reply_to=["support@example.com"],
    headers={"List-Unsubscribe": "<mailto:unsubscribe@example.com>"},
)
message.attach("report.csv", "type,total\nShirts,4\n", "text/csv")   # from memory
message.attach_file(settings.BASE_DIR / "docs" / "guide.pdf")       # from disk
message.send()                                                       # or send(using="newsletters")
```

`settings` comes from `from django.conf import settings`.

For a file stored in a model's `FileField`, read it through the field so it also works with remote storage:

```python
with invoice.document.open("rb") as file:
    message.attach("invoice.pdf", file.read(), "application/pdf")
```

> [!NOTE]
> For inline images, pass `attach()` a `MIMEPart` from Python's `email.message`. See the [official example](https://docs.djangoproject.com/en/6.1/topics/email/#django.core.mail.EmailMessage.attach).

[↑ Back to Contents](#contents)

---

## 14. Sending Many Messages

`send_mail()` opens a new connection on every call. When sending many messages, reuse one.

**`send_mass_mail`**: separate plain-text messages over one connection.

```python
from django.core.mail import send_mass_mail

messages = tuple(
    ("Reminder", "Update your wardrobe.", None, [email])   # (subject, message, from, recipients)
    for email in ("ada@example.com", "grace@example.com")
)
send_mass_mail(messages)
```

> [!WARNING]
> One message with many addresses in `recipient_list` **shows everyone all the addresses**. Send one message per person.

**`send_messages`**: the same idea for `EmailMessage` objects, including HTML ones.

```python
from django.core import mail

messages = [
    mail.EmailMessage("Reminder", "Update your wardrobe.", None, [email])
    for email in ("ada@example.com", "grace@example.com")
]
mail.mailers.default.send_messages(messages)       # or mail.mailers["newsletters"]
```

To keep the connection open across several calls, use the mailer as a context manager:

```python
with mail.mailers["newsletters"] as backend:
    backend.send_messages(first_batch)
    backend.send_messages(second_batch)
```

For large campaigns, send in batches from a background job, respect your provider's rate limits and include a way to unsubscribe.

[↑ Back to Contents](#contents)

---

## 15. Emailing Admins and Managers

```python
# settings.py
ADMINS = ["admin@example.com"]          # a list of address strings
MANAGERS = ["manager@example.com"]
SERVER_EMAIL = "errors@example.com"     # "From" for these messages
EMAIL_SUBJECT_PREFIX = "[Wardrobe] "    # default: "[Django] "
```

```python
from django.core.mail import mail_admins, mail_managers

mail_admins("Import failed", "The nightly import stopped early.")
mail_managers("New signup", "A new account was created.")
```

> [!TIP]
> With `DEBUG = False`, Django's default logging emails `ADMINS` about server errors (HTTP 500), provided email is configured.

[↑ Back to Contents](#contents)

---

## 16. Password Reset Emails

Django's reset views write and send the email for you. Add the URLs from [Chapter 06 §20](06-admin-and-authentication.md#20-password-management), configure `MAILERS`, then customise as needed:

```python
from django.contrib.auth import views as auth_views
from django.urls import path

urlpatterns = [
    path(
        "password/reset/",
        auth_views.PasswordResetView.as_view(
            subject_template_name="accounts/emails/password_reset_subject.txt",
            email_template_name="accounts/emails/password_reset.txt",
            html_email_template_name="accounts/emails/password_reset.html",   # optional
        ),
        name="password_reset",
    ),
]
```

The email body builds the link from the context Django provides:

```django-html
{# accounts/emails/password_reset.txt #}
{% autoescape off %}
Reset your password:
{{ protocol }}://{{ domain }}{% url 'password_reset_confirm' uidb64=uid token=token %}
{% endautoescape %}
```

The subject template should be a single line. In development, copy the link from the console output.

> [!NOTE]
> The "done" page looks the same whether or not an account exists, so the form doesn't reveal who is registered.

[↑ Back to Contents](#contents)

---

## 17. Sending Safely

Any public page that sends email can be abused for spam or phishing.

| Risk | Defence |
| --- | --- |
| Visitor chooses the recipient | Fix recipients in code, or use addresses you have verified |
| Spam through your forms | Rate-limit them; don't echo the visitor's text to an unverified address |
| Header injection with new lines | Django raises `ValueError` for CR or LF in headers when sending |
| Injected addresses through a display name | Build addresses with `Address`, never f-strings |

```python
from email.headerregistry import Address

recipient = Address(display_name=user.get_full_name(), addr_spec=user.email)
send_mail("Hello", "Welcome!", None, [recipient])     # not f"{name} <{email}>"
```

Django's built-in backends accept `Address` objects. If a third-party one doesn't, pass `str(recipient)`.

### 17.a A contact form

Send **from your own address** and put the visitor's in `reply_to`. Sending "from" their address is likely to fail your provider's checks.

```python
# wardrobe/forms.py
class ContactForm(forms.Form):
    email = forms.EmailField()
    subject = forms.CharField(max_length=100)      # single-line field
    message = forms.CharField(widget=forms.Textarea, max_length=2000)
```

```python
# wardrobe/views.py
class ContactView(View):
    template_name = "wardrobe/contact.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        return render(request, self.template_name, {"form": ContactForm()})

    def post(self, request: HttpRequest) -> HttpResponse:
        form = ContactForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            EmailMessage(
                subject=f"Contact: {data['subject']}",
                body=data["message"],
                to=["support@example.com"],
                reply_to=[data["email"]],
            ).send()
            messages.success(request, "Message sent.")
            return redirect("wardrobe:contact")
        return render(request, self.template_name, {"form": form})
```

This assumes a `path("contact/", ContactView.as_view(), name="contact")` route. Imports are as in the forms and [messages framework](05-forms-and-crud.md#12-messages-framework) sections of [Chapter 05](05-forms-and-crud.md). Add rate limiting before making it public.

### 17.b Handling failures

By default, sending errors raise. Catch them only where you can do something useful, and log them:

```python
import logging

logger = logging.getLogger(__name__)

try:
    message.send()
except OSError:                      # covers SMTP and network errors
    logger.exception("Could not send email")
```

[↑ Back to Contents](#contents)

---

## 18. Send After Commit, in the Background

Sending inside a request makes the user wait for the mail server. There are two separate concerns:

| Concern | Solution |
| --- | --- |
| Don't email about data that gets rolled back | `transaction.on_commit` ([Chapter 07 §4](07-signals-and-roles.md#4-side-effects-after-commit)) |
| Don't make the user wait | A background task ([§20](#20-what-is-the-tasks-framework)) with a backend that has a worker |

```python
from functools import partial

from django.db import transaction

transaction.on_commit(partial(send_new_item_email.enqueue, clothe_pk=clothe.pk))
```

`send_new_item_email` is defined in [§22](#22-define-a-task).

> [!NOTE]
> `on_commit` alone does **not** run in the background. Nor does Django's `ImmediateBackend`.

[↑ Back to Contents](#contents)

---

## 19. Testing Email

The test runner swaps in the in-memory backend, so no real email is sent. Each message lands in `mail.outbox`, which is emptied between tests.

```python
from django.core import mail
from django.test import TestCase


class EmailTests(TestCase):
    def test_sends_welcome_email(self):
        mail.send_mail("Welcome", "Hello!", None, ["ada@example.com"])

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.subject, "Welcome")
        self.assertEqual(message.to, ["ada@example.com"])
        self.assertEqual(message.sent_using, "default")      # which mailer was used
```

For HTML email, `message.alternatives` holds the extra versions:

```python
self.assertEqual(message.alternatives[0].mimetype, "text/html")
self.assertIn("Ada", message.alternatives[0].content)
```

If the code sends inside `on_commit`, `TestCase` never really commits. Run the callbacks explicitly:

```python
with self.captureOnCommitCallbacks(execute=True):
    self.client.post("/wardrobe/new/", data)      # data: valid form values
```

If those callbacks enqueue a task, also use `ImmediateBackend` so it runs ([§25](#25-testing-tasks)).

[↑ Back to Contents](#contents)

---

## 20. What is the Tasks Framework?

Some work should not block a response: sending email, resizing an image, calling a slow API. A **task** is a function you ask Django to run *later, elsewhere*.

```mermaid
flowchart LR
    V[View] -->|enqueue| Q[(Queue store)]
    V -->|returns immediately| U([User])
    Q --> W[Worker process]
    W -->|status + result| Q
```

> [!IMPORTANT]
> Django handles **defining, validating, queueing and reading results**. It does **not** ship a worker that executes queued tasks. Its built-in backends are for development and testing; production needs a third-party backend that provides a worker and a durable queue (see the Django [Community Ecosystem](https://www.djangoproject.com/community/ecosystem/) page).

[↑ Back to Contents](#contents)

---

## 21. Configure a Backend

```python
# settings.py
TASKS = {
    "default": {
        "BACKEND": "django.tasks.backends.immediate.ImmediateBackend",
    }
}
```

| Backend | What it does | Use for |
| --- | --- | --- |
| `ImmediateBackend` | Runs the task **right away, in the same process** | Development, tests |
| `DummyBackend` | Stores the task and **never runs it** | Tests that only assert "it was enqueued" |
| Third-party | Real queue + worker | Production |

Switching to a real backend later means changing only `BACKEND`; your task code stays the same.

[↑ Back to Contents](#contents)

---

## 22. Define a Task

By convention tasks live in `tasks.py`. Decorate a **module-level function** with `@task`.

```python
# wardrobe/tasks.py
from django.core.mail import send_mail
from django.tasks import task

from .models import Clothe


@task
def send_new_item_email(clothe_pk: int) -> int:
    clothe = Clothe.objects.get(pk=clothe_pk)               # re-fetch inside the task
    return send_mail(
        subject="New item added",
        message=f"{clothe} was added to your wardrobe.",
        from_email=None,
        recipient_list=["owner@example.com"],
    )
```

`send_mail` and the `MAILERS` setting are covered in [§9](#9-how-django-sends-email).

Options go on the decorator:

```python
@task(priority=2, queue_name="emails")
def send_new_item_email(clothe_pk: int) -> int: ...
```

> [!WARNING]
> Arguments and return values are **serialised to JSON**, so they must survive a `json.dumps()` / `json.loads()` round trip unchanged. Pass a **primary key**, not a model instance. `datetime` objects fail, and a tuple comes back as a list.

Need to know how the task is running (which attempt, its result id)? Ask for the context:

```python
@task(takes_context=True)
def send_new_item_email(context, clothe_pk: int) -> None:
    print(f"Attempt {context.attempt}, result id {context.task_result.id}")
```

The first parameter of a `takes_context` task must be `context`.

[↑ Back to Contents](#contents)

---

## 23. Enqueue a Task

```python
result = send_new_item_email.enqueue(clothe_pk=clothe.pk)       # async variant: await ...aenqueue(...)
```

Use it in a view:

```python
from functools import partial

from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views import View

from .forms import ClotheForm
from .tasks import send_new_item_email


class ClotheCreateView(View):
    def post(self, request: HttpRequest) -> HttpResponse:
        form = ClotheForm(request.POST, request.FILES)
        if form.is_valid():
            clothe = form.save()
            transaction.on_commit(partial(send_new_item_email.enqueue, clothe_pk=clothe.pk))
            return redirect("wardrobe:detail", pk=clothe.pk)
        return render(request, "wardrobe/clothe_form.html", {"form": form})
```

> [!WARNING]
> **The transaction trap.** A worker runs in another process with its own database connection. If you enqueue *inside* a transaction, the worker can start before the data is committed and not find it. Wrap the call in `transaction.on_commit(...)`, binding the arguments with `functools.partial` as above ([Chapter 03 §15](03-migrations-and-querysets.md#15-transactions)).

Change a task's settings for one call without altering the original:

```python
send_new_item_email.using(priority=10).enqueue(clothe_pk=clothe.pk)
```

[↑ Back to Contents](#contents)

---

## 24. Read the Result

`enqueue()` returns a `TaskResult`.

```python
result = send_new_item_email.enqueue(clothe_pk=1)

result.id             # unique id: store it to look the result up later
result.status         # READY, RUNNING, FAILED or SUCCESSFUL
result.refresh()      # re-read the latest state from the backend
result.return_value   # the function's return value (once SUCCESSFUL)
result.errors         # exceptions and tracebacks (if FAILED)
```

Look a result up later, from another request:

```python
result = send_new_item_email.get_result(result_id)
```

Because the status can change after the view has returned, a task is **fire-and-forget by default**. If the user needs the outcome, store the `result.id` and show a "processing" state that polls or refreshes.

[↑ Back to Contents](#contents)

---

## 25. Testing Tasks

```python
from django.test import TestCase, override_settings

IMMEDIATE = {"default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"}}
DUMMY = {"default": {"BACKEND": "django.tasks.backends.dummy.DummyBackend"}}


class TaskTests(TestCase):
    @override_settings(TASKS=IMMEDIATE)
    def test_task_runs_and_succeeds(self):
        result = send_new_item_email.enqueue(clothe_pk=self.clothe.pk)
        self.assertEqual(result.status.name, "SUCCESSFUL")

    @override_settings(TASKS=DUMMY)
    def test_view_enqueues_a_task(self):
        from django.tasks import default_task_backend

        default_task_backend.clear()
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/wardrobe/new/", self.valid_data)   # your form's valid fields
        self.assertEqual(len(default_task_backend.results), 1)
```

> [!IMPORTANT]
> The view enqueues inside `transaction.on_commit`, but `TestCase` never commits its transaction. `captureOnCommitCallbacks(execute=True)` runs the pending callbacks when the block ends, so make your assertions **after** it.

[↑ Back to Contents](#contents)

---

## 26. Task, Signal or Command?

| Need | Use |
| --- | --- |
| Slow work **started by a request** (email, thumbnails) | **Task** |
| React to a model event across apps | **Signal** ([Chapter 07](07-signals-and-roles.md)); have it `enqueue` a task if the reaction is slow |
| Run on a **schedule** (nightly cleanup) | **Management command** ([Chapter 09 §1](09-commands-checks-and-cli.md#1-writing-your-own-command)) triggered by cron or a scheduler |
| Must complete before the response | Plain code, not a task |

[↑ Back to Contents](#contents)

---

## 27. Checkpoint ✅

- [ ] I can configure `CACHES` and explain why `LocMemCache` is for development only
- [ ] I can cache a value with `cache.get_or_set()`
- [ ] I can cache a view (with `method_decorator`) and a template fragment
- [ ] I know three ways to invalidate and why a cached page must not contain personal data
- [ ] I can configure `MAILERS` for development and production
- [ ] I can send plain-text, HTML and attached email
- [ ] I can send many messages without exposing recipients
- [ ] I can protect an email-sending form from abuse
- [ ] I know the difference between sending after commit and sending in the background
- [ ] I can test email with `mail.outbox`
- [ ] I can explain what Django's tasks framework provides and what it leaves to a worker
- [ ] I can define a task, enqueue it, and read its `TaskResult`
- [ ] I know why arguments must be JSON-serialisable and why to pass a `pk`
- [ ] I use `transaction.on_commit` when enqueueing after a write

**Next →** [Chapter 09: Commands, System Checks and Standalone CLI](09-commands-checks-and-cli.md)

🏠 [Home](README.md) · ◀ [Signals and Roles](07-signals-and-roles.md) · [Commands, Checks and CLI](09-commands-checks-and-cli.md) ▶
