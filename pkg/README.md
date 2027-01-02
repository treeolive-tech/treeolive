<!-- ramani: pkg/README.md -->
<h1 align="center">Treeolive Framework</h1>

<p align="center">
  <strong>Django, minus the setup tax.</strong><br>
  Drop a folder in <code>app/</code> and it is installed and routed. Bootstrap and Sass compile themselves. A content security policy is wired in.
</p>

<div align="center">

[![PyPI version](https://img.shields.io/pypi/v/treeolive?color=006600&label=pypi&include_prereleases)](https://pypi.org/project/treeolive/)
[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django 6.1+](https://img.shields.io/badge/django-6.1%2B-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Built with uv](https://img.shields.io/badge/built%20with-uv-DE5FE9)](https://docs.astral.sh/uv/)
![Status: alpha](https://img.shields.io/badge/status-alpha-E95420)
![MIT license](https://img.shields.io/badge/license-MIT-blue)

</div>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#what-you-get">What you get</a> ·
  <a href="#project-layout">Layout</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#settings">Settings</a> ·
  <a href="#sass-and-bootstrap">Sass &amp; Bootstrap</a> ·
  <a href="#deploying">Deploying</a>
</p>

> **Treeolive Framework** is an independent framework layer on top of Django. It keeps Django's models, views, admin and ORM exactly as they are, and removes the parts of a new project that are the same every time: listing apps, wiring URLs, serving CSS, choosing a database, setting a content security policy and building for deployment. You write `app/blog/`; Treeolive Framework does the rest.

> Treeolive Framework is an independent project and is not affiliated with or endorsed by the Django Software Foundation.

```console
$ treeolive startproject mysite && cd mysite
$ treeolive startapp blog
$ treeolive runserver
```

## Why

Every Django project starts with the same afternoon: add the app to `INSTALLED_APPS`, add its URLs to the root `urls.py`, wire up static files, bolt on a CSS build, swap SQLite for Postgres in production, remember the middleware order. Treeolive Framework makes those decisions once, in code you can read, and lets you override any of them in `settings.py`.

## Quick start

You need Python 3.14+. Install the optional `bootstrap` extra for Bootstrap, Bootstrap Icons and a bundled Dart Sass compiler (the `sass` extra is the compiler alone). Without either, explicitly set `SASS_EXECUTABLE` to a Sass executable path or to `"auto"` to search `PATH`.

```bash
uv tool install "treeolive[bootstrap]"  # the command, Bootstrap and a bundled Sass compiler
treeolive startproject mysite         # create a project
cd mysite
treeolive startapp blog               # create app/blog
treeolive migrate
treeolive runserver                   # builds Sass, serves, live-reloads
```

Prefer pip? `pip install "treeolive[bootstrap]"`. Using Postgres or Vercel? Add an extra:

```bash
uv add "treeolive[postgres]"       # psycopg 3 with the connection pool
uv add "treeolive[vercel]"
```

`trv` is a shorter alias for `treeolive`. Run `treeolive help` for the full list of commands.

## What you get

- 🔎 **Apps find themselves.** Every folder in `app/` that has an `apps.py` is installed as `app.<folder>`. No list to maintain.
- 🛣️ **URLs wire themselves.** Any app with a `urls.py` is mounted at `/<app label>/`. One app (default `app.home`) is the home app, mounted at `/` and placed last so it can be a catch-all.
- 🎨 **Bootstrap and Sass, no Node.** Pick the Bootstrap parts you want with `BOOTSTRAP_INCLUDES`, write `.scss` beside your templates, and Dart Sass compiles both. See the [full Sass guide](https://github.com/treeolive-tech/treeolive/blob/main/pkg/src/treeolive/contrib/sass/README.md).
- ⚡ **Live reload in development.** `django-browser-reload` is added when `DEBUG=True`, and waits for the CSS to finish compiling before it refreshes.
- 🛡️ **Content Security Policy on by default.** Django's built-in CSP middleware, with nonces for scripts and styles and Google Fonts allowed.
- 🗜️ **Compression built in.** Brotli and gzip through `django-http-compression`.
- 🐘 **Database from one variable.** Set `DATABASE_URL` for Postgres. Leave it unset and you get SQLite.
- 🧱 **A tidy `.trv/` folder.** Generated files live in one git-ignored place, never inside the installed package.
- 🚢 **Deploy workflow included.** One command writes a GitHub Actions workflow that builds a ready-to-run `deploy` branch.
- 🧪 **Checks that explain themselves.** Treeolive checks catch missing static settings, ignored apps, missing Sass, and insecure production settings.
- 🧹 **Linting wired up.** New projects ship with `pre-commit`, `ruff` through `uv format` and `uv check`, `djlint` for templates and [`ramani`](https://github.com/treeolive-tech/ramani) for path comments.

## Project layout

```text
mysite/
├── app/
│   ├── home/               the home app (created for you)
│   │   ├── apps.py
│   │   └── ...             models, views, urls.py, templates, static
│   └── settings.py         every setting, in one readable file
├── pyproject.toml
├── README.md
└── .pre-commit-config.yaml
```

There is no `manage.py`, `asgi.py` or `wsgi.py` to maintain. In development, `treeolive` takes the place of `manage.py`. For deployment, `treeolive createfile` writes them when you need them (see [Deploying](#deploying)).

Generated and local files stay out of git:

```text
.trv/             generated static files and build stamps
.env*          local environment files
db.sqlite3     the development database
public/        collected static and media files
```

### How apps and URLs are found

```text
app/
├── blog/   apps.py  urls.py     →  installed as app.blog, mounted at /blog/
├── shop/   apps.py  urls.py     →  installed as app.shop, mounted at /shop/
├── home/   apps.py  urls.py     →  installed as app.home, mounted at / (last)
└── notes/  models.py            →  ignored: no apps.py, so not an app
```

Change the home app with `HOME_APP = "app.landing"`, and where it is mounted with `HOME_URL = "start"`.

To send visitors of the home URL somewhere else, set `HOME_REDIRECT_URL` to a path, a full URL or a URL name, such as `"admin:index"`. The home app's other routes keep working.

## Commands

Use `treeolive` anywhere. Commands that need a project (those that touch `app/settings.py`) are hidden, and refuse to run, outside one.

| Command                                           | What it does                                                                      |
| ------------------------------------------------- | --------------------------------------------------------------------------------- |
| `treeolive startproject NAME`                     | Create a project with settings in `app/` and a first `home` app                   |
| `treeolive startapp NAME`                         | Create `app/NAME` and set its `AppConfig.name` to `app.NAME`                      |
| `treeolive runserver`                             | Build Sass if needed, then run Django's development server                        |
| `treeolive collectstatic`                         | Build Sass, then collect. Sass sources are left out and no confirmation is asked  |
| `treeolive sass --build`                          | Compile Bootstrap and your Sass by hand (`--if-changed` skips what is up to date) |
| `treeolive createfile manage\|asgi\|wsgi\|deploy` | Write (or `--remove`) one of the files a deployment needs                         |
| `treeolive version`                               | Print the installed Treeolive Framework version                                   |
| `treeolive check --deploy`                        | Run Django's deployment checks plus Treeolive's production checks                 |

Everything else Django ships (`migrate`, `makemigrations`, `createsuperuser`, `shell`, `test`) works as usual through `treeolive`.

### `treeolive createfile`

```bash
treeolive createfile manage                 # manage.py in the project root
treeolive createfile asgi --set             # app/asgi.py, and ASGI_APPLICATION now points at it
treeolive createfile wsgi --remove --reset  # delete it, point back at Treeolive's built-in one
treeolive createfile deploy --overwrite     # .github/workflows/deploy.yml
```

An existing file is never replaced unless you pass `--overwrite`. `--set` and `--reset` edit the matching line in `app/settings.py`.

## Settings

`treeolive startproject` generates `app/settings.py` with sensible values. The Treeolive Framework-specific pieces are a few helper calls and some optional settings.

```python
from treeolive.conf import Settings

INSTALLED_APPS = Settings.installed_apps(defaults=[...], app_dir=APP_DIR, debug=DEBUG)
MIDDLEWARE = Settings.middleware(middlewares=[...], debug=DEBUG)
STATICFILES_DIRS = Settings.staticfiles_dirs([], base_dir=BASE_DIR)
```

| Helper                      | What it adds                                                                                                              |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `Settings.installed_apps`   | Your discovered `app.*` apps, then your defaults, then `treeolive.core`, reload (debug only), compression and staticfiles |
| `Settings.middleware`       | Your middleware, then compression, then browser reload (debug only)                                                       |
| `Settings.staticfiles_dirs` | Your folders, then Bootstrap's JS and icon font (with the `bootstrap` extra), then `.trv/static` for generated files such as the compiled Bootstrap |

| Setting              | Default          | What it does                                                 |
| -------------------- | ---------------- | ------------------------------------------------------------ |
| `HOME_APP`           | `"app.home"`     | The app mounted at the home URL, placed last in the URLs     |
| `HOME_URL`           | `""`             | Where the home app is mounted                                |
| `HOME_REDIRECT_URL`  | `None`           | Where the home URL redirects to (a path, URL or URL name)    |
| `ADMIN_URL`          | `"admin"`        | Where the admin lives                                        |
| `RELOAD_URL`         | `"__reload__"`   | Browser reload endpoint (debug only)                         |
| `BOOTSTRAP_INCLUDES` | see Sass section | Which Bootstrap parts to compile, or `None` to switch off    |
| `SASS_DART_OPTIONS`  | compressed + map | Passed to the Dart Sass command line                         |
| `SASS_EXECUTABLE`    | `None`           | External Sass path, or `"auto"` to opt into searching `PATH` |
| `SASS_GITIGNORE`     | `True`           | Keep generated CSS out of git automatically                  |

### Environment

| Variable        | Effect                                                                   |
| --------------- | ------------------------------------------------------------------------ |
| `DEBUG`         | `true` by default. Set to `false` in production                          |
| `SECRET_KEY`    | Required when `DEBUG` is `false`; a throwaway key is used in development |
| `ALLOWED_HOSTS` | Comma-separated hosts; defaults to `localhost,127.0.0.1`                 |
| `DATABASE_URL`  | A Postgres URL. Unset means SQLite at `db.sqlite3`                       |

Environment files belong at the project root:

- `.env.local` is loaded only in debug mode (`DEBUG=true`).
- `.env.prod` is loaded only outside debug mode (`DEBUG=false`).
- `.env` is always loaded.

The mode-specific file is loaded first, then `.env`, so the shared file only fills values not already set. Existing process environment variables take the highest precedence. All environment files are git-ignored.

The same loading behavior is used by `treeolive`, `manage.py`, and the generated ASGI/WSGI entry points.

## Sass and Bootstrap

Install Treeolive with `treeolive[bootstrap]`, or `treeolive[sass]` for Sass alone (or configure `SASS_EXECUTABLE` to use an external Sass executable), add the folders you want, and write SCSS.

```django
{% load sass %}
{% bootstrap_css %}
{% sass_css "blog/css/site.css" %}
```

```text
app/blog/static/blog/css/site.scss   ← you write this
app/blog/static/blog/css/site.css    ← generated, served as /static/blog/css/site.css
```

- Bootstrap's Sass comes from [`bootstrap6`](https://pypi.org/project/bootstrap6/). It compiles to your project's `.trv/static/`, and only the parts listed in `BOOTSTRAP_INCLUDES` are built.
- Bootstrap's JavaScript and the [Bootstrap Icons](https://pypi.org/project/bootstrap-icons/) font are served from `{% static 'vendor/bootstrap/js/bootstrap.bundle.min.js' %}` and `{% static 'vendor/bootstrap-icons/bootstrap-icons.min.css' %}`.
- Your SCSS compiles beside the source, incrementally, and a background watcher rebuilds on every save, partials included.
- Compile errors are printed, not thrown, so the dev server keeps running.
- In production the template tags only emit static URLs, and `treeolive collectstatic` does the build.

The full guide, with every option, is in the [Sass guide on GitHub](https://github.com/treeolive-tech/treeolive/blob/main/pkg/src/treeolive/contrib/sass/README.md).

## Deploying

```bash
treeolive createfile deploy
```

That writes `.github/workflows/deploy.yml`. On every push to `main` it generates `manage.py`, `app/asgi.py` and `app/wsgi.py`, points `settings.py` at them, and force-pushes the result to a `deploy` branch. Point your host (Vercel, a VPS, anything that runs a Django project) at that branch.

For a production server, set `DEBUG=false`, `SECRET_KEY`, `ALLOWED_HOSTS` and `DATABASE_URL`, install Treeolive with its `bootstrap` or `sass` extra (or provide Dart Sass separately), and run `treeolive collectstatic`.
The generated deploy workflow runs `treeolive check --deploy --fail-level WARNING` before pushing the deploy branch.

Want a server to run it on? [`msingi`](https://github.com/treeolive-tech/msingi) provisions an Ubuntu box (Nginx, Certbot, PostgreSQL, uv) from a single GitHub Actions run.

## Requirements

- Python **3.14+** and Django **6.1+**
- The optional **`bootstrap` extra** (Bootstrap, Bootstrap Icons and bundled Dart Sass), the **`sass` extra** (Dart Sass alone), or an explicitly configured external Sass executable
- Installed with Treeolive: `django-browser-reload`, `django-http-compression[brotli]`, `djangorestframework`, `pillow` and `python-dotenv`

## Status

Treeolive is **alpha**. The shape of a project is settling, but settings and helpers may still change between releases. Pin a version in `pyproject.toml`, and read the release notes before upgrading.

## Development

```bash
git clone https://github.com/treeolive-tech/treeolive.git
cd treeolive
uv sync
uv run pre-commit install
```

## License

MIT © Treeolive Tech Ltd. Use it, change it, ship it; just keep the copyright notice.

---

<p align="center">
  <em>"...but the people who know their God shall be strong and do exploits."</em><br>
  Daniel 11:32
</p>

