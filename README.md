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

## Befehle

### Check und Suche

```bash
lieferengpass pruefe Amoxicillin
lieferengpass pruefe 23456789
lieferengpass suche Amoxicillin
lieferengpass suche --wirkstoff amoxicillin --limit 5
lieferengpass suche --atc J01 --krankenhaus
lieferengpass suche --klassifikation versorgungskritisch --grund produktionsproblem
lieferengpass suche --tage 14 --neu
```

`pruefe` antwortet auch bei „betroffen: nein“ mit Exit 0. `suche` nimmt einen
freien Suchbegriff positional oder gezielte Filter; alle Filter werden
kombiniert. Ohne Suchbegriff und ohne Filter listet `suche` die aktuellen
Meldungen (Standardlimit 20).

### Meldung anzeigen

```bash
lieferengpass zeige 1
lieferengpass zeige LE2026004288
lieferengpass zeige 23456789
lieferengpass zeige LE2026004288 --erster
```

`zeige 1` bezieht sich auf die Nummer aus der letzten Suche. Mehrdeutige
Kennungen bieten im Terminal eine nummerierte Auswahl; ohne Terminal gibt es
eine Liste und Exit 2. `--erster` wählt ohne Rückfrage den ersten Treffer.

### Neueste Meldungen

```bash
lieferengpass neu
lieferengpass neu --tage 7
lieferengpass neu --tage 30 --limit 50
```

`neu` listet Erstmeldungen relativ zu heute (oder zu
`LIEFERENGPASS_HEUTE` in Tests).

### Watchlist

```bash
lieferengpass watch add "Amoxicillin"
lieferengpass watch list
lieferengpass watch remove "Amoxicillin"
lieferengpass watch
```

Die Watchlist liegt lokal im Benutzerverzeichnis. Der erste Lauf meldet alle
aktuellen Treffer als neu; spätere Läufe melden neue Meldungen und beendete
Engpässe. Beendete Engpässe verschwinden aus der Quelle und werden am Wegfall
einer zuvor gesehenen Bearbeitungsnummer erkannt.

### Agenten und Skripte

```bash
lieferengpass --json suche --wirkstoff amoxicillin
lieferengpass suche --wirkstoff amoxicillin --json
lieferengpass config
```

`--json` gilt vor und nach dem Unterkommando. Ohne `--json` wird bei einer Pipe
automatisch JSON ausgegeben; im Terminal erscheint lesbarer Text. Das genaue
Schema steht in [INTERFACE.md](INTERFACE.md).

## Konfiguration

| Variable | Bedeutung |
|---|---|
| `LIEFERENGPASS_BASE_URL` | Basis-URL; das Tool ruft `<base>/public/csv` ab. Default: `https://anwendungen.pharmnet-bund.de/lieferengpassmeldungen`. |
| `LIEFERENGPASS_HEUTE` | Bezugsdatum `JJJJ-MM-TT` für `--tage`, `--seit` und `neu` (nur für deterministische Tests). |
| `LIEFERENGPASS_CACHE_DIR` | Cache-Verzeichnis (Default `~/.cache/lieferengpass-cli`). |
| `LIEFERENGPASS_STATE_DIR` | Watchlist und letzte Suche (Default `~/.local/state/lieferengpass-cli`). |
| `LIEFERENGPASS_CACHE_TTL` | Cache-Dauer in Sekunden (Default 900). |

Die CSV wird höchstens einmal pro Befehl geladen und 15 Minuten gecacht.
Watchlist und Cache werden mit Rechten 0600 (Ordner 0700) angelegt.

## Exit-Codes

| Code | Bedeutung |
|---|---|
| 0 | Erfolg, auch „betroffen: nein“ oder echte 0 Treffer bei lesbarer Quelle. |
| 1 | Nicht gefunden, z. B. unbekannte Bearbeitungsnummer oder PZN. |
| 2 | Usage-Fehler, z. B. unbekanntes Unterkommando oder mehrdeutige Kennung ohne Terminal. |
| 3 | Netz- oder Quellenfehler (HTTP ≠ 200, Redirect, HTML statt CSV, fehlende Kopfzeile, 0 Datenzeilen). |
| 4 | Login nötig (reserviert, tritt hier nicht auf). |

## Datenquelle, Datenschutz und Grenzen

Das Tool lädt die öffentliche CSV der BfArM-Lieferengpassmeldungen
(`/public/csv`). Telefon und E-Mail der Zulassungsinhaber werden weder
ausgegeben noch gespeichert. Suche und Filter laufen vollständig lokal; die
Quelle bekommt keine Suchparameter. Bei Wartung, HTML statt CSV oder einem
Quellhinweis statt Daten meldet das Tool einen Quellenfehler mit nächstem
Schritt und nie stillschweigend „keine Engpässe“.

Dieses Werkzeug ist **inoffiziell** und nicht von BfArM oder PharmNet.Bund
bestätigt. Die Schnittstelle kann sich ändern. Es ist keine medizinische
Beratung; die Daten sind Herstellermeldungen an das BfArM. Fragen Sie bei
Fragen zur eigenen Versorgung Ihre Apotheke oder Arztpraxis.

## Entwicklung

- UX-Spezifikation: `docs/UX.md`
- Anforderungen: [ANFORDERUNGEN.md](ANFORDERUNGEN.md)
- Schnittstelle: [INTERFACE.md](INTERFACE.md)
- Gate: `python3 tests/harness/ux_check.py . --spec-only`
- Tests: `pytest -q`

## Lizenz

MIT (Copyright smlfg). Siehe [LICENSE](LICENSE).
