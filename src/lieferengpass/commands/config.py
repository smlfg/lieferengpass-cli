"""Unterkommando ``config``."""

from __future__ import annotations

import argparse

from ..output import emit_json

NAME = "config"


def add_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        NAME, help="Effektive Basis-URL, Cache-/State-Pfade und Bezugsdatum zeigen."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        dest="json",
        help="Genau ein JSON-Objekt ausgeben.",
    )
    parser.set_defaults(func=run)


def run(args: argparse.Namespace, ctx) -> int:
    settings = ctx.settings
    data = {
        "base_url": settings.base_url,
        "cache_dir": str(settings.cache_dir),
        "state_dir": str(settings.state_dir),
        "cache_ttl": settings.cache_ttl,
        "heute": settings.today.isoformat(),
    }
    if ctx.use_json:
        emit_json(data)
        return 0
    print(f"Basis-URL: {settings.base_url}")
    print(f"Cache: {settings.cache_dir}")
    print(f"State/Watchlist: {settings.state_dir}")
    print(f"Cache-Dauer: {settings.cache_ttl} s")
    print(f"Bezugsdatum: {settings.today.isoformat()}")
    return 0
