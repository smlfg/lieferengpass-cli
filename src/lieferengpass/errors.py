"""Einheitliche fachliche Fehler mit Exit-Code und nächstem Schritt."""

from __future__ import annotations


class AppError(Exception):
    """Fachlicher Fehler; ``code`` ist der Prozess-Exit-Code."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
