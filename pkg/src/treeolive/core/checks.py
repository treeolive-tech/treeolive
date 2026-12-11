# ramani: pkg/src/treeolive/core/checks.py
"""System checks."""

from pathlib import Path
from typing import Any

from django.apps import apps
from django.conf import settings
from django.core.checks import CheckMessage, Error, Warning, register

from .. import PKG_NAME
from ..conf import TreeoliveDir
from ..contrib.sass.apps import SassConfig
from .apps import CoreConfig

SETTING_APP_REQUIREMENTS: dict[str, str] = {
    "BOOTSTRAP_INCLUDES": SassConfig.name,
    "SASS_DART_OPTIONS": SassConfig.name,
    "SASS_EXECUTABLE": SassConfig.name,
    "SASS_GITIGNORE": SassConfig.name,
}

LOCAL_HOSTS: frozenset[str] = frozenset({"localhost", "127.0.0.1", "[::1]", "::1"})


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


@register("staticfiles")
def generated_static_dir_is_served(**kwargs: Any) -> list[CheckMessage]:
    """Ensure `.treeolive/static` is in `STATICFILES_DIRS` when Bootstrap is built."""
    base_dir = getattr(settings, "BASE_DIR", None)
    if (
        base_dir is None
        or getattr(settings, "BOOTSTRAP_INCLUDES", None) is None
        or not apps.is_installed(SassConfig.name)
    ):
        return []

    static_dir = TreeoliveDir.static_dir(base_dir).resolve()
    entries = (
        entry[1] if isinstance(entry, (list, tuple)) else entry
        for entry in getattr(settings, "STATICFILES_DIRS", [])
    )
    if any(Path(entry).resolve() == static_dir for entry in entries):
        return []
    return [
        Error(
            f"'{static_dir}' is missing from STATICFILES_DIRS, so the compiled Bootstrap CSS is not served.",
            hint="Set STATICFILES_DIRS = Settings.staticfiles_dirs([...], base_dir=BASE_DIR).",
            id=f"{CoreConfig.name}.E002",
        )
    ]


@register("settings")
def home_app_is_installed(**kwargs: Any) -> list[CheckMessage]:
    """Ensure `HOME_APP` names an installed app."""
    home_app = getattr(settings, "HOME_APP", None)
    if not home_app or apps.is_installed(home_app):
        return []
    return [
        Warning(
            f"HOME_APP is '{home_app}', which is not an installed app.",
            hint="Use an app's full name, such as 'app.home'.",
            id=f"{CoreConfig.name}.W001",
        )
    ]


@register("settings")
def app_folders_are_installed(**kwargs: Any) -> list[CheckMessage]:
    """Warn about `APP_DIR` folders that look like apps but are not installed."""
    app_dir = getattr(settings, "APP_DIR", None)
    if app_dir is None or not Path(app_dir).is_dir():
        return []

    messages: list[CheckMessage] = []
    for folder in sorted(Path(app_dir).iterdir()):
        dotted = f"{Path(app_dir).name}.{folder.name}"
        if (
            not folder.is_dir()
            or folder.name.startswith(("_", "."))
            or apps.is_installed(dotted)
        ):
            continue
        if (folder / "apps.py").is_file():
            messages.append(
                Warning(
                    f"'{folder.name}' has an apps.py but '{dotted}' is not installed.",
                    hint=f"Set the AppConfig name to '{dotted}'.",
                    id=f"{CoreConfig.name}.W003",
                )
            )
        elif (folder / "urls.py").is_file() or (folder / "models.py").is_file():
            messages.append(
                Warning(
                    f"'{folder.name}' has no apps.py, so it is not installed and its URLs and models are ignored.",
                    hint=f"Create it with `{PKG_NAME} startapp {folder.name}`, or add an apps.py.",
                    id=f"{CoreConfig.name}.W002",
                )
            )
    return messages


@register("settings", "bootstrap")
def bootstrap_is_installed(**kwargs: Any) -> list[CheckMessage]:
    """Ensure the `bootstrap` extra is installed when `BOOTSTRAP_INCLUDES` is set."""
    from ..contrib.sass.utils import SassBootstrap

    if (
        getattr(settings, "BOOTSTRAP_INCLUDES", None) is None
        or SassBootstrap.available()
    ):
        return []
    return [
        Error(
            "BOOTSTRAP_INCLUDES is set, but Bootstrap is not installed.",
            hint='Install the extra: pip install "treeolive[bootstrap]". Or set BOOTSTRAP_INCLUDES = None.',
            id=f"{CoreConfig.name}.E003",
        )
    ]


@register("settings")
def sass_is_available(**kwargs: Any) -> list[CheckMessage]:
    """In development, warn when Sass is needed but cannot be found."""
    if not settings.DEBUG or not apps.is_installed(SassConfig.name):
        return []

    from ..contrib.sass.utils import Sass, SassCompilerError

    try:
        Sass.resolve(getattr(settings, "SASS_EXECUTABLE", None))
    except SassCompilerError as error:
        return [
            Warning(
                str(error),
                hint=(
                    "Install Treeolive's optional `bootstrap` or `sass` extra, or Dart Sass: "
                    "https://sass-lang.com/install"
                ),
                id=f"{CoreConfig.name}.W004",
            )
        ]
    return []


@register("security", deploy=True)
def allowed_hosts_are_not_local(**kwargs: Any) -> list[CheckMessage]:
    """In deployment, warn when `ALLOWED_HOSTS` only has local hosts."""
    hosts = {host.lower() for host in settings.ALLOWED_HOSTS}
    if not hosts or not hosts <= LOCAL_HOSTS:
        return []
    return [
        Warning(
            "ALLOWED_HOSTS only contains local hosts.",
            hint="Set the ALLOWED_HOSTS environment variable to your domain.",
            id=f"{CoreConfig.name}.W005",
        )
    ]
