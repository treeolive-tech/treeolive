<!-- ramani: site/dev/app/a_python/02-data-types-and-strings.md -->
🏠 [Home](README.md) · ◀ [Getting Started](01-getting-started.md) · [Control Flow and Errors](03-control-flow-and-errors.md) ▶

# 🔤 Python: Data Types and Strings

> [!NOTE]
> **Chapter 02 · 🌱 Beginner.** Values, the types they come in, how to convert between them, read input, do arithmetic and work with text.

**🎯 What you'll learn**

- Variables, naming rules and type hints
- The core built-in types and how to cast between them
- Reading user input safely
- Arithmetic operators, float pitfalls and `Decimal`
- Strings: indexing, slicing, methods and formatting (f-strings, t-strings)

## Contents

- [1. Variables](#1-variables)
  - [1.a Type hints](#1a-type-hints)
- [2. Core Datatypes](#2-core-datatypes)
- [3. Type Casting](#3-type-casting)
- [4. User Input](#4-user-input)
- [5. Operators](#5-operators)
  - [5.a Arithmetic](#5a-arithmetic)
  - [5.b Augmented assignment and precedence](#5b-augmented-assignment-and-precedence)
  - [5.c Floats and money](#5c-floats-and-money)
- [6. Strings](#6-strings)
  - [6.a Indexing and slicing](#6a-indexing-and-slicing)
  - [6.b Immutability](#6b-immutability)
  - [6.c Find, replace and other methods](#6c-find-replace-and-other-methods)
  - [6.d Formatting](#6d-formatting)
  - [6.e Template strings (3.14)](#6e-template-strings-314)
- [7. Checkpoint ✅](#7-checkpoint-)

---

## 1. Variables

A variable is a **name** that points to a value. Assigning with `=` creates or re-points the name.

```python
name = "Chris"
age = 21
is_student = True

age = age + 1               # reassignment
a, b = 1, 2                 # several at once
a, b = b, a                 # swap, no temp variable needed
```

Python is **dynamically typed**: a name can point to any type, and the _value_ carries the type.

| Naming rule                                     | Example                      |
| ----------------------------------------------- | ---------------------------- |
| `snake_case` for variables and functions        | `total_price`                |
| `UPPER_CASE` for constants (by convention)      | `MAX_RETRIES = 3`            |
| `PascalCase` for classes                        | `UserProfile`                |
| Letters, digits, `_`; cannot start with a digit | `item2` ✅ · `2item` ❌      |
| Don't shadow built-ins                          | not `list = [...]`, `id = 5` |

### 1.a Type hints

Hints document what you intend. Python does **not** enforce them at runtime; editors and tools like `ruff` and type checkers do.

```python
age: int = 21
nickname: str | None = None            # a str or None (not Optional[str])
type UserId = int                      # a type alias (Python 3.12+)
```

Python 3.14 evaluates annotations lazily, so a class can refer to itself in a hint without quotes.

[↑ Back to Contents](#contents)

---

## 2. Core Datatypes

```python
# Numbers
n: int = 5
pi: float = 3.14159

# Text
s: str = "hello"

# Booleans
flag: bool = False

# Nothing / empty value
nothing: None = None

# Collections (Chapter 04)
items: list[int] = [1, 2, 3]
coords: tuple[int, int] = (10, 20)
unique: set[str] = {"a", "b"}
config: dict[str, str] = {"mode": "dev"}
```

| Type    | Mutable? | Holds                     |
| ------- | -------- | ------------------------- |
| `int`   | no       | whole numbers (any size)  |
| `float` | no       | approximate decimals      |
| `str`   | no       | text                      |
| `bool`  | no       | `True` / `False`          |
| `None`  | no       | "no value"                |
| `list`  | **yes**  | ordered collection        |
| `tuple` | no       | ordered, fixed collection |
| `set`   | **yes**  | unique items              |
| `dict`  | **yes**  | key → value mapping       |

Check a value's type:

```python
print(type(pi))                 # <class 'float'>
print(isinstance(pi, float))    # True: prefer this in conditions
```

[↑ Back to Contents](#contents)

---

## 3. Type Casting

Casting converts a value to another type.

```python
num = int("123")        # 123
price = float("9.99")   # 9.99
text = str(42)          # "42"
int(3.9)                # 3, truncates; it does not round
```

Casts can fail:

```python
int("abc")              # ValueError
int("3.5")              # ValueError: go through float first → int(float("3.5"))
```

> [!WARNING]
> `bool()` of a non-empty string is always `True`, even `"False"`. `bool("")` is `False`. See truthiness in [Chapter 03 §1.b](03-control-flow-and-errors.md#1b-truthiness).

[↑ Back to Contents](#contents)

---

## 4. User Input

`input()` reads a line and **always returns a string**.

```python
name = input("What is your name? ").strip()    # strip stray whitespace
print("Hi", name)
```

Convert, and handle bad input:

```python
raw = input("Age? ")

try:
    age = int(raw)
except ValueError:
    print("Please type a whole number")
else:
    print("Next year you will be", age + 1)
```

`try` / `except` is explained in [Chapter 03 §5](03-control-flow-and-errors.md#5-exceptions).

[↑ Back to Contents](#contents)

---

## 5. Operators

### 5.a Arithmetic

```python
10 + 3      # 13
10 - 3      # 7
10 * 3      # 30
10 / 3      # 3.333... (always a float)
10 // 3     # 3   floor division
10 % 3      # 1   remainder
2 ** 5      # 32  power
divmod(10, 3)   # (3, 1): quotient and remainder together
round(3.14159, 2)   # 3.14
```

### 5.b Augmented assignment and precedence

```python
x = 10
x += 1      # x = x + 1
x *= 2      # x = x * 2

result = (2 + 3) * 4    # parentheses beat memorising precedence
```

Underscores make big numbers readable: `1_000_000`.

### 5.c Floats and money

Floats are binary approximations:

```python
0.1 + 0.2 == 0.3        # False  (0.30000000000000004)
```

For money, or anything that must be exact, use `Decimal` built from a **string**:

```python
from decimal import Decimal

total = Decimal("0.10") + Decimal("0.20")     # Decimal('0.30')
```

> [!TIP]
> Compare floats with `math.isclose(a, b)`, never `==`.

[↑ Back to Contents](#contents)

---

## 6. Strings

### 6.a Indexing and slicing

Strings are sequences of characters. Indexes start at `0`; negative indexes count from the end.

```python
s = "Python"
s[0]        # 'P'
s[-1]       # 'n'
```

Slicing is `s[start:stop:step]`; **stop is exclusive**, and every part is optional.

```python
s = "abcdefgh"
s[0:3]      # 'abc'
s[3:]       # 'defgh'
s[:3]       # 'abc'
s[::2]      # 'aceg'
s[::-1]     # 'hgfedcba' (reversed)
```

### 6.b Immutability

Strings cannot be changed in place; build a new one.

```python
s = "hi"
# s[0] = "H"        # TypeError
s = "H" + s[1:]     # 'Hi'
```

### 6.c Find, replace and other methods

```python
"py" in "python"                # True: membership
"banana".find("na")             # 2, or -1 if missing
"banana".index("na")            # like find(), but raises ValueError
"hello world".replace("world", "python")
```

| Method                                | Result                                                              |
| ------------------------------------- | ------------------------------------------------------------------- |
| `s.strip()` / `lstrip()` / `rstrip()` | remove surrounding whitespace                                       |
| `s.lower()` / `upper()` / `title()`   | change case                                                         |
| `s.startswith("x")` / `endswith("x")` | prefix / suffix test                                                |
| `s.split(",")`                        | string → list ([Chapter 04 §3](04-collections.md#3-split-and-join)) |
| `",".join(items)`                     | list → string                                                       |
| `s.isdigit()` / `isalpha()`           | character-class tests                                               |
| `s.count("a")`                        | number of occurrences                                               |
| `s.zfill(5)`                          | left-pad with zeros: `"42"` → `"00042"`                             |

### 6.d Formatting

**f-strings** are the default choice. Anything after `:` is a format spec.

```python
name, age = "Ada", 12
f"{name} is {age} years old"

f"pi ≈ {3.14159:.2f}"       # 3.14   2 decimal places
f"{1234567:,}"              # 1,234,567   thousands separator
f"{name:>10}|{name:<10}|{name:^10}"      # right, left, centre in 10 chars
f"{0.256:.1%}"              # 25.6%
f"{age = }"                 # age = 12   debugging
```

Older styles you will meet in existing code:

```python
"{0} + {0} = {1}".format(2, 4)      # str.format()
"%s is %d" % ("Ada", 12)            # legacy % formatting
```

### 6.e Template strings (3.14)

A **t-string** (`t"..."`) looks like an f-string but does **not** produce a `str`. It produces a `Template` that keeps the literal text and the interpolated values separate, so a library can escape or validate them before combining (safe SQL, HTML, shell).

```python
from string.templatelib import Interpolation, Template

evil = "<script>"
template: Template = t"<p>{evil}</p>"

def render_html(template: Template) -> str:
    parts: list[str] = []
    for item in template:                   # strings and Interpolation objects, in order
        if isinstance(item, Interpolation):
            parts.append(str(item.value).replace("<", "&lt;"))
        else:
            parts.append(item)
    return "".join(parts)

render_html(template)       # '<p>&lt;script></p>'
```

> [!NOTE]
> Use f-strings for plain text. Reach for t-strings only when you are writing, or using, a function that processes the pieces.

[↑ Back to Contents](#contents)

---

## 7. Checkpoint ✅

- [ ] I can create variables, follow naming conventions and add type hints
- [ ] I can name the core types and say which are mutable
- [ ] I can cast between types and know which casts can fail
- [ ] I can read input, convert it and handle a `ValueError`
- [ ] I know `/` vs `//` vs `%`, and why money uses `Decimal`
- [ ] I can slice a string, including reversing it
- [ ] I can format a string with an f-string and a format spec

**Next →** [Chapter 03: Control Flow and Errors](03-control-flow-and-errors.md)

🏠 [Home](README.md) · ◀ [Getting Started](01-getting-started.md) · [Control Flow and Errors](03-control-flow-and-errors.md) ▶
