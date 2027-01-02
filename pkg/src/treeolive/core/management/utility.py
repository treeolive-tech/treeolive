# ramani: pkg/src/treeolive/core/management/utility.py
"""Django management utility customized for Treeolive commands."""

import sys
from collections import defaultdict
from collections.abc import Collection

from django.core.management import ManagementUtility, get_commands
from django.core.management.base import BaseCommand

from ...conf import PKG_VERBOSE_NAME
from .exit_codes import ExitCode

__all__: list[str] = ["TreeoliveManagementUtility"]


class TreeoliveManagementUtility(ManagementUtility):
    """Hide Django's core commands and optionally hide Treeolive commands."""

    def __init__(
        self, argv: list[str], *, hidden_commands: Collection[str] = ()
    ) -> None:
        super().__init__(argv)
        self.hidden_commands = frozenset(hidden_commands)

    def _visible_commands(self) -> dict[str, str]:
        """Return visible command names mapped to their owning apps."""
        return {
            name: app
            for name, app in get_commands().items()
            if app != "django.core" and name not in self.hidden_commands
        }

    def main_help_text(self, commands_only: bool = False) -> str:
        """Return the branded help listing, grouped by app."""
        commands = self._visible_commands()
        if commands_only:
            return "\n".join(sorted(commands))

        groups: defaultdict[str, list[str]] = defaultdict(list)
        for name, app in commands.items():
            groups[app.rpartition(".")[-1]].append(name)

        lines = [
            PKG_VERBOSE_NAME,
            "",
            f"Type '{self.prog_name} help <subcommand>' for help on a specific subcommand.",
            "",
            "Available subcommands:",
        ]
        for app in sorted(groups):
            lines += ["", f"[{app}]", *(f"    {name}" for name in sorted(groups[app]))]
        return "\n".join(lines)

    def fetch_command(self, subcommand: str) -> BaseCommand:
        """Return a visible command or exit when the name is unavailable."""
        if subcommand not in self._visible_commands() and subcommand != "help":
            sys.stderr.write(
                f"Unknown command: {subcommand!r}\n"
                f"Type '{self.prog_name} help' for usage.\n"
            )
            sys.exit(ExitCode.ERROR)
        return super().fetch_command(subcommand)
