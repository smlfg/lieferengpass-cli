"""Kommandozeile für ``lieferengpass``."""

from __future__ import annotations

import argparse
import importlib
import json
import sys

from . import __version__
from .errors import AppError

COMMAND_MODULES: tuple[str, ...] = ("suche", "pruefe", "zeige", "neu", "watch", "config")

JSON_HELP = "Genau ein JSON-Objekt auf stdout (vor oder nach dem Unterkommando)."


class JsonArgumentParser(argparse.ArgumentParser):
    """argparse-Parser, der Usage-Fehler mit ``--json`` als JSON meldet."""

    def error(self, message: str) -> None:  # type: ignore[override]
        message = (
            f"{message} Nächster Schritt: `{self.prog} --help` zeigt die "
            "verfügbaren Befehle und Optionen."
        )
        if "--json" in sys.argv:
            print(json.dumps({"fehler": message, "exit": 2}, ensure_ascii=False))
            self.print_usage(sys.stderr)
        else:
            super().error(message)
        raise SystemExit(2)


def _load_command_modules() -> list:
    modules = []
    for name in COMMAND_MODULES:
        modules.append(importlib.import_module(f".commands.{name}", __package__))
    return modules


def build_parser() -> argparse.ArgumentParser:
    parser = JsonArgumentParser(
        prog="lieferengpass",
        description=(
            "Gemeldete Arzneimittel-Lieferengpässe aus der öffentlichen "
            "BfArM-Datenbank (PharmNet.Bund) im Terminal."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        dest="json",
        help=JSON_HELP,
    )
    subparsers = parser.add_subparsers(dest="command", metavar="BEFEHL")
    for module in _load_command_modules():
        module.add_parser(subparsers)
    return parser


def _use_json(args: argparse.Namespace) -> bool:
    return bool(getattr(args, "json", False)) or not sys.stdout.isatty()


def _report_error(error: AppError, use_json: bool) -> None:
    if use_json:
        print(
            json.dumps(
                {"fehler": error.message, "exit": error.code},
                ensure_ascii=False,
            )
        )
    else:
        print(error.message, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # --help/--version/Usage
        return int(exc.code or 0)

    if not getattr(args, "command", None):
        parser.print_help()
        return 0

    use_json = _use_json(args)
    try:
        from .context import Context
        from .source import load_settings

        settings = load_settings()
        context = Context(settings=settings, use_json=use_json)
        return int(args.func(args, context) or 0)
    except AppError as error:
        _report_error(error, use_json)
        return error.code
    except (KeyboardInterrupt, EOFError):
        print("Abgebrochen. Nächster Schritt: Befehl erneut ausführen.", file=sys.stderr)
        return 130
    except BrokenPipeError:
        return 0
    except Exception as error:  # noqa: BLE001 - nie Tracebacks nach außen
        message = (
            f"Unerwarteter Fehler: {error}. "
            "Nächster Schritt: erneut versuchen oder `lieferengpass --help` lesen."
        )
        if use_json:
            print(json.dumps({"fehler": message, "exit": 1}, ensure_ascii=False))
        else:
            print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
