"""Unterkommando ``suche``."""

from __future__ import annotations

import argparse

from ..errors import AppError
from ..model import Meldung, to_german_date
from ..output import emit_json
from ..search import (
    filter_meldungen,
    make_cutoff,
    sort_by_letzte,
    suggest,
)
from ..source import load_meldungen
from ..state import save_last_search

NAME = "suche"


def add_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        NAME, help="Suche nach Name, Wirkstoff, PZN oder ATC und filtere."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="json",
        help="Genau ein JSON-Objekt ausgeben.",
    )
    parser.add_argument("begriff", nargs="?", help="Freitext in Name/Wirkstoff.")
    parser.add_argument("--wirkstoff", help="Wirkstoff enthält TEXT.")
    parser.add_argument("--pzn", help="Exakte 8-stellige PZN.")
    parser.add_argument("--atc", help="ATC-Code beginnt mit PRAEFIX.")
    parser.add_argument(
        "--krankenhaus",
        action="store_true",
        help="Nur krankenhausrelevante Meldungen.",
    )
    parser.add_argument(
        "--klassifikation",
        help="versorgungsrelevant oder versorgungskritisch.",
    )
    parser.add_argument("--grund", help="produktion oder sonstige.")
    parser.add_argument("--seit", help="Letzte Meldung ab JJJJ-MM-TT.")
    parser.add_argument("--tage", type=int, help="Letzte Meldung der letzten N Tage.")
    parser.add_argument(
        "--neu", action="store_true", help="Nur Erstmeldungen."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Höchstens N Treffer (0 = alle).",
    )
    parser.set_defaults(func=run)


def _limit(value: int) -> int | None:
    if value < 0:
        raise AppError(
            2,
            f"Ungültiger Wert für --limit: {value}. "
            "Nächster Schritt: 0 oder eine positive Zahl angeben.",
        )
    return None if value == 0 else value


KLASSIFIKATION_WERTE = ("versorgungsrelevant", "versorgungskritisch")
GRUND_WERTE = ("produktion", "produktionsproblem", "sonstige")


def _validate_filters(args: argparse.Namespace) -> None:
    if args.klassifikation is not None:
        wert = args.klassifikation.strip().casefold()
        if wert not in KLASSIFIKATION_WERTE:
            raise AppError(
                2,
                f"Ungültiger Wert für --klassifikation: {args.klassifikation}. "
                "Nächster Schritt: versorgungsrelevant oder versorgungskritisch "
                "angeben.",
            )
    if args.grund is not None:
        wert = args.grund.strip().casefold()
        if wert not in GRUND_WERTE:
            raise AppError(
                2,
                f"Ungültiger Wert für --grund: {args.grund}. "
                "Nächster Schritt: produktion, produktionsproblem oder sonstige "
                "angeben.",
            )
    if args.pzn is not None:
        wert = args.pzn.strip()
        if len(wert) != 8 or not wert.isdigit():
            raise AppError(
                2,
                f"Ungültige PZN: {args.pzn} (erwartet 8 Ziffern). "
                "Nächster Schritt: eine 8-stellige PZN angeben.",
            )


def _render(meldung: Meldung, nummer: int) -> list[str]:
    return [
        f"{nummer}) {meldung.arzneimittel}",
        "Wirkstoff: "
        f"{meldung.wirkstoffe or 'unbekannt'} | "
        f"ATC {meldung.atc or 'unbekannt'} | "
        f"PZN {meldung.pzn or 'unbekannt'}",
        f"Beginn: {to_german_date(meldung.beginn) or 'unbekannt'} | "
        f"Voraussichtliches Ende: {to_german_date(meldung.ende) or 'unbekannt'}",
        f"Meldung {meldung.bearbeitungsnummer} | "
        f"Grund: {meldung.grund or meldung.art_des_grundes or 'unbekannt'}",
    ]


def run(args: argparse.Namespace, ctx) -> int:
    _validate_filters(args)
    settings = ctx.settings
    meldungen = load_meldungen(settings)
    cutoff = make_cutoff(seit=args.seit, tage=args.tage, today=settings.today)
    treffer = filter_meldungen(
        meldungen,
        begriff=args.begriff,
        wirkstoff=args.wirkstoff,
        pzn=args.pzn,
        atc=args.atc,
        krankenhaus=args.krankenhaus,
        klassifikation=args.klassifikation,
        grund=args.grund,
        cutoff=cutoff,
        cutoff_field="letzte_meldung",
        neu=args.neu,
    )
    treffer = sort_by_letzte(treffer)
    limit = _limit(args.limit)
    if limit is not None:
        treffer = treffer[:limit]
    save_last_search(settings, treffer)

    if ctx.use_json:
        emit_json({"anzahl": len(treffer), "treffer": [m.to_dict() for m in treffer]})
        return 0

    lines = [f"Gefundene Engpässe: {len(treffer)}"]
    for nummer, meldung in enumerate(treffer, start=1):
        lines.extend(_render(meldung, nummer))
    if not treffer and args.begriff:
        vorschlag = suggest(args.begriff, meldungen)
        if vorschlag:
            lines.append(f"Meinten Sie: {vorschlag}?")
    print("\n".join(lines))
    return 0
