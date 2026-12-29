<!-- ramani: site/dev/app/a_python/05-functions.md -->
🏠 [Home](README.md) · ◀ [Collections](04-collections.md) · [Classes and Modules](06-classes-and-modules.md) ▶

# 🧩 Python: Functions

> [!NOTE]
> **Chapter 05 · 🌱 Beginner.** Functions package reusable behaviour: inputs in, a result out.

**🎯 What you'll learn**

- Define and call functions; parameters vs arguments; defaults
- Keyword arguments, `*args`, `**kwargs`, keyword-only and positional-only parameters
- Return values, including several at once
- Scope, and lambdas

## Contents

- [1. Defining and Calling](#1-defining-and-calling)
- [2. Parameters vs Arguments](#2-parameters-vs-arguments)
- [3. Default Values](#3-default-values)
- [4. Keyword Arguments](#4-keyword-arguments)
  - [4.a Mixing positional and keyword](#4a-mixing-positional-and-keyword)
  - [4.b Keyword-only and positional-only](#4b-keyword-only-and-positional-only)
- [5. `*args` and `**kwargs`](#5-args-and-kwargs)
- [6. Return Values](#6-return-values)
- [7. Lambda Functions](#7-lambda-functions)
- [8. Scope](#8-scope)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. Defining and Calling

```python
def greet(name: str) -> None:
    """Print a greeting."""
    print(f"Hello, {name}!")


greet("Ada")
```

A function takes inputs and optionally returns a value. The `-> None` hint says it returns nothing useful. Docstring style is in [Chapter 01 §5.b](01-getting-started.md#5b-docstrings).

[↑ Back to Contents](#contents)

---

## 2. Parameters vs Arguments

- **Parameters**: the names in the definition
- **Arguments**: the values you pass in the call

```python
def add(a: int, b: int) -> int:     # a, b are parameters
    return a + b


result = add(2, 3)                  # 2, 3 are arguments
```

[↑ Back to Contents](#contents)

---

## 3. Default Values

```python
def power(base: int, exponent: int = 2) -> int:
    return base**exponent


power(3)        # 9
power(3, 3)     # 27
```

Parameters with defaults must come **after** those without.

> [!WARNING]
> **Never use a mutable default** (`[]`, `{}`). It is created once and shared by every call.
>
> ```python
> def add_item(x, items=[]):         # ❌ the same list every call
>     items.append(x)
>     return items
> ```

Use `None` as the sentinel:

```python
def add_item(x: int, items: list[int] | None = None) -> list[int]:
    if items is None:
        items = []
    items.append(x)
    return items
```

[↑ Back to Contents](#contents)

---

## 4. Keyword Arguments

Pass arguments **by name** to make calls self-explanatory and order-independent.

```python
def greet(name: str, punctuation: str = "!") -> None:
    print(f"Hello, {name}{punctuation}")


greet(name="Ada")
greet(name="Ada", punctuation="!!!")
greet(punctuation="?", name="Ada")      # order doesn't matter when named
```

### 4.a Mixing positional and keyword

Positional arguments come **first**.

```python
def add3(a: int, b: int, c: int) -> int:
    return a + b + c


add3(1, 2, c=3)         # ✅
# add3(a=1, 2, 3)       # ❌ SyntaxError: positional argument after keyword
```

### 4.b Keyword-only and positional-only

A bare `*` forces everything after it to be passed by name. A `/` forces everything before it to be passed by position.

```python
def connect(host: str, *, port: int = 5432, timeout: float = 10.0) -> None: ...

connect("db.local", port=5433)      # ✅
# connect("db.local", 5433)         # ❌ TypeError

def clamp(value: float, /, low: float = 0, high: float = 1) -> float:
    return max(low, min(value, high))
```

Keyword-only parameters are a good way to keep calls readable when a function has several flags.

[↑ Back to Contents](#contents)

---

## 5. `*args` and `**kwargs`

`*args` collects extra **positional** arguments into a tuple; `**kwargs` collects extra **keyword** arguments into a dict.

```python
def total(*nums: int) -> int:
    return sum(nums)


def debug(**info: object) -> None:
    for key, value in info.items():
        print(key, "=", value)


total(1, 2, 3, 4)                           # 10
debug(user="chris", active=True, score=10)
```

**Unpacking when calling** works the other way round:

```python
nums = [1, 2, 3]
total(*nums)                                # same as total(1, 2, 3)

options = {"punctuation": "!!!"}
greet("Ada", **options)                     # same as greet("Ada", punctuation="!!!")
```

| Syntax in a **definition** | Meaning                              |
| -------------------------- | ------------------------------------ |
| `*args`                    | extra positionals → tuple            |
| `**kwargs`                 | extra keywords → dict                |
| `*`                        | everything after is keyword-only     |
| `/`                        | everything before is positional-only |

[↑ Back to Contents](#contents)

---

## 6. Return Values

`return` ends the function and hands back a value.

```python
def square(x: int) -> int:
    return x * x


result = square(5)
```

A function with no `return` (or a bare `return`) returns `None`.

```python
def say_hi() -> None:
    print("hi")


value = say_hi()
print(value)            # None
```

**Early return** keeps code flat:

```python
def safe_divide(a: float, b: float) -> float | None:
    if b == 0:
        return None
    return a / b
```

**Several values** are returned as a tuple and unpacked by the caller ([Chapter 04 §4](04-collections.md#4-tuples)):

```python
def min_max(values: list[int]) -> tuple[int, int]:
    return min(values), max(values)


low, high = min_max([3, 1, 9])
```

> [!TIP]
> A function should either **do** something (print, write, send: returns `None`) or **compute** something (returns a value). Mixing both makes code harder to test.

[↑ Back to Contents](#contents)

---

## 7. Lambda Functions

A lambda is a small anonymous function limited to **one expression**.

```python
square = lambda x: x * x
square(5)               # 25
```

Their real use is short inline functions, mainly `key=` ([Chapter 04 §7](04-collections.md#7-sorting)):

```python
users = [{"name": "Ada", "age": 12}, {"name": "Chris", "age": 25}]
by_age = sorted(users, key=lambda u: u["age"])
```

Prefer `def` when the logic is non-trivial, needs a name or a docstring, or is reused:

```python
def is_even(n: int) -> bool:
    return n % 2 == 0
```

> [!NOTE]
> Don't assign a lambda to a name (`square = lambda ...`); `ruff` flags it (`E731`) and a `def` shows up properly in tracebacks. The example above is only to show what a lambda is.

[↑ Back to Contents](#contents)

---

## 8. Scope

Names created inside a function are **local**; they vanish when it returns.

```python
x = 10


def f() -> None:
    x = 99          # a new local x
    print(x)        # 99


f()
print(x)            # 10: the global is untouched
```

Python looks a name up in this order: **L**ocal → **E**nclosing function → **G**lobal → **B**uilt-in.

To rebind a global (rare; usually a design smell) use `global`; to rebind a variable of an enclosing function use `nonlocal`:

```python
count = 0


def inc() -> None:
    global count
    count += 1


def counter():
    n = 0

    def step() -> int:
        nonlocal n
        n += 1
        return n

    return step
```

Reading a global needs no keyword; only **assigning** does. Prefer passing values in and returning results out.

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can define a function with type hints and call it
- [ ] I can explain parameters vs arguments
- [ ] I know why mutable defaults are dangerous and use `None` instead
- [ ] I can call with keyword arguments and use keyword-only parameters
- [ ] I can write `*args` / `**kwargs` and unpack with `*` / `**` at the call
- [ ] I know a function without `return` gives `None`, and can return several values
- [ ] I can write a lambda for `key=` and know when to use `def` instead
- [ ] I can explain local vs global scope

**Next →** [Chapter 06: Classes and Modules](06-classes-and-modules.md)

🏠 [Home](README.md) · ◀ [Collections](04-collections.md) · [Classes and Modules](06-classes-and-modules.md) ▶
