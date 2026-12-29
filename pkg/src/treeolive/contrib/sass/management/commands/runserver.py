# ramani: pkg/src/treeolive/contrib/sass/management/commands/runserver.py
from typing import Any

from django.contrib.staticfiles.management.commands.runserver import (
    Command as RunserverCommand,
)
from django.core.management import call_command

from .....core.management.base import Verbosity


class Command(RunserverCommand):
    def inner_run(self, *args: Any, **options: Any) -> None:
        """Check settings, recompile SCSS only if they changed, then run the server."""
        self.check(tags=["bootstrap"])  # fail on a missing extra before building
        call_command(
            "sass",
            build=True,
            if_changed=True,
            verbosity=Verbosity(options["verbosity"]),
        )
        super().inner_run(*args, **options)
