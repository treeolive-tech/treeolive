<!-- ramani: site/dev/app/a_python/06-classes-and-modules.md -->
🏠 [Home](README.md) · ◀ [Functions](05-functions.md) · [Files, Paths and Data](07-files-paths-and-data.md) ▶

# 🏗️ Python: Classes and Modules

> [!NOTE]
> **Chapter 06 · 🌿 Intermediate.** Bundle data and behaviour into classes, then organise code across files with modules and packages.

**🎯 What you'll learn**

- Classes, objects, `__init__`, attributes and methods
- Class attributes, `@property`, `@classmethod`, `@staticmethod`
- Inheritance and `super()`
- `@dataclass` for data-holding classes
- Modules, imports, packages and the `__name__` guard

## Contents

- [1. Classes and Objects](#1-classes-and-objects)
- [2. Instance Attributes and Methods](#2-instance-attributes-and-methods)
- [3. Class Attributes](#3-class-attributes)
- [4. Properties](#4-properties)
- [5. Class Methods](#5-class-methods)
- [6. Static Methods](#6-static-methods)
- [7. Which Kind of Method?](#7-which-kind-of-method)
- [8. Inheritance](#8-inheritance)
  - [8.a Overriding and `super()`](#8a-overriding-and-super)
- [9. Dataclasses](#9-dataclasses)
- [10. Modules and Packages](#10-modules-and-packages)
  - [10.a What is a module?](#10a-what-is-a-module)
  - [10.b Importing](#10b-importing)
  - [10.c Packages](#10c-packages)
  - [10.d The `__name__` guard](#10d-the-__name__-guard)
- [11. Checkpoint ✅](#11-checkpoint-)

---

## 1. Classes and Objects

A **class** is a blueprint; an **object** (instance) is one thing built from it.

```python
class Person:
    def __init__(self, name: str) -> None:
        self.name = name


p = Person("Chris")         # parentheses are required to create an instance
print(p.name)               # Chris
```

`__init__` runs when the object is created. `self` is the instance being built, and is always the first parameter of an instance method.

> [!WARNING]
> `p = Person` (no parentheses) binds the **class itself**, not an instance.

[↑ Back to Contents](#contents)

---

## 2. Instance Attributes and Methods

Attributes hold per-object data; methods are functions that work on it.

```python
class Person:
    def __init__(self, name: str) -> None:
        self.name = name

    def greet(self) -> str:
        return f"Hi, I am {self.name}"

    def __repr__(self) -> str:                  # shown in the REPL, logs and debuggers
        return f"Person(name={self.name!r})"

    def __str__(self) -> str:                   # shown by print() and f-strings
        return self.name


p = Person("Ada")
p.greet()           # 'Hi, I am Ada'
```

Define `__repr__` on every class you write. If you define only one of the two, make it `__repr__`; `print()` falls back to it.

[↑ Back to Contents](#contents)

---

## 3. Class Attributes

A class attribute is **shared by every instance**.

```python
class Counter:
    total_created = 0

    def __init__(self) -> None:
        Counter.total_created += 1


Counter()
Counter()
print(Counter.total_created)    # 2
```

> [!WARNING]
> Never give a class attribute a mutable value you intend to change per instance (`tags = []`): every instance shares it. Set per-instance data in `__init__`. For genuine class-level constants use a tuple, or annotate with `typing.ClassVar`. This is what `ruff`'s `RUF012` checks.

```python
from typing import ClassVar


class Config:
    ALLOWED_MODES = ("dev", "prod")             # immutable: safe
    registry: ClassVar[dict[str, int]] = {}     # explicitly class-level
```

[↑ Back to Contents](#contents)

---

## 4. Properties

A `@property` is accessed like an attribute but runs code, so it is ideal for derived values and validation. Don't add `()`.

```python
class Rectangle:
    def __init__(self, width: float, height: float) -> None:
        self.width = width
        self.height = height

    @property
    def area(self) -> float:            # computed on access
        return self.width * self.height


class Temperature:
    def __init__(self, celsius: float) -> None:
        self._celsius = celsius         # leading _ means "internal, by convention"

    @property
    def celsius(self) -> float:
        return self._celsius

    @celsius.setter
    def celsius(self, value: float) -> None:
        if value < -273.15:
            raise ValueError("below absolute zero")
        self._celsius = value


r = Rectangle(3, 4)
r.area                  # 12, not r.area()
```

> [!TIP]
> Start with a plain attribute. Switch to a property only when you need validation or a computed value; callers' code (`obj.celsius`) does not change.

[↑ Back to Contents](#contents)

---

## 5. Class Methods

A `@classmethod` receives the **class** (`cls`), not an instance. Use it for **alternative constructors** and for class-level data.

```python
class Person:
    def __init__(self, name: str, age: int) -> None:
        self.name = name
        self.age = age

    @classmethod
    def from_string(cls, text: str) -> Person:          # alternative constructor
        name, age = text.split(",")
        return cls(name.strip(), int(age))


p = Person.from_string("Ada, 12")       # called on the class, no instance needed
```

Using `cls(...)` rather than `Person(...)` means a subclass calling `from_string` gets an instance of **itself**. Python 3.14 evaluates annotations lazily, so `-> Person` needs no quotes inside the class.

Class-level state:

```python
class Profile:
    _name: str | None = None

    @classmethod
    def set_name(cls, provided_name: str) -> None:
        cls._name = provided_name

    def __init__(self) -> None:
        self.name = self._name


Profile.set_name("Kevin")       # before any instance exists
Profile().name                  # 'Kevin'
```

[↑ Back to Contents](#contents)

---

## 6. Static Methods

A `@staticmethod` takes neither `self` nor `cls`. It is a plain function namespaced inside the class, for utilities conceptually related to it.

```python
class Temperature:
    @staticmethod
    def c_to_f(celsius: float) -> float:
        return celsius * 9 / 5 + 32


Temperature.c_to_f(100)     # 212.0
```

If it doesn't need the class at all, a module-level function is often simpler.

[↑ Back to Contents](#contents)

---

## 7. Which Kind of Method?

| Type                | Decorator       | First parameter | Can reach              | Use for                               |
| ------------------- | --------------- | --------------- | ---------------------- | ------------------------------------- |
| **Instance method** | none            | `self`          | instance **and** class | behaviour on one object               |
| **Property**        | `@property`     | `self`          | instance               | computed or validated attributes      |
| **Class method**    | `@classmethod`  | `cls`           | the class              | alternative constructors, class state |
| **Static method**   | `@staticmethod` | none            | nothing                | helpers that belong with the class    |

[↑ Back to Contents](#contents)

---

## 8. Inheritance

A child class inherits the behaviour of a parent.

```python
class Animal:
    def speak(self) -> str:
        return "..."


class Dog(Animal):
    def speak(self) -> str:         # overrides Animal.speak
        return "woof"


Dog().speak()                       # 'woof'
isinstance(Dog(), Animal)           # True
issubclass(Dog, Animal)             # True
```

### 8.a Overriding and `super()`

`super()` calls the parent's version, so you extend rather than replace.

```python
class Base:
    def __init__(self, name: str) -> None:
        self.name = name


class Child(Base):
    def __init__(self, name: str, age: int) -> None:
        super().__init__(name)      # let Base set up name
        self.age = age


c = Child("Chris", 25)
print(c.name, c.age)                # Chris 25
```

> [!TIP]
> **Inheritance models "is a"** (a `Dog` is an `Animal`). For "has a", store the other object as an attribute (a `Car` has an `Engine`). When in doubt, prefer composition.

[↑ Back to Contents](#contents)

---

## 9. Dataclasses

For classes that mostly hold data, `@dataclass` writes `__init__`, `__repr__` and `__eq__` for you.

```python
from dataclasses import dataclass, field


@dataclass
class Clothe:
    description: str
    price: float = 0.0
    tags: list[str] = field(default_factory=list)   # mutable default: use a factory


c = Clothe("blue shirt", 19.5)
print(c)                    # Clothe(description='blue shirt', price=19.5, tags=[])
c == Clothe("blue shirt", 19.5)     # True
```

| Option                        | Effect                               |
| ----------------------------- | ------------------------------------ |
| `@dataclass(frozen=True)`     | immutable instances (and hashable)   |
| `@dataclass(order=True)`      | adds `<`, `>` comparisons            |
| `@dataclass(slots=True)`      | less memory, faster attribute access |
| `field(default_factory=list)` | a fresh mutable default per instance |

[↑ Back to Contents](#contents)

---

## 10. Modules and Packages

### 10.a What is a module?

A module is a `.py` file. Its filename is its name.

```
math_utils.py       # a module
main.py             # imports it
```

### 10.b Importing

```python
import math
print(math.sqrt(9))

from math import sqrt, pi           # import specific names
print(sqrt(9))

import math as m                    # alias
from collections import defaultdict as dd
```

| Style                  | Use when                                         |
| ---------------------- | ------------------------------------------------ |
| `import module`        | you want the origin visible (`math.sqrt`)        |
| `from module import x` | a few names used often                           |
| `import x as y`        | long or conflicting names (`import numpy as np`) |
| `from module import *` | **avoid**: pollutes the namespace                |

Put imports at the top of the file, in three groups separated by a blank line: standard library, third-party, your own code. `ruff` can sort them for you.

### 10.c Packages

A package is a folder of modules, usually with an `__init__.py` (which may be empty).

```
myapp/
├── __init__.py
├── utils.py
└── models/
    ├── __init__.py
    └── user.py
```

```python
from myapp import utils
from myapp.models.user import User
```

Inside a package, **relative imports** refer to siblings: `from . import utils`, `from .models import user`, `from ..shared import helpers`.

Run a module inside a package with `-m`, so imports resolve:

```bash
uv run python -m myapp.cli
```

### 10.d The `__name__` guard

When a file is **run**, its `__name__` is `"__main__"`; when it is **imported**, it is the module's name. The guard lets one file be both a script and a library:

```python
def main() -> None:
    print("Hello")


if __name__ == "__main__":
    main()
```

[↑ Back to Contents](#contents)

---

## 11. Checkpoint ✅

- [ ] I can write a class with `__init__`, methods and `__repr__`
- [ ] I know class attributes are shared, and why not to use mutable ones
- [ ] I can use `@property`, `@classmethod` and `@staticmethod` and say when each fits
- [ ] I can subclass, override and call `super()`
- [ ] I can write a `@dataclass`, using `default_factory` for lists and dicts
- [ ] I can import with `import`, `from … import` and `as`
- [ ] I can lay out a package and explain the `__name__` guard

**Next →** [Chapter 07: Files, Paths and Data](07-files-paths-and-data.md)

🏠 [Home](README.md) · ◀ [Functions](05-functions.md) · [Files, Paths and Data](07-files-paths-and-data.md) ▶
