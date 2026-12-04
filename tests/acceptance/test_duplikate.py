from helpers import (
    REPO,
    FakeServer,
    combined,
    environment,
    home_dir,
    json_object,
    run_tool,
    source_spec,
)

FIXTURE = "tests/fixtures/ux/lieferengpass_duplikate.csv"


def test_pruefe_zaehlt_eine_meldung_je_bearbeitungsnummer():
    with home_dir() as home, FakeServer(source_spec(FIXTURE), REPO) as server:
        result = run_tool(
            ["pruefe", "Amoxicillin", "--json"],
            environment(server, home),
        )
        data = json_object(result)
        assert result.returncode == 0, combined(result)
        assert data["anzahl"] == 2, data
        assert len(data["meldungen"]) == 2, data
        zahlen = [meldung["bearbeitungsnummer"] for meldung in data["meldungen"]]
        assert len(set(zahlen)) == 2, data


def test_watch_meldet_neue_bearbeitungsnummer_einmal():
    with home_dir() as home, FakeServer(source_spec(FIXTURE), REPO) as server:
        env = environment(server, home)
        add = run_tool(["watch", "add", "Amoxicillin", "--json"], env)
        assert add.returncode == 0, combined(add)
        result = run_tool(["watch", "--json"], env)
        data = json_object(result)
        assert result.returncode == 0, combined(result)
        assert data["anzahl"] == 2, data
        assert data["neu"] == 2, data
        begriff = data["eintraege"][0]
        assert len(begriff["treffer"]) == 2, data
        assert len(begriff["neu"]) == 2, data
        neu_zahlen = [meldung["bearbeitungsnummer"] for meldung in begriff["neu"]]
        assert len(set(neu_zahlen)) == 2, data
