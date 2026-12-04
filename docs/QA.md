# Pflicht-QA: lieferengpass-cli

- Datum: 2026-12-04
- Version: 0.1.0, Commit `288ebba`
- Installation: frisch per `pipx install git+https://github.com/smlfg/lieferengpass-cli`
  in `scratch/pipx` (Python 3.14.7), Protokoll `scratch/qa/pipx-install.log`
- Prüfer: opencode S5 (separater Prüfer, nicht der Entwickler); am Code wurde
  während der Erstprüfung nichts geändert.
- Nachprüfung: opencode S6 am 2026-12-04; die vier FAILs wurden im Code behoben,
  mit Tests abgesichert und erneut geprüft.
- Live-Quelle: öffentliche BfArM-CSV, nur lesende GET-Aufrufe. `HOME`,
  Cache und State lagen während der Prüfung unter `scratch/`; der Live-Cache
  wurde nach der Prüfung gelöscht.
- Fake-Server: `tests/harness/fake_server.py` mit den `ux-routes` aus
  `docs/UX.md`.

Ergebnis: **52 OK / 52 Prüfungen**. Die vier ursprünglichen FAILs wurden in S6
behoben und live bzw. gegen den Fake-Server nachgeprüft.

| Prüfung | Befehl | Erwartet | Ergebnis | Beleg |
|---|---|---|---|---|
| 01 Frische pipx-Installation | `pipx install git+https://github.com/smlfg/lieferengpass-cli` | Paket 0.1.0, Befehl `lieferengpass` im PATH | OK | `scratch/qa/pipx-install.log`; `lieferengpass --version` → `0.1.0` |
| 02 README-Installationszeile | Abgleich README gegen Installationsprotokoll | identische Git-URL | OK | `README.md` Zeile im Schnellstart, `pipx-install.log` |
| 03 README `pruefe` gegen Fake | `lieferengpass pruefe Amoxicillin` | Betroffen ja, 2 Treffer, Enden | OK | `scratch/qa/fake-1.log` |
| 04 README `suche` gegen Fake | `lieferengpass suche --wirkstoff amoxicillin` | 2 Treffer, PZN/ATC/Ende | OK | `scratch/qa/fake-2.log` |
| 05 README `zeige` gegen Fake | `lieferengpass zeige 1` | erste Meldung vollständig | OK | `scratch/qa/fake-3.log` |
| 06 README `neu` gegen Fake | `lieferengpass neu --tage 7` | 3 Erstmeldungen | OK | `scratch/qa/fake-4.log` |
| 07 README `watch add` gegen Fake | `lieferengpass watch add "Amoxicillin"` | Eintrag gespeichert | OK | `scratch/qa/fake-5.log` |
| 08 README `watch` gegen Fake | `lieferengpass watch` | 2 Treffer, 2 neu, 0 beendet | OK | `scratch/qa/fake-6.log` |
| 09 Live `pruefe` | `lieferengpass pruefe Amoxicillin` | Betroffen ja mit Ende | OK | `scratch/qa/live-pruefe.log` |
| 10 Live `suche` | `lieferengpass suche --wirkstoff amoxicillin` | plausible Treffer mit PZN | OK | `scratch/qa/live-suche.log` |
| 11 Live `zeige 1` | `lieferengpass zeige 1` | erste Meldung der letzten Suche | OK | `scratch/qa/live-zeige.log` |
| 12 Live `zeige` per PZN | `lieferengpass zeige 02557959` | passende Meldung | OK | `scratch/qa/live-zeige-pzn.log` |
| 13 Live `zeige` mehrdeutig im TTY | `lieferengpass zeige LE2026004271`, Auswahl `2` | nummerierte Auswahl, gewählte PZN | OK | `scratch/qa/live-zeige-auswahl.log` |
| 14 Live `zeige` mehrdeutig ohne TTY | `lieferengpass zeige LE2026004271` | Exit 2, Kandidaten sichtbar | OK | `scratch/qa/ambiguous.out` (JSON wegen Pipe; siehe Hinweis) |
| 15 Live `neu` | `lieferengpass neu --tage 7` | Erstmeldungen, Datum absteigend | OK | `scratch/qa/live-neu.log`; Datumsprüfung 0 Verstöße |
| 16 Live Watchlist-Verwaltung | `watch add`, `watch list`, `watch remove`, `watch` | idempotent, leere Liste mit nächstem Schritt | OK | `scratch/qa/live-watch-*.log` |
| 17 Watch neu/beendet | Fake-Sequenz voll → weniger → weniger+neu | neu und beendet korrekt erkannt | OK | `scratch/qa/watch-1.json` bis `watch-3.json` |
| 18 Live `config` im TTY | `lieferengpass config` | Basis-URL, Pfade, TTL, Bezugsdatum | OK | `scratch/qa/live-config.log` |
| 19 Filter `--krankenhaus` | `lieferengpass --json suche --krankenhaus --limit 0` | alle Treffer krankenhausrelevant | OK | `scratch/qa/check_filters.txt` |
| 20 Filter `--klassifikation versorgungsrelevant` | `lieferengpass --json suche --klassifikation versorgungsrelevant --limit 0` | alle enthalten `versrel` | OK | `scratch/qa/check_filters.txt` |
| 21 Filter `--klassifikation versorgungskritisch` | `lieferengpass --json suche --klassifikation versorgungskritisch --limit 0` | alle enthalten `verskri` | OK | `scratch/qa/check_filters.txt` |
| 22 Filter `--grund produktion` | `lieferengpass --json suche --grund produktion --limit 0` | alle `Produktionsproblem` | OK | `scratch/qa/check_filters.txt` |
| 23 Filter `--grund sonstige` | `lieferengpass --json suche --grund sonstige --limit 0` | alle `Sonstige` | OK | `scratch/qa/check_filters.txt` |
| 24 Filter `--neu` | `lieferengpass --json suche --neu --limit 0` | alle `Erstmeldung` | OK | `scratch/qa/check_filters.txt` |
| 25 Filter `--tage 7` | `lieferengpass --json suche --tage 7 --limit 0` | letzte Meldung ≥ 27.11.2026 | OK | `scratch/qa/check_filters.txt` |
| 26 Filter `--seit` | `lieferengpass --json suche --seit 2026-11-01 --limit 0` | letzte Meldung ≥ 01.11.2026 | OK | `scratch/qa/check_filters.txt` |
| 27 Filter `--atc` | `lieferengpass --json suche --atc J01 --limit 0` | alle ATC beginnen mit `J01` | OK | `scratch/qa/check_filters.txt` |
| 28 Filter `--pzn` | `lieferengpass --json suche --pzn <PZN> --limit 0` | alle PZN exakt gleich | OK | `scratch/qa/check_filters.txt` |
| 29 Filter `--wirkstoff` | `lieferengpass --json suche --wirkstoff amoxicillin --limit 0` | alle Wirkstoffe enthalten den Begriff | OK | `scratch/qa/check_filters.txt` |
| 30 Limit | `lieferengpass --json suche --limit 5` | genau 5 Treffer | OK | `scratch/qa/check_filters.txt` |
| 31 Filter vor Limit | `lieferengpass --json suche --krankenhaus --limit 3` | 3 Treffer, alle krankenhausrelevant | OK | `scratch/qa/check_filters.txt` |
| 32 Tippfehler-Vorschlag | `lieferengpass pruefe Amoxicilin` | „Meinten Sie …“ | OK | `scratch/qa/live-typo.log` |
| 33 Umlaut-/ß-Toleranz | `lieferengpass --json suche --wirkstoff omega-3-sauren --limit 0` | Treffer trotz `ä`/`ß`-Faltung | OK | `scratch/qa/check_filters.txt` |
| 34 Leere Treffer `pruefe` | `lieferengpass pruefe GibtEsNicht` | Exit 0, Betroffen nein | OK | `scratch/qa/live-leer.log` |
| 35 Leere Treffer `suche` | `lieferengpass suche GibtEsNicht` | Exit 0, 0 Treffer | OK | `scratch/qa/live-suche-leer.log` |
| 36 Netzfehler | `LIEFERENGPASS_BASE_URL=http://127.0.0.1:1 lieferengpass suche Amoxicillin` | Exit 3, nächster Schritt, kein Traceback | OK | `scratch/qa/live-netzfehler.log`, `netzfehler.json` |
| 37 Ungültige Env-Werte | `LIEFERENGPASS_CACHE_TTL=abc lieferengpass config` | Exit 2, nächster Schritt, kein Traceback | OK | `scratch/qa/env.out` |
| 38 JSON vor/nach Unterkommando | beide Stellungen je Unterkommando | genau ein JSON-Objekt | OK | `scratch/qa/pytest-acceptance.txt` (43 passed) |
| 39 TTY-Text / Pipe-JSON | `script -qc "lieferengpass suche …"` bzw. Pipe | TTY deutscher Text, Pipe JSON | OK | `scratch/qa/live-suche.log`, `config`-JSON |
| 40 `--help` aller Unterkommandos | `lieferengpass <befehl> --help` | verständlich, Exit 0 | OK | `scratch/qa/help-version.txt` |
| 41 `--version` | `lieferengpass --version` | Exit 0, Version | OK | `scratch/qa/help-version.txt` |
| 42 Strg+C | `timeout -s INT 1 lieferengpass suche Amoxicillin` gegen langsamen Fake | Abbruchmeldung, kein Traceback | OK | `scratch/qa/sigint.err` |
| 43 EOF bei Auswahl | `lieferengpass zeige LE2026004271` mit EOF | Exit 2, nächster Schritt, kein Traceback | OK | `scratch/qa/live-zeige-eof.log` |
| 44 Rechte | `stat` auf Cache/State | Ordner 0700, Dateien 0600 | OK | `scratch/qa/perms-cache-ttl.txt` |
| 45 Cache-TTL | zwei `suche`-Aufrufe hintereinander | kein zweiter Abruf, mtime unverändert | OK | `scratch/qa/perms-cache-ttl.txt` |
| 46 Keine Kontaktdaten in Ausgaben | Sichtprüfung der Live-Logs | kein Telefon/E-Mail in Text/JSON | OK | `scratch/qa/live-*.log` |
| 47 Gesamte Testsuite | `scratch/venv/bin/pytest -q` | grün | OK | `scratch/out-pytest-s6.txt`: 99 passed (nach Fix) |
| 48 Akzeptanztests Fehler/Filter/JSON | `pytest -q tests/acceptance/…` | grün | OK | `scratch/out-acceptance-s6.txt`: 49 passed (nach Fix) |
| 49 Datenschutz: Roh-CSV im Cache | `lieferengpass pruefe Amoxicillin`, dann Cache inspizieren | Telefon/E-Mail werden nicht gespeichert | OK (nach Fix 7a35baf) | Live erneut geprüft: Cache ohne Spalten `Telefon`/`E-Mail`, 0 Kontaktwerte bei 959 Datenzeilen (`scratch/qa/s6-privacy.txt`) |
| 50 Doppelte PZN-Zeilen | `lieferengpass --json pruefe Amoxicillin`; Fake-Duplikate + `watch` | eine Meldung je Bearbeitungsnummer bzw. unterscheidbare Ausgabe | OK (nach Fix 0df8edd) | Live erneut geprüft: `anzahl=3` bei 3 verschiedenen Bearbeitungsnummern; Fake-Duplikate: `watch` `neu=2` bei 2 Bearbeitungsnummern, PZN sichtbar (`scratch/qa/s6-live-pruefe.json`, `scratch/qa/s6-fake-dupes.txt`) |
| 51 Ungültige Filterwerte | `suche --klassifikation quatsch`; `suche --grund quatsch`; `suche --pzn abc` | Exit 2 mit nächstem Schritt | OK (nach Fix 55b10f1) | Alle drei Befehle Exit 2 mit nächstem Schritt (`scratch/qa/s6-fix34.txt`) |
| 52 Usage-Fehler ohne nächsten Schritt | `lieferengpass quatsch`; `suche --quatsch`; `pruefe` | Fehler nennt nächsten Schritt | OK (nach Fix c26575c) | Alle drei Befehle Exit 2, Meldung nennt `--help` als nächsten Schritt (`scratch/qa/s6-fix34.txt`) |

