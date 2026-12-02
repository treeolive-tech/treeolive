# ramani: pkg/src/treeolive/core/management/commands/startproject.py
"""``olive startproject``: create a Treeolive project layout."""

from pathlib import Path
from typing import Any

from django.core.management import call_command
from django.core.management.commands.startproject import Command as StartProjectCommand
from django.test import override_settings

from ...apps import CoreConfig
from ...utils.commands import NonSystemCheckedCommand, Verbosity
from ...utils.console import Style
from ...utils.version import Version


class Command(StartProjectCommand, NonSystemCheckedCommand):
    help = "Create a Treeolive project with settings in app/."
    rewrite_template_suffixes = (
        *StartProjectCommand.rewrite_template_suffixes,
        (".gitignore-tpl", ".gitignore"),
        (".md-tpl", ".md"),
        (".toml-tpl", ".toml"),
        (".yaml-tpl", ".yaml"),
    )

    def handle(self, **options: Any) -> None:
        target = (
            Path(options["directory"]).expanduser().resolve()
            if options["directory"]
            else Path.cwd() / options["name"]
        )
        if options["template"] is None:
            options["template"] = str(
                CoreConfig.resources / "templates" / "startproject"
            )
        options["extensions"] = [*options["extensions"], "md", "toml", "yaml"]
        options["treeolive_version"] = Version.get("treeolive").output
        super().handle(**options)
        with override_settings(APP_DIR=target / "app"):
            call_command("startapp", "main", verbosity=Verbosity.QUIET)
        self.write_output(
            [
                ("✓ Created project ", Style.SUCCESS),
                (options["name"], Style.HIGHLIGHT),
                (" in ", Style.SUCCESS),
                (str(target), Style.HIGHLIGHT),
            ],
            verbosity=Verbosity(options["verbosity"]),
        )
