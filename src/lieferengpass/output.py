"""Kleine Ausgabe-Helfer."""

from __future__ import annotations

import json


def emit_json(data: object) -> None:
    print(json.dumps(data, ensure_ascii=False))