## Behobene FAILs (S6)

1. **Behoben (7a35baf): Datenschutz: Roh-CSV im Cache enthielt Telefon und E-Mail.**
   Vor dem Fix schrieb `src/lieferengpass/source.py:338-340` die geladene CSV
   unverändert in den Cache. Die Quelle enthält die Spalten `Telefon` und `E-Mail`; im
   Live-Lauf waren 385 echte Telefon- und 949 echte E-Mail-Werte in 959 Zeilen
   gespeichert. Die Anforderung sagt: Telefon und E-Mail der Zulassungsinhaber
   „NICHT ausgeben, nicht speichern“. Der Cache ist zwar 0600/0700, speichert
   die Daten aber bis zu 15 Minuten. Erwartet: vor dem Cachen entfernen oder
   nur die benötigten Felder ablegen.

2. **Behoben (0df8edd): Mehrere PZN-Zeilen derselben Meldung wurden als mehrere Treffer gezählt.**
   Vor dem Fix gaben `pruefe`, `neu` und `watch` pro PZN-Zeile einen Treffer aus. Dadurch
   erscheinen identische Meldungen mehrfach (live z. B. `Amoxicillin AL TS`
   dreimal mit `LE2026004271`), und `watch` meldet `Neu: 5` für 3
   Bearbeitungsnummern. Die Watchlist verfolgt laut Schnittstelle
   „neue Bearbeitungsnummern“; ein erster Lauf sollte daher je
   Bearbeitungsnummer zählen bzw. die PZN sichtbar machen. Relevante Stellen:
   `src/lieferengpass/commands/pruefe.py:54-56`,
   `src/lieferengpass/commands/neu.py:49`, `src/lieferengpass/commands/watch.py:140-147`.

