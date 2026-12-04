"""Datenmodell einer Lieferengpassmeldung."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

EMPTY_VALUES = {"", "n/a", "na", "-", "—", "keine angabe"}


def clean(value: str | None) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text.casefold() in EMPTY_VALUES:
        return ""
    return text


def to_iso(value: str | None) -> str:
    """Wandelt ``TT.MM.JJJJ`` in ``JJJJ-MM-TT``; leer bleibt leer."""
    text = clean(value)
    if not text:
        return ""
    for template in ("%d.%m.%Y", "%d.%m.%y"):
        try:
            return datetime.strptime(text, template).date().isoformat()
        except ValueError:
            continue
    try:
        return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
    except ValueError:
        return ""


def to_german_date(value: str) -> str:
    """Wandelt ``JJJJ-MM-TT`` in ``TT.MM.JJJJ``; Unbekanntes bleibt leer."""
    text = (value or "").strip()
    try:
        return datetime.strptime(text, "%Y-%m-%d").strftime("%d.%m.%Y")
    except ValueError:
        return text


def pzn_values(value: str) -> list[str]:
    """Zerlegt eine PZN-Spalte in ihre einzelnen PZN (eine Meldung kann mehrere haben)."""
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def pzn_matches(value: str, wanted: str) -> bool:
    wanted = (wanted or "").strip()
    return bool(wanted) and wanted in pzn_values(value)


def merge_pzn(first: str, second: str) -> str:
    values = pzn_values(first)
    for pzn in pzn_values(second):
        if pzn not in values:
            values.append(pzn)
    return ", ".join(values)


@dataclass(frozen=True)
class Meldung:
    pzn: str
    bearbeitungsnummer: str
    meldungsart: str
    beginn: str
    ende: str
    letzte_meldung: str
    erstmeldung: str
    art_des_grundes: str
    arzneimittel: str
    atc: str
    wirkstoffe: str
    krankenhausrelevant: bool
    zulassungsinhaber: str
    grund: str
    anmerkung_zum_grund: str
    alternativpraeparat: str
    darreichungsform: str
    klassifikation: str

    def to_dict(self) -> dict:
        return {
            "pzn": self.pzn,
            "bearbeitungsnummer": self.bearbeitungsnummer,
            "meldungsart": self.meldungsart,
            "beginn": self.beginn,
            "ende": self.ende,
            "letzte_meldung": self.letzte_meldung,
            "erstmeldung": self.erstmeldung,
            "art_des_grundes": self.art_des_grundes,
            "arzneimittel": self.arzneimittel,
            "atc": self.atc,
            "wirkstoffe": self.wirkstoffe,
            "krankenhausrelevant": self.krankenhausrelevant,
            "zulassungsinhaber": self.zulassungsinhaber,
            "grund": self.grund,
            "anmerkung_zum_grund": self.anmerkung_zum_grund,
            "alternativpraeparat": self.alternativpraeparat,
            "darreichungsform": self.darreichungsform,
            "klassifikation": self.klassifikation,
        }

    def to_state(self) -> dict:
        """Verkürzter Datensatz für die Watchlist (ohne Kontaktdaten)."""
        return {
            "bearbeitungsnummer": self.bearbeitungsnummer,
            "arzneimittel": self.arzneimittel,
            "wirkstoffe": self.wirkstoffe,
            "ende": self.ende,
            "letzte_meldung": self.letzte_meldung,
        }

    @classmethod
    def from_state(cls, data: dict) -> dict:
        return {
            "bearbeitungsnummer": clean(data.get("bearbeitungsnummer")),
            "arzneimittel": clean(data.get("arzneimittel")),
            "wirkstoffe": clean(data.get("wirkstoffe")),
            "ende": clean(data.get("ende")),
            "letzte_meldung": clean(data.get("letzte_meldung")),
        }

    def kurz(self) -> str:
        return (
            f"{self.arzneimittel} (Meldung {self.bearbeitungsnummer}), "
            f"Ende: {to_german_date(self.ende) or 'unbekannt'}"
        )
