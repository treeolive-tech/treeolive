# ramani: pkg/src/treeolive/core/utils/treeolive_dir.py
"""Treeolive's per-project working folder, `.treeolive`."""

from pathlib import Path
from typing import ClassVar, final

__all__: list[str] = ["TreeoliveDir"]


@final
class TreeoliveDir:
    """The `.treeolive` folder in a project: generated files that must not be committed.

    Parts of Treeolive that need somewhere to put generated files use subfolders of it:

    - `static/`: generated static files, served and collected through
      `STATICFILES_DIRS` (see `Conf.staticfiles_dirs`). Always created, so
      `STATICFILES_DIRS` never points at a missing folder
    - other folders for features' own bookkeeping, such as `sass/` build stamps,
      created by whatever needs them

    The folder gets a `.gitignore` containing `*`, so nothing in it is committed.
    The location is `BASE_DIR / ".treeolive"`, so it only exists in a project.

    Examples::

        TreeoliveDir.path()  # Path("/srv/site/.treeolive")
        TreeoliveDir.static_dir()  # Path("/srv/site/.treeolive/static")
        TreeoliveDir.ensure()  # creates .treeolive and its .gitignore if missing
    """

    __slots__ = ()

    def __new__(cls):
        raise TypeError(f"{cls.__name__} cannot be instantiated.")

    NAME: ClassVar[str] = ".treeolive"

    @classmethod
    def path(cls, base_dir: Path | None = None) -> Path:
        """Return the `.treeolive` folder inside `base_dir`.

        Without `base_dir` this uses `settings.BASE_DIR` and raises `AttributeError`
        if the settings don't define it. Pass `base_dir` while settings are still
        being loaded, when `django.conf.settings` can't be read yet.
        """
        if base_dir is None:
            from django.conf import settings

            base_dir = settings.BASE_DIR
        return Path(base_dir) / cls.NAME

    @classmethod
    def static_dir(cls, base_dir: Path | None = None) -> Path:
        """Return `.treeolive/static`, where generated static files are written."""
        return cls.path(base_dir) / "static"

    @classmethod
    def ensure(cls, base_dir: Path | None = None) -> Path:
        """Create `.treeolive`, its `static/` folder and its `.gitignore` if missing.

        Returns the `.treeolive` folder. An existing `.gitignore` is never changed, so you
        can adjust it if you want. Raises `OSError` if the folders can't be created.
        """
        root = cls.path(base_dir)
        cls.static_dir(base_dir).mkdir(parents=True, exist_ok=True)
        try:
            with (root / ".gitignore").open("x", encoding="utf-8") as file:
                file.write("*\n")
        except FileExistsError:
            pass
        return root
