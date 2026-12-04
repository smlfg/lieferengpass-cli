"""Unterkommando ``zeige``."""

from __future__ import annotations

import argparse
import sys

from ..errors import AppError
from ..model import Meldung, pzn_matches, pzn_values, to_german_date
from ..output import emit_json
from ..source import load_meldungen
from ..state import load_last_search

NAME = "zeige"


def add_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        NAME, help="Zeigt eine Meldung (Nummer, Bearbeitungsnummer oder PZN)."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="json",
        help="Genau ein JSON-Objekt ausgeben.",
    )
    parser.add_argument(
        "kennung", metavar="KENNUNG", help="Nummer aus der letzten Suche, Bearbeitungsnummer oder PZN."
    )
    parser.add_argument(
        "--erster",
        action="store_true",
        help="Bei mehreren Treffern ohne Terminal den ersten nehmen.",
    )
    parser.set_defaults(func=run)


def _find(
    meldungen: list[Meldung], kennung: str, settings
) -> list[Meldung]:
    if kennung.isdigit() and len(kennung) == 8:
        return [m for m in meldungen if pzn_matches(m.pzn, kennung)]
    if kennung.isdigit():
        index = int(kennung)
        treffer = load_last_search(settings)
        if index < 1 or index > len(treffer):
            return []
        referenz = treffer[index - 1]
        nummer = str(referenz.get("bearbeitungsnummer", ""))
        pzn = str(referenz.get("pzn", ""))
        return [
            m
            for m in meldungen
            if m.bearbeitungsnummer == nummer
            and (
                not pzn
                or any(value in pzn_values(m.pzn) for value in pzn_values(pzn))
            )
        ]
    wanted = kennung.casefold()
    return [m for m in meldungen if m.bearbeitungsnummer.casefold() == wanted]


def _choose(candidates: list[Meldung], settings) -> Meldung:
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        lines = ["Mehrdeutige Kennung. Kandidaten:"]
        for nummer, meldung in enumerate(candidates, start=1):
            lines.append(
                f"  {nummer}) {meldung.arzneimittel} "
                f"(Meldung {meldung.bearbeitungsnummer}, PZN {meldung.pzn})"
            )
        lines.append(
            "Nächster Schritt: genauere Kennung angeben oder `--erster` nutzen."
        )
        raise AppError(2, "\n".join(lines))
    for nummer, meldung in enumerate(candidates, start=1):
        print(
            f"{nummer}) {meldung.arzneimittel} "
            f"(Meldung {meldung.bearbeitungsnummer}, PZN {meldung.pzn})",
            file=sys.stderr,
        )
    try:
        raw = input(f"Auswahl [1-{len(candidates)}]: ").strip()
    except EOFError:
        raise AppError(
            2,
            "Keine Auswahl getroffen. Nächster Schritt: `--erster` nutzen.",
        ) from None
    try:
        index = int(raw)
    except ValueError:
        index = 0
    if index < 1 or index > len(candidates):
        raise AppError(
            2,
            f"Ungültige Auswahl: {raw!r}. Nächster Schritt: erneut versuchen.",
        )
    return candidates[index - 1]


def _render(meldung: Meldung) -> list[str]:
    return [
        f"Meldung {meldung.bearbeitungsnummer}",
        f"Arzneimittel: {meldung.arzneimittel or 'unbekannt'}",
        f"Wirkstoff: {meldung.wirkstoffe or 'unbekannt'}",
        f"PZN: {meldung.pzn or 'unbekannt'}",
        f"ATC: {meldung.atc or 'unbekannt'}",
        f"Meldungsart: {meldung.meldungsart or 'unbekannt'}",
        f"Beginn: {to_german_date(meldung.beginn) or 'unbekannt'}",
        f"Voraussichtliches Ende: {to_german_date(meldung.ende) or 'unbekannt'}",
        f"Letzte Meldung: {to_german_date(meldung.letzte_meldung) or 'unbekannt'}",
        f"Erstmeldung: {to_german_date(meldung.erstmeldung) or 'unbekannt'}",
        f"Art des Grundes: {meldung.art_des_grundes or 'unbekannt'}",
        f"Grund: {meldung.grund or 'unbekannt'}",
        f"Anmerkung zum Grund: {meldung.anmerkung_zum_grund or 'keine'}",
        f"Alternativpräparat: {meldung.alternativpraeparat or 'keines gemeldet'}",
        f"Darreichungsform: {meldung.darreichungsform or 'unbekannt'}",
        f"Klassifikation: {meldung.klassifikation or 'unbekannt'}",
        "Krankenhausrelevant: " + ("ja" if meldung.krankenhausrelevant else "nein"),
        f"Zulassungsinhaber: {meldung.zulassungsinhaber or 'unbekannt'}",
    ]


def run(args: argparse.Namespace, ctx) -> int:
    settings = ctx.settings
    meldungen = load_meldungen(settings)
    candidates = _find(meldungen, args.kennung.strip(), settings)
    if not candidates:
        raise AppError(
            1,
            f"Nicht gefunden: {args.kennung}. Nächster Schritt: "
            "`lieferengpass suche <Begriff>` oder `lieferengpass neu`.",
        )
    if len(candidates) > 1:
        if args.erster:
            candidates = [candidates[0]]
        else:
            candidates = [_choose(candidates, settings)]
    meldung = candidates[0]

    if ctx.use_json:
        emit_json({"meldung": meldung.to_dict()})
        return 0
    print("\n".join(_render(meldung)))
    return 0
