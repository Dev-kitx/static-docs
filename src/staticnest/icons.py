"""Inline SVG icons from the vendored Lucide set."""

from __future__ import annotations

from functools import lru_cache
from importlib import resources
import re

ICON_TOKEN_RE = re.compile(r"\{\{ icon:([a-z0-9-]+) \}\}")


def _icon_root():
    return resources.files("staticnest") / "vendor" / "lucide" / "icons"


@lru_cache(maxsize=None)
def icon_names() -> frozenset[str]:
    return frozenset(
        entry.name.removesuffix(".svg") for entry in _icon_root().iterdir() if entry.name.endswith(".svg")
    )


@lru_cache(maxsize=None)
def render_icon(name: str) -> str:
    """Return the inline SVG for a bundled icon, or raise ValueError if it is unknown."""
    if name not in icon_names():
        available = ", ".join(sorted(icon_names()))
        raise ValueError(f"Unknown icon '{name}'. Available icons: {available}")
    source = (_icon_root() / f"{name}.svg").read_text()
    svg = " ".join(source[source.index("<svg") :].split())
    return svg.replace("<svg", '<svg aria-hidden="true"', 1)


def expand_icons(template: str) -> str:
    """Replace ``{{ icon:name }}`` placeholders in a built-in template."""
    return ICON_TOKEN_RE.sub(lambda match: render_icon(match.group(1)), template)
