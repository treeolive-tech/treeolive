<!-- ramani: site/dev/app/a_python/03-control-flow-and-errors.md -->
🏠 [Home](README.md) · ◀ [Data Types and Strings](02-data-types-and-strings.md) · [Collections](04-collections.md) ▶

# 🔀 Python: Control Flow and Errors

> [!NOTE]
> **Chapter 03 · 🌱 Beginner.** Make decisions, repeat work, and handle things going wrong.

**🎯 What you'll learn**

- Comparisons, boolean logic and truthiness
- `if` / `elif` / `else` and the conditional expression
- `match` / `case` structural pattern matching
- `while` and `for` loops, `range`, `enumerate`, `break` / `continue`
- Exceptions: `try`, `except`, `else`, `finally`, `raise`, custom exceptions

## Contents

- [1. Comparisons and Booleans](#1-comparisons-and-booleans)
  - [1.a Comparison operators](#1a-comparison-operators)
  - [1.b Truthiness](#1b-truthiness)
  - [1.c `and`, `or`, `not`](#1c-and-or-not)
  - [1.d `any()` and `all()`](#1d-any-and-all)
- [2. Conditionals](#2-conditionals)
- [3. `match` / `case`](#3-match--case)
- [4. Loops](#4-loops)
  - [4.a `while`](#4a-while)
  - [4.b `for`](#4b-for)
  - [4.c `range()`](#4c-range)
  - [4.d `break`, `continue` and loop `else`](#4d-break-continue-and-loop-else)
- [5. Exceptions](#5-exceptions)
  - [5.a `try` / `except`](#5a-try--except)
  - [5.b Several exceptions](#5b-several-exceptions)
  - [5.c `else` and `finally`](#5c-else-and-finally)
  - [5.d `raise`](#5d-raise)
  - [5.e Custom exceptions](#5e-custom-exceptions)
  - [5.f Common exceptions](#5f-common-exceptions)
- [6. Checkpoint ✅](#6-checkpoint-)

---

## 1. Comparisons and Booleans

### 1.a Comparison operators

```python
5 == 5      # True   equal
5 != 2      # True   not equal
5 < 10      # True
5 <= 5      # True
5 > 3       # True
5 >= 6      # False
```

Python allows **chaining**: `0 < x < 10` means `0 < x and x < 10`.

**Equality vs identity**

- `==` compares **values**
- `is` checks whether two names point to the **same object**

```python
a = [1, 2]
b = [1, 2]
a == b          # True
a is b          # False: two separate lists

x = None
x is None       # ✅ the correct way to test for None
```

### 1.b Truthiness

In a condition, these are **falsy**; everything else is truthy:

| Falsy                        | Example                         |
| ---------------------------- | ------------------------------- |
| `False`, `None`              |                                 |
| zero                         | `0`, `0.0`                      |
| empty collections and string | `""`, `[]`, `()`, `{}`, `set()` |

```python
if "":
    print("won't run")

if [1, 2]:
    print("runs")
```

### 1.c `and`, `or`, `not`

```python
is_admin, is_owner = True, False

is_admin and is_owner       # False
is_admin or is_owner        # True
not is_owner                # True
```

They **short-circuit**: `and` stops at the first falsy value, `or` at the first truthy one, and each returns that value (not necessarily a `bool`).

```python
name = "" or "Anonymous"        # 'Anonymous': a handy default
```

### 1.d `any()` and `all()`

```python
values = [0, 1, 2]
any(values)         # True   at least one truthy
all(values)         # False  not all truthy

names = ["Ada", "", "Linus"]
all(n.strip() for n in names)   # False: one name is empty
```

[↑ Back to Contents](#contents)

---

## 2. Conditionals

```python
score = 78

if score >= 90:
    grade = "A"
elif score >= 80:
    grade = "B"
elif score >= 70:
    grade = "C"
else:
    grade = "D"
```

Python checks top to bottom and runs the **first** branch that is true. `elif` and `else` are optional.

**Combining conditions**

```python
if age >= 18 and has_id:
    print("Allowed")

if role in {"admin", "moderator"}:      # membership test; a set is fast
    print("Elevated access")
```

**Conditional expression (ternary)**: a one-line `if` that produces a value:

```python
message = "Welcome" if is_logged_in else "Please log in"
```

[↑ Back to Contents](#contents)

---

## 3. `match` / `case`

Structural pattern matching: a `switch` that can also take data apart. The first matching `case` wins; `_` matches anything.

```python
command = "start"

match command:
    case "start":
        print("starting")
    case "stop" | "quit":            # OR pattern
        print("stopping")
    case _:                          # wildcard: the default
        print("unknown")
```

**Sequences**: bind names while matching shape:

```python
point = (10, 0)

match point:
    case (0, 0):
        print("origin")
    case (x, 0):
        print(f"on x-axis at {x}")
    case (0, y):
        print(f"on y-axis at {y}")
    case (x, y):
        print(f"somewhere: {x}, {y}")
```

**Mappings**: match dict keys, ignore the rest:

```python
event = {"type": "click", "x": 3, "y": 9}

match event:
    case {"type": "click", "x": x, "y": y}:
        print(f"click at {x},{y}")
    case {"type": "key", "key": key}:
        print(f"key {key}")
```

**Guards** add an `if` to a case:

```python
value = 15

match value:
    case x if x < 0:
        print("negative")
    case 0:
        print("zero")
    case x if x < 10:
        print("small")
    case _:
        print("big")
```

> [!TIP]
> A bare name in a `case` (like `x`) **captures** the value; it does not compare to an existing variable. To compare against a constant, use a dotted name (`Status.OK`) or a literal.

[↑ Back to Contents](#contents)

---

## 4. Loops

### 4.a `while`

Repeat while a condition holds. Use it when you don't know the number of iterations.

```python
count = 0

while count < 3:
    print(count)
    count += 1          # update the condition, or the loop never ends
```

### 4.b `for`

Iterate over anything iterable: strings, lists, dicts, files, ranges.

```python
for ch in "abc":
    print(ch)

names = ["Ada", "Linus", "Grace"]
for i, name in enumerate(names, start=1):       # index + value
    print(i, name)
```

Walk two sequences together with `zip()`:

```python
for name, score in zip(names, (90, 85, 70)):
    print(name, score)
```

### 4.c `range()`

`range(stop)`, `range(start, stop)` or `range(start, stop, step)`; **stop is exclusive**.

```python
for i in range(5):
    print(i)            # 0 1 2 3 4

for i in range(2, 10, 2):
    print(i)            # 2 4 6 8
```

### 4.d `break`, `continue` and loop `else`

```python
for n in range(10):
    if n == 3:
        continue        # skip this iteration
    if n == 7:
        break           # leave the loop
    print(n)
```

A loop's `else` runs only if the loop finished **without** `break`:

```python
for n in numbers:
    if n < 0:
        print("found a negative")
        break
else:
    print("all non-negative")
```

[↑ Back to Contents](#contents)

---

## 5. Exceptions

Exceptions are how Python reports errors. An unhandled one stops the program with a traceback.

```mermaid
flowchart TD
    T[try block runs] --> E{Exception?}
    E -->|no| EL[else block]
    E -->|yes| EX[matching except block]
    EL --> F[finally block: always]
    EX --> F
```

### 5.a `try` / `except`

```python
raw = input("Enter a number: ")

try:
    n = int(raw)
except ValueError:
    print("That was not a valid integer")
else:
    print("You typed", n)
```

> [!IMPORTANT]
> Catch the **specific** exception you expect. A bare `except:` or `except Exception:` hides bugs.

### 5.b Several exceptions

```python
try:
    value = int(input("Number: "))
    result = 10 / value
except (ValueError, ZeroDivisionError) as e:
    print("Error:", e)
```

Python 3.14 lets you drop the parentheses when there is no `as`, but keeping them is clearer and works everywhere.

Separate `except` blocks give different handling per error; the first match wins, so put specific ones first.

### 5.c `else` and `finally`

- `else` runs if **no** exception occurred
- `finally` runs **no matter what**: cleanup

```python
try:
    f = open("data.txt", encoding="utf-8")
except FileNotFoundError:
    print("Missing file")
else:
    with f:
        print(f.read())
finally:
    print("done trying")
```

For files, prefer `with open(...)` ([Chapter 07 §3](07-files-paths-and-data.md#3-opening-files-with-with)), which closes for you.

### 5.d `raise`

```python
def set_age(age: int) -> None:
    if age < 0:
        raise ValueError("age must be >= 0")
```

Re-raise inside `except` with a bare `raise`. Chain a cause with `from`:

```python
try:
    config = load_config()
except FileNotFoundError as e:
    raise RuntimeError("cannot start without config") from e
```

### 5.e Custom exceptions

```python
class AppError(Exception):
    """Base class for this app's errors."""


class ValidationFailed(AppError):
    pass


def do_work(ok: bool) -> None:
    if not ok:
        raise ValidationFailed("Something went wrong")
```

Catching `AppError` now catches every app-specific error.

### 5.f Common exceptions

| Exception           | Typical cause                                                  |
| ------------------- | -------------------------------------------------------------- |
| `ValueError`        | right type, bad value: `int("abc")`                            |
| `TypeError`         | wrong type: `"a" + 1`                                          |
| `KeyError`          | missing dict key: `d["x"]`                                     |
| `IndexError`        | list index out of range                                        |
| `AttributeError`    | no such attribute: `None.name`                                 |
| `ZeroDivisionError` | `1 / 0`                                                        |
| `FileNotFoundError` | path does not exist ([Chapter 07](07-files-paths-and-data.md)) |
| `KeyboardInterrupt` | the user pressed Ctrl+C                                        |

[↑ Back to Contents](#contents)

---

## 6. Checkpoint ✅

- [ ] I know `==` vs `is`, and the list of falsy values
- [ ] I can write `if` / `elif` / `else` and a ternary
- [ ] I can use `match` with literals, sequences, mappings and guards
- [ ] I can choose between `while` and `for`, and use `range`, `enumerate` and `zip`
- [ ] I know what `break`, `continue` and loop `else` do
- [ ] I can write `try` / `except` / `else` / `finally` and catch a **specific** exception
- [ ] I can raise built-in and custom exceptions

**Next →** [Chapter 04: Collections](04-collections.md)

🏠 [Home](README.md) · ◀ [Data Types and Strings](02-data-types-and-strings.md) · [Collections](04-collections.md) ▶
