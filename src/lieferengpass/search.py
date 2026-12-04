"""Clientseitige Suche, Filter und Sortierung."""

from __future__ import annotations

import difflib
import unicodedata
from datetime import date, datetime, timedelta

from .errors import AppError
from .model import Meldung, pzn_matches


def fold(value: str) -> str:
    """Kleinschreibung ohne Akzente; ``ß`` wird zu ``ss``."""
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(char for char in text if not unicodedata.combining(char))
    return text.casefold().replace("ß", "ss")


def contains(haystack: str, needle: str) -> bool:
    return fold(needle) in fold(haystack)


def parse_iso_date(value: str, option: str) -> date:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise AppError(
            2,
            f"Ungültiges Datum für {option}: {value!r} (erwartet JJJJ-MM-TT). "
            "Nächster Schritt: Datum korrigieren.",
        ) from None


def make_cutoff(
    *, seit: str | None, tage: int | None, today: date
) -> date | None:
    cutoff: date | None = None
    if seit:
        cutoff = parse_iso_date(seit, "--seit")
    if tage is not None:
        if tage < 0:
            raise AppError(
                2,
                f"Ungültiger Wert für --tage: {tage}. "
                "Nächster Schritt: positive Zahl angeben.",
            )
        other = today - timedelta(days=tage)
        cutoff = other if cutoff is None else max(cutoff, other)
    return cutoff


def _grund_match(meldung: Meldung, grund: str) -> bool:
    wanted = fold(grund)
    actual = fold(meldung.art_des_grundes)
    if wanted.startswith("produk"):
        return "produktionsproblem" in actual
    if wanted.startswith("sonst"):
        return "sonstige" in actual
    return wanted in actual


def _klassifikation_match(meldung: Meldung, klassifikation: str) -> bool:
    wanted = fold(klassifikation)
    actual = fold(meldung.klassifikation)
    if "krit" in wanted:
        return "verskri" in actual
    if "relev" in wanted:
        return "versrel" in actual
    return wanted in actual


def filter_meldungen(
    meldungen: list[Meldung],
    *,
    begriff: str | None = None,
    wirkstoff: str | None = None,
    pzn: str | None = None,
    atc: str | None = None,
    krankenhaus: bool = False,
    klassifikation: str | None = None,
    grund: str | None = None,
    cutoff: date | None = None,
    cutoff_field: str = "letzte_meldung",
    neu: bool = False,
) -> list[Meldung]:
    result: list[Meldung] = []
    for meldung in meldungen:
        if begriff and not (
            contains(meldung.arzneimittel, begriff)
            or contains(meldung.wirkstoffe, begriff)
        ):
            continue
        if wirkstoff and not contains(meldung.wirkstoffe, wirkstoff):
            continue
        if pzn and not pzn_matches(meldung.pzn, pzn):
            continue
        if atc and not fold(meldung.atc).startswith(fold(atc.strip())):
            continue
        if krankenhaus and not meldung.krankenhausrelevant:
            continue
        if klassifikation and not _klassifikation_match(meldung, klassifikation):
            continue
        if grund and not _grund_match(meldung, grund):
            continue
        if neu and fold(meldung.meldungsart) != "erstmeldung":
            continue
        if cutoff is not None:
            value = getattr(meldung, cutoff_field)
            if not value or value < cutoff.isoformat():
                continue
        result.append(meldung)
    return result


def sort_by_letzte(meldungen: list[Meldung]) -> list[Meldung]:
    return sorted(
        meldungen,
        key=lambda m: (m.letzte_meldung or "", m.bearbeitungsnummer),
        reverse=True,
    )


def sort_by_erstmeldung(meldungen: list[Meldung]) -> list[Meldung]:
    return sorted(
        meldungen,
        key=lambda m: (m.erstmeldung or "", m.bearbeitungsnummer),
        reverse=True,
    )


def suggest(begriff: str, meldungen: list[Meldung]) -> str | None:
    if not begriff.strip():
        return None
    candidates: dict[str, str] = {}
    for meldung in meldungen:
        for value in (meldung.arzneimittel, meldung.wirkstoffe):
            if value:
                candidates.setdefault(fold(value), value)
    matches = difflib.get_close_matches(
        fold(begriff), list(candidates), n=1, cutoff=0.6
    )
    if not matches:
        return None
    return candidates[matches[0]]
