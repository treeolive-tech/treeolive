<!-- ramani: site/dev/app/a_python/01-getting-started.md -->
🏠 [Home](README.md) · [Data Types and Strings](02-data-types-and-strings.md) ▶

# 🚀 Python: Getting Started

> [!NOTE]
> **Chapter 01 · 🌱 Beginner.** Start here if you have never written code. No prior knowledge assumed.

**🎯 What you'll learn**

- What Python is and how it runs your code
- Install `uv`, create a project, run a file, the REPL and one-liners
- `print()`, indentation and the `main()` entry-point pattern
- Comments and docstrings
- The conventions every later chapter follows

## Contents

- [1. What is Python?](#1-what-is-python)
  - [1.a How your code runs](#1a-how-your-code-runs)
- [2. Setting Up](#2-setting-up)
  - [2.a Install `uv`](#2a-install-uv)
  - [2.b Create a project](#2b-create-a-project)
  - [2.c Run code](#2c-run-code)
  - [2.d What `uv init` created](#2d-what-uv-init-created)
- [3. The `print()` Function](#3-the-print-function)
- [4. Program Flow](#4-program-flow)
  - [4.a Indentation](#4a-indentation)
  - [4.b The entry-point pattern](#4b-the-entry-point-pattern)
- [5. Comments and Docstrings](#5-comments-and-docstrings)
  - [5.a Comments](#5a-comments)
  - [5.b Docstrings](#5b-docstrings)
  - [5.c `help()` and `__doc__`](#5c-help-and-__doc__)
- [6. Conventions Used in These Notes](#6-conventions-used-in-these-notes)
- [7. Checkpoint ✅](#7-checkpoint-)

---

## 1. What is Python?

Python is a **general-purpose**, **high-level** language known for readable syntax. It is used for scripting and automation, web backends, data analysis, CLIs and tooling.

> [!IMPORTANT]
> These notes target **Python 3.14+** and use [`uv`](https://docs.astral.sh/uv/) for everything: installing Python, creating projects, adding packages, running code. Never `pip install` into your system Python.

### 1.a How your code runs

```mermaid
flowchart LR
    S[📄 hello.py<br/>source code] --> I[Interpreter<br/>python]
    I -->|compiles to bytecode, then runs it| O[🖥️ Output]
```

Python is **interpreted**: you hand the interpreter a file (or type into it live) and it executes the code top to bottom. There is no separate "compile" step for you to run.

[↑ Back to Contents](#contents)

---

## 2. Setting Up

### 2.a Install `uv`

Follow the [official instructions](https://docs.astral.sh/uv/getting-started/installation/) for your OS, then verify:

```bash
uv --version
```

`uv` downloads and manages Python itself, so you do not install Python separately.

### 2.b Create a project

```bash
uv init hello --python 3.14     # new project pinned to Python 3.14
cd hello
uv python list                  # what uv can install or has installed
```

`uv` fetches Python 3.14 the first time it is needed. To install a version up front: `uv python install 3.14`.

### 2.c Run code

**① Run a file**: edit `main.py`:

```python
print("Hello, world!")
```

```bash
uv run main.py
```

**② The REPL**: type code and see results immediately. Exit with `exit()` or Ctrl+D.

```bash
uv run python
```

**③ A one-liner**:

```bash
uv run python -c "print(2 + 2)"
```

> [!TIP]
> `uv run <command>` runs inside the project's environment, so you never activate a virtualenv. Every command in these notes is written as `uv run ...`.

### 2.d What `uv init` created

```
hello/
├── .python-version     # the pinned Python version
├── pyproject.toml      # project metadata and dependencies
├── main.py             # starter script
└── README.md
```

A `.venv/` folder and a `uv.lock` file appear after the first `uv run`. [Chapter 11](11-uv-and-tooling.md) covers them in depth.

[↑ Back to Contents](#contents)

---

## 3. The `print()` Function

`print()` writes text to standard output (your terminal).

```python
print("Hello")
print("A", "B", "C")          # items separated by a space
print("A", "B", sep="-")      # custom separator → A-B
print("no newline", end="")   # custom ending (default is "\n")
```

A handy debugging pattern is the `=` specifier in an f-string ([Chapter 02 §6.d](02-data-types-and-strings.md#6d-formatting)):

```python
value = 42
print(f"{value = }")          # value = 42
```

[↑ Back to Contents](#contents)

---

## 4. Program Flow

Python runs code **top to bottom**, one statement at a time.

### 4.a Indentation

Indentation is **syntax**, not decoration: it defines blocks. Use 4 spaces.

```python
x = 10

if x > 5:
    print("big")
    print("still inside the if")

print("always runs")
```

The structures you will meet, and where:

| Structure    | Looks like       | Chapter                             |
| ------------ | ---------------- | ----------------------------------- |
| Conditionals | `if` / `elif`    | [03](03-control-flow-and-errors.md) |
| Loops        | `for`, `while`   | [03](03-control-flow-and-errors.md) |
| Exceptions   | `try` / `except` | [03](03-control-flow-and-errors.md) |
| Functions    | `def name(...):` | [05](05-functions.md)               |

### 4.b The entry-point pattern

Put the work in `main()` and guard the call. The file then runs as a script **and** can be imported without side effects ([Chapter 06 §10](06-classes-and-modules.md#10-modules-and-packages)).

```python
def main() -> None:
    print("running")


if __name__ == "__main__":
    main()
```

[↑ Back to Contents](#contents)

---

## 5. Comments and Docstrings

### 5.a Comments

```python
# A full-line comment
x = 10  # an inline comment
```

- Explain **why**, not **what**.
- Keep them current: a stale comment is worse than none.
- Don't narrate obvious code.

```python
# Retry once: the upstream API drops the first request after idle
response = fetch(url)
```

### 5.b Docstrings

A docstring is a string literal that is the **first statement** of a module, function, class or method. It is the standard way to document behaviour.

```python
"""Utilities for parsing CLI arguments."""      # module docstring

import argparse


class User:
    """Represents a user in the system."""      # class docstring

    def __init__(self, name: str) -> None:
        self.name = name


def read_text(path: str) -> str:
    """Read a UTF-8 text file and return its contents."""    # function docstring
    with open(path, encoding="utf-8") as f:
        return f.read()
```

Style ([PEP 257](https://peps.python.org/pep-0257/)): start with a one-line summary in the imperative mood ("Return…", not "Returns…"), add detail only when needed, and mention arguments or return values if they are not obvious.

### 5.c `help()` and `__doc__`

```python
help(str)               # in the REPL: read the docs of any object
print(read_text.__doc__)
```

[↑ Back to Contents](#contents)

---

## 6. Conventions Used in These Notes

| Convention                                                     | Why                                                                     |
| -------------------------------------------------------------- | ----------------------------------------------------------------------- |
| **Python 3.14+** only                                          | No legacy workarounds                                                   |
| `uv` for everything (`uv add`, `uv run`)                       | One tool, reproducible environments                                     |
| f-strings for formatting                                       | Readable and fast                                                       |
| Type hints on functions                                        | Better editor help, self-documenting                                    |
| `X \| None` instead of `Optional[X]`                           | Modern syntax                                                           |
| Tuples for constant class attributes                           | Satisfies `ruff` rule `RUF012` (mutable class attrs)                    |
| `pathlib` over `os.path`                                       | Objects beat string juggling ([Chapter 07](07-files-paths-and-data.md)) |
| Examples end with a `main()` guard when they are whole scripts | One consistent shape                                                    |

> [!TIP]
> Format and lint with `uv run ruff format` and `uv run ruff check` (add it once with `uv add --dev ruff`).

[↑ Back to Contents](#contents)

---

## 7. Checkpoint ✅

- [ ] I can explain what the interpreter does with a `.py` file
- [ ] I ran `uv init`, `uv run main.py`, the REPL and a `-c` one-liner
- [ ] I know indentation defines blocks
- [ ] I can write a `main()` function with the `__name__` guard
- [ ] I can write a comment that explains _why_ and a one-line docstring

**Next →** [Chapter 02: Data Types and Strings](02-data-types-and-strings.md)

🏠 [Home](README.md) · [Data Types and Strings](02-data-types-and-strings.md) ▶
