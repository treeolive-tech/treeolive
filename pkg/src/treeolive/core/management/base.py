# ramani: pkg/src/treeolive/core/management/base.py
"""Base classes for Treeolive management commands."""

from enum import IntEnum
from importlib.metadata import version
from typing import Any, TextIO

from django.core.management.base import BaseCommand

from ...conf import PKG_NAME

__all__: list[str] = [
    "NonSystemCheckedCommand",
    "TreeoliveCommand",
    "Verbosity",
]


class Verbosity(IntEnum):
    """Django management command output levels."""

    QUIET = 0
    NORMAL = 1
    VERBOSE = 2
    VERY_VERBOSE = 3


class TreeoliveCommand(BaseCommand):
    """Base for Treeolive commands: Treeolive's version and `log()` output."""

    verbosity: Verbosity = Verbosity.NORMAL

    def __init__(
        self,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
        no_color: bool = False,
        force_color: bool = False,
    ) -> None:
        super().__init__(stdout, stderr, no_color, force_color)
        self.suppressed_base_arguments = {"--settings", "--pythonpath"}

    def get_version(self) -> str:
        """Return the installed Treeolive version."""
        return version(PKG_NAME)

    def execute(self, *args: Any, **options: Any) -> str | None:
        """Remember the verbosity, then run the command."""
        self.verbosity = Verbosity(options["verbosity"])
        return super().execute(*args, **options)

    def log(
        self,
        text: str | list[tuple[str, str]],
        style: str = "plain",
        *,
        min_verbosity: Verbosity = Verbosity.NORMAL,
    ) -> None:
        """Write styled output to `self.stdout` when verbosity permits."""
        if self.verbosity < min_verbosity:
            return

        from .console import styled

        color = self.style.SUCCESS("x") != "x"
        self.stdout.write(styled(text, style, color=color))


class NonSystemCheckedCommand(TreeoliveCommand):
    """Base for commands that skip Django system checks."""

    requires_system_checks = ()
