# ramani: pkg/src/treeolive/conf/package.py
from pathlib import Path

__all__: list[str] = ["PKG_DIR", "PKG_NAME", "PKG_SHORT_NAME", "PKG_VERBOSE_NAME"]

PKG_DIR: Path = Path(__file__).resolve().parent.parent

PKG_NAME: str = PKG_DIR.name

PKG_SHORT_NAME: str = "trv"

PKG_VERBOSE_NAME: str = f"{PKG_NAME.capitalize()} Framework"
