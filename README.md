# lieferengpass-cli

Gemeldete Arzneimittel-Lieferengpässe aus der öffentlichen BfArM-Datenbank
(PharmNet.Bund) im Terminal: nach Arzneimittelname, Wirkstoff, PZN oder
ATC-Code suchen, nach Krankenhausrelevanz, Klassifikation, Grund und Datum
filtern, eine Meldung anzeigen, die neuesten Meldungen listen und eine
Watchlist eigener Medikamente auf neue und beendete Engpässe prüfen.

Die Daten sind Herstellermeldungen an das BfArM. Dieses Werkzeug gibt keine
medizinische Beratung; fragen Sie bei Fragen Ihre Apotheke oder Arztpraxis.

## Schnellstart

```bash
pipx install git+https://github.com/smlfg/lieferengpass-cli
lieferengpass pruefe Amoxicillin
lieferengpass suche --wirkstoff amoxicillin
lieferengpass zeige 1
lieferengpass neu --tage 7
lieferengpass watch add "Amoxicillin"
lieferengpass watch
```

`pipx` legt den Befehl `lieferengpass` in den PATH. `pruefe` beantwortet die
typische Frage „Ist mein Medikament gerade von einem Lieferengpass betroffen
und bis wann?“. `suche` filtert clientseitig, `zeige` zeigt eine Meldung mit
Beginn, voraussichtlichem Ende, Grund, Darreichungsform und Alternativpräparat.
`neu` listet die jüngsten Erstmeldungen, `watch` meldet neue und beendete
Engpässe seit dem letzten Lauf. Für Agenten gibt es `--json`.

## Datenquelle

Das Tool lädt die öffentliche CSV der BfArM-Lieferengpassmeldungen
(`/public/csv`). Telefon und E-Mail der Zulassungsinhaber werden weder
ausgegeben noch gespeichert. Die CSV wird 15 Minuten lokal gecacht. Die
Basis-URL lässt sich mit `LIEFERENGPASS_BASE_URL` überschreiben (Tests gegen
einen Fake-Server).

## Entwicklung

- UX-Spezifikation: `docs/UX.md`
- Gate: `python3 tests/harness/ux_check.py . --spec-only`
- Tests: `pytest -q`

Lizenz: MIT (Copyright smlfg).
