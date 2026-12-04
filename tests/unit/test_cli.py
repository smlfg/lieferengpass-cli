import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def _env(**extra: str) -> dict[str, str]:
    home = Path(tempfile.mkdtemp(prefix="cli-home-", dir=str(REPO / "scratch" / "tmp")))
    env = {
        "HOME": str(home),
        "XDG_CACHE_HOME": str(home / "cache"),
        "XDG_STATE_HOME": str(home / "state"),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": str(REPO / "src"),
        "LANG": "C.UTF-8",
    }
    env.update(extra)
    return env


def _run(args, **extra):
    return subprocess.run(
        [sys.executable, "-m", "lieferengpass", *args],
        cwd=str(REPO),
        env=_env(**extra),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=60,
    )


def test_help_und_version_enden_mit_exit_0():
    for args in (["--help"], ["--version"], ["suche", "--help"]):
        result = _run(args)
        assert result.returncode == 0, result.stderr
        assert "Traceback" not in result.stderr


def test_ungueltige_base_url_ist_sauberer_fehler():
    result = _run(["--json", "config"], LIEFERENGPASS_BASE_URL="keine-url")
    assert result.returncode == 2
    assert "Traceback" not in result.stderr
    data = json.loads(result.stdout)
    assert data["exit"] == 2


def test_netzfehler_wird_quelle_nicht_lesbar_ohne_traceback():
    result = _run(
        ["suche", "Amoxicillin"],
        LIEFERENGPASS_BASE_URL="http://127.0.0.1:1",
        LIEFERENGPASS_CACHE_TTL="0",
    )
    assert result.returncode == 3, result.stderr
    text = (result.stdout + result.stderr).lower()
    assert "quelle" in text
    assert "lieferengpass" in text
    assert "traceback" not in text


def test_usage_fehler_mit_json_ist_ein_json_objekt():
    result = _run(["--json", "gibtsnicht"])
    assert result.returncode == 2
    assert "Traceback" not in result.stderr
    data = json.loads(result.stdout)
    assert data["exit"] == 2
    assert "fehler" in data


@pytest.mark.parametrize(
    "args",
    [
        ["suche", "--klassifikation", "quatsch", "--limit", "0"],
        ["suche", "--grund", "quatsch", "--limit", "0"],
        ["suche", "--pzn", "abc", "--limit", "0"],
    ],
)
def test_ungueltige_filterwerte_sind_usage_fehler(args):
    result = _run(["--json", *args])
    assert result.returncode == 2, result.stderr
    assert "Traceback" not in result.stderr
    data = json.loads(result.stdout)
    assert data["exit"] == 2
    assert "nächster schritt" in data["fehler"].lower()


@pytest.mark.parametrize(
    "args",
    [["quatsch"], ["suche", "--quatsch"], ["pruefe"]],
)
def test_usage_fehler_nennen_den_naechsten_schritt(args):
    result = _run(args)
    text = (result.stdout or "") + (result.stderr or "")
    assert result.returncode == 2, text
    assert "Nächster Schritt" in text, text
    assert "--help" in text, text
    assert "Traceback" not in text
