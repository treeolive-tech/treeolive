# ramani: pkg/src/treeolive/core/management/cli.py
"""Command-line entry point."""

from sys import argv

from ...conf import PKG_NAME, PKG_SHORT_NAME, PKG_VERBOSE_NAME
from .console import Style, cprint
from .exit_codes import ExitCode
from .registry import command_registry


def _run_builtin(*, standalone_only: bool = False) -> None:
    """Run a built-in command with a minimal Django setup and no Django core commands.

    Examples::

        _run_builtin()  # every built-in command
        _run_builtin(standalone_only=True)  # hides project-specific commands outside a project
    """
    from django import setup
    from django.conf import settings

    from ...contrib.sass.apps import SassConfig
    from ..apps import CoreConfig
    from .utility import TreeoliveManagementUtility

    if not settings.configured:
        settings.configure(
            INSTALLED_APPS=[CoreConfig.name, SassConfig.name], LOGGING_CONFIG=None
        )
        setup()

    hidden = command_registry.project_commands if standalone_only else ()
    TreeoliveManagementUtility(
        [PKG_SHORT_NAME, *argv[1:]], hidden_commands=hidden
    ).execute()


def _run_project_or_help(command: str) -> None:
    """Run a command against the project's settings, or show help if none is found."""
    from ...conf import SettingsNotFound, load_project_env, settings_module

    try:
        module = settings_module()
    except SettingsNotFound:
        if command not in command_registry.help_commands:
            from .exit_codes import ExitCode

            cprint(
                [
                    ("Unknown command: ", Style.ERROR),
                    (f"'{command}'", Style.HIGHLIGHT),
                    ("\nType ", Style.PLAIN),
                    (f"'{PKG_SHORT_NAME} help'", Style.HIGHLIGHT),
                    (" for usage.", Style.PLAIN),
                ]
            )
            raise SystemExit(ExitCode.ERROR)
        else:
            try:
                _run_builtin(standalone_only=True)
            finally:
                if len(argv) == 2:
                    cprint(
                        [
                            ("\nNo app/settings.py found.", Style.WARNING),
                            (
                                "\n\nTo see project-specific commands, run this from the root of a ",
                                Style.PLAIN,
                            ),
                            (PKG_VERBOSE_NAME, Style.HIGHLIGHT),
                            (
                                " project (the folder that contains `app/settings.py`).",
                                Style.PLAIN,
                            ),
                        ]
                    )
    else:
        from os import environ
        from pathlib import Path
        from sys import path

        from django.core.management import execute_from_command_line

        base_dir = Path.cwd()
        path.insert(0, str(base_dir))
        environ.setdefault("DJANGO_SETTINGS_MODULE", module)
        load_project_env(base_dir, environ)

        execute_from_command_line([PKG_SHORT_NAME, *argv[1:]])


def _print_version(package: str) -> ExitCode:
    """Print an installed package's version, or a diagnostic when unavailable."""
    from importlib.metadata import PackageNotFoundError, version

    try:
        package_version = version(package)
    except PackageNotFoundError:
        cprint(
            [
                ("Could not determine version for package ", Style.ERROR),
                (f"'{package}'", Style.HIGHLIGHT),
                (
                    f".\nPackage '{package}' is not installed or could not be found.",
                    Style.ERROR,
                ),
            ]
        )
        return ExitCode.ERROR
    cprint(package_version, Style.SUCCESS)
    return ExitCode.SUCCESS


def main() -> None:
    """Dispatch the CLI command."""
    command: str | None = argv[1] if len(argv) > 1 else None

    match command:
        case None:
            cprint(
                "...but the people who know their God shall be strong and do exploits. — Daniel 11:32",
                Style.INFO,
            )

        case "-V" | "--version" | "version":
            raise SystemExit(_print_version(PKG_NAME))

        case _ if command in command_registry.standalone_commands:
            _run_builtin()

        case _:
            _run_project_or_help(command)


if __name__ == "__main__":
    main()
