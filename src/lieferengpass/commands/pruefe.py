"""Unterkommando ``pruefe``."""

from __future__ import annotations

import argparse

from ..model import to_german_date
from ..output import emit_json
from ..search import filter_meldungen, sort_by_letzte, suggest
from ..source import load_meldungen

NAME = "pruefe"


def add_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        NAME, help="Kurzcheck: ist ein Medikament oder Wirkstoff betroffen?"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="json",
        help="Genau ein JSON-Objekt ausgeben.",
    )
    parser.add_argument("name", metavar="NAME_ODER_PZN", help="Name, Wirkstoff oder PZN.")
    parser.set_defaults(func=run)


def run(args: argparse.Namespace, ctx) -> int:
    settings = ctx.settings
    meldungen = load_meldungen(settings)
    begriff = args.name.strip()
    if begriff.isdigit() and len(begriff) == 8:
        treffer = filter_meldungen(meldungen, pzn=begriff)
    else:
        treffer = filter_meldungen(meldungen, begriff=begriff)
    treffer = sort_by_letzte(treffer)

    if ctx.use_json:
        emit_json(
            {
                "betroffen": bool(treffer),
                "suchbegriff": args.name,
                "anzahl": len(treffer),
                "meldungen": [m.to_dict() for m in treffer],
            }
        )
        return 0

    lines = [
        f"Betroffen: {'ja' if treffer else 'nein'}",
        f"Suchbegriff: {args.name}",
        f"Gefundene Meldungen: {len(treffer)}",
    ]
    for meldung in treffer:
        lines.append(
            f"{meldung.arzneimittel} ({meldung.wirkstoffe or 'Wirkstoff unbekannt'}), "
            f"voraussichtliches Ende: {to_german_date(meldung.ende) or 'unbekannt'} "
            f"(Meldung {meldung.bearbeitungsnummer})"
        )
    if not treffer:
        vorschlag = suggest(begriff, meldungen)
        if vorschlag:
            lines.append(f"Meinten Sie: {vorschlag}?")
        else:
            lines.append(
                "Nächster Schritt: Schreibweise prüfen oder "
                "`lieferengpass suche <Begriff>` nutzen."
            )
    print("\n".join(lines))
    return 0
