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


def _run_text(server, home, args):
    return run_tool(args, environment(server, home), tty=True)


def test_ux_pruefe_amoxicillin_meldet_betroffen_und_ende():
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        result = _run_text(server, home, ["pruefe", "Amoxicillin"])
        text = combined(result)
        assert result.returncode == 0, text
        assert "Betroffen: ja" in text
        assert "Suchbegriff: Amoxicillin" in text
        assert "Gefundene Meldungen: 2" in text
        assert "Amoxipen 1000 mg Filmtabletten (Amoxicillin)" in text
        assert "voraussichtliches Ende: 31.01.2027" in text
        assert "LE2026004288" in text
        assert_no_traceback(result)


def test_ux_suche_wirkstoff_und_zeige_nummer():
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        env = environment(server, home)
        suche = run_tool(["suche", "--wirkstoff", "amoxicillin"], env, tty=True)
        text = combined(suche)
        assert suche.returncode == 0, text
        assert "Gefundene Engpässe: 2" in text
        assert "1) Amoxipen 1000 mg Filmtabletten" in text
        assert "Wirkstoff: Amoxicillin | ATC J01CA04 | PZN 23456789" in text
        assert "Beginn: 01.06.2026 | Voraussichtliches Ende: 31.01.2027" in text
        assert "2) Amoxipen 500 mg Filmtabletten" in text
        assert "Meldung LE2026004271 | Grund: Erhöhte Nachfrage" in text

        zeige = run_tool(["zeige", "1"], env, tty=True)
        text = combined(zeige)
        assert zeige.returncode == 0, text
        assert "Meldung LE2026004288" in text
        assert "Arzneimittel: Amoxipen 1000 mg Filmtabletten" in text
        assert "Beginn: 01.06.2026" in text
        assert "Voraussichtliches Ende: 31.01.2027" in text
        assert "Grund: Erhöhte Nachfrage" in text
        assert "Alternativpräparat: Amoxipen 500 mg Filmtabletten" in text
        assert_no_traceback(suche)
        assert_no_traceback(zeige)


def test_ux_neu_tage_7_listet_drei_erstmeldungen():
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        result = _run_text(server, home, ["neu", "--tage", "7"])
        text = combined(result)
        assert result.returncode == 0, text
        assert "Neueste Erstmeldungen (letzte 7 Tage): 3" in text
        assert "1) Metopress 50 mg Tabletten" in text
        assert "Erstmeldung: 29.11.2026 | Voraussichtliches Ende: 31.03.2027" in text
        assert "2) Amoxipen 1000 mg Filmtabletten" in text
        assert "3) Amoxipen 500 mg Filmtabletten" in text
        assert_no_traceback(result)


def test_ux_watch_add_und_watch_meldet_neue_engpaesse():
    with home_dir() as home, FakeServer(source_spec(), REPO) as server:
        env = environment(server, home)
        add = run_tool(["watch", "add", "Amoxicillin"], env, tty=True)
        text = combined(add)
        assert add.returncode == 0, text
        assert "Watchlist-Eintrag gespeichert: Amoxicillin" in text

        watch = run_tool(["watch"], env, tty=True)
        text = combined(watch)
        assert watch.returncode == 0, text
        assert "Watchlist: Amoxicillin" in text
        assert "Treffer: 2" in text
        assert "Neu: 2 | Beendet: 0" in text
        assert "[neu] Amoxipen 1000 mg Filmtabletten (Meldung LE2026004288), Ende: 31.01.2027" in text
        assert_no_traceback(add)
        assert_no_traceback(watch)

