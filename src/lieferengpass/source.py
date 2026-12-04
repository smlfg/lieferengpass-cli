"""Abruf, Cache und Parser der BfArM-Lieferengpass-CSV."""

from __future__ import annotations

import csv
import hashlib
import io
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__
from .errors import AppError
from .model import Meldung, clean, merge_pzn, to_iso

DEFAULT_BASE_URL = (
    "https://anwendungen.pharmnet-bund.de/lieferengpassmeldungen"
)
USER_AGENT = (
    f"lieferengpass-cli/{__version__} "
    "(+https://github.com/smlfg/lieferengpass-cli)"
)
DEFAULT_CACHE_TTL = 900
TIMEOUT = 20.0
HINT_PHRASES = (
    "zu viele treffer",
    "zu viele ergebnisse",
    "suche einschränken",
    "suche einschraenken",
    "eingabefehler",
)

REQUIRED_COLUMNS = (
    "PZN",
    "Bearbeitungsnummer",
    "Arzneimittlbezeichnung",
    "Wirkstoffe",
    "Datum der letzten Meldung",
)


def _source_error(message: str) -> AppError:
    return AppError(
        3,
        f"{message} Nächster Schritt: Verbindung prüfen und mit "
        "`lieferengpass config` erneut versuchen.",
    )


def _data_error(message: str) -> AppError:
    return AppError(
        3,
        f"Quelle meldet keinen verwertbaren Datensatz: {message} "
        "Nächster Schritt: Suche einschränken oder später mit "
        "`lieferengpass suche` erneut versuchen.",
    )


@dataclass(frozen=True)
class Settings:
    base_url: str
    cache_dir: Path
    state_dir: Path
    cache_ttl: int
    today: date


def _home() -> Path:
    return Path(os.path.expanduser("~"))


def _xdg(env_name: str, fallback: Path) -> Path:
    value = os.environ.get(env_name)
    if value:
        return Path(os.path.expanduser(value))
    return fallback


def _parse_today(value: str | None) -> date:
    if not value:
        return date.today()
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise AppError(
            2,
            f"Ungültiges LIEFERENGPASS_HEUTE: {value!r} (erwartet JJJJ-MM-TT). "
            "Nächster Schritt: Variable korrigieren oder entfernen.",
        ) from None


def _parse_ttl(value: str | None) -> int:
    if value is None or value.strip() == "":
        return DEFAULT_CACHE_TTL
    try:
        ttl = int(value.strip())
    except ValueError:
        raise AppError(
            2,
            f"Ungültiges LIEFERENGPASS_CACHE_TTL: {value!r} (erwartet ganze "
            "Sekunden). Nächster Schritt: Variable korrigieren oder entfernen.",
        ) from None
    if ttl < 0:
        raise AppError(
            2,
            "Ungültiges LIEFERENGPASS_CACHE_TTL: darf nicht negativ sein. "
            "Nächster Schritt: Variable korrigieren oder entfernen.",
        )
    return ttl


def _validate_base_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise AppError(
            2,
            f"Ungültige LIEFERENGPASS_BASE_URL: {value!r} (erwartet http(s)-URL). "
            "Nächster Schritt: Variable korrigieren oder entfernen.",
        )
    return value.rstrip("/")


def load_settings() -> Settings:
    base = _validate_base_url(
        os.environ.get("LIEFERENGPASS_BASE_URL", DEFAULT_BASE_URL).strip()
        or DEFAULT_BASE_URL
    )
    cache_dir = Path(
        os.environ.get("LIEFERENGPASS_CACHE_DIR")
        or (_xdg("XDG_CACHE_HOME", _home() / ".cache") / "lieferengpass-cli")
    ).expanduser()
    state_dir = Path(
        os.environ.get("LIEFERENGPASS_STATE_DIR")
        or (_xdg("XDG_STATE_HOME", _home() / ".local" / "state") / "lieferengpass-cli")
    ).expanduser()
    return Settings(
        base_url=base,
        cache_dir=cache_dir,
        state_dir=state_dir,
        cache_ttl=_parse_ttl(os.environ.get("LIEFERENGPASS_CACHE_TTL")),
        today=_parse_today(os.environ.get("LIEFERENGPASS_HEUTE")),
    )


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def _write_private(path: Path, data: bytes) -> None:
    _ensure_dir(path.parent)
    path.write_bytes(data)
    try:
        path.chmod(0o600)
    except OSError:
        pass


