<!-- ramani: site/dev/app/b_django/09-commands-checks-and-cli.md -->
🏠 [Home](README.md) · ◀ [Caching, Email and Tasks](08-caching-email-and-tasks.md)

# 🖥️ Django: Commands, System Checks and Standalone CLI

> [!NOTE]
> **Chapter 09 · 🌳 Advanced.** Write your own management commands, let Django inspect your project for mistakes, then build a command-line tool on the same machinery: no website, no database, almost no settings.

**🎯 What you'll learn**

- Write a custom management command and call it from code with `call_command`
- What system checks are, `check --deploy`, writing your own, and `requires_system_checks`
- Why Django's command system makes a good CLI framework
- Minimal settings, colored output, wiring a console script with `uv`, testing, and growing the tool later

## Contents

- [1. Writing Your Own Command](#1-writing-your-own-command)
- [2. Calling Commands from Code](#2-calling-commands-from-code)
- [3. What are System Checks?](#3-what-are-system-checks)
- [4. Running Checks](#4-running-checks)
- [5. Writing Your Own Check](#5-writing-your-own-check)
- [6. Silencing Checks](#6-silencing-checks)
- [7. Checks and Management Commands](#7-checks-and-management-commands)
- [8. The Idea: Django as a CLI Framework](#8-the-idea-django-as-a-cli-framework)
- [9. CLI Project Layout](#9-cli-project-layout)
- [10. Minimal Settings](#10-minimal-settings)
- [11. The CLI Entry Point](#11-the-cli-entry-point)
- [12. The CLI Command](#12-the-cli-command)
- [13. Colored Output](#13-colored-output)
- [14. A Single-Command Tool](#14-a-single-command-tool)
- [15. Testing a CLI](#15-testing-a-cli)
- [16. Shipping It](#16-shipping-it)
- [17. Growing Later](#17-growing-later)
- [18. Checkpoint ✅](#18-checkpoint-)

---

## 1. Writing Your Own Command

Custom commands are for tasks you run from the terminal or a scheduler: imports, cleanups, reports.

```
wardrobe/
└── management/
    ├── __init__.py
    └── commands/
        ├── __init__.py
        └── archive_old_clothes.py      # → manage.py archive_old_clothes
```

```python
# wardrobe/management/commands/archive_old_clothes.py
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from wardrobe.models import Clothe


class Command(BaseCommand):
    help = "Archive clothes not worn for N days."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--days", type=int, default=365, help="Inactivity threshold")
        parser.add_argument("--dry-run", action="store_true", help="Show count without changing data")

    def handle(self, *args, **options) -> None:
        days = options["days"]
        if days < 1:
            raise CommandError("--days must be at least 1.")

        cutoff = timezone.now() - timedelta(days=days)
        queryset = Clothe.objects.filter(last_worn__lt=cutoff, is_archived=False)
        count = queryset.count()

        if options["dry_run"]:
            self.stdout.write(f"{count} item(s) would be archived.")
            return

        queryset.update(is_archived=True)
        self.stdout.write(self.style.SUCCESS(f"Archived {count} item(s)."))
```

```bash
uv run manage.py archive_old_clothes --days 180 --dry-run
```

- Use `self.stdout.write` (not `print`) so output can be captured in tests.
- Raise `CommandError` for user-facing failures; Django prints it and exits non-zero.
- Test with `call_command("archive_old_clothes", days=30)` ([§2](#2-calling-commands-from-code)).
- Django runs the **system checks** before every command. Commands that don't need them can opt out; see [§3](#3-what-are-system-checks).
- Want a standalone CLI built on management commands, without a website? See [§8](#8-the-idea-django-as-a-cli-framework).

[↑ Back to Contents](#contents)

---

## 2. Calling Commands from Code

`call_command` runs any management command from Python: tests, scripts, views, other commands.

```python
from io import StringIO

from django.core.management import call_command

call_command("migrate")                                    # no arguments
call_command("loaddata", "initial_data", verbosity=0)      # positional args first, options as kwargs
call_command("archive_old_clothes", days=30, dry_run=True) # kwargs use the option's dest name (dry_run)
call_command("archive_old_clothes", "--days", "30", "--dry-run")   # or CLI-style strings

out = StringIO()
call_command("archive_old_clothes", days=30, dry_run=True, stdout=out)   # capture output
assert "would be archived" in out.getvalue()
```

In a test:

```python
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase


class ArchiveCommandTests(TestCase):
    def test_rejects_zero_days(self):
        with self.assertRaises(CommandError):
            call_command("archive_old_clothes", days=0)
```

| Detail         | Behaviour                                                                   |
| -------------- | --------------------------------------------------------------------------- |
| Option names   | Use the `dest` (`dry_run`), not the flag (`--dry-run`), when passing kwargs |
| `CommandError` | Raised to the caller instead of printing and exiting                        |
| System checks  | **Skipped** by default (`skip_checks=True`)                                 |
| Output         | `stdout=` / `stderr=` redirect it, which makes assertions easy              |

[↑ Back to Contents](#contents)

---

## 3. What are System Checks?

A **system check** is a function that looks at your project (settings, models, URLs, templates…) and returns a list of problems. Django runs them automatically, so many mistakes are caught at startup rather than in production.

```mermaid
flowchart LR
    CMD[manage.py command] --> RUN[Run registered checks]
    RUN --> E{Any Error<br/>or Critical?}
    E -->|yes| STOP[Print messages and stop]
    E -->|no| GO[Run the command]
```

Checks run for `runserver`, `migrate`, `makemigrations`, `test` and the `check` command itself. A message has a **level**, an **id** and an optional **hint**:

```
?: (security.W004) You have not set a value for the SECURE_HSTS_SECONDS setting. ...
    HINT: ...
wardrobe.Clothe.type: (fields.E005) 'choices' must be a mapping or an iterable ...
```

| Level        | Class             | Value | Effect                        |
| ------------ | ----------------- | ----- | ----------------------------- |
| Debug        | `checks.Debug`    | 10    | Hidden unless verbose         |
| Info         | `checks.Info`     | 20    | Shown                         |
| Warning      | `checks.Warning`  | 30    | Shown; does not stop anything |
| **Error**    | `checks.Error`    | 40    | **Stops** the command         |
| **Critical** | `checks.Critical` | 50    | **Stops** the command         |

The id is `<area>.<letter><number>`: `W` for warning, `E` for error (`models.E001`, `security.W004`).

[↑ Back to Contents](#contents)

---

## 4. Running Checks

```bash
uv run manage.py check                          # all checks
uv run manage.py check wardrobe                 # one app
uv run manage.py check --tag models             # only checks with a tag
uv run manage.py check --list-tags              # list available tags
uv run manage.py check --deploy                 # extra production checks (security, caching…)
uv run manage.py check --deploy --fail-level WARNING   # non-zero exit on warnings too (good for CI)
```

> [!TIP]
> Run `check --deploy` against your **production** settings before every release. It flags `DEBUG = True`, a missing `SECURE_SSL_REDIRECT`, weak `SECRET_KEY` values and more.

Built-in tags include `admin`, `caches`, `compatibility`, `database`, `files`, `models`, `security`, `signals`, `staticfiles`, `templates` and `urls`.

[↑ Back to Contents](#contents)

---

## 5. Writing Your Own Check

A check is a function that accepts `app_configs` and `**kwargs` and returns a list of messages (empty list = all good). Register it with `@checks.register`.

```python
# wardrobe/checks.py
from django.conf import settings
from django.core import checks


@checks.register("wardrobe")                       # a custom tag, so `check --tag wardrobe` works
def check_upload_limit(app_configs, **kwargs) -> list[checks.CheckMessage]:
    errors: list[checks.CheckMessage] = []
    limit = getattr(settings, "WARDROBE_MAX_UPLOAD_MB", None)

    if limit is None:
        errors.append(
            checks.Warning(
                "WARDROBE_MAX_UPLOAD_MB is not set.",
                hint="Add WARDROBE_MAX_UPLOAD_MB = 5 to settings.py.",
                id="wardrobe.W001",
            )
        )
    elif limit <= 0:
        errors.append(
            checks.Error(
                "WARDROBE_MAX_UPLOAD_MB must be greater than zero.",
                id="wardrobe.E001",
            )
        )
    return errors
```

Register the module when the app starts, the same way as signals ([Chapter 07](07-signals-and-roles.md)):

```python
# wardrobe/apps.py
class WardrobeConfig(AppConfig):
    name = "wardrobe"

    def ready(self) -> None:
        from . import checks  # noqa: F401
```

**Deployment-only checks** run just for `check --deploy`:

```python
@checks.register(checks.Tags.security, deploy=True)
def check_debug_off(app_configs, **kwargs) -> list[checks.CheckMessage]:
    if settings.DEBUG:
        return [checks.Error("DEBUG must be False in production.", id="wardrobe.E002")]
    return []
```

**Model checks:** override the `check()` classmethod and call `super()` first. Pass `obj=` so the message names the model.

```python
class Clothe(models.Model):
    @classmethod
    def check(cls, **kwargs) -> list[checks.CheckMessage]:
        errors = super().check(**kwargs)
        if not cls._meta.ordering:
            errors.append(
                checks.Warning(
                    "Clothe has no default ordering; paginated lists may be unstable.",
                    obj=cls,
                    id="wardrobe.W002",
                )
            )
        return errors
```

[↑ Back to Contents](#contents)

---

## 6. Silencing Checks

```python
# settings.py
SILENCED_SYSTEM_CHECKS = [
    "models.W042",          # id of a warning you have decided to accept
]
```

Silence a check only when you have understood it and chosen to accept it. Warnings are usually telling you something.

[↑ Back to Contents](#contents)

---

## 7. Checks and Management Commands

Every command declares whether it needs the checks via **`requires_system_checks`** (note the `s`):

| Value                   | Meaning                                              |
| ----------------------- | ---------------------------------------------------- |
| `"__all__"`             | Run **every** check before the command (the default) |
| `(checks.Tags.models,)` | Run only checks with these tags                      |
| `()`                    | Run **none**                                         |

```python
from django.core import checks
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Print a report. Needs the models, not the whole project."
    requires_system_checks = (checks.Tags.models,)
```

```python
class Command(BaseCommand):
    help = "Doesn't touch the project at all."
    requires_system_checks = ()                  # skip all checks
    requires_migrations_checks = False           # (default) don't warn about unapplied migrations
```

> [!WARNING]
> Use a **tuple** (or list), never `None` or `False`: Django raises `TypeError` for anything that isn't `"__all__"`, a list or a tuple. An empty **tuple** also keeps `ruff` happy, because a list literal as a class attribute triggers `RUF012`.

Other ways to skip checks:

| How                           | Scope                                                    |
| ----------------------------- | -------------------------------------------------------- |
| `--skip-checks` flag          | One run of a command that normally checks                |
| `call_command(...)`           | Skipped by default ([§2](#2-calling-commands-from-code)) |
| `requires_system_checks = ()` | That command, always                                     |

Commands for tools that run without a full project (a standalone CLI, a data-fixing script) are the usual reason to switch checks off; see [§8](#8-the-idea-django-as-a-cli-framework).

[↑ Back to Contents](#contents)

---

## 8. The Idea: Django as a CLI Framework

Management commands already give you argument parsing (`argparse`), `--help`, `--version`, `-v/--verbosity`, `--no-color`, error handling with exit codes, colored output and `call_command` for tests. A CLI package can borrow all of it:

```mermaid
flowchart LR
    T[Terminal: mycli greet Ada] --> E[console script<br/>mycli.cli:main]
    E --> S[Minimal settings<br/>INSTALLED_APPS = mycli]
    S --> U[ManagementUtility]
    U --> C[management/commands/greet.py]
    C --> O[Colored output]
```

| You keep                                                  | You drop                                        |
| --------------------------------------------------------- | ----------------------------------------------- |
| Command classes, argument parsing, styles, `call_command` | URLs, templates, admin, sessions, auth          |
| The ORM, _if_ you add a database later                    | System checks, the database (until you need it) |

[↑ Back to Contents](#contents)

---

## 9. CLI Project Layout

Create the package with `uv`:

```bash
uv init --package mycli --python 3.14      # src/ layout with a build system
cd mycli
uv add "django>=6.1"
```

```
mycli/
├── pyproject.toml
└── src/
    └── mycli/
        ├── __init__.py
        ├── __main__.py            # python -m mycli
        ├── cli.py                 # the entry point
        ├── settings.py            # minimal Django settings
        └── management/
            ├── __init__.py
            └── commands/
                ├── __init__.py
                └── greet.py       # → mycli greet
```

```toml
# pyproject.toml
[project]
name = "mycli"
version = "0.1.0"
requires-python = ">=3.14"
dependencies = ["django>=6.1"]

[project.scripts]
mycli = "mycli.cli:main"           # creates the `mycli` executable
```

The `management/commands/` folders must live **inside an app listed in `INSTALLED_APPS`**; that is how Django finds them. Here the package `mycli` is that app.

[↑ Back to Contents](#contents)

---

## 10. Minimal Settings

```python
# src/mycli/settings.py
INSTALLED_APPS = ["mycli"]      # the only app: it holds the commands

USE_TZ = True
LOGGING_CONFIG = None           # don't let Django configure logging; the CLI stays in charge
```

That is the whole file. What you can leave out, and why:

| Setting                                   | Needed?                                                                             |
| ----------------------------------------- | ----------------------------------------------------------------------------------- |
| `DATABASES`                               | No. It defaults to "no database". Add it only if a command uses the ORM             |
| `SECRET_KEY`                              | Only if something signs data (sessions, cookies, `signing`). A CLI normally doesn't |
| `ROOT_URLCONF`, `TEMPLATES`, `MIDDLEWARE` | No: nothing serves HTTP                                                             |
| `django.contrib.*` apps                   | No                                                                                  |

**Alternative: no settings file at all.** Configure in code before Django starts:

```python
from django.conf import settings

if not settings.configured:
    settings.configure(INSTALLED_APPS=["mycli"], USE_TZ=True, LOGGING_CONFIG=None)
```

[↑ Back to Contents](#contents)

---

## 11. The CLI Entry Point

```python
# src/mycli/cli.py
import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mycli.settings")

    from django.core.management import execute_from_command_line

    execute_from_command_line(["mycli", *sys.argv[1:]])      # "mycli" becomes the program name in --help
```

```python
# src/mycli/__main__.py
from mycli.cli import main

main()
```

Import Django **inside** `main()` so the settings variable is set first. Passing `"mycli"` as `argv[0]` makes help and error text say `mycli`, not `__main__.py`.

[↑ Back to Contents](#contents)

---

## 12. The CLI Command

```python
# src/mycli/management/commands/greet.py
from importlib.metadata import version

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Greet someone."

    requires_system_checks = ()                 # no checks: there is no project to check
    requires_migrations_checks = False          # no database
    suppressed_base_arguments = frozenset({"--settings", "--pythonpath", "--traceback"})   # hide Django-isms from --help

    def get_version(self) -> str:
        return version("mycli")                 # `mycli greet --version` shows YOUR version

    def add_arguments(self, parser) -> None:
        parser.add_argument("name", help="Who to greet")
        parser.add_argument("--shout", action="store_true", help="UPPERCASE the greeting")

    def handle(self, *args, **options) -> None:
        name = options["name"].strip()
        if not name:
            raise CommandError("name must not be empty.")      # prints in red, exits with code 1

        greeting = f"Hello, {name}!"
        if options["shout"]:
            greeting = greeting.upper()

        if options["verbosity"] >= 2:
            self.stdout.write(self.style.NOTICE(f"(greeting {name!r})"))
        self.stdout.write(self.style.SUCCESS(greeting))
```

```bash
uv run mycli greet Ada
uv run mycli greet Ada --shout -v 2
uv run mycli greet --help
uv run mycli greet "   "          # → CommandError, exit code 1
```

- `requires_system_checks = ()` disables the checks ([§3](#3-what-are-system-checks)). The attribute must be a tuple or list or `"__all__"`; `None` raises `TypeError`, and a tuple keeps `ruff`'s `RUF012` quiet.
- `suppressed_base_arguments` is a `frozenset` for the same `RUF012` reason.
- `self.stdout` and `self.stderr` wrap `sys.stdout` / `sys.stderr`; `stderr` is already styled as an error.

[↑ Back to Contents](#contents)

---

## 13. Colored Output

Inside a command, `self.style` is ready to use. Colors turn themselves **off** when output isn't a terminal (a pipe, a file, CI), and `--no-color` / `--force-color` are built-in flags.

| `self.style.…`                     | Typical use                                   |
| ---------------------------------- | --------------------------------------------- |
| `SUCCESS`                          | Finished OK (green)                           |
| `WARNING`                          | Something to notice (yellow)                  |
| `ERROR`                            | A failure (red)                               |
| `NOTICE`                           | Side information (red/dim, varies by palette) |
| `MIGRATE_HEADING`, `MIGRATE_LABEL` | Section headings and labels, as in `migrate`  |
| `HTTP_SUCCESS`, `HTTP_NOT_FOUND`…  | Status-code coloring                          |
| `SQL_KEYWORD`, `SQL_TABLE`…        | SQL output                                    |

```python
self.stdout.write(self.style.SUCCESS("Done"))
self.stdout.write("Careful", self.style.WARNING)       # a style_func can also be the second argument
self.stderr.write("Could not read the file")            # red automatically
```

Outside a command (for example in `cli.py`), use the helpers in `django.core.management.color`:

```python
from django.core.management.color import color_style, no_style, supports_color
from django.utils import termcolors

style = color_style()                       # same palette the commands use; respects the terminal
print(style.ERROR("Something failed"))

plain = no_style()                          # every style is a no-op: for tests or --no-color
print(plain.ERROR("Something failed"))      # "Something failed", no escape codes

supports_color()                            # True if the terminal can show colors

bold_cyan = termcolors.make_style(opts=("bold",), fg="cyan")    # your own style
print(bold_cyan("mycli"))
```

Users can recolor everything with the `DJANGO_COLORS` environment variable, for example `DJANGO_COLORS="light"` (palette for light terminals) or `DJANGO_COLORS="nocolor"`.

[↑ Back to Contents](#contents)

---

## 14. A Single-Command Tool

`execute_from_command_line` lists Django's built-in commands too (`mycli check`, `mycli shell`…). For a tool that does **one thing**, skip the dispatcher and run your command class directly:

```python
# src/mycli/cli.py
import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mycli.settings")

    import django

    django.setup()

    from mycli.management.commands.greet import Command

    Command().run_from_argv(["mycli", "greet", *sys.argv[1:]])
```

```bash
uv run mycli Ada --shout      # no "greet" subcommand word
```

`run_from_argv` parses the arguments, runs the command, prints a `CommandError` neatly and exits with its return code.

[↑ Back to Contents](#contents)

---

## 15. Testing a CLI

```python
# tests/conftest.py
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mycli.settings")
django.setup()
```

```python
# tests/test_greet.py
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError


def test_greets_politely():
    out = StringIO()
    call_command("greet", "Ada", stdout=out)
    assert "Hello, Ada!" in out.getvalue()


def test_shout():
    out = StringIO()
    call_command("greet", "Ada", shout=True, stdout=out)
    assert "HELLO, ADA!" in out.getvalue()


def test_empty_name_fails():
    with pytest.raises(CommandError):
        call_command("greet", " ")
```

```bash
uv add --dev pytest
uv run pytest
```

`call_command` ([§2](#2-calling-commands-from-code)) skips system checks by default and raises `CommandError` instead of exiting.

[↑ Back to Contents](#contents)

---

## 16. Shipping It

```bash
uv build                    # wheel + sdist in dist/
uv tool install .           # install `mycli` as a global tool
mycli greet Ada
uvx --from . mycli greet Ada    # run once without installing
```

[↑ Back to Contents](#contents)

---

## 17. Growing Later

Because it is still Django, you can add pieces **when** you need them:

```python
# settings.py: a small local database (e.g. for caching results or storing history)
from pathlib import Path

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path.home() / ".mycli" / "db.sqlite3",
    }
}
```

Add `models.py` to the `mycli` app, then `makemigrations` / `migrate` work as usual ([Chapter 03](03-migrations-and-querysets.md)). Commands that use the ORM can keep `requires_system_checks = ()`, or opt back in with `(checks.Tags.models,)`.

> [!TIP]
> **When Django is the wrong tool:** for a tiny one-off script, `argparse` or a dedicated CLI library is lighter and starts faster. Choose this pattern when you want Django's commands, ORM, settings and testing story in a tool that isn't a website.

[↑ Back to Contents](#contents)

---

## 18. Checkpoint ✅

- [ ] I can write a custom management command with arguments
- [ ] I can run a command from code with `call_command` and test it
- [ ] I can read a check message (level, id, hint)
- [ ] I run `check --deploy` before releasing
- [ ] I can register my own check and give it a tag
- [ ] I know `requires_system_checks` takes `"__all__"`, a tuple or a list, and how to disable it for one command
- [ ] I can lay out a `uv` package whose commands live in `management/commands/`
- [ ] I can write minimal settings (`INSTALLED_APPS`, `USE_TZ`, `LOGGING_CONFIG = None`) and explain what I left out
- [ ] I can color output with `self.style` and `django.core.management.color`
- [ ] I can test a command with `call_command` and ship it with `uv tool install`

**🎓 You've finished the Django course. Next, make your pages reactive with [Learn HTMX with Django](../d_htmx/README.md).**

[⬅️ Back to Home](README.md)

🏠 [Home](README.md) · ◀ [Caching, Email and Tasks](08-caching-email-and-tasks.md)
