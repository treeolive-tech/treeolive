# ramani: pkg/src/treeolive/contrib/sass/__init__.py
from typing import Literal

__all__: list[str] = ["BootstrapIncludesType"]

type BootstrapIncludesType = list[str] | Literal["__all__"] | None
