import pytest

from helpers import (
    REPO,
    FakeServer,
    assert_no_traceback,
    combined,
    environment,
    home_dir,
    run_tool,
    source_spec,
)

FEHLERFORMEN = [
    pytest.param(404, "text/html; charset=utf-8", "", id="404"),
    pytest.param(410, "text/html; charset=utf-8", "", id="410"),
    pytest.param(302, "text/html; charset=utf-8", "", id="302"),
    pytest.param(
        200,
        "text/html; charset=utf-8",
        "tests/fixtures/ux/quelle_fehler.html",
        id="text/html",
    ),
]

HAUPTABRUF = [
    pytest.param(["suche"], id="suche"),
    pytest.param(["pruefe", "Amoxicillin"], id="pruefe"),
    pytest.param(["neu", "--tage", "7"], id="neu"),
    pytest.param(["zeige", "LE2026004288"], id="zeige"),
]


@pytest.mark.parametrize("status,content_type,response", FEHLERFORMEN)
@pytest.mark.parametrize("args", HAUPTABRUF)
def test_hauptabruf_nicht_lesbar_liefert_exit_3(status, content_type, response, args):
    spec = source_spec(response=response, status=status, content_type=content_type)
    with home_dir() as home, FakeServer(spec, REPO) as server:
        result = run_tool(args, environment(server, home), tty=True)
        text = combined(result)
        assert result.returncode == 3, text
        assert "quelle" in text.lower(), text
        assert "lieferengpass" in text.lower(), text
        assert_no_traceback(result)


def test_unbekannte_bearbeitungsnummer_liefert_exit_1_und_naechsten_schritt():
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        result = run_tool(
            ["zeige", "LE9999999999"], environment(server, home), tty=True
        )
        text = combined(result)
        assert result.returncode == 1, text
        assert "nicht gefunden" in text.lower(), text
        assert "lieferengpass suche" in text.lower(), text
        assert_no_traceback(result)


def test_unbekannte_pzn_bei_pruefe_ist_kein_quellenfehler():
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        result = run_tool(
            ["pruefe", "99999999"], environment(server, home), tty=True
        )
        text = combined(result)
        assert result.returncode == 0, text
        assert "betroffen: nein" in text.lower(), text
        assert_no_traceback(result)
