# ramani: pkg/src/treeolive/core/management/commands/startproject.py
"""``trv startproject``: create a Treeolive project layout."""

from importlib.metadata import version
from pathlib import Path
from typing import Any

from django.core.management import call_command
from django.core.management.commands.startproject import Command as StartProjectCommand
from django.test import override_settings

from ....conf import PKG_NAME, PKG_SHORT_NAME, PKG_VERBOSE_NAME
from ...apps import CoreConfig
from ..base import NonSystemCheckedCommand, Verbosity
from ..console import Style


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
        options["pkg_version"] = version(PKG_NAME)
        options["pkg_name"] = PKG_NAME
        options["pkg_short_name"] = PKG_SHORT_NAME
        options["pkg_verbose_name"] = PKG_VERBOSE_NAME
        super().handle(**options)
        with override_settings(APP_DIR=target / "app"):
            call_command("startapp", "home", verbosity=Verbosity.QUIET)
        self.log(
            [
                ("✓ Created project ", Style.SUCCESS),
                (options["name"], Style.HIGHLIGHT),
                (" in ", Style.SUCCESS),
                (str(target), Style.HIGHLIGHT),
            ]
        )
