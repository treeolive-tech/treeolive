# ramani: pkg/src/treeolive/core/management/cli.py
"""Command-line entry point."""

from sys import argv

from ... import PKG_NAME, PKG_VERBOSE_NAME
from ..utils.commands import command_registry
from ..utils.console import Style, cprint


class OliveManagementUtility:
    """Run built-in commands without exposing Django's core-only commands."""

    def __init__(self, argv: list[str], *, hidden_commands: set[str]) -> None:
        from django.core.management import ManagementUtility

        class Utility(ManagementUtility):
            def main_help_text(self, commands_only: bool = False) -> str:
                from collections import defaultdict

                from django.core.management import get_commands
                from django.core.management.color import color_style

                commands = {
                    name: app
                    for name, app in get_commands().items()
                    if name not in hidden_commands
                    and (app != "django.core" or name == "help")
                }
                if commands_only:
                    return "Available subcommands:\n\n" + "\n".join(sorted(commands))

                usage = [
                    "Treeolive Framework",
                    "",
                    f"Type '{self.prog_name} help <subcommand>' for help on a specific subcommand.",
                    "",
                    "Available subcommands:",
                ]
                grouped: dict[str, list[str]] = defaultdict(list)
                for name, app in commands.items():
                    grouped[app.rpartition(".")[-1]].append(name)
                style = color_style()
                for app in sorted(grouped):
                    usage.extend(["", style.NOTICE(f"[{app}]")])
                    usage.extend(f"    {name}" for name in sorted(grouped[app]))
                if self.settings_exception is not None:
                    usage.append(
                        style.NOTICE(
                            "Note that only Treeolive commands are listed because "
                            f"settings are not configured ({self.settings_exception})."
                        )
                    )
                return "\n".join(usage)

            def fetch_command(self, subcommand: str):
                from django.core.management import get_commands
                from django.core.management.base import CommandError

                commands = get_commands()
                if subcommand in hidden_commands or (
                    commands.get(subcommand) == "django.core" and subcommand != "help"
                ):
                    raise CommandError(f"Unknown command: '{subcommand}'")
                return super().fetch_command(subcommand)

        self.utility = Utility(argv)

    def execute(self) -> None:
        """Execute the command with the configured minimal settings."""
        self.utility.execute()


def _run_builtin(*, scripts_only: bool = False) -> None:
    """Run a built-in command with a minimal Django setup and no Django core commands.

    Examples::

        _run_builtin()  # every built-in command
        _run_builtin(scripts_only=True)  # hides project-specific commands outside a project
    """
    from django import setup
    from django.conf import settings

    from ...contrib.sass.apps import SassConfig
    from ..apps import CoreConfig

    if not settings.configured:
        settings.configure(
            INSTALLED_APPS=[CoreConfig.name, SassConfig.name],
            LOGGING_CONFIG=None,
        )
        setup()

    hidden = command_registry.project_commands if scripts_only else set()
    OliveManagementUtility(["olive", *argv[1:]], hidden_commands=hidden).execute()


def _run_project_or_help(command: str) -> None:
    """Run a command against the project's settings, or show help if none is found."""
    from ..utils.conf import SettingsNotFound, settings_module

    try:
        module = settings_module()
    except SettingsNotFound:
        if command not in command_registry.help_commands:
            from ..utils.exit import Exit

            cprint(
                [
                    ("Unknown command: ", Style.ERROR),
                    (f"'{command}'", Style.HIGHLIGHT),
                    ("\nType ", Style.PLAIN),
                    (f"'{PKG_NAME} help'", Style.HIGHLIGHT),
                    (" for usage.", Style.PLAIN),
                ]
            )
            raise SystemExit(Exit.ERROR)
        else:
            try:
                _run_builtin(scripts_only=True)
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

        from dotenv import load_dotenv

        base_dir = Path.cwd()
        path.insert(0, str(base_dir))
        environ.setdefault("DJANGO_SETTINGS_MODULE", module)
        dotenv = base_dir / ".env.local"

        if dotenv.is_file():
            load_dotenv(dotenv)

        from django.core.management import execute_from_command_line

        execute_from_command_line(["olive", *argv[1:]])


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
            from ..utils.version import print_version

            raise SystemExit(print_version(PKG_NAME))

        case _ if command in command_registry.script_commands:
            _run_builtin()

        case _:
            _run_project_or_help(command)


if __name__ == "__main__":
    main()
