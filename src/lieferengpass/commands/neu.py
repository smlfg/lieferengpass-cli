"""Unterkommando ``neu``."""

from __future__ import annotations

import argparse

from ..errors import AppError
from ..model import to_german_date
from ..output import emit_json
from ..search import filter_meldungen, make_cutoff, sort_by_erstmeldung
from ..source import load_meldungen

NAME = "neu"


def add_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        NAME, help="Jüngste Erstmeldungen der letzten Tage anzeigen."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="json",
        help="Genau ein JSON-Objekt ausgeben.",
    )
    parser.add_argument(
        "--tage", type=int, default=7, help="Zeitraum in Tagen (Default 7)."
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


def run(args: argparse.Namespace, ctx) -> int:
    settings = ctx.settings
    meldungen = load_meldungen(settings)
    cutoff = make_cutoff(seit=None, tage=args.tage, today=settings.today)
    treffer = filter_meldungen(
        meldungen,
        cutoff=cutoff,
        cutoff_field="erstmeldung",
        neu=True,
    )
    treffer = sort_by_erstmeldung(treffer)
    limit = _limit(args.limit)
    if limit is not None:
        treffer = treffer[:limit]

    if ctx.use_json:
        emit_json(
            {
                "anzahl": len(treffer),
                "tage": args.tage,
                "meldungen": [m.to_dict() for m in treffer],
            }
        )
        return 0

    lines = [f"Neueste Erstmeldungen (letzte {args.tage} Tage): {len(treffer)}"]
    for nummer, meldung in enumerate(treffer, start=1):
        lines.append(f"{nummer}) {meldung.arzneimittel}")
        lines.append(
            f"Erstmeldung: {to_german_date(meldung.erstmeldung) or 'unbekannt'} | "
            f"Voraussichtliches Ende: {to_german_date(meldung.ende) or 'unbekannt'}"
        )
    if not treffer:
        lines.append(
            "Nächster Schritt: Zeitraum mit `lieferengpass neu --tage 30` erweitern."
        )
    print("\n".join(lines))
    return 0
