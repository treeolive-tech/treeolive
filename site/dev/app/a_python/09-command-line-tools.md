<!-- ramani: site/dev/app/a_python/09-command-line-tools.md -->
🏠 [Home](README.md) · ◀ [Standard Library Toolkit](08-standard-library-toolkit.md) · [Concurrency](10-concurrency.md) ▶

# 🖥️ Python: Command-Line Tools

> [!NOTE]
> **Chapter 09 · 🌿 Intermediate.** Everything for building a CLI: parse arguments, run other programs, and make the output pleasant.

**🎯 What you'll learn**

- `sys.argv`, and `argparse` for real argument parsing
- Positionals, flags, types, choices, `nargs`, groups, subcommands, custom validators
- `subprocess`: run external commands safely, capture output, handle errors, `Popen`
- `rich`: colour, tables, progress bars, spinners and tracebacks

## Contents

- [1. `sys.argv`](#1-sysargv)
- [2. `argparse`](#2-argparse)
  - [2.a A minimal CLI](#2a-a-minimal-cli)
  - [2.b Positional arguments](#2b-positional-arguments)
  - [2.c Flags and actions](#2c-flags-and-actions)
  - [2.d Names, `dest` and `metavar`](#2d-names-dest-and-metavar)
  - [2.e Types, choices and defaults](#2e-types-choices-and-defaults)
  - [2.f `nargs`: multiple values](#2f-nargs-multiple-values)
  - [2.g Required, exclusive and grouped](#2g-required-exclusive-and-grouped)
  - [2.h Subcommands](#2h-subcommands)
  - [2.i Custom type validators](#2i-custom-type-validators)
  - [2.j Post-parse validation](#2j-post-parse-validation)
  - [2.k The `Namespace`](#2k-the-namespace)
  - [2.l Customising the parser](#2l-customising-the-parser)
- [3. `subprocess`](#3-subprocess)
  - [3.a `run()` vs `Popen()`](#3a-run-vs-popen)
  - [3.b Running safely](#3b-running-safely)
  - [3.c Capturing output](#3c-capturing-output)
  - [3.d Key parameters](#3d-key-parameters)
  - [3.e Handling errors](#3e-handling-errors)
  - [3.f Input, directory and environment](#3f-input-directory-and-environment)
  - [3.g `Popen`: background processes](#3g-popen-background-processes)
  - [3.h Common patterns](#3h-common-patterns)
- [4. `rich`](#4-rich)
  - [4.a Console and markup](#4a-console-and-markup)
  - [4.b Tables and panels](#4b-tables-and-panels)
  - [4.c Progress and status](#4c-progress-and-status)
  - [4.d Tracebacks](#4d-tracebacks)
  - [4.e Putting it together](#4e-putting-it-together)
- [5. Checkpoint ✅](#5-checkpoint-)

---

## 1. `sys.argv`

`sys.argv` is the raw list of command-line strings. `argv[0]` is the script name; real arguments start at `argv[1]`. Everything is a string.

```python
import sys

# uv run script.py arg1 arg2
sys.argv            # ['script.py', 'arg1', 'arg2']
sys.argv[1:]        # ['arg1', 'arg2']
```

```python
import sys

if len(sys.argv) != 2:
    print("Usage: backup.py <directory>")
    sys.exit(1)

directory = sys.argv[1]
name = sys.argv[1] if len(sys.argv) > 1 else "World"     # optional with a default
```

|                    | `sys.argv`      | `argparse`  |
| ------------------ | --------------- | ----------- |
| Type               | raw list of str | full parser |
| `--help`           | manual          | automatic   |
| Type conversion    | manual          | built in    |
| Validation, errors | manual          | built in    |
| Subcommands        | painful         | built in    |

Use `sys.argv` for throwaway scripts with one or two arguments. Use `argparse` for everything else.

[↑ Back to Contents](#contents)

---

## 2. `argparse`

### 2.a A minimal CLI

```python
import argparse


def main() -> int:
    parser = argparse.ArgumentParser(description="Demo CLI")
    parser.add_argument("name", help="Name to greet")
    args = parser.parse_args()

    print(f"Hello, {args.name}!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())        # the return value becomes the exit code
```

```bash
uv run app.py Chris         # Hello, Chris!
uv run app.py --help        # auto-generated help
```

Exit code `0` means success; non-zero means failure. `argparse` exits with `2` on a usage error.

### 2.b Positional arguments

Required by default; matched by position.

```python
parser.add_argument("input", help="input file")
parser.add_argument("output", help="output file")
```

```bash
uv run script.py data.csv results.json      # args.input='data.csv', args.output='results.json'
```

### 2.c Flags and actions

```python
parser.add_argument("--verbose", action="store_true")                  # True when present
parser.add_argument("--no-color", action="store_false", dest="color")  # False when present
parser.add_argument("-v", "--verbosity", action="count", default=0)    # -v, -vv, -vvv
parser.add_argument("--include", action="append")                      # --include x --include y → ['x', 'y']
parser.add_argument("--version", action="version", version="%(prog)s 2.0")
```

| `action=`                    | Result                          |
| ---------------------------- | ------------------------------- |
| `store`                      | store the value (default)       |
| `store_true` / `store_false` | boolean flag                    |
| `store_const`                | store a fixed `const`           |
| `count`                      | how many times the flag appears |
| `append`                     | collect repeats into a list     |
| `version`                    | print the version and exit      |

```python
args = parser.parse_args()
if args.verbosity >= 2:
    print("debug output")
```

### 2.d Names, `dest` and `metavar`

```python
parser.add_argument(
    "--output", "-o",              # short and long form
    dest="output_file",            # attribute name on args: args.output_file
    metavar="FILE",                # placeholder shown in --help
    help="output file path",
)
parser.add_argument("--threads", type=int, default=4, help="worker threads (default: %(default)s)")
```

Dashes in a flag become underscores in the attribute: `--log-file` → `args.log_file`.

### 2.e Types, choices and defaults

```python
from pathlib import Path

parser.add_argument("--count", type=int, default=1)
parser.add_argument("--ratio", type=float, default=0.5)
parser.add_argument("--path", type=Path)
parser.add_argument("--mode", choices=("dev", "prod"), default="dev")
parser.add_argument("--level", choices=(1, 2, 3), type=int)
```

> [!WARNING]
> Never use `type=bool`: `bool("False")` is `True`. Use `action="store_true"` for boolean flags. (Or `action=argparse.BooleanOptionalAction` to get `--color` / `--no-color` automatically.)

### 2.f `nargs`: multiple values

```python
parser.add_argument("files", nargs="+", help="files to process")                    # one or more
parser.add_argument("--exclude", nargs="*", default=())                             # zero or more
parser.add_argument("--point", nargs=2, type=float, metavar=("X", "Y"))             # exactly two
parser.add_argument("--config", nargs="?", const="default.conf", default="app.conf")
```

| `nargs` | Meaning                                     | Result       |
| ------- | ------------------------------------------- | ------------ |
| `N`     | exactly N values                            | list         |
| `?`     | 0 or 1 value (`const` if flag has no value) | single value |
| `*`     | 0 or more                                   | list         |
| `+`     | 1 or more                                   | list         |

### 2.g Required, exclusive and grouped

```python
parser.add_argument("--config", required=True)      # make an option mandatory

group = parser.add_mutually_exclusive_group(required=True)
group.add_argument("--encrypt", action="store_true")
group.add_argument("--decrypt", action="store_true")
# --encrypt --decrypt → error: argument --decrypt: not allowed with argument --encrypt

db = parser.add_argument_group("database options")  # only organises --help output
db.add_argument("--host", default="localhost")
db.add_argument("--port", type=int, default=5432)
```

### 2.h Subcommands

For tools like `git commit` / `git push`:

```python
parser = argparse.ArgumentParser(prog="mytool")
sub = parser.add_subparsers(dest="command", required=True)

init = sub.add_parser("init", help="initialise a repository")
init.add_argument("--bare", action="store_true")

commit = sub.add_parser("commit", help="record changes")
commit.add_argument("-m", "--message", required=True)

clone = sub.add_parser("clone", help="clone a repository")
clone.add_argument("url")
clone.add_argument("directory", nargs="?")

args = parser.parse_args()

match args.command:
    case "init":
        print(f"init (bare={args.bare})")
    case "commit":
        print(f"commit: {args.message}")
    case "clone":
        print(f"clone {args.url}")
```

```bash
uv run mytool.py commit -m "Initial commit"
```

Bind each subcommand to a function with `init.set_defaults(func=run_init)` and call `args.func(args)` to avoid a long `match`.

### 2.i Custom type validators

`type=` accepts any callable. Raise `argparse.ArgumentTypeError` for bad values:

```python
import argparse
from pathlib import Path


def positive_int(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from None
    if n <= 0:
        raise argparse.ArgumentTypeError(f"{value} must be a positive integer")
    return n


def existing_file(value: str) -> Path:
    path = Path(value)
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"file not found: {value}")
    return path


parser = argparse.ArgumentParser()
parser.add_argument("--threads", type=positive_int)
parser.add_argument("--input", type=existing_file)
```

A factory makes a parametrised validator:

```python
from collections.abc import Callable


def float_between(lo: float, hi: float) -> Callable[[str], float]:
    def validate(value: str) -> float:
        try:
            f = float(value)
        except ValueError:
            raise argparse.ArgumentTypeError(f"{value!r} must be a number") from None
        if not lo <= f <= hi:
            raise argparse.ArgumentTypeError(f"{value} must be between {lo} and {hi}")
        return f

    return validate


parser.add_argument("--probability", type=float_between(0.0, 1.0))
```

### 2.j Post-parse validation

For rules across several arguments, check after parsing and call `parser.error()`, which prints usage and exits with code 2:

```python
parser.add_argument("--input", type=Path)
parser.add_argument("--output", type=Path)
parser.add_argument("--overwrite", action="store_true")
args = parser.parse_args()

if args.input and not args.input.exists():
    parser.error(f"input file not found: {args.input}")
if args.output and args.output.exists() and not args.overwrite:
    parser.error(f"{args.output} exists; use --overwrite to replace it")
```

### 2.k The `Namespace`

`parse_args()` returns an `argparse.Namespace`; read values as attributes.

```python
args = parser.parse_args(["--name", "Alice", "--age", "30"])    # pass a list to test without a shell
args.name           # 'Alice'
vars(args)          # {'name': 'Alice', 'age': 30}
```

Use `argparse.ArgumentParser` and `argparse.Namespace` as type hints, and build the parser in its own function so it can be tested:

```python
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="My tool")
    parser.add_argument("--input", type=Path)
    return parser


def run(args: argparse.Namespace) -> int:
    print(f"Processing {args.input}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(build_parser().parse_args()))
```

### 2.l Customising the parser

```python
parser = argparse.ArgumentParser(
    prog="myapp",
    description="What the program does",
    epilog="Example:\n  %(prog)s --input data.csv --output out.json",
    formatter_class=argparse.RawDescriptionHelpFormatter,   # keep the epilog's line breaks
    allow_abbrev=False,        # require full option names
    exit_on_error=False,       # raise ArgumentError instead of exiting
    suggest_on_error=True,     # 3.14: "did you mean --verbose?"
    color=True,                # 3.14: coloured help; honours NO_COLOR
)
```

[↑ Back to Contents](#contents)

---

## 3. `subprocess`

### 3.a `run()` vs `Popen()`

|            | `subprocess.run()`   | `subprocess.Popen()`             |
| ---------- | -------------------- | -------------------------------- |
| Behaviour  | waits until finished | returns immediately              |
| Returns    | `CompletedProcess`   | a `Popen` object                 |
| Complexity | simple               | advanced                         |
| Use for    | almost everything    | background tasks, live streaming |

Start with `run()`.

### 3.b Running safely

```python
import subprocess
import sys

subprocess.run([sys.executable, "--version"])       # sys.executable = the current Python
```

Always pass the command as a **list**, never a single shell string:

```python
subprocess.run(["git", "commit", "-m", "Update README"])         # ✅ each argument is separate
subprocess.run("git commit -m 'Update README'", shell=True)      # ❌ shell-injection risk
```

> [!WARNING]
> Use `shell=True` only when you truly need shell features (pipes, wildcards, redirects), and **never** with unsanitised user input.

### 3.c Capturing output

```python
result = subprocess.run(
    ["python", "--version"],
    capture_output=True,       # stdout and stderr
    text=True,                 # str instead of bytes
)

result.stdout           # standard output
result.stderr           # standard error
result.returncode       # 0 = success
result.args             # the command that ran
```

Merge stderr into stdout with `stdout=subprocess.PIPE, stderr=subprocess.STDOUT`.

`text=True` gives `str`; without it you get `bytes` (decode with `.decode("utf-8")`), which suits binary data or unknown encodings.

### 3.d Key parameters

```python
subprocess.run(
    ["command", "arg1"],
    capture_output=True,
    text=True,
    encoding="utf-8",             # explicit encoding in text mode
    check=True,                   # raise CalledProcessError on a non-zero exit
    timeout=30,                   # raise TimeoutExpired after N seconds
    input="data\n",               # send to stdin
    cwd="/path/to/dir",           # run in this folder
    env={**os.environ, "KEY": "value"},   # extend the environment (import os)
)
```

### 3.e Handling errors

**Check the code yourself** when a non-zero exit is normal:

```python
result = subprocess.run(["git", "diff", "--quiet"])
print("clean" if result.returncode == 0 else "has changes")
```

**`check=True`** to fail fast:

```python
try:
    result = subprocess.run(
        ["git", "status"], capture_output=True, text=True, check=True, timeout=30
    )
except FileNotFoundError:
    print("git is not installed")
except subprocess.CalledProcessError as e:
    print(f"failed (exit {e.returncode}): {e.stderr}")
except subprocess.TimeoutExpired:
    print("timed out")
```

| Exception                       | Meaning                         |
| ------------------------------- | ------------------------------- |
| `FileNotFoundError`             | command not found               |
| `PermissionError`               | not executable                  |
| `subprocess.CalledProcessError` | non-zero exit with `check=True` |
| `subprocess.TimeoutExpired`     | `timeout` exceeded              |

### 3.f Input, directory and environment

```python
import os
from pathlib import Path
from shutil import which

subprocess.run(
    ["python", "-c", "print(f'Hello, {input()}!')"],
    input="Alice\n", capture_output=True, text=True,
)

subprocess.run(["git", "log", "-1"], cwd=Path.home() / "projects" / "app")
subprocess.run(["command"], env={**os.environ, "DEBUG": "1"})

if which("git"):                    # is it on PATH?
    subprocess.run(["git", "status"])
```

### 3.g `Popen`: background processes

```python
import subprocess
from time import sleep

process = subprocess.Popen(
    ["python", "-m", "http.server", "8000"],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
)
print(f"PID {process.pid}")
sleep(5)                            # do other work

process.terminate()                 # SIGTERM: ask nicely
try:
    process.wait(timeout=5)
except subprocess.TimeoutExpired:
    process.kill()                  # SIGKILL: force
    process.wait()                  # reap it
```

| Member                                    | Use                                   |
| ----------------------------------------- | ------------------------------------- |
| `process.pid`                             | process id                            |
| `process.poll()`                          | exit code, or `None` if still running |
| `process.wait(timeout=5)`                 | block until done                      |
| `process.communicate(input=…, timeout=…)` | send input, get `(stdout, stderr)`    |
| `process.terminate()` / `kill()`          | stop it                               |

> [!IMPORTANT]
> Use `.communicate()` instead of reading `process.stdout` and `process.stderr` separately: a full pipe buffer can **deadlock** you.

Live line-by-line output (the child must flush):

```python
process = subprocess.Popen(["command"], stdout=subprocess.PIPE, text=True)
for line in process.stdout:
    print(line, end="")
process.wait()
```

### 3.h Common patterns

```python
# A value from a command
commit = subprocess.run(
    ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
).stdout.strip()

# A sequence that stops at the first failure
steps = (["git", "add", "."], ["git", "commit", "-m", "auto"], ["git", "push"])
for cmd in steps:
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        print(f"Failed: {' '.join(cmd)}\n{e.stderr}")
        break

# Parse output
out = subprocess.run(["git", "branch"], capture_output=True, text=True, check=True).stdout
branches = [line.strip().lstrip("* ") for line in out.splitlines() if line.strip()]
```

[↑ Back to Contents](#contents)

---

## 4. `rich`

`rich` is a third-party library for **beautiful terminal output**. Add it to your project:

```bash
uv add rich
```

### 4.a Console and markup

```python
from rich.console import Console

console = Console()
console.print("Hello, [bold magenta]rich[/]!")
console.print("[green]Success[/green]")
console.print("[bold red]Error:[/] Something went wrong")
```

`console.print()` understands markup, emoji codes and rich objects. When printing **user-provided** text, escape it so stray `[brackets]` aren't read as markup:

```python
from rich.markup import escape

console.print(escape(user_text))
```

### 4.b Tables and panels

```python
from rich.panel import Panel
from rich.table import Table

table = Table(title="Scores")
table.add_column("Name", style="cyan")
table.add_column("Score", justify="right")
table.add_row("Ada", "12")
table.add_row("Chris", "25")
console.print(table)

console.print(Panel.fit("Important message", title="Notice"))
```

### 4.c Progress and status

```python
import time
from rich.progress import track

for _ in track(range(100), description="Working..."):      # a progress bar around any iterable
    time.sleep(0.01)

with console.status("Loading...", spinner="dots"):         # a spinner for "doing work…"
    time.sleep(1.5)
console.print("[green]Done[/green]")
```

### 4.d Tracebacks

```python
from rich.traceback import install

install(show_locals=True)          # all uncaught exceptions render beautifully

try:
    1 / 0
except Exception:
    console.print_exception(show_locals=False)       # or print one on demand
```

### 4.e Putting it together

`argparse` for input, `Console` for output, `status` for feedback, `print_exception` for errors:

```python
import argparse
import time

from rich.console import Console


def main() -> int:
    parser = argparse.ArgumentParser(description="Demo CLI with rich")
    parser.add_argument("name", help="Who to greet")
    args = parser.parse_args()

    console = Console()
    try:
        with console.status("Preparing...", spinner="dots"):
            time.sleep(0.5)
        console.print(f"Hello, [bold cyan]{args.name}[/]!")
    except Exception:
        console.print_exception(show_locals=False)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

To install a CLI like this as a real command (`mytool …`), see [Chapter 11 §4.f](11-uv-and-tooling.md#4f-shipping-a-cli).

[↑ Back to Contents](#contents)

---

## 5. Checkpoint ✅

- [ ] I know when `sys.argv` is enough and when to use `argparse`
- [ ] I can add positionals, flags, `choices`, `nargs` and `count` / `append` actions
- [ ] I can write subcommands and a custom `type=` validator
- [ ] I use `parser.error()` for cross-argument checks and return an exit code from `main()`
- [ ] I pass commands to `subprocess.run` as lists and avoid `shell=True`
- [ ] I can capture output, set `check=True` / `timeout`, and handle the exceptions
- [ ] I know `Popen` needs `communicate()` to avoid deadlocks
- [ ] I can print tables, progress bars, spinners and tracebacks with `rich`

**Next →** [Chapter 10: Concurrency](10-concurrency.md)

🏠 [Home](README.md) · ◀ [Standard Library Toolkit](08-standard-library-toolkit.md) · [Concurrency](10-concurrency.md) ▶