def _cache_path(settings: Settings, url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return settings.cache_dir / f"meldungen-{digest}.csv"


def _fetch(settings: Settings, url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            status = getattr(response, "status", 200)
            content_type = response.headers.get_content_type()
            payload = response.read()
    except urllib.error.HTTPError as error:
        raise _source_error(
            f"Quelle nicht lesbar: HTTP {error.code} von {url}."
        ) from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        reason = getattr(error, "reason", error)
        raise _source_error(
            f"Quelle nicht lesbar: {reason} ({url})."
        ) from None
    if status != 200:
        raise _source_error(f"Quelle nicht lesbar: HTTP {status} von {url}.")
    if "csv" not in content_type and content_type not in {
        "text/plain",
        "application/octet-stream",
    }:
        raise _source_error(
            "Quelle nicht lesbar: unerwarteter Inhaltstyp "
            f"{content_type or 'unbekannt'} statt CSV."
        )
    return payload


def _decode(payload: bytes) -> str:
    if payload.startswith(b"\xef\xbb\xbf"):
        payload = payload[3:]
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError:
        return payload.decode("latin-1")


CONTACT_COLUMNS = ("Telefon", "E-Mail", "E-Mail-Adresse")


def sanitize_csv(payload: bytes) -> bytes:
    """Entfernt Telefon und E-Mail, bevor die CSV im Cache landet."""
    text = _decode(payload)
    stripped = text.lstrip("\ufeff \t\r\n")
    lines = stripped.splitlines()
    if not lines or not lines[0].strip().casefold().startswith("pzn"):
        return payload
    try:
        rows = list(csv.reader(io.StringIO(stripped), delimiter=";"))
    except csv.Error:
        return payload
    if not rows:
        return payload
    wanted = {name.casefold() for name in CONTACT_COLUMNS}
    contact = {
        index
        for index, name in enumerate(rows[0])
        if name.strip().casefold() in wanted
    }
    if not contact:
        return payload
    changed = False
    for row in rows[1:]:
        for index in contact:
            if index < len(row) and row[index].strip():
                row[index] = ""
                changed = True
    if not changed:
        return payload
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def _column_index(header: list[str], names: tuple[str, ...]) -> int | None:
    lowered = {name.strip().casefold(): index for index, name in enumerate(header)}
    for name in names:
        index = lowered.get(name.casefold())
        if index is not None:
            return index
    return None


def parse_csv(payload: bytes) -> list[Meldung]:
    text = _decode(payload)
    stripped = text.lstrip("\ufeff \t\r\n")
    first_line = stripped.splitlines()[0].strip() if stripped.splitlines() else ""
    lowered = stripped[:4000].casefold()
    hint = next((phrase for phrase in HINT_PHRASES if phrase in lowered), None)

    if not first_line.casefold().startswith("pzn"):
        if hint:
            raise _data_error(f"Hinweis der Quelle ({hint}).")
        raise _source_error(
            "Quelle nicht lesbar: CSV-Kopfzeile fehlt oder Inhalt ist HTML."
        )

    reader = csv.reader(io.StringIO(stripped), delimiter=";")
    try:
        header = next(reader)
    except StopIteration:
        raise _data_error("CSV ist leer.") from None

    indices = {
        "pzn": _column_index(header, ("PZN",)),
        "bearbeitungsnummer": _column_index(header, ("Bearbeitungsnummer",)),
        "meldungsart": _column_index(header, ("Meldungsart",)),
        "beginn": _column_index(header, ("Beginn",)),
        "ende": _column_index(header, ("Ende",)),
        "letzte_meldung": _column_index(
            header, ("Datum der letzten Meldung", "Letzte Meldung")
        ),
        "erstmeldung": _column_index(
            header, ("Datum der Erstmeldung", "Erstmeldung")
        ),
        "art_des_grundes": _column_index(header, ("Art des Grundes",)),
        "arzneimittel": _column_index(
            header, ("Arzneimittlbezeichnung", "Arzneimittelbezeichnung")
        ),
        "atc": _column_index(header, ("Atc Code", "ATC-Code", "ATC")),
        "wirkstoffe": _column_index(header, ("Wirkstoffe", "Wirkstoff")),
        "krankenhausrelevant": _column_index(
            header, ("Krankenhausrelevant",)
        ),
        "zulassungsinhaber": _column_index(header, ("Zulassungsinhaber",)),
        "grund": _column_index(header, ("Grund",)),
        "anmerkung_zum_grund": _column_index(
            header, ("Anm. zum Grund", "Anmerkung zum Grund")
        ),
        "alternativpraeparat": _column_index(
            header, ("Alternativpräparat", "Alternativpraeparat")
        ),
        "darreichungsform": _column_index(header, ("Darreichungsform",)),
        "klassifikation": _column_index(header, ("klassifikation",)),
    }
    missing = [
        column
        for column in REQUIRED_COLUMNS
        if _column_index(header, (column,)) is None
    ]
    if missing:
        raise _source_error(
            "Quelle nicht lesbar: CSV-Kopfzeile unvollständig (fehlt: "
            + ", ".join(missing)
            + ")."
        )

    def value(row: list[str], key: str) -> str:
        index = indices[key]
        if index is None or index >= len(row):
            return ""
        return clean(row[index])

    meldungen: list[Meldung] = []
    for row in reader:
        if not row or all(not str(cell).strip() for cell in row):
            continue
        if len(row) < len(header):
            row = row + [""] * (len(header) - len(row))
        meldungen.append(
            Meldung(
                pzn=value(row, "pzn"),
                bearbeitungsnummer=value(row, "bearbeitungsnummer"),
                meldungsart=value(row, "meldungsart"),
                beginn=to_iso(value(row, "beginn")),
                ende=to_iso(value(row, "ende")),
                letzte_meldung=to_iso(value(row, "letzte_meldung")),
                erstmeldung=to_iso(value(row, "erstmeldung")),
                art_des_grundes=value(row, "art_des_grundes"),
                arzneimittel=value(row, "arzneimittel"),
                atc=value(row, "atc"),
                wirkstoffe=value(row, "wirkstoffe"),
                krankenhausrelevant=value(row, "krankenhausrelevant").casefold()
                == "ja",
                zulassungsinhaber=value(row, "zulassungsinhaber"),
                grund=value(row, "grund"),
                anmerkung_zum_grund=value(row, "anmerkung_zum_grund"),
                alternativpraeparat=value(row, "alternativpraeparat"),
                darreichungsform=value(row, "darreichungsform"),
                klassifikation=value(row, "klassifikation"),
            )
        )
    meldungen = _dedupe_by_bearbeitungsnummer(meldungen)
    if not meldungen:
        raise _data_error("die CSV enthält keine Datenzeilen.")
    return meldungen


def _dedupe_by_bearbeitungsnummer(meldungen: list[Meldung]) -> list[Meldung]:
    """Fasst PZN-Zeilen derselben Meldung zu einem Eintrag zusammen."""
    result: list[Meldung] = []
    positions: dict[str, int] = {}
    for meldung in meldungen:
        key = meldung.bearbeitungsnummer
        if not key:
            result.append(meldung)
            continue
        position = positions.get(key)
        if position is None:
            positions[key] = len(result)
            result.append(meldung)
            continue
        existing = result[position]
        merged = merge_pzn(existing.pzn, meldung.pzn)
        if merged != existing.pzn:
            result[position] = replace(existing, pzn=merged)
    return result


def load_meldungen(settings: Settings) -> list[Meldung]:
    url = f"{settings.base_url}/public/csv"
    cache_path = _cache_path(settings, url)
    payload: bytes | None = None
    if cache_path.is_file():
        try:
            age = time.time() - cache_path.stat().st_mtime
        except OSError:
            age = settings.cache_ttl + 1
        if settings.cache_ttl > 0 and age <= settings.cache_ttl:
            try:
                payload = cache_path.read_bytes()
            except OSError:
                payload = None
    if payload is None:
        payload = sanitize_csv(_fetch(settings, url))
        try:
            _write_private(cache_path, payload)
        except OSError:
            pass
    else:
        cleaned = sanitize_csv(payload)
        if cleaned != payload:
            try:
                _write_private(cache_path, cleaned)
            except OSError:
                pass
            payload = cleaned
    return parse_csv(payload)
