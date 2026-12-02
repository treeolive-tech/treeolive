# ramani: pkg/src/treeolive/contrib/sass/management/commands/runserver.py
from typing import Any

from django.contrib.staticfiles.management.commands.runserver import (
    Command as RunserverCommand,
)
from django.core.management import call_command

from .....core.management.base import Verbosity


class Command(RunserverCommand):
    def inner_run(self, *args: Any, **options: Any) -> None:
        """Recompile SCSS only if the watched settings changed, then run the server."""
        call_command(
            "sass",
            build=True,
            if_changed=True,
            verbosity=Verbosity(options["verbosity"]),
        )
        super().inner_run(*args, **options)
