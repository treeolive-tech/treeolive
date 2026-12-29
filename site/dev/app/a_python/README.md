<!-- ramani: site/dev/app/a_python/README.md -->
⬅️ [Back to Learning Home](../../README.md)

<div align="center">

# 🐍 Learn Python

**From "what is a variable?" to CLIs, concurrency and free-threaded Python, one chapter at a time.**

![Python](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-managed-DE5FE9?logo=uv&logoColor=white)
![Chapters](https://img.shields.io/badge/Chapters-11-blue)
![Level](https://img.shields.io/badge/Level-Beginner%20%E2%86%92%20Advanced-success)

</div>

---

## 🗺️ Learning Path

Read in order. Each chapter builds on the ones before it.

```mermaid
flowchart LR
    subgraph F[🌱 Foundations]
        A[01 Getting Started] --> B[02 Data Types and Strings] --> C[03 Control Flow and Errors] --> D[04 Collections] --> E[05 Functions]
    end
    subgraph B2[🌿 Building Programs]
        G[06 Classes and Modules] --> H[07 Files, Paths and Data] --> I[08 Standard Library Toolkit] --> J[09 Command-Line Tools]
    end
    subgraph M[🌳 Mastery]
        K[10 Concurrency] --> L[11 uv and Tooling]
    end
    E --> G
    J --> K
```

| Stage                            | You can…                                                                                                                                              |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🌱 **Foundations** (01–05)       | Run Python with `uv`, work with every core type, make decisions and loops, handle errors, store data in collections, write functions                  |
| 🌿 **Building programs** (06–09) | Model things with classes, split code into modules, read and write files and data formats, handle dates and randomness, build real command-line tools |
| 🌳 **Mastery** (10–11)           | Run work in parallel with threads, processes and free-threaded Python; manage Pythons, projects, scripts and tools with `uv`                          |

---

## 📚 Contents

| #   | Chapter                                                    | Level | Key topics                                                                                               |
| --- | ---------------------------------------------------------- | ----- | -------------------------------------------------------------------------------------------------------- |
| 01  | [Getting Started](01-getting-started.md)                   | 🌱    | What Python is, `uv`, running code, `print`, indentation, `main()`, comments, docstrings                 |
| 02  | [Data Types and Strings](02-data-types-and-strings.md)     | 🌱    | Variables, type hints, core types, casting, `input`, operators, `Decimal`, strings, f-strings, t-strings |
| 03  | [Control Flow and Errors](03-control-flow-and-errors.md)   | 🌱    | Comparisons, truthiness, `if`, `match`, `while`, `for`, `range`, exceptions, custom errors               |
| 04  | [Collections](04-collections.md)                           | 🌱    | Lists, tuples, sets, dicts, `split` / `join`, sorting, comprehensions                                    |
| 05  | [Functions](05-functions.md)                               | 🌱    | Parameters, defaults, keyword-only, `*args` / `**kwargs`, return values, lambdas, scope                  |
| 06  | [Classes and Modules](06-classes-and-modules.md)           | 🌿    | Classes, properties, class and static methods, inheritance, dataclasses, imports, packages               |
| 07  | [Files, Paths and Data](07-files-paths-and-data.md)        | 🌿    | `open`, modes, encodings, `pathlib`, `shutil`, zip, CSV, JSON, TOML, atomic writes                       |
| 08  | [Standard Library Toolkit](08-standard-library-toolkit.md) | 🌿    | `datetime`, time zones, ISO 8601, `random` vs `secrets`, `timeit`, profiling                             |
| 09  | [Command-Line Tools](09-command-line-tools.md)             | 🌿    | `sys.argv`, `argparse`, subcommands, `subprocess`, `rich`                                                |
| 10  | [Concurrency](10-concurrency.md)                           | 🌳    | The GIL, free-threaded 3.14t, `threading`, `multiprocessing`, `concurrent.futures`, graceful shutdown    |
| 11  | [uv and Tooling](11-uv-and-tooling.md)                     | 🌿🌳  | Python versions, projects, lockfile, scripts, `uvx`, `[project.scripts]`, `uv pip`, migrating, `nodeenv` |

---

## 🧭 How to Use These Notes

- **Boxes:** > [!NOTE] background, > [!TIP] shortcuts, > [!WARNING] pitfalls, > [!IMPORTANT] must-knows.
- **Every chapter** starts with _What you'll learn_ and a _Contents_ list, and ends with a ✅ _Checkpoint_ you can use to self-test.
- **Run the code.** Keep a scratch project open (`uv init scratch` in [Chapter 01](01-getting-started.md)) and type the examples.

## 📏 Conventions

All commands use [`uv`](https://docs.astral.sh/uv/): `uv add <package>`, `uv run <file>`.

| Convention                                      | Why                           |
| ----------------------------------------------- | ----------------------------- |
| **Python 3.14+**                                | No legacy workarounds         |
| `uv` for Pythons, projects, scripts and tools   | One tool instead of five      |
| f-strings, type hints, `X \| None`              | Modern, readable syntax       |
| `pathlib` and `encoding="utf-8"`                | Portable file handling        |
| Tuples for class attributes (`ALLOWED = (...)`) | Keeps `ruff` (`RUF012`) happy |

---

## 🔗 Official References

- [Python documentation](https://docs.python.org/3/)
- [What's New in Python 3.14](https://docs.python.org/3/whatsnew/3.14.html)
- [uv documentation](https://docs.astral.sh/uv/)
