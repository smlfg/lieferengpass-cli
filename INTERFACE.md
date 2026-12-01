# Schnittstelle: lieferengpass

Aufruf: `lieferengpass [--json] <unterkommando> [argumente ...]`

Das Werkzeug ist rein lesend und braucht keinen Login. Alle Befehle nehmen
Namen, Suchbegriffe oder Kennungen positional an; Pflicht-Optionen gibt es
nicht. `--help` und `--version` enden mit Exit 0.

## Globale Optionen

| Option | Bedeutung |
|---|---|
| `--json` | Genau ein JSON-Objekt auf stdout. Vor oder nach dem Unterkommando erlaubt (`lieferengpass --json suche …` und `lieferengpass suche … --json`). |
| `--help` | Hilfe; Exit 0. |
| `--version` | Version; Exit 0. |

Ohne `--json` wird im Terminal (stdout ist ein TTY) lesbarer deutscher Text
ausgegeben; bei Pipe/Agent (stdout ist kein TTY) automatisch JSON. Prompts und
Fehlertexte gehen auf stderr. Mit `--json` steht auf stdout genau ein
parsebares JSON-Objekt, auch bei Usage-Fehlern.

## Unterkommandos

### `lieferengpass pruefe NAME_ODER_PZN`

Beantwortet die Frage „betroffen: ja/nein“ und nennt Treffer mit
voraussichtlichem Ende.

- `NAME_ODER_PZN` (positional, erforderlich): Arzneimittelname, Wirkstoff oder
  8-stellige PZN.
- Textausgabe (Beispiel): `Betroffen: ja`, `Suchbegriff: …`,
  `Gefundene Meldungen: 2`, danach je Treffer Name, Wirkstoff, Ende und
  Bearbeitungsnummer.
- JSON: `{"betroffen": bool, "suchbegriff": str, "anzahl": int, "meldungen": [Meldung, …]}`
- Exit 0 sowohl bei „betroffen: ja“ als auch bei „betroffen: nein“ (sofern die
  Quelle lesbar ist). Quellenfehler: Exit 3.

### `lieferengpass suche [BEGRIFF] [optionen]`

Sucht und filtert clientseitig. Alle angegebenen Filter werden UND-verknüpft.
`BEGRIFF` durchsucht Arzneimittelname und Wirkstoff, case-insensitiv und
umlaut-/ß-tolerant; bei 0 Treffern wird ein ähnlicher Begriff vorgeschlagen,
sofern einer existiert.

| Option | Bedeutung |
|---|---|
| `--wirkstoff TEXT` | Wirkstoff enthält TEXT (case-insensitiv). |
| `--pzn PZN` | exakte 8-stellige PZN. |
| `--atc PRAEFIX` | ATC-Code beginnt mit PRAEFIX (z. B. `J01`). |
| `--krankenhaus` | nur krankenhausrelevante Meldungen (`ja`). |
| `--klassifikation {versorgungsrelevant,versorgungskritisch}` | `versorgungsrelevant` trifft `versrel` und `verskri (auch versrel)`; `versorgungskritisch` nur `verskri (auch versrel)`. |
| `--grund {produktion,sonstige}` | `produktion` trifft `Produktionsproblem`, `sonstige` trifft `Sonstige`. |
| `--seit JJJJ-MM-TT` | letzte Meldung am oder nach diesem Datum. |
| `--tage N` | letzte Meldung in den letzten N Tagen (Basis: `LIEFERENGPASS_HEUTE`, sonst heute). |
| `--neu` | nur `Meldungsart` = `Erstmeldung`. |
| `--limit N` | höchstens N Treffer, Default 20, `0` = alle. Filter und Sortierung laufen vor dem Limit. |

- Sortierung: `Datum der letzten Meldung` absteigend, danach Bearbeitungsnummer.
- Textausgabe: `Gefundene Engpässe: N`, danach nummerierte Treffer `1) …`.
- JSON: `{"anzahl": int, "treffer": [Meldung, …]}`; `anzahl` ist die Zahl der
  tatsächlich ausgegebenen Treffer nach dem Limit.
- 0 Treffer bei lesbarer, nicht-leerer CSV: Exit 0 mit `"anzahl": 0`.

### `lieferengpass zeige KENNUNG [--erster]`

Zeigt eine Meldung mit allen lesbaren Feldern außer Telefon und E-Mail.

