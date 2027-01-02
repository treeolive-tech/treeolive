# ramani: pkg/src/treeolive/core/management/registry.py
"""Discovery and classification of built-in management commands."""

import ast
from pathlib import Path

from ...conf import PKG_DIR

__all__: list[str] = ["CommandRegistry", "command_registry"]


class CommandRegistry:
    """Discover built-in command names and classify project-independent commands."""

    def __init__(self) -> None:
        files = sorted(
            file
            for file in PKG_DIR.rglob("management/commands/*.py")
            if not file.stem.startswith("_")
        )
        self.help_commands: set[str] = {"help", "-h"}
        self.standalone_commands: set[str] = {
            file.stem for file in files if self._is_standalone_command(file)
        }
        self.project_commands: set[str] = {
            file.stem for file in files
        } - self.standalone_commands

    @staticmethod
    def _is_standalone_command(file: Path) -> bool:
        """Identify commands that inherit `NonSystemCheckedCommand` without importing them."""
        tree = ast.parse(file.read_text(encoding="utf-8"))
        return any(
            isinstance(node, ast.ClassDef)
            and node.name == "Command"
            and any(
                isinstance(base, ast.Name) and base.id == "NonSystemCheckedCommand"
                for base in node.bases
            )
            for node in tree.body
        )


command_registry = CommandRegistry()
