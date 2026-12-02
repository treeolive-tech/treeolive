# ramani: pkg/src/treeolive/core/apps.py
from pathlib import Path

from django.apps import AppConfig

from .. import PKG_NAME


class CoreConfig(AppConfig):
    base: Path = Path(__file__).resolve().parent
    resources: Path = base / "resources"
    static: Path = base / "static"
    name: str = f"{PKG_NAME}.{base.name}"

    def ready(self) -> None:
        from ..conf import TreeoliveDir, in_project
        from . import checks  # noqa: F401

        if not in_project(loaded=True):
            return
        try:
            TreeoliveDir.ensure()
        except OSError:
            pass  # A read-only deployment doesn't need `.treeolive` while running.