- `KENNUNG` (positional, erforderlich): Nummer aus der letzten Suche (`1`, `2`,
  …), Bearbeitungsnummer (z. B. `LE2026004288`) oder 8-stellige PZN.
- `--erster`: bei mehreren Treffern ohne TTY den ersten nehmen statt Exit 2.
- Mehrdeutig im TTY: nummerierte Auswahl. Mehrdeutig ohne TTY: Liste der
  Kandidaten auf stderr und Exit 2 (Usage).
- Unbekannte Kennung: Exit 1 „nicht gefunden“ mit nächstem Schritt.
- JSON: `{"meldung": Meldung}`.

### `lieferengpass neu [--tage N] [--limit N]`

Listet die jüngsten Erstmeldungen.

- `--tage N`: Default 7; Basis `LIEFERENGPASS_HEUTE`, sonst heute; gefiltert
  wird auf `Datum der Erstmeldung`.
- `--limit N`: Default 20, `0` = alle.
- Textausgabe: `Neueste Erstmeldungen (letzte N Tage): K`, danach nummerierte
  Treffer mit Erstmeldungsdatum und voraussichtlichem Ende.
- JSON: `{"anzahl": int, "tage": int, "meldungen": [Meldung, …]}`.
- 0 Treffer bei lesbarer CSV: Exit 0 mit `"anzahl": 0`.

### `lieferengpass watch [aktion]`

Watchlist eigener Medikamente/Wirkstoffe, lokal im Benutzerverzeichnis.

| Aufruf | Bedeutung |
|---|---|
| `watch add NAME` | Eintrag speichern; idempotent. Text: `Watchlist-Eintrag gespeichert: NAME`. |
| `watch list` | Einträge anzeigen. |
| `watch remove NAME` | Eintrag entfernen; idempotent, Exit 0 auch wenn er fehlte. |
| `watch` | alle Einträge prüfen und neue sowie beendete Engpässe seit dem letzten Lauf melden. |

- Erster Lauf eines Eintrags: alle aktuellen Treffer gelten als neu. Spätere
  Läufe melden neue Bearbeitungsnummern als neu und weggefallene zuvor
  gesehene Bearbeitungsnummern als beendet.
- Textausgabe (Beispiel):
  `Watchlist: Amoxicillin`, `Treffer: 2`, `Neu: 2 | Beendet: 0`,
  `[neu] Amoxipen 1000 mg Filmtabletten (Meldung LE2026004288), Ende: 31.01.2027`.
- JSON: `{"watchlist": [str, …], "anzahl": int, "neu": int, "beendet": int, "eintraege": [{"begriff": str, "treffer": [Meldung, …], "neu": [Meldung, …], "beendet": [Meldung, …]}]}`.
- 0 Treffer bei lesbarer CSV: Exit 0 mit `"anzahl": 0` und `Neu: 0 | Beendet: 0`.
- Quellenfehler: Exit 3; niemals „keine neuen“ melden.

### `lieferengpass config`

Zeigt effektive Basis-URL, Cache- und State-Pfade, Cache-Dauer und das
Bezugsdatum für relative Datumsfilter.

- JSON: `{"base_url": str, "cache_dir": str, "state_dir": str, "cache_ttl": int, "heute": str}`.

## JSON-Objekt `Meldung`

Datumsangaben in JSON sind ISO (`JJJJ-MM-TT`), in Text `TT.MM.JJJJ`. Telefon
und E-Mail fehlen immer.

```json
{
  "pzn": "23456789",
  "bearbeitungsnummer": "LE2026004288",
  "meldungsart": "Erstmeldung",
  "beginn": "2026-06-01",
  "ende": "2027-01-31",
  "letzte_meldung": "2026-12-01",
  "erstmeldung": "2026-11-28",
  "art_des_grundes": "Sonstige",
  "arzneimittel": "Amoxipen 1000 mg Filmtabletten",
  "atc": "J01CA04",
  "wirkstoffe": "Amoxicillin",
  "krankenhausrelevant": true,
  "zulassungsinhaber": "Beispiel Pharma GmbH",
  "grund": "Erhöhte Nachfrage",
  "anmerkung_zum_grund": "",
  "alternativpraeparat": "Amoxipen 500 mg Filmtabletten",
  "darreichungsform": "Filmtablette",
  "klassifikation": "verskri (auch versrel)"
}
```

