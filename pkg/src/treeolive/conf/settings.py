# ramani: pkg/src/treeolive/conf/settings.py
"""Compose Treeolive's recommended Django settings."""

from collections.abc import Sequence
from importlib.util import find_spec
from os import getenv
from pathlib import Path
from typing import ClassVar, final
from urllib.parse import parse_qsl, urlparse

from .. import PKG_NAME
from .project import TreeoliveDir

__all__: list[str] = ["Settings"]


@final
class Settings:
    """Build project settings with Treeolive's framework defaults."""

    __slots__ = ()

    def __new__(cls):
        raise TypeError(f"{cls.__name__} cannot be instantiated.")

    _HTTP_COMPRESSION_APP: ClassVar[str] = "django_http_compression"
    _RELOAD_APP: ClassVar[str] = "django_browser_reload"
    _DEBUG_APPS: ClassVar[frozenset[str]] = frozenset({_RELOAD_APP})

    @classmethod
    def debug(cls, *, default: bool = True) -> bool:
        """Read the DEBUG environment value, defaulting to a local development mode."""
        value = getenv("DEBUG")
        return default if value is None else value.lower() == "true"

    @classmethod
    def secret_key(cls, *, debug: bool, development_key: str) -> str:
        """Read SECRET_KEY, using the development key only while debug mode is enabled."""
        return getenv("SECRET_KEY", development_key if debug else "")

    @classmethod
    def allowed_hosts(cls, *, defaults: Sequence[str]) -> list[str]:
        """Read and normalize the ALLOWED_HOSTS environment value."""
        value = getenv("ALLOWED_HOSTS")
        if value is None:
            return [host for host in defaults if host.strip()]
        return [host.strip() for host in value.split(",") if host.strip()]

    @classmethod
    def databases(cls, *, base_dir: Path) -> dict[str, dict[str, object]]:
        """Build DATABASES from DATABASE_URL or fall back to SQLite."""
        database_url = getenv("DATABASE_URL")
        if database_url:
            url = urlparse(database_url)
            return {
                "default": {
                    "ENGINE": "django.db.backends.postgresql",
                    "NAME": url.path.lstrip("/"),
                    "USER": url.username,
                    "PASSWORD": url.password,
                    "HOST": url.hostname,
                    "PORT": url.port,
                    "OPTIONS": dict(parse_qsl(url.query)),
                }
            }
        return {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": base_dir / "db.sqlite3",
            }
        }

    @classmethod
    def debug_app_enabled(cls, app_name: str, *, debug: bool) -> bool:
        """Return whether an optional app is enabled in debug mode."""
        return debug and app_name in cls._DEBUG_APPS

    @classmethod
    def _framework_apps(cls, *, debug: bool = False) -> list[str]:
        """Return included framework apps, including reload support in debug mode."""
        return [
            *(
                [cls._RELOAD_APP]
                if cls.debug_app_enabled(cls._RELOAD_APP, debug=debug)
                else []
            ),
            cls._HTTP_COMPRESSION_APP,
        ]

    @classmethod
    def _framework_middleware(cls, *, debug: bool = False) -> list[str]:
        """Return framework middleware in request order, with reload support last."""
        return [
            "django_http_compression.middleware.HttpCompressionMiddleware",
            *(
                ["django_browser_reload.middleware.BrowserReloadMiddleware"]
                if cls.debug_app_enabled(cls._RELOAD_APP, debug=debug)
                else []
            ),
        ]

    @staticmethod
    def _discover_apps(app_dir: Path) -> list[str]:
        """Return dotted paths of folders in `app_dir` that have an `apps.py`."""
        if not app_dir.is_dir():
            return []
        return [
            f"{app_dir.name}.{folder.name}"
            for folder in sorted(app_dir.iterdir())
            if (folder / "apps.py").is_file()
        ]

    @classmethod
    def installed_apps(
        cls, defaults: list[str], *, app_dir: Path, debug: bool = False
    ) -> list[str]:
        """Return project apps, defaults, then Treeolive's framework apps.

        `{package}.core` comes first among the framework apps and before the reload app.
        """
        ours: list[str] = [
            f"{PKG_NAME}.core",
            *cls._framework_apps(debug=debug),
            "django.contrib.staticfiles",
        ]
        found: list[str] = cls._discover_apps(app_dir)
        return [*(app for app in [*found, *defaults] if app not in ours), *ours]

    @classmethod
    def staticfiles_dirs(
        cls,
        dirs: Sequence[str | Path | tuple[str, str | Path]] = (),
        *,
        base_dir: Path,
    ) -> list[str | Path | tuple[str, str | Path]]:
        """Return `dirs` followed by Treeolive's own static folders.

        Your folders come first, so a file there wins over one of the same name in
        Treeolive's. Ours are Bootstrap's JavaScript and the Bootstrap Icons font, when
        the `bootstrap` extra is installed, and `.treeolive/static`, which holds
        generated files such as compiled Bootstrap CSS. A repeat of `.treeolive/static`
        in `dirs` is dropped.

        Examples::

            Settings.staticfiles_dirs([], base_dir=BASE_DIR)
            # [("vendor/bootstrap/js", ...), ("vendor/bootstrap-icons", ...), BASE_DIR / ".treeolive/static"]
            # {% static "vendor/bootstrap/js/bootstrap.bundle.min.js" %}
            # {% static "vendor/bootstrap-icons/bootstrap-icons.min.css" %}
        """
        ours = TreeoliveDir.static_dir(base_dir)
        return [
            *(d for d in dirs if isinstance(d, (list, tuple)) or Path(d) != ours),
            *cls._bootstrap_dirs(),
            ours,
        ]

    @staticmethod
    def _bootstrap_dirs() -> list[tuple[str, Path]]:
        """Return the Bootstrap JavaScript and icon font folders that are installed."""
        dirs: list[tuple[str, Path]] = []
        if find_spec("bootstrap6"):
            from bootstrap6 import folder

            dirs.append(("vendor/bootstrap/js", folder("js")))
        if find_spec("bootstrap_icons"):
            from bootstrap_icons import folder

            dirs.append(("vendor/bootstrap-icons", folder("font")))
        return dirs

    @classmethod
    def middleware(cls, middlewares: list[str], *, debug: bool = False) -> list[str]:
        """Return `middlewares` with Treeolive's framework middleware in order."""
        ours = cls._framework_middleware(debug=debug)
        return [*(m for m in middlewares if m not in ours), *ours]
