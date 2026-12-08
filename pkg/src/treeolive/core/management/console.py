# ramani: pkg/src/treeolive/core/management/console.py
"""Console helpers: Treeolive's color palette on top of Django's color support."""

from collections.abc import Callable
from enum import StrEnum

from django.core.management.color import supports_color
from django.utils.termcolors import make_style

from .base import Verbosity

__all__: list[str] = ["Style", "cprint", "styled"]


class Style(StrEnum):
    """Semantic style names. ``PLAIN`` applies no styling."""

    PLAIN = "plain"
    ERROR = "error"
    WARNING = "warning"
    SUCCESS = "success"
    INFO = "info"
    DEBUG = "debug"
    HIGHLIGHT = "highlight"


_FORMATTERS: dict[str, Callable[[str], str]] = {
    Style.ERROR: make_style(fg="red", opts=("bold",)),
    Style.WARNING: make_style(fg="yellow", opts=("bold",)),
    Style.SUCCESS: make_style(fg="green", opts=("bold",)),
    Style.INFO: make_style(fg="cyan", opts=("bold",)),
    Style.DEBUG: make_style(fg="magenta", opts=("bold",)),
    Style.HIGHLIGHT: make_style(fg="blue", opts=("bold",)),
}


def styled(
    text: str | list[tuple[str, str]],
    style: str = Style.PLAIN,
    *,
    color: bool | None = None,
) -> str:
    """Return text, or `(segment, style)` pairs, with ANSI styles; `color` defaults to the terminal's support.

    Plain and unknown styles are left as-is.

    Examples::

        styled("Failed", Style.ERROR)  # "\\x1b[31;1mFailed\\x1b[0m"
        styled([("Copied ", Style.SUCCESS), ("a.txt", Style.HIGHLIGHT)])
        styled("Failed", Style.ERROR, color=False)  # "Failed"
    """
    if color is None:
        color = supports_color()
    segments = [(text, style)] if isinstance(text, str) else text
    return "".join(
        _FORMATTERS[seg_style](seg) if color and seg_style in _FORMATTERS else seg
        for seg, seg_style in segments
    )


def cprint(
    text: str | list[tuple[str, str]],
    style: str = Style.PLAIN,
    end: str = "\n",
    *,
    verbosity: Verbosity = Verbosity.NORMAL,
    min_verbosity: Verbosity = Verbosity.NORMAL,
) -> None:
    """Print styled text outside a command (e.g. in the CLI entry point).

    Use ``Style.PLAIN`` for an unstyled segment. Inside a command, use `self.log()`.

    Examples::

        cprint("Failed", Style.ERROR)
        cprint([("Copied ", Style.SUCCESS), ("a.txt", Style.HIGHLIGHT)])
    """
    if verbosity < min_verbosity:
        return
    print(styled(text, style), end=end)
