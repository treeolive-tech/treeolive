<!-- ramani: site/dev/app/a_python/10-concurrency.md -->
🏠 [Home](README.md) · ◀ [Command-Line Tools](09-command-line-tools.md) · [uv and Tooling](11-uv-and-tooling.md) ▶

# ⚡ Python: Concurrency

> [!NOTE]
> **Chapter 10 · 🌳 Advanced.** Do several things at once: threads, processes, the modern `concurrent.futures` API, free-threaded Python, and shutting down cleanly.

**🎯 What you'll learn**

- Threads vs processes, the GIL, and which to pick
- Free-threaded Python (no GIL) and why locks now matter
- `threading`, `multiprocessing` and `concurrent.futures`
- Getting results and exceptions back out of workers
- Handling Ctrl+C and graceful shutdown

## Contents

- [1. The Fundamentals](#1-the-fundamentals)
  - [1.a Threads vs processes](#1a-threads-vs-processes)
  - [1.b The GIL](#1b-the-gil)
  - [1.c What to use when](#1c-what-to-use-when)
- [2. Free-Threaded Python](#2-free-threaded-python)
- [3. Threading](#3-threading)
  - [3.a Basic pattern](#3a-basic-pattern)
  - [3.b Returning values](#3b-returning-values)
  - [3.c Many threads](#3c-many-threads)
  - [3.d Locks and race conditions](#3d-locks-and-race-conditions)
- [4. Multiprocessing](#4-multiprocessing)
  - [4.a Basic pattern](#4a-basic-pattern)
  - [4.b Memory isolation](#4b-memory-isolation)
  - [4.c Returning values](#4c-returning-values)
  - [4.d Process methods](#4d-process-methods)
- [5. `concurrent.futures`](#5-concurrentfutures)
- [6. Exceptions in Concurrent Code](#6-exceptions-in-concurrent-code)
- [7. Ctrl+C and Graceful Shutdown](#7-ctrlc-and-graceful-shutdown)
- [8. Quick Reference](#8-quick-reference)
- [9. Checkpoint ✅](#9-checkpoint-)

---

## 1. The Fundamentals

Normal Python runs one instruction at a time. Two tools run work concurrently:

- **Threading**: several tasks inside one process, sharing memory
- **Multiprocessing**: several independent Python processes, each with its own memory

(A third, `asyncio`, runs many I/O tasks in a single thread and is outside these notes.)

### 1.a Threads vs processes

```
One process                               Many processes
├── Thread 1 ─┐                           ├── Process 1 (own memory)  ✗ can't see 2
├── Thread 2 ─┼─→ share the same memory   └── Process 2 (own memory)  ✗ can't see 1
└── Thread 3 ─┘
```

### 1.b The GIL

The **Global Interpreter Lock** lets only one thread run Python bytecode at a time (in the default build).

- **Threads (default build):** can't use several CPU cores for CPU-heavy work; fine for I/O waits
- **Processes:** no shared GIL, so true parallelism
- **Free-threaded build:** the GIL is removed ([§2](#2-free-threaded-python))

| Feature          | Threads (default)  | Threads (free-threaded)       | Processes                    |
| ---------------- | ------------------ | ----------------------------- | ---------------------------- |
| Memory           | shared             | shared                        | isolated                     |
| Sharing data     | easy               | easy, but must be thread-safe | needs `Queue` / `Manager`    |
| True parallelism | ❌                 | ✅                            | ✅                           |
| Best for         | I/O-bound          | I/O- **and** CPU-bound        | CPU-bound                    |
| Overhead         | light              | light                         | heavier (start-up, pickling) |
| Exceptions       | stay in the thread | stay in the thread            | stay in the process          |

### 1.c What to use when

| Work                                                   | Choose                                                      |
| ------------------------------------------------------ | ----------------------------------------------------------- |
| Waiting on I/O: API calls, scraping, files, databases  | threads (`ThreadPoolExecutor`)                              |
| Crunching numbers: maths, images, compression, parsing | processes (`ProcessPoolExecutor`), or free-threaded threads |
| Both                                                   | processes for CPU, threads for I/O inside them              |

[↑ Back to Contents](#contents)

---

## 2. Free-Threaded Python

CPython has an optional build with the GIL disabled (PEP 703). It is **officially supported since 3.14** (PEP 779) but is not the default build.

**Get it with `uv`**: the `t` suffix selects the free-threaded build.

```bash
uv python install 3.14t
uv run --python 3.14t script.py       # run one script on it
uv python pin 3.14t                   # or pin the project to it
```

**Check, and control, the GIL**

```python
import sys
import sysconfig

sysconfig.get_config_var("Py_GIL_DISABLED")   # 1 → this is a free-threaded build
sys._is_gil_enabled()                         # False → the GIL is actually off right now
```

```bash
PYTHON_GIL=1 uv run --python 3.14t script.py     # force the GIL back on (e.g. a dependency isn't ready)
uv run --python 3.14t python -X gil=1 script.py  # same, via a flag
```

**CPU-bound work with threads** (a win only on the free-threaded build):

```python
from threading import Thread
from time import perf_counter


def cpu_task(n: int, results: dict[int, int]) -> None:
    results[n] = sum(i * i for i in range(n * 1_000_000))


results: dict[int, int] = {}
threads = [Thread(target=cpu_task, args=(n, results)) for n in range(1, 5)]

start = perf_counter()
for t in threads:
    t.start()
for t in threads:
    t.join()
print(f"Threaded: {perf_counter() - start:.2f}s")     # ≈ sequential time on default Python; much faster free-threaded
```

> [!IMPORTANT]
> **Thread safety becomes your job.** The GIL used to hide many races by accident. Without it, `counter += 1` from several threads **loses updates**. Protect shared mutable state with a `Lock` ([§3.d](#3d-locks-and-race-conditions)). Code that is correct with locks runs correctly on **both** builds.

Built-in `list` and `dict` are internally locked for single operations like `append`, but compound steps (check, then write) are still not atomic.

| Build              | Single-thread overhead | CPU-bound threads | Status            |
| ------------------ | ---------------------- | ----------------- | ----------------- |
| Default (GIL on)   | baseline               | no parallelism    | default           |
| Free-threaded 3.13 | ~40% slower            | true parallelism  | experimental      |
| Free-threaded 3.14 | ~5–10% slower          | true parallelism  | supported, opt-in |

**Caveats**

- A single third-party C extension that isn't free-threading-ready **silently re-enables the GIL**. Check `sys._is_gil_enabled()` at runtime.
- Multiprocessing still has a place: crash isolation, and ecosystems not yet ready.

[↑ Back to Contents](#contents)

---

## 3. Threading

### 3.a Basic pattern

```python
from threading import Thread
from time import sleep


def long_square(num: int) -> None:
    sleep(1)
    print(num**2)


t1 = Thread(target=long_square, args=(1,))
t2 = Thread(target=long_square, args=(2,))

t1.start()          # both run concurrently
t2.start()
t1.join()           # wait for each to finish
t2.join()           # total ≈ 1 second, not 2
```

| Member               | Purpose                              |
| -------------------- | ------------------------------------ |
| `start()`            | begin running in the background      |
| `join(timeout=None)` | wait until finished (or the timeout) |
| `is_alive()`         | still running?                       |
| `name`               | get or set the name (great for logs) |
| `daemon=True`        | killed automatically at program exit |

### 3.b Returning values

`Thread` has no return value. Pass a **shared container** for the thread to write into (threads share memory):

```python
def long_square(num: int, results: dict[int, int]) -> None:
    sleep(1)
    results[num] = num**2


results: dict[int, int] = {}
t = Thread(target=long_square, args=(3, results))
t.start()
t.join()
print(results)      # {3: 9}
```

For anything beyond this, use [`ThreadPoolExecutor`](#5-concurrentfutures): `future.result()` returns the value directly.

### 3.c Many threads

Use a list, and **start everything first, then join everything**:

```python
results: dict[int, int] = {}
threads = [Thread(target=long_square, args=(n, results), name=f"worker-{n}") for n in range(100)]

for t in threads:
    t.start()
for t in threads:
    t.join()

print(len(results))      # 100 results in ≈ 1 second instead of 100
```

### 3.d Locks and race conditions

```python
from threading import Lock, Thread

counter = 0
lock = Lock()


def increment() -> None:
    global counter
    for _ in range(100_000):
        with lock:              # one thread at a time inside this block
            counter += 1


threads = [Thread(target=increment) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(counter)                  # 1,000,000: always correct. Without the lock it can be less.
```

**Threading best practices**

1. Always `join()` your threads (or make them `daemon`).
2. Start all, then join all.
3. Guard shared mutable state with a `Lock`.
4. Name your threads.
5. Prefer `ThreadPoolExecutor` over hand-managed threads.

[↑ Back to Contents](#contents)

---

## 4. Multiprocessing

> [!NOTE]
> `multiprocessing` pickles the function and its arguments to send them to the child. Functions must be **defined at module level**; lambdas and nested functions can't be pickled. The third-party `multiprocess` package (`uv add multiprocess`) has the same API using a more capable pickler, useful in notebooks.

### 4.a Basic pattern

```python
from multiprocessing import Process
from time import sleep


def long_square(num: int) -> None:
    sleep(1)
    print(f"{num} squared is {num**2}")


if __name__ == "__main__":           # REQUIRED
    p = Process(target=long_square, args=(1,))
    p.start()
    p.join()
```

The `if __name__ == "__main__":` guard stops each child from re-importing and re-running the script, which would spawn processes without end. Windows and macOS always needed it; since **Python 3.14 Linux does too**, because its default start method changed from `fork` to `forkserver`.

### 4.b Memory isolation

A child gets a **copy** of its arguments. Changes stay in the child:

```python
results: dict[int, int] = {}

def long_square(num: int, results: dict[int, int]) -> None:
    results[num] = num**2

if __name__ == "__main__":
    p = Process(target=long_square, args=(1, results))
    p.start()
    p.join()
    print(results)      # {}  ← unchanged
```

### 4.c Returning values

| Option                    | How                                            | Use when                           |
| ------------------------- | ---------------------------------------------- | ---------------------------------- |
| **`ProcessPoolExecutor`** | `future.result()` ([§5](#5-concurrentfutures)) | almost always: simplest            |
| **`Queue`**               | children `put()`, parent `get()`               | streaming results                  |
| **`Manager`**             | `manager.dict()` / `list()` shared proxies     | complex shared state               |
| Print or write files      | each child outputs on its own                  | quick scripts (output interleaves) |

**Queue.** Read the results **before** joining: a child blocked on a full queue never exits.

```python
from multiprocessing import Process, Queue


def long_square(num: int, queue: Queue) -> None:
    queue.put((num, num**2))


if __name__ == "__main__":
    queue: Queue = Queue()
    processes = [Process(target=long_square, args=(n, queue)) for n in range(10)]
    for p in processes:
        p.start()

    results = dict(queue.get() for _ in processes)     # exactly one result per process
    for p in processes:
        p.join()
    print(results)
```

**Manager**

```python
from multiprocessing import Manager, Process


def long_square(num: int, results) -> None:
    results[num] = num**2           # results is a managed proxy dict


if __name__ == "__main__":
    with Manager() as manager:
        results = manager.dict()
        processes = [Process(target=long_square, args=(n, results)) for n in range(10)]
        for p in processes:
            p.start()
        for p in processes:
            p.join()
        print(dict(results))        # copy to a normal dict
```

### 4.d Process methods

```python
p = Process(target=worker, args=(5,))
p.start()
p.join(timeout=5)        # wait up to 5 s
p.is_alive()
p.pid, p.name, p.exitcode      # exitcode is None while running
p.terminate()            # SIGTERM
p.kill()                 # SIGKILL
```

Always `join` or `terminate` processes so none are left behind. Processes pay off only for **CPU-heavy** work; for I/O they cost more than they save.

[↑ Back to Contents](#contents)

---

## 5. `concurrent.futures`

The recommended starting point. One interface over threads and processes, with a **pool** that limits workers, returns values, and re-raises exceptions in your code.

| Executor                  | Runs tasks in           | For                                                      |
| ------------------------- | ----------------------- | -------------------------------------------------------- |
| `ThreadPoolExecutor`      | threads                 | I/O-bound                                                |
| `ProcessPoolExecutor`     | processes               | CPU-bound                                                |
| `InterpreterPoolExecutor` | sub-interpreters (3.14) | CPU-bound without process overhead; each has its own GIL |

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
from time import sleep


def risky(x: int) -> int:
    sleep(0.1)
    if x < 0:
        raise ValueError(f"negative value: {x}")
    return x**2


with ThreadPoolExecutor(max_workers=4) as executor:
    futures = {executor.submit(risky, x): x for x in (-1, 2, -3, 4, 5)}

    for future in as_completed(futures):             # in completion order
        x = futures[future]
        try:
            print(f"✓ {x} -> {future.result()}")      # re-raises the task's exception
        except ValueError as e:
            print(f"✗ {x} -> {e}")
```

**`map`** for the simple "apply to each item, in order" case:

```python
with ThreadPoolExecutor(max_workers=8) as executor:
    squares = list(executor.map(risky, [1, 2, 3, 4]))
```

**CPU-bound work**: swap the executor, and keep the `__main__` guard:

```python
from concurrent.futures import ProcessPoolExecutor


def heavy(x: int) -> int:
    return sum(i * i for i in range(x))


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as executor:
        for result in executor.map(heavy, [10**6, 2 * 10**6, 3 * 10**6]):
            print(result)
```

**Hybrid**: processes for the CPU stage, with a thread pool inside each for I/O:

```python
def fetch_batch(urls: list[str]) -> list[str]:
    with ThreadPoolExecutor(max_workers=10) as executor:      # I/O in threads
        return list(executor.map(download, urls))


def process_batch(urls: list[str]) -> int:
    pages = fetch_batch(urls)
    return sum(len(p) for p in pages)                          # CPU work in the process


if __name__ == "__main__":
    batches = [urls[i : i + 25] for i in range(0, len(urls), 25)]
    with ProcessPoolExecutor(max_workers=4) as executor:
        print(sum(executor.map(process_batch, batches)))
```

[↑ Back to Contents](#contents)

---

## 6. Exceptions in Concurrent Code

An exception inside a thread or process does **not** propagate to the main program:

```python
def failing() -> None:
    raise ValueError("Something went wrong!")


t = Thread(target=failing)
t.start()
t.join()
print("main carries on")       # the error was printed, but main never saw it
```

**Solution 1: `concurrent.futures`** (recommended). `future.result()` re-raises it ([§5](#5-concurrentfutures)).

**Solution 2: catch inside the worker** and store the failure:

```python
def safe_worker(func, arg, results: dict, errors: dict) -> None:
    try:
        results[arg] = func(arg)
    except Exception as e:
        errors[arg] = e
```

| Exception                           | Meaning                         |
| ----------------------------------- | ------------------------------- |
| `concurrent.futures.CancelledError` | the future was cancelled        |
| `concurrent.futures.TimeoutError`   | `result(timeout=…)` ran out     |
| `multiprocessing.ProcessError`      | base for process errors         |
| `RuntimeError`                      | an operation in the wrong state |

[↑ Back to Contents](#contents)

---

## 7. Ctrl+C and Graceful Shutdown

On Ctrl+C the **main thread** gets `KeyboardInterrupt`; worker **threads keep running**; each **process** receives SIGINT itself.

**Threads: stop with an `Event`**

```python
from threading import Event, Thread
from time import sleep

stop = Event()


def worker(worker_id: int) -> None:
    while not stop.is_set():
        print(f"worker {worker_id} working")
        sleep(1)
    print(f"worker {worker_id} stopped")


threads = [Thread(target=worker, args=(i,)) for i in range(3)]
for t in threads:
    t.start()

try:
    while True:
        sleep(0.1)
except KeyboardInterrupt:
    stop.set()                  # tell every worker to finish its loop
    for t in threads:
        t.join()
```

**Daemon threads** die instantly with the program: fine for background chatter, wrong for work that must finish.

```python
Thread(target=worker, args=(0,), daemon=True).start()
```

**Processes: terminate, wait, then kill**

```python
try:
    for p in processes:
        p.join()
except KeyboardInterrupt:
    for p in processes:
        p.terminate()               # SIGTERM
    for p in processes:
        p.join(timeout=5)
        if p.is_alive():
            p.kill()                # SIGKILL
```

**Handle SIGINT and SIGTERM together** (SIGTERM is what `docker stop` and `kill` send):

```python
import signal
from threading import Event

stop = Event()


def handle_signal(signum, frame) -> None:
    stop.set()


signal.signal(signal.SIGINT, handle_signal)
signal.signal(signal.SIGTERM, handle_signal)

while not stop.is_set():
    ...                              # do a unit of work
```

| Scenario              | Approach                                   |
| --------------------- | ------------------------------------------ |
| Threads               | `Event()` for shutdown                     |
| Throwaway threads     | `daemon=True`                              |
| Processes             | `terminate()` → `join(timeout)` → `kill()` |
| Long-running services | handle SIGINT **and** SIGTERM              |

[↑ Back to Contents](#contents)

---

## 8. Quick Reference

**Library choice**

| Task                        | Build               | Use                             |
| --------------------------- | ------------------- | ------------------------------- |
| Simple I/O tasks            | default             | `threading.Thread`              |
| I/O with results and errors | default             | `ThreadPoolExecutor`            |
| Simple CPU tasks            | default             | `multiprocessing.Process`       |
| CPU with results and errors | default             | `ProcessPoolExecutor`           |
| CPU-bound, simpler code     | free-threaded 3.14t | `Thread` / `ThreadPoolExecutor` |

**Common mistakes**

| Mistake                                       | Why it's wrong                             | Do this instead                              |
| --------------------------------------------- | ------------------------------------------ | -------------------------------------------- |
| Processes for API calls                       | overhead, and the GIL isn't the bottleneck | threads or `asyncio`                         |
| Threads for heavy maths (default build)       | the GIL serialises them                    | processes, or the free-threaded build        |
| Assuming "free-threaded" means no GIL always  | one old C extension re-enables it          | check `sys._is_gil_enabled()`                |
| No locks on shared state                      | lost updates, especially without the GIL   | `Lock` around read-modify-write              |
| Not joining                                   | early exit, zombie processes               | `join()` or use a pool                       |
| Expecting shared variables across processes   | children get copies                        | `Queue`, `Manager`, or `future.result()`     |
| No `__main__` guard                           | endless process spawning                   | always guard multiprocessing code            |
| Joining a process before draining its `Queue` | deadlock                                   | `get()` the results first                    |
| Ignoring exceptions                           | silent failures                            | `concurrent.futures`, or catch in the worker |
| Unbounded workers                             | resource exhaustion                        | pools with `max_workers`                     |

> [!TIP]
> Start with `concurrent.futures`. Reach for raw `Thread` / `Process` only when you need manual control.

[↑ Back to Contents](#contents)

---

## 9. Checkpoint ✅

- [ ] I can explain the GIL and why it matters for threads
- [ ] I know when to pick threads, processes or free-threaded threads
- [ ] I can install and verify free-threaded Python with `uv python install 3.14t`
- [ ] I protect shared state with a `Lock`
- [ ] I always guard multiprocessing code with `if __name__ == "__main__":`
- [ ] I can get results and exceptions back with `concurrent.futures`
- [ ] I can shut workers down cleanly on Ctrl+C or SIGTERM

**Next →** [Chapter 11: uv and Tooling](11-uv-and-tooling.md)

🏠 [Home](README.md) · ◀ [Command-Line Tools](09-command-line-tools.md) · [uv and Tooling](11-uv-and-tooling.md) ▶
