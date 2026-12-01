"""Unterkommando ``watch``."""

from __future__ import annotations

import argparse

from ..errors import AppError
from ..model import to_german_date
from ..output import emit_json
from ..search import filter_meldungen, sort_by_letzte
from ..source import load_meldungen
from ..state import load_watch, save_watch

NAME = "watch"

AKTIONEN = ("add", "list", "remove")


def add_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        NAME,
        help="Watchlist verwalten oder auf neue/beendete Engpässe prüfen.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="json",
        help="Genau ein JSON-Objekt ausgeben.",
    )
    parser.add_argument(
        "aktion",
        nargs="?",
        metavar="AKTION",
        help="add, list oder remove; ohne Aktion wird geprüft.",
    )
    parser.add_argument("name", nargs="?", metavar="NAME", help="Eintrag für add/remove.")
    parser.set_defaults(func=run)


def _require_name(args: argparse.Namespace, aktion: str) -> str:
    if not args.name:
        raise AppError(
            2,
            f"Für `watch {aktion}` fehlt der Name. "
            f"Nächster Schritt: lieferengpass watch {aktion} <Begriff>.",
        )
    return args.name.strip()


def _render_ended(record: dict) -> str:
    return (
        f"{record.get('arzneimittel') or 'unbekannt'} "
        f"(Meldung {record.get('bearbeitungsnummer') or 'unbekannt'}), "
        f"Ende: {to_german_date(record.get('ende', '')) or 'unbekannt'}"
    )


def run(args: argparse.Namespace, ctx) -> int:
    settings = ctx.settings
    eintraege = load_watch(settings)
    aktion = (args.aktion or "").strip().lower()

    if aktion and aktion not in AKTIONEN:
        raise AppError(
            2,
            f"Unbekannte Watch-Aktion: {args.aktion}. "
            "Nächster Schritt: `lieferengpass watch add|list|remove <Begriff>` "
            "oder `lieferengpass watch`.",
        )

    if aktion == "add":
        name = _require_name(args, "add")
        eintraege.setdefault(name, {"seen": {}})
        save_watch(settings, eintraege)
        namen = list(eintraege)
        if ctx.use_json:
            emit_json({"gespeichert": name, "watchlist": namen})
        else:
            print(f"Watchlist-Eintrag gespeichert: {name}")
        return 0

    if aktion == "list":
        namen = list(eintraege)
        if ctx.use_json:
            emit_json({"watchlist": namen})
        elif not namen:
            print(
                "Watchlist ist leer. Nächster Schritt: "
                'lieferengpass watch add "Amoxicillin".'
            )
        else:
            print("Watchlist:")
            for name in namen:
                print(f" - {name}")
        return 0

    if aktion == "remove":
        name = _require_name(args, "remove")
        target = next(
            (key for key in eintraege if key.casefold() == name.casefold()), None
        )
        if target is not None:
            del eintraege[target]
            save_watch(settings, eintraege)
        namen = list(eintraege)
        if ctx.use_json:
            emit_json({"entfernt": name, "watchlist": namen})
        else:
            print(f"Watchlist-Eintrag entfernt: {name}")
        return 0

    return _check(settings, eintraege, ctx)


def _check(settings, eintraege: dict[str, dict], ctx) -> int:
    if not eintraege:
        if ctx.use_json:
            emit_json(
                {
                    "watchlist": [],
                    "anzahl": 0,
                    "neu": 0,
                    "beendet": 0,
                    "eintraege": [],
                }
            )
        else:
            print(
                "Watchlist ist leer. Nächster Schritt: "
                'lieferengpass watch add "Amoxicillin".'
            )
        return 0

    meldungen = load_meldungen(settings)
    ausgabe = []
    gesamt = neu_gesamt = beendet_gesamt = 0

    for name, entry in eintraege.items():
        seen_before: dict[str, dict] = entry.get("seen", {})
        treffer = sort_by_letzte(filter_meldungen(meldungen, begriff=name))
        current: dict[str, dict] = {}
        neu = []
        for meldung in treffer:
            current[meldung.bearbeitungsnummer] = meldung.to_state()
            if meldung.bearbeitungsnummer not in seen_before:
                neu.append(meldung)
        beendet = [
            record
            for nummer, record in seen_before.items()
            if nummer not in current
        ]
        entry["seen"] = current
        gesamt += len(treffer)
        neu_gesamt += len(neu)
        beendet_gesamt += len(beendet)
        ausgabe.append(
            {
                "begriff": name,
                "treffer": treffer,
                "neu": neu,
                "beendet": beendet,
            }
        )

    save_watch(settings, eintraege)

    if ctx.use_json:
        emit_json(
            {
                "watchlist": list(eintraege),
                "anzahl": gesamt,
                "neu": neu_gesamt,
                "beendet": beendet_gesamt,
                "eintraege": [
                    {
                        "begriff": item["begriff"],
                        "treffer": [m.to_dict() for m in item["treffer"]],
                        "neu": [m.to_dict() for m in item["neu"]],
                        "beendet": item["beendet"],
                    }
                    for item in ausgabe
                ],
            }
        )
        return 0

    lines: list[str] = []
    for index, item in enumerate(ausgabe):
        if index:
            lines.append("")
        lines.append(f"Watchlist: {item['begriff']}")
        lines.append(f"Treffer: {len(item['treffer'])}")
        lines.append(
            f"Neu: {len(item['neu'])} | Beendet: {len(item['beendet'])}"
        )
        for meldung in item["neu"]:
            lines.append(f"[neu] {meldung.kurz()}")
        for record in item["beendet"]:
            lines.append(f"[beendet] {_render_ended(record)}")
    print("\n".join(lines))
    return 0
