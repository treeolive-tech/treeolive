# ramani: pkg/src/treeolive/conf/project.py
"""Project discovery and Treeolive's per-project working directory."""

from collections.abc import MutableMapping
from functools import cache
from os import environ
from pathlib import Path
from typing import ClassVar, final

from django.apps import AppConfig, apps

__all__: list[str] = [
    "SettingsNotFound",
    "TreeoliveDir",
    "in_project",
    "load_project_env",
    "project_app_configs",
    "settings_module",
]


class SettingsNotFound(Exception):
    """Raised when `app/settings.py` is missing from the working directory."""


def in_project(*, loaded: bool) -> bool:
    """Return whether a Treeolive project is available.

    `loaded` checks the configured settings; otherwise this checks the working
    directory for `app/settings.py`.
    """
    if loaded:
        from django.conf import settings

        return all(hasattr(settings, name) for name in ("BASE_DIR", "APP_DIR"))
    return (Path.cwd() / "app" / "settings.py").is_file()


@cache
def settings_module() -> str:
    """Return `app.settings`, or raise `SettingsNotFound` if it is unavailable."""
    if not in_project(loaded=False):
        raise SettingsNotFound(f"No app/settings.py found in {Path.cwd()}")
    return "app.settings"


def load_project_env(
    base_dir: Path | None = None,
    environment: MutableMapping[str, str] | None = None,
) -> None:
    """Load the appropriate mode file, then the shared `.env` file.

    Process environment values take precedence. The mode file is loaded first,
    followed by `.env`, so `.env` only fills values not already set.
    """
    from dotenv import dotenv_values

    base_dir = base_dir or Path.cwd()
    environment = environ if environment is None else environment

    debug_value = environment.get("DEBUG")
    if debug_value is None:
        debug_value = dotenv_values(base_dir / ".env").get("DEBUG")

    debug = debug_value is None or debug_value.lower() == "true"
    mode_env = base_dir / (".env.local" if debug else ".env.prod")

    for filename in (mode_env, base_dir / ".env"):
        if not filename.is_file():
            continue
        for key, value in dotenv_values(filename).items():
            if value is not None and key not in environment:
                environment[key] = value


def project_app_configs() -> list[AppConfig]:
    """Return installed app configs whose names start with `app.`."""
    return [
        app_config
        for app_config in apps.get_app_configs()
        if app_config.name.startswith("app.")
    ]


@final
class TreeoliveDir:
    """The `.treeolive` folder in a project: generated files that must not be committed.

    Parts of Treeolive that need somewhere to put generated files use subfolders of it:

    - `static/`: generated static files, served and collected through
      `STATICFILES_DIRS` (see `Settings.staticfiles_dirs`). Always created, so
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
