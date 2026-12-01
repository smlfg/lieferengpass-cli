"""Lokaler Zustand: letzte Suche und Watchlist (0600/0700)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .errors import AppError
from .model import Meldung
from .source import Settings


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def write_json(path: Path, data: object) -> None:
    ensure_dir(path.parent)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        tmp.chmod(0o600)
    except OSError:
        pass
    os.replace(tmp, path)
    try:
        path.chmod(0o600)
    except OSError:
        pass


def read_json(path: Path) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError):
        raise AppError(
            2,
            f"Zustandsdatei unlesbar: {path}. "
            "Nächster Schritt: Datei prüfen oder löschen und erneut versuchen.",
        ) from None


def _last_search_path(settings: Settings) -> Path:
    return settings.state_dir / "last_search.json"


def _watch_path(settings: Settings) -> Path:
    return settings.state_dir / "watch.json"


def save_last_search(settings: Settings, meldungen: list[Meldung]) -> None:
    data = {
        "treffer": [
            {"bearbeitungsnummer": m.bearbeitungsnummer, "pzn": m.pzn}
            for m in meldungen
        ]
    }
    write_json(_last_search_path(settings), data)


def load_last_search(settings: Settings) -> list[dict]:
    data = read_json(_last_search_path(settings))
    if not isinstance(data, dict):
        return []
    treffer = data.get("treffer")
    if not isinstance(treffer, list):
        return []
    return [item for item in treffer if isinstance(item, dict)]


def load_watch(settings: Settings) -> dict[str, dict]:
    data = read_json(_watch_path(settings))
    if data is None:
        return {}
    if not isinstance(data, dict):
        return {}
    eintraege = data.get("eintraege")
    if not isinstance(eintraege, dict):
        return {}
    result: dict[str, dict] = {}
    for name, entry in eintraege.items():
        if not isinstance(name, str):
            continue
        if not isinstance(entry, dict):
            entry = {}
        seen = entry.get("seen")
        if not isinstance(seen, dict):
            seen = {}
        result[name] = {
            "seen": {
                str(key): Meldung.from_state(value)
                for key, value in seen.items()
                if isinstance(value, dict)
            }
        }
    return result


def save_watch(settings: Settings, eintraege: dict[str, dict]) -> None:
    write_json(_watch_path(settings), {"eintraege": eintraege})
