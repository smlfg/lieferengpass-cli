# UX-Spec: lieferengpass

`lieferengpass` zeigt gemeldete Arzneimittel-Lieferengpässe aus der öffentlichen
BfArM-Datenbank (PharmNet.Bund) im Terminal. Das Werkzeug ist rein lesend: keine
Anmeldung, keine schreibenden Aktionen. Alle Befehle sind so abtippbar, wie ein
Mensch sie im Terminal eingibt. Die Beispieldaten in den Fixtures sind
synthetisch (erfundene Präparate, PZN und Firmen).

## Meta

```ux-meta
{"tool": "lieferengpass",
 "install": "pipx install git+https://github.com/smlfg/lieferengpass-cli",
 "base_url_env": "LIEFERENGPASS_BASE_URL",
 "env": {"LIEFERENGPASS_HEUTE": "2026-12-01"}}
```

`LIEFERENGPASS_BASE_URL` zeigt im Test auf den Fake-Server; das Tool ruft dort
`/public/csv` ab. `LIEFERENGPASS_HEUTE` legt nur für deterministische Tests das
Bezugsdatum für `neu --tage` fest (Format `JJJJ-MM-TT`).

## Sitzungen

### Erster Check nach der Installation

Die Installation legt den Befehl `lieferengpass` in den PATH. Danach fragt ein
Mensch direkt nach seinem Medikament; die Antwort nennt „betroffen“ und das
voraussichtliche Ende.

```ux-session
$ pipx install git+https://github.com/smlfg/lieferengpass-cli
$ lieferengpass pruefe Amoxicillin
< Betroffen: ja
< Suchbegriff: Amoxicillin
< Gefundene Meldungen: 2
< Amoxipen 1000 mg Filmtabletten (Amoxicillin), voraussichtliches Ende: 31.01.2027 (Meldung LE2026004288)
< Amoxipen 500 mg Filmtabletten (Amoxicillin), voraussichtliches Ende: 27.01.2027 (Meldung LE2026004271)
! exit 0
```

### Nach Wirkstoff suchen und eine Meldung ansehen

Der Suchbegriff steht positional bzw. in `--wirkstoff`. Die Treffer sind
durchnummeriert, damit `zeige 1` ohne Nachschlagen der Bearbeitungsnummer
funktioniert.

```ux-session
$ lieferengpass suche --wirkstoff amoxicillin
< Gefundene Engpässe: 2
< 1) Amoxipen 1000 mg Filmtabletten
< Wirkstoff: Amoxicillin | ATC J01CA04 | PZN 23456789
< Beginn: 01.06.2026 | Voraussichtliches Ende: 31.01.2027
< 2) Amoxipen 500 mg Filmtabletten
< Meldung LE2026004271 | Grund: Erhöhte Nachfrage
$ lieferengpass zeige 1
< Meldung LE2026004288
< Arzneimittel: Amoxipen 1000 mg Filmtabletten
< Beginn: 01.06.2026
< Voraussichtliches Ende: 31.01.2027
< Grund: Erhöhte Nachfrage
< Alternativpräparat: Amoxipen 500 mg Filmtabletten
! exit 0
```

### Neueste Erstmeldungen der letzten Woche

`neu --tage 7` listet die jüngsten Erstmeldungen relativ zu `LIEFERENGPASS_HEUTE`
(im Alltag: heute). Die Meldungsart wird clientseitig geprüft.

```ux-session
$ lieferengpass neu --tage 7
< Neueste Erstmeldungen (letzte 7 Tage): 3
< 1) Metopress 50 mg Tabletten
< Erstmeldung: 29.11.2026 | Voraussichtliches Ende: 31.03.2027
< 2) Amoxipen 1000 mg Filmtabletten
< 3) Amoxipen 500 mg Filmtabletten
! exit 0
```

### Watchlist anlegen und prüfen

Die Watchlist liegt lokal im Benutzerverzeichnis. Der erste Lauf meldet alle
aktuellen Treffer als neu; spätere Läufe melden neue Meldungen und beendete
Engpässe (Wegfall einer zuvor gesehenen Bearbeitungsnummer).

```ux-session
$ lieferengpass watch add "Amoxicillin"
< Watchlist-Eintrag gespeichert: Amoxicillin
$ lieferengpass watch
< Watchlist: Amoxicillin
< Treffer: 2
< Neu: 2 | Beendet: 0
< [neu] Amoxipen 1000 mg Filmtabletten (Meldung LE2026004288), Ende: 31.01.2027
! exit 0
```

## Lesende Routen

Das Tool lädt die komplette CSV einmal pro Befehl (Cache 15 Minuten). Alle
Filter und die Suche laufen clientseitig; die Quelle kennt keine
Query-Parameter. `Telefon` und `E-Mail` der Zulassungsinhaber werden weder
ausgegeben noch gespeichert.

```ux-routes
[{"method":"GET","path":"/public/csv","response":"tests/fixtures/ux/lieferengpass.csv","status":200,"content_type":"text/csv; charset=utf-8"}]
```

## Keine schreibenden Aktionen

Das Werkzeug ist rein lesend. Es gibt deshalb keine `ux-formsteps`, keine
`[j/N]`-Bestätigung und keine `credential_env`. `login`, `logout` und
`whoami` existieren nicht.
