"""Laufzeitkontext für Unterkommandos."""

from __future__ import annotations

from dataclasses import dataclass

from .source import Settings


@dataclass
class Context:
    settings: Settings
    use_json: bool
