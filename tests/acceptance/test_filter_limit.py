import pytest

from helpers import REPO, FakeServer, environment, home_dir, json_object, run_tool, source_spec

seite_groesse = 5
FILTER_FIXTURE = "tests/fixtures/ux/lieferengpass_filter.csv"
DATUM_FIXTURE = "tests/fixtures/ux/lieferengpass_datum.csv"

FILTER = [
    pytest.param(["--grund", "produktionsproblem"], "grund", id="grund"),
    pytest.param(["--krankenhaus"], "krankenhaus", id="krankenhaus"),
    pytest.param(
        ["--klassifikation", "versorgungsrelevant"],
        "klassifikation",
        id="klassifikation",
    ),
    pytest.param(["--wirkstoff", "Filterwirkstoff"], "wirkstoff", id="wirkstoff"),
    pytest.param(["Filtermed"], "begriff", id="begriff"),
    pytest.param(
        ["--tage", "7", "--grund", "produktionsproblem"], "tage", id="tage"
    ),
]


@pytest.mark.parametrize("argumente,art", FILTER)
def test_filter_vor_limit_liefert_genau_drei_passende_treffer(argumente, art):
    spec = source_spec(FILTER_FIXTURE)
    with home_dir() as home, FakeServer(spec, REPO) as server:
        env = environment(server, home)
        result = run_tool(
            ["suche", *argumente, "--limit", "3", "--json"], env
        )
        data = json_object(result)
        assert result.returncode == 0
        assert data["anzahl"] == 3, data
        assert len(data["treffer"]) == 3, data
        for treffer in data["treffer"]:
            if art == "grund":
                assert treffer["art_des_grundes"] == "Produktionsproblem"
            elif art == "krankenhaus":
                assert treffer["krankenhausrelevant"] is True
            elif art == "klassifikation":
                assert "versrel" in treffer["klassifikation"]
            elif art == "wirkstoff":
                assert "Filterwirkstoff" in treffer["wirkstoffe"]
            elif art == "begriff":
                assert "Filtermed" in treffer["arzneimittel"]
            elif art == "tage":
                assert treffer["art_des_grundes"] == "Produktionsproblem"
                assert treffer["letzte_meldung"] >= "2026-11-24"


def test_datum_filter_ueber_zwei_seiten_vor_limit():
    spec = source_spec(DATUM_FIXTURE)
    with home_dir() as home, FakeServer(spec, REPO) as server:
        env = environment(server, home)
        result = run_tool(
            ["suche", "--tage", "7", "--limit", "3", "--json"], env
        )
        data = json_object(result)
        assert result.returncode == 0
        assert data["anzahl"] == 3, data
        assert len(data["treffer"]) == 3, data
        assert all(
            treffer["letzte_meldung"] >= "2026-11-24"
            for treffer in data["treffer"]
        ), data


def test_seit_filter_vor_limit_liefert_genau_drei_passende_treffer():
    spec = source_spec(DATUM_FIXTURE)
    with home_dir() as home, FakeServer(spec, REPO) as server:
        env = environment(server, home)
        result = run_tool(
            ["suche", "--seit", "2026-11-28", "--limit", "3", "--json"], env
        )
        data = json_object(result)
        assert result.returncode == 0
        assert data["anzahl"] == 3, data
        assert len(data["treffer"]) == 3, data
        assert all(
            treffer["letzte_meldung"] >= "2026-11-28"
            for treffer in data["treffer"]
        ), data
