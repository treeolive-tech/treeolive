<!-- ramani: site/dev/app/a_python/04-collections.md -->
🏠 [Home](README.md) · ◀ [Control Flow and Errors](03-control-flow-and-errors.md) · [Functions](05-functions.md) ▶

# 🧺 Python: Collections

> [!NOTE]
> **Chapter 04 · 🌱 Beginner.** Lists, tuples, sets and dictionaries hold many values at once. Sorting and comprehensions put them to work.

**🎯 What you'll learn**

- Choose between `list`, `tuple`, `set` and `dict`
- The everyday methods of each, plus `split` / `join`
- Sorting with `sort()`, `sorted()` and `key=`
- Comprehensions for building collections in one expression

## Contents

- [1. Which Collection?](#1-which-collection)
- [2. Lists](#2-lists)
- [3. Split and Join](#3-split-and-join)
- [4. Tuples](#4-tuples)
- [5. Sets](#5-sets)
- [6. Dictionaries](#6-dictionaries)
  - [6.a Access and update](#6a-access-and-update)
  - [6.b Methods](#6b-methods)
  - [6.c Grouping with `setdefault`](#6c-grouping-with-setdefault)
  - [6.d Iterating](#6d-iterating)
- [7. Sorting](#7-sorting)
- [8. Comprehensions](#8-comprehensions)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. Which Collection?

|                 | `list`                | `tuple`                   | `set`                 | `dict`               |
| --------------- | --------------------- | ------------------------- | --------------------- | -------------------- |
| Literal         | `[1, 2]`              | `(1, 2)`                  | `{1, 2}`              | `{"a": 1}`           |
| Ordered         | ✅                    | ✅                        | ❌                    | ✅ (insertion order) |
| Mutable         | ✅                    | ❌                        | ✅                    | ✅                   |
| Duplicates      | ✅                    | ✅                        | ❌                    | keys unique          |
| Fast `in` check | ❌ (scans)            | ❌ (scans)                | ✅                    | ✅ (on keys)         |
| Use for         | a sequence you change | a fixed record, constants | uniqueness, set maths | lookup by key        |

> [!NOTE]
> `{}` is an empty **dict**. An empty set is `set()`.

[↑ Back to Contents](#contents)

---

## 2. Lists

Ordered, mutable collections.

```python
nums = [10, 20, 30]
nums[0]             # 10
nums[1] = 999       # change an item
nums[-1]            # 30, the last item
nums[1:]            # slicing works as with strings; returns a new list

for n in nums:
    print(n)
```

**Methods**

```python
items = ["a", "b"]
items.append("c")           # add one at the end
items.extend(["d", "e"])    # add many
items.insert(0, "z")        # insert at an index

items.pop()                 # remove and return the last
items.pop(0)                # remove and return the item at index 0
items.remove("b")           # remove the first matching value

items.sort()                # sort in place (see §7)
items.reverse()             # reverse in place

copy_items = items.copy()   # shallow copy
items.clear()               # empty the list

values = [1, 2, 2, 3]
values.count(2)             # 2
values.index(3)             # 3, the index of the first 3
```

> [!WARNING]
> `b = a` does **not** copy a list; both names point to the same list. Use `a.copy()` or `a[:]`. A copy is _shallow_: nested lists are still shared.

[↑ Back to Contents](#contents)

---

## 3. Split and Join

```python
"a,b,c".split(",")              # ['a', 'b', 'c']
" ".join(["one", "two", "three"])   # 'one two three'

"  a   b\n c  ".split()         # ['a', 'b', 'c']: no argument splits on any whitespace
```

`join` is a **string** method that takes the list, so `", ".join(words)`, not `words.join(", ")`. Items must already be strings.

[↑ Back to Contents](#contents)

---

## 4. Tuples

Ordered and **immutable**. Use them for fixed groups of values.

```python
point = (10, 20)
point[0]                    # 10
# point[0] = 5              # TypeError

x, y = point                # unpacking
first, *rest = (1, 2, 3, 4) # first=1, rest=[2, 3, 4]
single = (5,)               # the comma makes a tuple, not the parentheses
```

Returning several values is returning a tuple:

```python
def min_max(values: list[int]) -> tuple[int, int]:
    return min(values), max(values)


low, high = min_max([3, 1, 9])
```

> [!TIP]
> Prefer a tuple for constant sequences, such as `ALLOWED_ROLES = ("admin", "editor")`. Immutable data cannot be changed by accident, and `ruff` flags mutable class attributes (`RUF012`).

[↑ Back to Contents](#contents)

---

## 5. Sets

Unordered collections of **unique** items.

```python
s = {1, 2, 2, 3}            # {1, 2, 3}
unique_names = set(["a", "b", "a"])     # dedupe a list

s.add(4)
s.update([5, 6])
s.remove(2)                 # KeyError if missing
s.discard(99)               # safe if missing
```

**Set operations**

```python
a = {1, 2, 3}
b = {3, 4, 5}

a | b       # {1, 2, 3, 4, 5}  union
a & b       # {3}              intersection
a - b       # {1, 2}           difference
a ^ b       # {1, 2, 4, 5}     in one but not both
a <= b      # subset test
```

[↑ Back to Contents](#contents)

---

## 6. Dictionaries

Map **keys → values**. Keys must be hashable (strings, numbers, tuples), and are unique.

```python
user = {
    "name": "Chris",
    "age": 25,
    "active": True,
}
```

### 6.a Access and update

```python
user["name"]                    # 'Chris' (KeyError if missing)
user.get("email")               # None
user.get("email", "N/A")        # 'N/A'

user["age"] = 26                # update
user["email"] = "c@example.com" # add
"age" in user                   # True: tests keys
```

**Merge**

```python
user.update({"active": False, "age": 27})       # in place

defaults = {"active": False, "theme": "dark"}
overrides = {"active": True}
merged = defaults | overrides                   # new dict; the right side wins
```

### 6.b Methods

```python
d = {"a": 1, "b": 2}

d.keys()                # dict_keys(['a', 'b'])
d.values()              # dict_values([1, 2])
d.items()               # dict_items([('a', 1), ('b', 2)])

d.pop("a")              # remove and return 1
d.pop("missing", 0)     # default if missing, no error
del d["b"]              # remove; KeyError if missing
d.clear()
```

### 6.c Grouping with `setdefault`

```python
groups: dict[str, list[int]] = {}

for n in [1, 2, 3, 4, 5]:
    key = "even" if n % 2 == 0 else "odd"
    groups.setdefault(key, []).append(n)

# {'odd': [1, 3, 5], 'even': [2, 4]}
```

`setdefault` returns the existing value, or inserts the default and returns that. For heavy grouping, `collections.defaultdict(list)` does the same without the call.

### 6.d Iterating

```python
for key in user:                    # keys by default
    print(key)

for key, value in user.items():     # key and value together
    print(key, value)
```

[↑ Back to Contents](#contents)

---

## 7. Sorting

|                       | `list.sort()`     | `sorted(iterable)` |
| --------------------- | ----------------- | ------------------ |
| Changes the original? | **yes**, in place | no                 |
| Returns               | `None`            | a **new list**     |
| Works on              | lists only        | any iterable       |

```python
nums = [3, 1, 2]
nums.sort()                         # nums is now [1, 2, 3]

original = [3, 1, 2]
result = sorted(original)           # original is unchanged
sorted(original, reverse=True)      # [3, 2, 1]
```

**Custom order with `key=`**: a function that turns each item into the value to sort by.

```python
names = ["chris", "Ada", "bob"]
sorted(names, key=str.lower)        # ['Ada', 'bob', 'chris']

users = [{"name": "Ada", "age": 12}, {"name": "Chris", "age": 25}]
sorted(users, key=lambda u: u["age"])           # lambdas: Chapter 05 §7
```

`operator.itemgetter("age")` is an alternative to the lambda. Sorting is **stable**: items with equal keys keep their original order, so you can sort by several keys in turn.

[↑ Back to Contents](#contents)

---

## 8. Comprehensions

A comprehension builds a collection in one expression.

```python
squares = [n * n for n in range(1, 6)]      # [1, 4, 9, 16, 25]
```

The equivalent loop:

```python
squares = []
for n in range(1, 6):
    squares.append(n * n)
```

**Conditions and nesting**

```python
evens = [n for n in range(10) if n % 2 == 0]
pairs = [(a, b) for a in [1, 2] for b in ["x", "y"]]    # [(1,'x'), (1,'y'), (2,'x'), (2,'y')]
```

**Dict and set comprehensions**

```python
names = ["Ada", "Linus", "Grace"]
lengths = {name: len(name) for name in names}           # {'Ada': 3, 'Linus': 5, 'Grace': 5}

prices = {"apple": 10, "banana": 5}
upper = {k.upper(): v for k, v in prices.items()}

initials = {name[0] for name in names}                  # a set
```

**Generator expressions** use parentheses and produce items lazily, one at a time, with no list built in memory:

```python
total = sum(n * n for n in range(1_000_000))
```

> [!TIP]
> If you need more than one `if`, nested loops or several statements, write a normal `for` loop. Readability wins.

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can pick the right collection for a job
- [ ] I know `b = a` does not copy a list
- [ ] I can `split` a string and `join` a list
- [ ] I can unpack a tuple, including `first, *rest`
- [ ] I can use set operations to compare two groups
- [ ] I can read a dict safely with `.get()` and iterate with `.items()`
- [ ] I know `sort()` vs `sorted()` and can sort with `key=`
- [ ] I can write list, dict and generator comprehensions, and know when not to

**Next →** [Chapter 05: Functions](05-functions.md)

🏠 [Home](README.md) · ◀ [Control Flow and Errors](03-control-flow-and-errors.md) · [Functions](05-functions.md) ▶