3. **Behoben (55b10f1): Ungültige Filterwerte wurden stillschweigend akzeptiert.**
   Vor dem Fix endeten `--klassifikation quatsch`, `--grund quatsch` und
   `--pzn abc` mit Exit 0 und `anzahl: 0`, statt als Usage-Fehler (Exit 2) mit nächstem Schritt
   zu enden. Die Schnittstelle nennt für `--klassifikation` und `--grund` feste
   Werte und für `--pzn` eine 8-stellige PZN. Relevante Stellen:
   `src/lieferengpass/commands/suche.py:35,43,46`.

4. **Behoben (c26575c): Usage-Fehler nannten keinen nächsten Schritt.**
   Vor dem Fix lieferten unbekanntes Unterkommando, unbekannte Option und
   fehlendes Pflichtargument nur die argparse-Usage mit Exit 2. Die Projektregel „Fehler nennen
   den nächsten Schritt“ ist damit für diese Fehlerklasse nicht erfüllt.

## Hinweise (nicht als FAIL gewertet)

- `lieferengpass --json` ohne Unterkommando druckt die Hilfe statt eines
  JSON-Objekts (Exit 0). Der Fall ist in `INTERFACE.md` nicht ausdrücklich
  geregelt.
- Mehrdeutiges `zeige` ohne TTY liefert wegen der Auto-JSON-Regel ein
  JSON-Objekt auf stdout; `INTERFACE.md` spricht an dieser Stelle von einer
  Kandidatenliste auf stderr. Die Exit-2-Semantik stimmt.
- `README.md` nutzt `--grund produktionsproblem`, `INTERFACE.md` nennt
  `produktion|sonstige`. Der Wert funktioniert, die Doku ist aber inkonsistent.
- `pruefe 99999999` trifft mehrere verschiedene Präparate, weil die Quelle
  `99999999` offenbar als Platzhalter-PZN verwendet. Das ist kein Tool-Fehler,
  aber bei PZN-Suchen mit dieser Nummer zu beachten.
- Die Live-CSV wuchs zwischen den Läufen (945 → 959 Zeilen); alle
  Datums-/Sortierprüfungen beziehen sich auf den Stand vom 2026-12-04.