Leere Quellwerte (`N/A`) werden zu `""` bzw. `null`; `krankenhausrelevant` ist
ein Boolean.

## Textausgabe

Deutsche Überschriften und Datum `TT.MM.JJJJ`. Treffer sind durchnummeriert.
Fehler nennen den nächsten Schritt, z. B.:

- `Nicht gefunden: LE9999999999. Nächster Schritt: lieferengpass suche <Begriff> oder lieferengpass neu.` (Exit 1)
- `Quelle nicht lesbar: … Nächster Schritt: Verbindung prüfen und erneut versuchen.` (Exit 3)
- `Quelle meldet keinen verwertbaren Datensatz: … Nächster Schritt: Suche einschränken oder später erneut versuchen.` (Exit 3)

Es erscheinen nie Tracebacks, auch nicht bei Strg+C oder EOF.

## Umgebungsvariablen

| Variable | Bedeutung | Default |
|---|---|---|
| `LIEFERENGPASS_BASE_URL` | Basis-URL der Lieferengpass-Anwendung; das Tool ruft `<base>/public/csv` ab. | `https://anwendungen.pharmnet-bund.de/lieferengpassmeldungen` |
| `LIEFERENGPASS_HEUTE` | Bezugsdatum `JJJJ-MM-TT` für `--tage`/`--seit` und `neu`; nur für deterministische Tests. | heutiges Datum |
| `LIEFERENGPASS_CACHE_DIR` | Cache-Verzeichnis. | `$XDG_CACHE_HOME/lieferengpass-cli` bzw. `~/.cache/lieferengpass-cli` |
| `LIEFERENGPASS_STATE_DIR` | Verzeichnis für Watchlist und letzte Suche. | `$XDG_STATE_HOME/lieferengpass-cli` bzw. `~/.local/state/lieferengpass-cli` |
| `LIEFERENGPASS_CACHE_TTL` | Cache-Dauer in Sekunden. | `900` |

Ungültige Werte (unparsebare Zahlen, ungültige URLs) führen zu einem sauberen
Fehler ohne Traceback.

## Pfade und Rechte

- Cache: `…/lieferengpass-cli/cache/` (Verzeichnis 0700, Dateien 0600), ein
  CSV-Abruf pro Befehl, TTL 15 Minuten.
- Watchlist: `…/lieferengpass-cli/watch.json` (0600, Ordner 0700).
- Letzte Suche (für `zeige 1`): `…/lieferengpass-cli/last_search.json` (0600).
- Konfigurationsdatei ist nicht erforderlich; alle Einstellungen kommen aus
  Umgebungsvariablen.

## Exit-Codes

| Code | Bedeutung |
|---|---|
| 0 | Erfolg, einschließlich „betroffen: nein“ und echter 0 Treffer bei lesbarer Quelle. |
| 1 | Nicht gefunden / fachlicher Fehler (unbekannte Bearbeitungsnummer, unbekannte PZN). |
| 2 | Usage-Fehler (unbekanntes Unterkommando, fehlende/ungültige Argumente, mehrdeutige Kennung ohne TTY). |
| 3 | Netz- oder Quellenfehler (HTTP ≠ 200, Redirect, falscher Inhaltstyp, HTML/Wartung, fehlende Kopfzeile, 0 Datenzeilen, Quellhinweis statt Daten). |
| 4 | Login nötig (reserviert; tritt bei diesem rein lesenden Werkzeug nicht auf). |

## Fehlerformen der Quelle

Der Hauptabruf `GET <base>/public/csv` wird wie folgt behandelt:

- 404, 410, 3xx (Redirect auf Start-/Suchseite) → Exit 3 „Quelle nicht lesbar“.
- 200 mit `text/html` statt `text/csv` → Exit 3.
- 200-CSV ohne Kopfzeile, mit 0 Datenzeilen oder mit Hinweis auf zu viele
  Treffer/Eingabefehler im Body → Exit 3.
- Erfolgreiche CSV ohne clientseitigen Treffer → Exit 0 mit `"anzahl": 0`.

Für `zeige`/`pruefe` gibt es keinen separaten Detail-HTTP-Abruf; unbekannte
Kennungen werden clientseitig erkannt und mit Exit 1 gemeldet.
