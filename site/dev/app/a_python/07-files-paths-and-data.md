<!-- ramani: site/dev/app/a_python/07-files-paths-and-data.md -->
🏠 [Home](README.md) · ◀ [Classes and Modules](06-classes-and-modules.md) · [Standard Library Toolkit](08-standard-library-toolkit.md) ▶

# 📁 Python: Files, Paths and Data

> [!NOTE]
> **Chapter 07 · 🌿 Intermediate.** Read and write files, manage paths with `pathlib`, move and archive them, and store data as CSV, JSON and TOML.

**🎯 What you'll learn**

- Text vs binary, file modes, `with`, reading and writing, encodings
- `pathlib`: build, inspect, search, copy, move and delete paths
- `shutil` and `zipfile` for copying trees and archives
- CSV, JSON and TOML
- Safe patterns: streaming large files and atomic writes

## Contents

- [1. Text vs Binary](#1-text-vs-binary)
- [2. File Modes](#2-file-modes)
- [3. Opening Files with `with`](#3-opening-files-with-with)
- [4. Reading](#4-reading)
  - [4.a Ways to read](#4a-ways-to-read)
  - [4.b File position](#4b-file-position)
- [5. Writing](#5-writing)
- [6. Encodings](#6-encodings)
- [7. `pathlib`](#7-pathlib)
  - [7.a Why `pathlib`](#7a-why-pathlib)
  - [7.b Creating paths](#7b-creating-paths)
  - [7.c Path properties](#7c-path-properties)
  - [7.d Modifying paths](#7d-modifying-paths)
  - [7.e Absolute, relative, resolved](#7e-absolute-relative-resolved)
  - [7.f Checking and creating](#7f-checking-and-creating)
  - [7.g Metadata](#7g-metadata)
  - [7.h Reading and writing](#7h-reading-and-writing)
  - [7.i Listing and globbing](#7i-listing-and-globbing)
  - [7.j Copy, move, delete](#7j-copy-move-delete)
- [8. `shutil`](#8-shutil)
- [9. Zip Files](#9-zip-files)
- [10. CSV](#10-csv)
- [11. JSON](#11-json)
- [12. TOML](#12-toml)
- [13. Common Patterns](#13-common-patterns)
- [14. Checkpoint ✅](#14-checkpoint-)

---

## 1. Text vs Binary

|                  | Text files                                | Binary files                |
| ---------------- | ----------------------------------------- | --------------------------- |
| Contain          | characters, decoded with an **encoding**  | raw bytes                   |
| `read()` returns | `str`                                     | `bytes`                     |
| Line endings     | OS-dependent (`\n` or `\r\n`), translated | untouched                   |
| Examples         | `.txt` `.py` `.csv` `.json`               | `.jpg` `.pdf` `.zip` `.mp3` |

```python
with open("text.txt", encoding="utf-8") as f:       # text → str
    content = f.read()

with open("image.jpg", "rb") as f:                  # binary → bytes
    data = f.read()
```

[↑ Back to Contents](#contents)

---

## 2. File Modes

| Mode | Read | Write | Creates if missing   | Truncates | Position |
| ---- | ---- | ----- | -------------------- | --------- | -------- |
| `r`  | ✅   | ❌    | ❌ (error)           | ❌        | start    |
| `w`  | ❌   | ✅    | ✅                   | ✅        | start    |
| `a`  | ❌   | ✅    | ✅                   | ❌        | end      |
| `x`  | ❌   | ✅    | ✅ (error if exists) | ❌        | start    |
| `r+` | ✅   | ✅    | ❌                   | ❌        | start    |
| `w+` | ✅   | ✅    | ✅                   | ✅        | start    |
| `a+` | ✅   | ✅    | ✅                   | ❌        | end      |

Add `b` for binary: `rb`, `wb`, `ab`. The default is `r` (text).

> [!WARNING]
> `w` **erases** an existing file the moment you open it. Use `x` to refuse to overwrite:
>
> ```python
> try:
>     with open("new.txt", "x", encoding="utf-8") as f:
>         f.write("Only written if new\n")
> except FileExistsError:
>     print("File already exists")
> ```

[↑ Back to Contents](#contents)

---

## 3. Opening Files with `with`

Always use a context manager: the file is closed automatically, even if an exception occurs.

```python
with open("notes.txt", encoding="utf-8") as f:
    data = f.read()
# f is closed here
```

Several files at once:

```python
with (
    open("input.txt", encoding="utf-8") as infile,
    open("output.txt", "w", encoding="utf-8") as outfile,
):
    outfile.write(infile.read().upper())
```

[↑ Back to Contents](#contents)

---

## 4. Reading

### 4.a Ways to read

```python
with open("notes.txt", encoding="utf-8") as f:
    text = f.read()             # the whole file as one str

with open("notes.txt", encoding="utf-8") as f:
    chunk = f.read(100)         # at most 100 characters

with open("notes.txt", encoding="utf-8") as f:
    for line in f:              # ✅ one line at a time: constant memory, best for big files
        print(line.rstrip("\n"))

with open("notes.txt", encoding="utf-8") as f:
    lines = f.readlines()       # list of lines, each ending in \n

with open("notes.txt", encoding="utf-8") as f:
    first = f.readline()        # one line; '' at end of file
```

For small files, [`Path.read_text()`](#7h-reading-and-writing) is shorter.

### 4.b File position

```python
with open("notes.txt", encoding="utf-8") as f:
    f.read(10)
    f.tell()            # 10: current position
    f.seek(0)           # back to the start
```

(In text mode, `seek` offsets other than `0` are limited; open in `"rb"` for byte-precise seeking: `f.seek(-10, 2)` = 10 bytes before the end.)

[↑ Back to Contents](#contents)

---

## 5. Writing

`write()` and `writelines()` do **not** add newlines.

```python
with open("out.txt", "w", encoding="utf-8") as f:
    f.write("Line 1\n")
    f.write("Line 2\n")

lines = ["one", "two", "three"]
with open("out.txt", "w", encoding="utf-8") as f:
    f.writelines(line + "\n" for line in lines)
```

`print(..., file=f)` adds the newline and converts values to strings:

```python
with open("out.txt", "w", encoding="utf-8") as f:
    print("Hello", file=f)
    print("multiple", "values", file=f)
```

**Append** adds to the end and creates the file if needed:

```python
with open("log.txt", "a", encoding="utf-8") as f:
    f.write("new entry\n")
```

**Flushing.** Writes are buffered until the file closes. `f.flush()` forces them to disk now: useful for logs.

[↑ Back to Contents](#contents)

---

## 6. Encodings

Always pass `encoding="utf-8"` explicitly. UTF-8 is on its way to becoming the default everywhere (PEP 686, Python 3.15), but some platforms (notably Windows) still default to another encoding, and explicit code is portable.

```python
# ❌ platform-dependent
with open("data.txt") as f: ...

# ✅ explicit
with open("data.txt", encoding="utf-8") as f: ...
```

The `errors=` parameter decides what happens on undecodable bytes:

| `errors=`   | Behaviour                                                |
| ----------- | -------------------------------------------------------- |
| `"strict"`  | raise `UnicodeDecodeError` (default)                     |
| `"replace"` | substitute the replacement character `\ufffd`            |
| `"ignore"`  | silently drop bad bytes (hides data loss; use sparingly) |

Binary files need no encoding: `open("image.png", "rb")`.

[↑ Back to Contents](#contents)

---

## 7. `pathlib`

### 7.a Why `pathlib`

`pathlib` gives paths an object-oriented API: cleaner and safer than gluing strings together with `os.path`.

```python
import os
path = os.path.join("folder", "sub", "file.txt")     # os.path: clunky
name = os.path.basename(path)

from pathlib import Path
path = Path("folder") / "sub" / "file.txt"           # pathlib: clear
name = path.name
```

`Path` objects are **immutable**: every operation returns a new one.

### 7.b Creating paths

```python
from pathlib import Path

p = Path("folder/file.txt")
p = Path("folder") / "subfolder" / "file.txt"       # the / operator (preferred)

Path.cwd()                                          # current working directory
Path.home()                                         # home directory
Path.home() / "Downloads"

Path("~/.config/app.json").expanduser()             # expand ~
Path("~/proj/../docs/a.txt").expanduser().resolve() # also normalise .. and symlinks
```

### 7.c Path properties

```python
p = Path("/home/user/documents/report.txt")

p.name          # 'report.txt'
p.stem          # 'report'
p.suffix        # '.txt'
p.suffixes      # ['.txt']
p.parent        # PosixPath('/home/user/documents')
p.parts         # ('/', 'home', 'user', 'documents', 'report.txt')
```

Multiple extensions:

```python
p = Path("archive.tar.gz")
p.suffix        # '.gz'
p.suffixes      # ['.tar', '.gz']
p.stem          # 'archive.tar'
```

### 7.d Modifying paths

```python
p = Path("folder/document.txt")

p.with_name("report.txt")       # folder/report.txt
p.with_suffix(".md")            # folder/document.md
p.with_suffix("")               # folder/document
p.with_stem("article")          # folder/article.txt
```

### 7.e Absolute, relative, resolved

```python
p = Path("folder/file.txt")
p.resolve()             # absolute; resolves symlinks and ../
p.absolute()            # absolute; leaves symlinks alone
p.is_absolute()

base = Path("/home/user/projects")
full = base / "myapp" / "src" / "main.py"
full.relative_to(base)          # myapp/src/main.py
full.is_relative_to(base)       # True

list(Path("a/b/c/file.txt").parents)    # [a/b/c, a/b, a, .]
```

### 7.f Checking and creating

```python
p = Path("data/input.txt")
p.exists()          # anything there?
p.is_file()
p.is_dir()
p.is_symlink()

Path("output").mkdir()                                          # error if it exists
Path("a/b/c").mkdir(parents=True, exist_ok=True)                # like mkdir -p
Path("log.txt").touch(exist_ok=True)                            # create an empty file if missing
```

### 7.g Metadata

```python
from datetime import datetime

s = Path("document.txt").stat()
s.st_size                                   # bytes
datetime.fromtimestamp(s.st_mtime)          # last modified
Path("script.sh").chmod(0o755)              # permissions (Unix)
```

### 7.h Reading and writing

```python
p = Path("notes.txt")

p.write_text("Hello\n", encoding="utf-8")       # overwrites
text = p.read_text(encoding="utf-8")
lines = p.read_text(encoding="utf-8").splitlines()

p.write_bytes(b"\x89PNG\r\n\x1a\n")
data = p.read_bytes()

with p.open("a", encoding="utf-8") as f:        # append, or any other mode
    f.write("Appended\n")
```

Create parent folders before writing to a nested path:

```python
nested = Path("parent/child/file.txt")
nested.parent.mkdir(parents=True, exist_ok=True)
nested.write_text("content", encoding="utf-8")
```

### 7.i Listing and globbing

```python
for item in Path(".").iterdir():            # immediate contents
    print(item)

files = [f for f in Path(".").iterdir() if f.is_file()]
newest = sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)
```

`glob()` matches in one folder; `rglob()` recurses.

```python
root = Path(".")
root.glob("*.md")               # current folder only
root.rglob("*.py")              # every subfolder too
root.glob("test_*.py")
root.glob("[0-9]*.txt")         # starts with a digit
root.rglob("src/*.py")          # .py files inside any src/ folder

[f for f in root.rglob("*") if f.is_file()]     # files only (rglob("*") includes dirs)
```

Walk a whole tree with `Path.walk()`:

```python
for folder, subfolders, filenames in Path(".").walk():
    for name in filenames:
        print(folder / name)
```

`p.match("*.py")` tests a path against a pattern.

### 7.j Copy, move, delete

Python 3.14 added native copy and move to `Path`:

```python
src, dst = Path("source.txt"), Path("destination.txt")

src.copy(dst)                           # copy a file (or a whole directory tree)
src.copy_into(Path("backup"))           # copy into a directory, keeping the name
src.move(dst)                           # move or rename
src.move_into(Path("archive"))
src.copy(dst, preserve_metadata=True)   # keep timestamps and permissions

src.rename(dst)                         # rename; fails on Windows if dst exists
src.replace(dst)                        # rename, overwriting dst

src.unlink()                            # delete a file
src.unlink(missing_ok=True)             # no error if already gone
Path("empty_dir").rmdir()               # delete an empty directory
```

Deleting a folder **and its contents** still uses `shutil.rmtree` ([§8](#8-shutil)).

**Symlinks**

```python
Path("link.txt").symlink_to(Path("original.txt"))
Path("link.txt").readlink()
Path("link.txt").unlink()               # removes the link, not the target
```

**Temporary directories** clean up after themselves:

```python
import tempfile

with tempfile.TemporaryDirectory() as tmpdir:
    work = Path(tmpdir) / "work.txt"
    work.write_text("temporary data", encoding="utf-8")
# the directory and everything in it is deleted here
```

[↑ Back to Contents](#contents)

---

## 8. `shutil`

High-level file and directory operations.

```python
import shutil

# Copying
shutil.copy("src.txt", "dst.txt")        # content + permissions
shutil.copy2("src.txt", "dst.txt")       # + timestamps (use for backups)
shutil.copyfile("src.txt", "dst.txt")    # content only
shutil.copytree("src_dir", "dst_dir", dirs_exist_ok=True)
shutil.copytree("src_dir", "dst_dir", ignore=shutil.ignore_patterns("*.tmp", ".DS_Store"))

# Moving
shutil.move("old.txt", "new.txt")        # rename
shutil.move("file.txt", "folder/")       # move into a directory

# Deleting
shutil.rmtree("folder")                  # ⚠️ permanent: deletes the folder and everything in it
shutil.rmtree("folder", ignore_errors=True)

# Disk usage
usage = shutil.disk_usage("/")
print(f"Free: {usage.free / 1024**3:.2f} GB")

# Finding programs on PATH
shutil.which("git")                      # '/usr/bin/git' or None
```

**Archives**

```python
shutil.make_archive("backup", "zip", "folder_to_archive")     # → backup.zip
shutil.make_archive("backup", "gztar", "folder")              # → backup.tar.gz
shutil.unpack_archive("backup.zip", "extracted_folder")
```

Formats: `zip`, `tar`, `gztar`, `bztar`, `xztar`.

[↑ Back to Contents](#contents)

---

## 9. Zip Files

`shutil.make_archive` covers whole folders. For finer control use `zipfile`:

```python
from zipfile import ZIP_DEFLATED, ZipFile

# Create (ZIP_DEFLATED compresses; the default stores uncompressed)
with ZipFile("archive.zip", "w", compression=ZIP_DEFLATED) as z:
    for path in ("a.txt", "b.txt"):
        z.write(path)

# List
with ZipFile("archive.zip") as z:
    print(z.namelist())

# Extract everything
with ZipFile("archive.zip") as z:
    z.extractall("output_folder")

# Read one member without extracting
with ZipFile("archive.zip") as z:
    with z.open("a.txt") as f:
        content = f.read().decode("utf-8")
```

> [!WARNING]
> Treat archives from untrusted sources with care. `zipfile` strips absolute paths and `..` segments on extraction, but a malicious archive can still be enormous (a "zip bomb"). Inspect `z.infolist()` sizes before extracting unknown files.

[↑ Back to Contents](#contents)

---

## 10. CSV

Open CSV files with `newline=""` so the `csv` module handles line endings itself.

```python
import csv

# Read rows as lists
with open("data.csv", encoding="utf-8", newline="") as f:
    for row in csv.reader(f):
        print(row)

# Read rows as dicts (the header row gives the keys)
with open("data.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        print(row["name"], row["age"])         # values are strings

# Write rows
rows = [["Name", "Age"], ["Alice", 30], ["Bob", 25]]
with open("out.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows(rows)

# Write dicts
people = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
with open("out.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=("name", "age"))
    writer.writeheader()
    writer.writerows(people)
```

[↑ Back to Contents](#contents)

---

## 11. JSON

```python
import json

# File ↔ Python
with open("data.json", encoding="utf-8") as f:
    data = json.load(f)

with open("out.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

# String ↔ Python
text = json.dumps({"name": "Chris", "age": 25}, indent=2)
back = json.loads(text)
```

| Option               | Effect                                                  |
| -------------------- | ------------------------------------------------------- |
| `indent=2`           | pretty-print                                            |
| `ensure_ascii=False` | keep non-ASCII characters readable (`こんにちは`)       |
| `sort_keys=True`     | stable key order, handy for diffs                       |
| `default=str`        | fallback to convert unsupported types (e.g. `datetime`) |

JSON supports only `dict`, `list`, `str`, `int`, `float`, `bool` and `None`. Tuples come back as lists, and `dict` keys become strings.

[↑ Back to Contents](#contents)

---

## 12. TOML

TOML is the format of `pyproject.toml` and most Python config.

```python
import tomllib

with open("pyproject.toml", "rb") as f:         # tomllib needs BYTES: open with "rb"
    data = tomllib.load(f)

print(data["project"]["name"])

tomllib.loads('name = "x"')                     # from a string
```

The standard library **cannot write TOML**. For robust writing (keeping comments and formatting) add a third-party library:

```bash
uv add tomlkit
```

[↑ Back to Contents](#contents)

---

## 13. Common Patterns

**Process a huge file without loading it**

```python
with open("huge.txt", encoding="utf-8") as f:
    for line in f:
        process(line)
```

**Atomic write**: write to a temp file in the same folder, then replace, so a crash never leaves a half-written original.

```python
import tempfile
from pathlib import Path


def safe_write(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as tmp:
        tmp.write(content)
    Path(tmp.name).replace(path)        # atomic on the same filesystem


safe_write(Path("important.txt"), "critical data")
```

**File errors**

| Exception            | Cause                                |
| -------------------- | ------------------------------------ |
| `FileNotFoundError`  | path doesn't exist                   |
| `PermissionError`    | no access rights                     |
| `FileExistsError`    | already exists (`x` mode, `mkdir`)   |
| `IsADirectoryError`  | expected a file, got a directory     |
| `NotADirectoryError` | expected a directory, got a file     |
| `UnicodeDecodeError` | wrong encoding                       |
| `OSError`            | parent of the above; disk full, etc. |

```python
try:
    text = Path("file.txt").read_text(encoding="utf-8")
except FileNotFoundError:
    print("File not found")
except PermissionError:
    print("Permission denied")
```

[↑ Back to Contents](#contents)

---

## 14. Checkpoint ✅

- [ ] I always use `with open(..., encoding="utf-8")`
- [ ] I know `w` erases and `x` refuses to overwrite
- [ ] I can read a large file line by line
- [ ] I can build paths with `/` and read their `name`, `stem`, `suffix` and `parent`
- [ ] I can `mkdir(parents=True, exist_ok=True)`, `glob` / `rglob` and `walk`
- [ ] I can copy, move and delete with `Path` and `shutil`
- [ ] I can read and write CSV, JSON and TOML (and know TOML writing needs `tomlkit`)
- [ ] I can do an atomic write

**Next →** [Chapter 08: Standard Library Toolkit](08-standard-library-toolkit.md)

🏠 [Home](README.md) · ◀ [Classes and Modules](06-classes-and-modules.md) · [Standard Library Toolkit](08-standard-library-toolkit.md) ▶
