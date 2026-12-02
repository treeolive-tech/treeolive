# ramani: pkg/src/treeolive/core/checks.py
"""System checks."""

import shutil
from pathlib import Path
from typing import Any

from django.apps import apps
from django.conf import settings
from django.core.checks import CheckMessage, Error, Warning, register

from ..contrib.sass.apps import SassConfig
from .apps import CoreConfig
from .utils.treeolive_dir import TreeoliveDir

SETTING_APP_REQUIREMENTS: dict[str, str] = {
    "BOOTSTRAP_INCLUDES": SassConfig.name,
    "SASS_DART_OPTIONS": SassConfig.name,
    "SASS_EXECUTABLE": SassConfig.name,
    "SASS_GITIGNORE": SassConfig.name,
}


@register("settings")
def configured_settings_have_required_apps(**kwargs: Any) -> list[CheckMessage]:
    """Ensure apps required by configured settings are installed."""
    missing_apps: dict[str, list[str]] = {}
    for setting_name, app_name in SETTING_APP_REQUIREMENTS.items():
        if getattr(settings, setting_name, None) is not None and not apps.is_installed(
            app_name
        ):
            missing_apps.setdefault(app_name, []).append(setting_name)

    if not missing_apps:
        return []

    details = "; ".join(
        f"'{app_name}' ({', '.join(sorted(setting_names))})"
        for app_name, setting_names in sorted(missing_apps.items())
    )
    app_names = ", ".join(repr(app_name) for app_name in sorted(missing_apps))
    return [
        Error(
            f"Configured settings require apps missing from INSTALLED_APPS: {details}.",
            hint=f"Add {app_names} to INSTALLED_APPS.",
            id=f"{CoreConfig.name}.E001",
        )
    ]


@register("settings")
def project_settings_are_complete(**kwargs: Any) -> list[CheckMessage]:
    """Report common configuration mistakes in Treeolive project settings."""
    base_dir = getattr(settings, "BASE_DIR", None)
    app_dir = getattr(settings, "APP_DIR", None)
    if base_dir is None or app_dir is None:
        return []

    base_dir = Path(base_dir)
    app_dir = Path(app_dir)
    messages: list[CheckMessage] = []
    static_dir = TreeoliveDir.static_dir(base_dir).resolve()
    configured_static_dirs = {
        (Path(entry[1]) if isinstance(entry, (tuple, list)) else Path(entry))
        for entry in getattr(settings, "STATICFILES_DIRS", [])
    }
    configured_static_dirs = {
        path.resolve() if path.is_absolute() else (base_dir / path).resolve()
        for path in configured_static_dirs
    }
    if static_dir not in configured_static_dirs:
        messages.append(
            Error(
                "Treeolive's generated static directory is missing from STATICFILES_DIRS.",
                hint="Add Conf.staticfiles_dirs([], base_dir=BASE_DIR) to settings.",
                id=f"{CoreConfig.name}.E002",
            )
        )

    home_app = getattr(settings, "HOME_APP", None) or "app.main"
    if not apps.is_installed(home_app):
        messages.append(
            Warning(
                f"HOME_APP '{home_app}' is not in INSTALLED_APPS.",
                hint=f"Add '{home_app}' to INSTALLED_APPS or choose an installed app.",
                id=f"{CoreConfig.name}.W001",
            )
        )

    if app_dir.is_dir():
        for folder in sorted(path for path in app_dir.iterdir() if path.is_dir()):
            if not (folder / "apps.py").is_file() and any(
                (folder / filename).is_file() for filename in ("urls.py", "models.py")
            ):
                messages.append(
                    Warning(
                        f"'{folder}' has URLs or models but no apps.py, so Treeolive ignores it.",
                        hint=f"Add {folder / 'apps.py'} with an AppConfig to install this app.",
                        id=f"{CoreConfig.name}.W002",
                    )
                )

        for config in apps.get_app_configs():
            config_path = Path(config.path).resolve()
            if config_path.parent == app_dir.resolve():
                expected_name = f"{app_dir.name}.{config_path.name}"
                if config.name != expected_name:
                    messages.append(
                        Warning(
                            f"AppConfig '{config.__class__.__name__}' has name "
                            f"'{config.name}', expected '{expected_name}'.",
                            hint=f"Set its name to '{expected_name}'.",
                            id=f"{CoreConfig.name}.W003",
                        )
                    )

    has_sass_sources = any(
        source.suffix in {".sass", ".scss"}
        for config in apps.get_app_configs()
        if config.name.startswith(f"{app_dir.name}.")
        for source in (Path(config.path) / "static").rglob("*")
        if source.is_file()
    )
    bootstrap_enabled = getattr(settings, "BOOTSTRAP_INCLUDES", None) is not None
    if (
        (bootstrap_enabled or has_sass_sources)
        and getattr(settings, "SASS_EXECUTABLE", None) is None
        and shutil.which("sass") is None
    ):
        messages.append(
            Warning(
                "Dart Sass is needed for Bootstrap or project Sass, but 'sass' is not on PATH.",
                hint="Install Dart Sass or set SASS_EXECUTABLE to its path.",
                id=f"{CoreConfig.name}.W004",
            )
        )
    return messages


@register(deploy=True)
def production_settings_are_secure(**kwargs: Any) -> list[CheckMessage]:
    """Warn about development-only settings during Django's deploy check."""
    messages: list[CheckMessage] = []
    if settings.DEBUG:
        messages.append(
            Warning(
                "DEBUG is enabled in production settings.",
                hint="Set DEBUG=false in the production environment.",
                id=f"{CoreConfig.name}.W005",
            )
        )

    if str(settings.SECRET_KEY).startswith("django-insecure-"):
        messages.append(
            Warning(
                "SECRET_KEY still uses Django's generated insecure key.",
                hint="Set SECRET_KEY to a private, randomly generated production value.",
                id=f"{CoreConfig.name}.W006",
            )
        )

    local_hosts = {"localhost", "127.0.0.1", "::1"}
    allowed_hosts = [str(host).lower() for host in settings.ALLOWED_HOSTS]
    if not allowed_hosts or all(host in local_hosts for host in allowed_hosts):
        messages.append(
            Warning(
                "ALLOWED_HOSTS is empty or contains only local hosts.",
                hint="Set ALLOWED_HOSTS to the hostnames served in production.",
                id=f"{CoreConfig.name}.W007",
            )
        )
    return messages
