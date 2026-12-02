# ramani: pkg/src/treeolive/core/utils/console.py
"""Console helpers using Django's management command color styles."""

from collections.abc import Callable
from enum import StrEnum
from os import environ
from typing import ClassVar

from django.core.management.color import supports_color
from django.utils.termcolors import make_style, parse_color_setting

from .commands import Verbosity

__all__: list[str] = ["Style", "console", "cprint"]


class Style(StrEnum):
    """Semantic style names; each value is a Django palette role.

    ``PLAIN`` applies no styling. Every other value is the role name used in
    ``DJANGO_COLORS`` (e.g. ``INFO`` is configured as ``http_info=...``).
    """

    PLAIN = "plain"
    ERROR = "error"
    WARNING = "warning"
    SUCCESS = "success"
    INFO = "http_info"
    DEBUG = "sql_field"
    HIGHLIGHT = "notice"


class _Console:
    COLORS: ClassVar[dict[Style, str]] = {
        Style.ERROR: "red,bold",
        Style.WARNING: "yellow,bold",
        Style.SUCCESS: "green,bold",
        Style.INFO: "cyan,bold",
        Style.DEBUG: "magenta,bold",
        Style.HIGHLIGHT: "blue,bold",
    }

    def __init__(self) -> None:
        self._style: dict[Style, Callable[[str], str]] = {}
        self._configured_colors: str | None = None

    def configure(self) -> None:
        colors = environ.get("DJANGO_COLORS", "")
        if colors == self._configured_colors:
            return
        if colors and colors.lower().startswith("nocolor"):
            self._style = {style: lambda text: text for style in self.COLORS}
        else:
            configured = parse_color_setting(colors) if colors else {}
            if configured is None:
                configured = {}
            self._style = {
                style: self._make_style(style, configured.get(style.value.upper(), {}))
                for style in self.COLORS
            }
        self._configured_colors = colors

    @classmethod
    def _make_style(
        cls, style: Style, configured: dict[str, tuple[str, ...] | str]
    ) -> Callable[[str], str]:
        """Build one semantic role from defaults and an optional Django override."""
        color, *options = cls.COLORS[style].split(",")
        foreground = configured.get("fg", color)
        if not isinstance(foreground, str):
            foreground = color
        configured_options = configured.get("opts", tuple(options))
        if isinstance(configured_options, str):
            configured_options = (configured_options,)
        background = configured.get("bg")
        if isinstance(background, str):
            return make_style(opts=configured_options, fg=foreground, bg=background)
        return make_style(opts=configured_options, fg=foreground)

    def apply(self, text: str, style: str) -> str:
        """Return ``text`` styled; plain or unknown styles are left as-is."""
        self.configure()
        try:
            role = Style(style)
        except ValueError:
            return text
        formatter = self._style.get(role)
        return formatter(text) if formatter and supports_color() else text


console = _Console()


def cprint(
    text: str | list[tuple[str, str]],
    style: str = Style.PLAIN,
    end: str = "\n",
    *,
    verbosity: Verbosity = Verbosity.NORMAL,
    min_verbosity: Verbosity = Verbosity.NORMAL,
) -> None:
    """Print text, or ``(segment, style)`` pairs, in Django management styles.

    Use ``Style.PLAIN`` for an unstyled segment.

    Examples::

        cprint("Failed", Style.ERROR)
        cprint([("Copied ", Style.SUCCESS), ("a.txt", Style.HIGHLIGHT)])
    """
    if verbosity < min_verbosity:
        return

    console.configure()
    segments = [(text, style)] if isinstance(text, str) else text
    print(
        "".join(console.apply(seg, seg_style) for seg, seg_style in segments), end=end
    )
