import pytest

from helpers import (
    REPO,
    FakeServer,
    assert_no_traceback,
    combined,
    environment,
    home_dir,
    json_object,
    run_tool,
    source_spec,
)

HINWEIS = "tests/fixtures/ux/quelle_hinweis.html"

SUCHEN = [
    pytest.param(["suche", "GibtEsNicht"], None, id="suche"),
    pytest.param(["pruefe", "GibtEsNicht"], None, id="pruefe"),
    pytest.param(["neu", "--tage", "1"], None, id="neu"),
    pytest.param(
        ["watch"], ["watch", "add", "GibtEsNicht"], id="watch"
    ),
]


@pytest.mark.parametrize("args,prepare", SUCHEN)
def test_echte_leere_treffer_liefern_exit_0_und_anzahl_0(args, prepare):
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        env = environment(server, home)
        if prepare:
            prepared = run_tool([*prepare, "--json"], env)
            assert prepared.returncode == 0, combined(prepared)
        result = run_tool([*args, "--json"], env)
        data = json_object(result)
        assert result.returncode == 0, combined(result)
        assert data["anzahl"] == 0, data
        if "pruefe" in args:
            assert data["betroffen"] is False
        assert_no_traceback(result)


@pytest.mark.parametrize("args,prepare", SUCHEN)
def test_quellhinweis_im_200_body_ist_fehler_und_nie_anzahl_0(args, prepare):
    spec = source_spec(HINWEIS, status=200, content_type="text/html; charset=utf-8")
    with home_dir() as home, FakeServer(spec, REPO) as server:
        env = environment(server, home)
        if prepare:
            prepared = run_tool([*prepare, "--json"], env)
            assert prepared.returncode == 0, combined(prepared)
        result = run_tool([*args, "--json"], env)
        text = combined(result)
        assert result.returncode != 0, text
        assert '"anzahl"' not in (result.stdout or ""), text
        assert "keine neuen" not in text.lower(), text
        assert "quelle" in text.lower(), text
        assert "lieferengpass" in text.lower(), text
        assert_no_traceback(result)
