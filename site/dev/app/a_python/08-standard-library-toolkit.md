<!-- ramani: site/dev/app/a_python/08-standard-library-toolkit.md -->
🏠 [Home](README.md) · ◀ [Files, Paths and Data](07-files-paths-and-data.md) · [Command-Line Tools](09-command-line-tools.md) ▶

# 🧰 Python: Standard Library Toolkit

> [!NOTE]
> **Chapter 08 · 🌿 Intermediate.** Three batteries you will reach for constantly: dates and times, randomness, and measuring speed.

**🎯 What you'll learn**

- `datetime`, `timedelta`, ISO 8601, time zones, and naive vs aware values
- `random` for simulations and `secrets` for security
- Timing code with `timeit` and `perf_counter`, and finding hot spots with `cProfile`

## Contents

- [1. Dates and Times](#1-dates-and-times)
  - [1.a The types](#1a-the-types)
  - [1.b Creating values](#1b-creating-values)
  - [1.c `timedelta`: durations](#1c-timedelta-durations)
  - [1.d Naive vs aware](#1d-naive-vs-aware)
  - [1.e Time zones with `zoneinfo`](#1e-time-zones-with-zoneinfo)
  - [1.f ISO 8601](#1f-iso-8601)
  - [1.g `strftime` and `strptime`](#1g-strftime-and-strptime)
  - [1.h Unix timestamps](#1h-unix-timestamps)
- [2. Randomness](#2-randomness)
  - [2.a `random`](#2a-random)
  - [2.b `secrets`](#2b-secrets)
- [3. Timing and Performance](#3-timing-and-performance)
- [4. Checkpoint ✅](#4-checkpoint-)

---

## 1. Dates and Times

### 1.a The types

| You have…       | Use                 |
| --------------- | ------------------- |
| A point in time | `datetime`          |
| A calendar date | `date`              |
| A clock time    | `time`              |
| A duration      | `timedelta`         |
| A time zone     | `zoneinfo.ZoneInfo` |

**Rules of thumb**

- Store and exchange times in **UTC**.
- Use **timezone-aware** datetimes for real-world moments.
- Use **ISO 8601 strings** for APIs, config and logs.

### 1.b Creating values

```python
from datetime import UTC, date, datetime, time

date.today()                            # today's date
datetime.now(UTC)                       # now, as an aware UTC datetime
time(hour=9, minute=30)

birthday = date(2000, 1, 1)
meeting = datetime(2026, 6, 5, 14, 0, tzinfo=UTC)
```

> [!WARNING]
> `datetime.utcnow()` and `utcfromtimestamp()` are deprecated: they return _naive_ values. Use `datetime.now(UTC)`.

### 1.c `timedelta`: durations

```python
from datetime import datetime, timedelta, UTC

now = datetime.now(UTC)
in_one_hour = now + timedelta(hours=1)
three_days_ago = now - timedelta(days=3)

end = now + timedelta(days=2, hours=5)
gap = end - now                          # a timedelta
gap.total_seconds()                      # 190800.0
end >= now                               # datetimes compare directly
```

### 1.d Naive vs aware

- **Naive**: `tzinfo` is `None`; the time zone is unknown
- **Aware**: has a `tzinfo`; unambiguous

```python
naive = datetime.now()
aware = datetime.now(UTC)
naive.tzinfo        # None
aware.tzinfo        # datetime.timezone.utc
```

Mixing them in a comparison or subtraction raises `TypeError`. For real-world times, use aware values and convert to UTC.

### 1.e Time zones with `zoneinfo`

```python
from zoneinfo import ZoneInfo

nairobi = ZoneInfo("Africa/Nairobi")
now_ke = datetime.now(nairobi)
now_utc = now_ke.astimezone(UTC)

meeting = datetime(2026, 6, 5, 14, 0, tzinfo=nairobi)       # a specific local time
```

> [!TIP]
> On Windows there is no system time-zone database. Add one with `uv add tzdata`.

### 1.f ISO 8601

The standard text format:

| Example                     | Meaning                  |
| --------------------------- | ------------------------ |
| `2026-06-05`                | date                     |
| `2026-06-05T14:30:00`       | datetime (naive)         |
| `2026-06-05T14:30:00+00:00` | datetime with UTC offset |

```python
text = datetime.now(UTC).isoformat()          # '2026-06-05T14:30:00.123456+00:00'
parsed = datetime.fromisoformat(text)         # also parses a trailing 'Z'
date.fromisoformat("2026-06-05")

datetime.now(UTC).isoformat().replace("+00:00", "Z")       # emit the 'Z' form
```

### 1.g `strftime` and `strptime`

`strftime` formats a datetime **to** a string; `strptime` parses a string **into** a datetime.

```python
dt = datetime(2026, 6, 5, 14, 30)

dt.strftime("%Y-%m-%d %H:%M")                               # '2026-06-05 14:30'
datetime.strptime("2026-06-05 14:30", "%Y-%m-%d %H:%M")     # naive datetime
```

| Code | Meaning          | Code | Meaning              |
| ---- | ---------------- | ---- | -------------------- |
| `%Y` | year (4 digits)  | `%H` | hour (00–23)         |
| `%m` | month (01–12)    | `%M` | minute (00–59)       |
| `%d` | day (01–31)      | `%S` | second (00–59)       |
| `%B` | month name       | `%A` | weekday name         |
| `%b` | short month name | `%z` | UTC offset (`+0300`) |

### 1.h Unix timestamps

Seconds since 1970-01-01T00:00:00Z.

```python
ts = datetime.now(UTC).timestamp()
datetime.fromtimestamp(ts, tz=UTC)          # back to an aware datetime
```

[↑ Back to Contents](#contents)

---

## 2. Randomness

### 2.a `random`

For simulations, games and sampling. It is **not** secure.

```python
import random

random.random()                 # float in [0.0, 1.0)
random.randint(1, 6)            # integer, both ends inclusive
random.uniform(1, 2)            # float between 1 and 2

items = ["a", "b", "c"]
random.choice(items)            # one item
random.sample(items, k=2)       # 2 unique items
random.choices(items, k=5)      # 5 items, with replacement

cards = [1, 2, 3, 4, 5]
random.shuffle(cards)           # shuffles IN PLACE
```

**Seeding** makes the sequence repeatable, which is useful in tests:

```python
random.seed(123)
random.randint(1, 10)           # same value every run
```

### 2.b `secrets`

For passwords, tokens, reset links and anything an attacker must not guess, use `secrets`.

```python
import secrets

secrets.token_hex(16)           # 32 hex characters
secrets.token_urlsafe(32)       # URL-safe random string
secrets.choice("abcdefgh")      # secure choice
secrets.compare_digest(a, b)    # constant-time comparison of secrets
```

|              | `random`                | `secrets`               |
| ------------ | ----------------------- | ----------------------- |
| Predictable? | yes, if seeded or known | no                      |
| Use for      | games, sampling, tests  | tokens, passwords, keys |

[↑ Back to Contents](#contents)

---

## 3. Timing and Performance

`timeit` runs code many times for a stable measurement.

```python
import timeit

seconds = timeit.timeit("sum(range(1000))", number=10_000)


def work() -> None:
    sum(range(1000))


seconds = timeit.timeit(work, number=10_000)        # time a callable
```

```bash
uv run python -m timeit "sum(range(1000))"
uv run python -m timeit -n 10000 "sum(range(1000))"
```

For a quick "how long did this take?" use `perf_counter`, a monotonic high-resolution clock:

```python
import time

start = time.perf_counter()
# ... do work ...
print(f"Took {time.perf_counter() - start:.6f} seconds")
```

To find **where** time goes, profile:

```bash
uv run python -m cProfile -s cumtime script.py
```

**Practical tips**

- Measure first; optimise the code that runs most often.
- A better algorithm beats a micro-optimisation.
- Use built-ins (`sum`, `sorted`, `str.join`) and membership tests on sets and dicts.

[↑ Back to Contents](#contents)

---

## 4. Checkpoint ✅

- [ ] I can pick between `datetime`, `date`, `time` and `timedelta`
- [ ] I know naive vs aware, and use `datetime.now(UTC)`
- [ ] I can convert between time zones with `zoneinfo`
- [ ] I can format and parse dates, including ISO 8601
- [ ] I know when to use `random` and when to use `secrets`
- [ ] I can time code with `timeit` and `perf_counter`

**Next →** [Chapter 09: Command-Line Tools](09-command-line-tools.md)

🏠 [Home](README.md) · ◀ [Files, Paths and Data](07-files-paths-and-data.md) · [Command-Line Tools](09-command-line-tools.md) ▶
