"""Gemeinsame Helfer fuer die Akzeptanztests von lieferengpass-cli."""

from __future__ import annotations

import json
import os
import pty
import select
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HARNESS = REPO / "tests" / "harness"
FIXTURES = REPO / "tests" / "fixtures" / "ux"
TOOL = "lieferengpass"
HEUTE = "2026-12-01"

if str(HARNESS) not in sys.path:
    sys.path.insert(0, str(HARNESS))

from fake_server import FakeServer  # noqa: E402
from ux_session import strip_ansi  # noqa: E402
from ux_spec import Route, UxSpec, parse  # noqa: E402

CSV_HEADER = [
    "PZN",
    "ENR",
    "Bearbeitungsnummer",
    "Referenzierte Erstmeldung",
    "Meldungsart",
    "Beginn",
    "Ende",
    "Datum der letzten Meldung",
    "Art des Grundes",
    "Arzneimittlbezeichnung",
    "Atc Code",
    "Wirkstoffe",
    "Krankenhausrelevant",
    "Zulassungsinhaber",
    "Telefon",
    "E-Mail",
    "Grund",
    "Anm. zum Grund",
    "Alternativpräparat",
    "Datum der Erstmeldung",
    "Info an Fachkreise",
    "Darreichungsform",
    "klassifikation",
]


def spec() -> UxSpec:
    return parse(REPO / "docs" / "UX.md")


def source_spec(
    response: str = "tests/fixtures/ux/lieferengpass.csv",
    status: int = 200,
    content_type: str = "text/csv; charset=utf-8",
) -> UxSpec:
    return UxSpec(
        meta={
            "tool": TOOL,
            "install": "pipx install git+https://github.com/smlfg/lieferengpass-cli",
            "base_url_env": "LIEFERENGPASS_BASE_URL",
            "env": {"LIEFERENGPASS_HEUTE": HEUTE},
        },
        routes=[
            Route(
                method="GET",
                path="/public/csv",
                response=response,
                status=status,
                content_type=content_type,
            )
        ],
    )


def _scratch() -> Path:
    path = REPO / "scratch" / "tmp" / "acceptance"
    path.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def home_dir():
    path = Path(tempfile.mkdtemp(prefix="home-", dir=str(_scratch())))
    for relative in ("config", "cache", "state", "data"):
        (path / relative).mkdir(parents=True, exist_ok=True)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def environment(server: FakeServer, home: Path) -> dict[str, str]:
    return {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / "config"),
        "XDG_CACHE_HOME": str(home / "cache"),
        "XDG_STATE_HOME": str(home / "state"),
        "XDG_DATA_HOME": str(home / "data"),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": str(HARNESS),
        "PYTHONUNBUFFERED": "1",
        "TERM": "xterm-256color",
        "LANG": "C.UTF-8",
        "ACCEPTANCE_SANDBOX": "1",
        "LIEFERENGPASS_BASE_URL": server.base_url,
        "LIEFERENGPASS_HEUTE": HEUTE,
    }


def tool_command() -> list[str]:
    override = os.environ.get("LIEFERENGPASS_BIN")
    if override:
        return [override]
    found = shutil.which(TOOL)
    if found:
        return [found]
    return [sys.executable, "-m", TOOL]


def run_tool(args, env: dict[str, str], tty: bool = False):
    command = tool_command() + [str(item) for item in args]
    if tty:
        return _run_tty(command, env)
    try:
        return subprocess.run(
            command,
            cwd=str(REPO),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except FileNotFoundError as exc:
        return subprocess.CompletedProcess(command, 127, "", str(exc))


def _run_tty(command: list[str], env: dict[str, str]):
    master, slave = pty.openpty()
    process = subprocess.Popen(
        command,
        cwd=str(REPO),
        env=env,
        stdin=slave,
        stdout=slave,
        stderr=slave,
        close_fds=True,
    )
    os.close(slave)
    output = b""
    deadline = time.monotonic() + 60
    try:
        while True:
            if time.monotonic() > deadline:
                process.kill()
                break
            ready, _, _ = select.select([master], [], [], 0.1)
            if ready:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                output += chunk
            elif process.poll() is not None:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                output += chunk
    finally:
        os.close(master)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    text = strip_ansi(output.decode("utf-8", "replace"))
    return subprocess.CompletedProcess(command, process.returncode, text, "")


def combined(result) -> str:
    return (result.stdout or "") + (result.stderr or "")


def json_object(result) -> dict:
    text = (result.stdout or "").strip()
    if not text:
        raise AssertionError(
            f"kein JSON auf stdout (Exit {result.returncode}): {combined(result)!r}"
        )
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"stdout ist kein einzelnes JSON-Objekt: {text!r} ({exc})"
        ) from exc
    if not isinstance(data, dict):
        raise AssertionError(f"JSON ist kein Objekt: {data!r}")
    return data


def assert_no_traceback(result) -> None:
    text = combined(result)
    assert "Traceback (most recent call last)" not in text, text
