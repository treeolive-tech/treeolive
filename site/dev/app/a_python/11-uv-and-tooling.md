<!-- ramani: site/dev/app/a_python/11-uv-and-tooling.md -->
🏠 [Home](README.md) · ◀ [Concurrency](10-concurrency.md)

# 🛠️ Python: uv and Tooling

> [!NOTE]
> **Chapter 11 · 🌿 Intermediate.** `uv` manages Pythons, projects, dependencies, scripts and tools. A short `nodeenv` section covers adding Node.js to the same workflow.

**🎯 What you'll learn**

- Why `uv` replaces `pip`, `venv`, `pyenv`, `pipx` and friends
- Install Pythons, create projects, add dependencies, lock and sync
- Run scripts with inline dependencies; run and install CLI tools (`uvx`)
- Ship your own CLI with `[project.scripts]`
- The legacy `uv pip` interface and how to migrate to `uv`
- Isolated Node.js environments with `nodeenv`

## Contents

- [1. What is `uv`?](#1-what-is-uv)
- [2. Install and Update](#2-install-and-update)
- [3. Python Versions](#3-python-versions)
- [4. Projects](#4-projects)
  - [4.a Create a project](#4a-create-a-project)
  - [4.b Layout and `pyproject.toml`](#4b-layout-and-pyprojecttoml)
  - [4.c Dependencies](#4c-dependencies)
  - [4.d Run commands](#4d-run-commands)
  - [4.e Lock and sync](#4e-lock-and-sync)
  - [4.f Shipping a CLI](#4f-shipping-a-cli)
  - [4.g Build and publish](#4g-build-and-publish)
- [5. Scripts](#5-scripts)
- [6. Tools (`uvx`)](#6-tools-uvx)
- [7. Virtual Environments and the `pip` Interface](#7-virtual-environments-and-the-pip-interface)
- [8. Configuration](#8-configuration)
- [9. Migrating to `uv`](#9-migrating-to-uv)
- [10. `nodeenv`: Node.js Environments](#10-nodeenv-nodejs-environments)
  - [10.a What and why](#10a-what-and-why)
  - [10.b Install and create](#10b-install-and-create)
  - [10.c Inside a project's `.venv`](#10c-inside-a-projects-venv)
  - [10.d Packages, freezing and the config file](#10d-packages-freezing-and-the-config-file)
  - [10.e Options and alternatives](#10e-options-and-alternatives)
- [11. Workflows and Common Mistakes](#11-workflows-and-common-mistakes)
- [12. Checkpoint ✅](#12-checkpoint-)

---

## 1. What is `uv`?

`uv` is an extremely fast Python package and project manager written in Rust by [Astral](https://astral.sh) (makers of Ruff). One tool replaces many:

| `uv` replaces         | For                                |
| --------------------- | ---------------------------------- |
| `pip`                 | installing packages                |
| `pip-tools`           | compiling and locking requirements |
| `pipx`                | running and installing CLI tools   |
| `pyenv`               | managing Python versions           |
| `virtualenv` / `venv` | creating virtual environments      |
| `poetry` / `rye`      | project management with a lockfile |
| `twine`               | publishing to PyPI                 |

**Why?** 10–100× faster than `pip` thanks to Rust and a global cache, a cross-platform lockfile (`uv.lock`), a self-contained binary, and it installs Python itself.

[↑ Back to Contents](#contents)

---

## 2. Install and Update

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Alternatives
brew install uv
pipx install uv
```

```bash
uv --version
uv self update          # update uv itself (standalone installer only)
uv self uninstall
```

[↑ Back to Contents](#contents)

---

## 3. Python Versions

`uv` downloads and manages Pythons, using builds from [python-build-standalone](https://github.com/astral-sh/python-build-standalone).

```bash
uv python install                 # latest
uv python install 3.14            # a specific version
uv python install 3.13 3.14       # several
uv python install 3.14t           # the free-threaded build (Chapter 10)

uv python list                    # installed and available
uv python list --only-installed
uv python uninstall 3.13
```

**Pin a version to a project**

```bash
uv python pin 3.14                # writes .python-version; commit it
uv run --python 3.13 script.py    # one-off override
uv venv --python 3.14
```

A project's `.python-version` and `requires-python` tell `uv` which Python to use. If it isn't installed, `uv` fetches it on demand.

[↑ Back to Contents](#contents)

---

## 4. Projects

Project mode is the main workflow for apps and libraries: `uv` manages the environment, resolution and lockfile for you.

### 4.a Create a project

```bash
uv init my-app --python 3.14          # an application (main.py)
uv init --package my-cli --python 3.14   # a package with src/ layout and a build system
uv init --lib my-lib                  # a library (src/ layout)
uv init                               # initialise the current folder
```

### 4.b Layout and `pyproject.toml`

```
my-app/
├── .gitignore
├── .python-version     # pinned Python (commit)
├── .venv/              # managed environment (do NOT commit)
├── README.md
├── main.py
├── pyproject.toml      # metadata and dependencies (the source of truth)
└── uv.lock             # exact resolved versions (commit)
```

```toml
[project]
name = "my-app"
version = "0.1.0"
description = "Add your description here"
readme = "README.md"
requires-python = ">=3.14"
dependencies = [
    "requests>=2.32",
    "rich>=14.0",
]

[dependency-groups]
dev = [
    "pytest>=8.0",
    "ruff>=0.8",
]
```

`uv.lock` is a cross-platform lockfile maintained by `uv`. Commit it; never edit it by hand.

### 4.c Dependencies

```bash
uv add requests                       # updates pyproject.toml, uv.lock and .venv
uv add "requests>=2.31,<3"            # with a constraint
uv add --dev pytest ruff              # development dependencies
uv add --group lint mypy              # a named group
uv add git+https://github.com/psf/requests
uv add --editable ../my-other-package

uv remove requests

uv lock --upgrade-package requests    # upgrade one package
uv lock --upgrade                     # upgrade everything
uv tree                               # the dependency tree
```

### 4.d Run commands

`uv run` is the primary way to execute code. Before every run it makes sure the lockfile matches `pyproject.toml` and the environment matches the lockfile.

```bash
uv run main.py
uv run main.py --port 8080            # arguments pass through
uv run pytest                         # tools in the environment
uv run ruff check .
uv run --with httpx fetch.py          # an ad-hoc extra dependency
uv run --no-project script.py         # ignore the project
```

You can also activate the environment yourself (`uv sync`, then `source .venv/bin/activate`, or `.venv\Scripts\activate` on Windows), but `uv run` makes that unnecessary.

### 4.e Lock and sync

```bash
uv lock                               # re-resolve; update uv.lock
uv sync                               # make .venv match uv.lock (includes the dev group)
uv sync --no-dev                      # production: skip dev dependencies
uv sync --group lint                  # include another group
uv sync --locked                      # CI: fail if uv.lock is out of date

uv export --no-dev --format requirements-txt > requirements.txt     # e.g. for Docker
```

### 4.f Shipping a CLI

Turn a function into a command by declaring a script entry point. With `uv init --package`, the build system is already set up:

```toml
# pyproject.toml
[project.scripts]
mycli = "mycli.cli:main"       # `mycli` runs main() from src/mycli/cli.py
```

```bash
uv run mycli --help            # run it from the project
uv tool install .              # install it as a global command
mycli --help
uvx --from . mycli --help      # run once without installing
```

### 4.g Build and publish

```bash
uv build                       # wheel + sdist into dist/
uv publish                     # upload to PyPI
uv publish --index-url https://registry.example.com/simple/
```

[↑ Back to Contents](#contents)

---

## 5. Scripts

A single file does not need a project. `uv` runs it in an isolated, automatically managed environment.

```bash
uv run script.py
uv run --with requests --with rich script.py
uv run --python 3.13 script.py
echo 'print("hello")' | uv run -
```

**Inline dependencies** (PEP 723) put a script's requirements inside the file, so it is self-contained and shareable:

```bash
uv init --script fetch.py --python 3.14
uv add --script fetch.py requests rich
```

```python
# /// script
# requires-python = ">=3.14"
# dependencies = [
#   "requests<3",
#   "rich",
# ]
# ///

import requests
from rich.pretty import pprint

pprint(requests.get("https://peps.python.org/api/peps.json").json())
```

```bash
uv run fetch.py       # dependencies are installed into a temporary environment
```

[↑ Back to Contents](#contents)

---

## 6. Tools (`uvx`)

`uv tool` manages CLI tools published as Python packages (like `pipx`). Each lives in its own isolated environment, with its executables on your `PATH`.

```bash
# Run once, no install (uvx = uv tool run)
uvx ruff check .
uvx ruff@0.8.0 check .                         # a specific version
uvx --from httpie http GET https://example.com # command name ≠ package name

# Install permanently
uv tool install ruff
uv tool install mkdocs --with mkdocs-material

# Manage
uv tool list
uv tool upgrade ruff
uv tool upgrade --all
uv tool uninstall ruff
```

> [!TIP]
> Use `uv add --dev ruff` + `uv run ruff` when a tool is part of **a project's** workflow, so everyone gets the same version. Use `uv tool install` for tools you want everywhere.

[↑ Back to Contents](#contents)

---

## 7. Virtual Environments and the `pip` Interface

In project mode `uv` creates and manages `.venv` for you. These commands are for **legacy** workflows and gradual migration.

```bash
uv venv                         # create .venv
uv venv --python 3.14           # with a specific Python
uv venv my-env                  # elsewhere
```

`uv pip` is a drop-in for `pip` and `pip-tools`:

```bash
uv pip install requests
uv pip install -r requirements.txt
uv pip install -e .             # editable install of the current project
uv pip uninstall requests
uv pip list --outdated
uv pip freeze
uv pip tree
uv pip check                    # look for conflicts

uv pip compile requirements.in -o requirements.txt      # pin (pip-compile)
uv pip compile requirements.in --universal -o requirements.txt
uv pip sync requirements.txt    # make the env match EXACTLY (removes extras)
```

> [!NOTE]
> Prefer `uv add` and `uv sync` in projects. They update `pyproject.toml` and the lockfile; `uv pip install` does not.

[↑ Back to Contents](#contents)

---

## 8. Configuration

Per project in `pyproject.toml`, globally in `~/.config/uv/uv.toml`.

```toml
# pyproject.toml
[[tool.uv.index]]
name = "private"
url = "https://my-private-registry.example.com/simple/"

[tool.uv.sources]
my-private-package = { index = "private" }       # take this package from that index
```

```toml
# ~/.config/uv/uv.toml
cache-dir = "~/.cache/uv"
```

| Environment variable     | Effect                        |
| ------------------------ | ----------------------------- |
| `UV_PYTHON`              | override the Python version   |
| `UV_PROJECT_ENVIRONMENT` | override the `.venv` location |
| `UV_INDEX_URL`           | primary package index         |
| `UV_EXTRA_INDEX_URL`     | additional index              |
| `UV_CACHE_DIR`           | cache location                |
| `UV_NO_CACHE`            | disable the cache             |

[↑ Back to Contents](#contents)

---

## 9. Migrating to `uv`

| From                              | To                                                       |
| --------------------------------- | -------------------------------------------------------- |
| `python -m venv .venv`            | `uv venv` (or just `uv sync`)                            |
| `pip install requests`            | `uv add requests`                                        |
| `pip install -r requirements.txt` | `uv add -r requirements.txt`                             |
| `pip freeze > requirements.txt`   | `uv export --format requirements-txt > requirements.txt` |
| `pip-compile requirements.in`     | `uv lock` (or `uv pip compile requirements.in`)          |
| `pip-sync requirements.txt`       | `uv sync`                                                |
| `pipx run ruff`                   | `uvx ruff`                                               |
| `pipx install ruff`               | `uv tool install ruff`                                   |
| `pyenv install 3.14`              | `uv python install 3.14`                                 |
| `poetry new app`                  | `uv init app`                                            |
| `poetry add requests`             | `uv add requests`                                        |
| `poetry install`                  | `uv sync`                                                |
| `poetry run pytest`               | `uv run pytest`                                          |
| `poetry build` / `publish`        | `uv build` / `uv publish`                                |

[↑ Back to Contents](#contents)

---

## 10. `nodeenv`: Node.js Environments

### 10.a What and why

`nodeenv` creates **isolated Node.js environments**: Python's `virtualenv`, but for Node. Each one has its own `node`, `npm` and global npm packages, installed in a folder you own (no root).

```
System
├── .venv/     ← Python packages
└── env/       ← Node.js + npm packages   (a nodeenv environment)
```

Use it when you want to **pin a Node version per project**, keep global npm packages from clashing, or have **one activation** for both Python and Node (common for Django projects with a JS toolchain). For Node-only work, a dedicated manager (`fnm`, `volta`) is more usual.

### 10.b Install and create

```bash
uvx nodeenv --version                       # try it with no install
uv tool install nodeenv                     # or install it globally
```

```bash
nodeenv --list                              # available Node versions
nodeenv --node=lts env                      # latest LTS (recommended for real work)
nodeenv --node=22.11.0 env                  # an exact version
nodeenv --node=system env                   # wrap the system Node: isolates npm only
```

```bash
source env/bin/activate                     # Linux/macOS    (Windows: env\Scripts\activate)
(env) $ node -v && npm -v
(env) $ deactivate_node                     # note: NOT `deactivate`
```

Without activating, call Node through the shim: `./env/bin/shim app.js`: handy in CI.

nodeenv downloads a **prebuilt** binary by default (seconds). `--source` compiles from source (Unix only, minutes) and is needed only for custom build flags.

### 10.c Inside a project's `.venv`

Layer Node into the project's own Python environment so one activation covers both. The `-p` flag means "use the **currently active** Python environment".

```bash
uv add --dev nodeenv
source .venv/bin/activate                   # Windows: .venv\Scripts\activate
(.venv) $ nodeenv -p --node=lts
(.venv) $ node --version
(.venv) $ npm install -g typescript
```

> [!WARNING]
> Forgetting `-p` creates a separate `env/` folder instead of merging into the active environment.

### 10.d Packages, freezing and the config file

```bash
(env) $ npm install -g typescript nodemon
(env) $ freeze requirements.txt             # global npm packages → file (like pip freeze)
(env) $ freeze -l requirements.txt          # local packages instead
```

```
# requirements.txt (npm, not pip)
typescript@5.3.3
nodemon@3.0.2
```

```bash
nodeenv --node=lts --requirements=requirements.txt env-copy    # recreate it elsewhere
nodeenv --requirements=requirements.txt --update env           # update packages only, keep Node
nodeenv --node=lts --force env                                 # overwrite an existing, non-empty folder
nodeenv --node=lts --prompt="(myproject)" env                  # custom shell prompt prefix
```

Persist defaults in `~/.nodeenvrc` (INI; command-line flags override it; `nodeenv -C "" env` ignores it):

```ini
[nodeenv]
node = lts
prebuilt = True
jobs = 4
```

### 10.e Options and alternatives

| Option                      | Meaning                                                      |
| --------------------------- | ------------------------------------------------------------ |
| `-n`, `--node=VERSION`      | version number, `latest`, `lts` or `system`                  |
| `-l`, `--list`              | list available versions                                      |
| `-p`, `--python-virtualenv` | install into the active Python environment                   |
| `-r`, `--requirements=FILE` | install the npm packages listed in the file                  |
| `--update`                  | update packages without reinstalling Node                    |
| `--force`                   | allow a non-empty target folder                              |
| `--prompt=PROMPT`           | custom prompt prefix                                         |
| `--prebuilt` / `--source`   | binary (default) or compile from source                      |
| `--mirror=URL`              | download from a mirror serving the `nodejs.org/dist/` layout |
| `--npm=VERSION`             | npm version to use                                           |
| `-j`, `--jobs=N`            | parallel make jobs (source builds)                           |
| `-C`, `--config-file=FILE`  | alternative config file                                      |
| `-v` / `-q`                 | verbose / quiet                                              |
| `--ignore_ssl_certs`        | **unsafe**: skips certificate checks                         |

| Tool        | Env location          | Windows | Per project         | Python integration |
| ----------- | --------------------- | ------- | ------------------- | ------------------ |
| **nodeenv** | any folder you choose | ✅      | ✅                  | ✅                 |
| `nvm`       | `~/.nvm/`             | ❌      | per version         | ❌                 |
| `volta`     | `~/.volta/`           | ✅      | via `package.json`  | ❌                 |
| `fnm`       | `~/.fnm/`             | ✅      | via `.node-version` | ❌                 |

[↑ Back to Contents](#contents)

---

## 11. Workflows and Common Mistakes

**New project**

```bash
uv init my-app --python 3.14 && cd my-app
uv add requests rich
uv add --dev pytest ruff
uv run main.py
uv run pytest
```

**Existing project**

```bash
git clone https://github.com/example/project && cd project
uv sync                  # exact versions from uv.lock, dev group included
uv run pytest
```

**Standalone script**

```bash
uv init --script fetch.py --python 3.14
uv add --script fetch.py requests rich
uv run fetch.py
```

| Mistake                                          | Why it's wrong                                 | Do this instead                    |
| ------------------------------------------------ | ---------------------------------------------- | ---------------------------------- |
| Committing `.venv/`                              | large, platform-specific, regenerable          | `.gitignore` it; commit `uv.lock`  |
| Not committing `uv.lock`                         | installs are no longer reproducible            | always commit it                   |
| Editing `uv.lock` by hand                        | it is machine-managed                          | `uv lock`, `uv add`, `uv remove`   |
| `pip install` inside a `uv` project              | bypasses `pyproject.toml` and the lockfile     | `uv add`                           |
| `uv pip sync` when you meant `uv pip install -r` | `sync` **removes** packages not in the file    | use `sync` only for an exact match |
| `python script.py` in a project                  | may use the wrong Python, skips the sync check | `uv run script.py`                 |
| `uv sync` without `--locked` in CI               | a stale lockfile is silently re-resolved       | `uv sync --locked`                 |
| `deactivate` to leave a nodeenv                  | different command                              | `deactivate_node`                  |
| `nodeenv --source` without a reason              | minutes instead of seconds                     | keep the default prebuilt binary   |

[↑ Back to Contents](#contents)

---

## 12. Checkpoint ✅

- [ ] I can install Pythons with `uv python install` and pin one with `uv python pin`
- [ ] I can create a project and `uv add`, `uv remove`, `uv run`, `uv sync`
- [ ] I know why `uv.lock` is committed and `.venv/` is not
- [ ] I can write a script with PEP 723 inline dependencies
- [ ] I can run a tool with `uvx` and install one with `uv tool install`
- [ ] I can expose a function as a command with `[project.scripts]`
- [ ] I can translate `pip`, `pipx`, `pyenv` and `poetry` commands to `uv`
- [ ] I can create a `nodeenv`, integrate it with `-p`, and leave it with `deactivate_node`

**🎓 You've finished the course. Go build something.**

[⬅️ Back to Home](README.md)

🏠 [Home](README.md) · ◀ [Concurrency](10-concurrency.md)
