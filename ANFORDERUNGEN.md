# Anforderungen: lieferengpass-cli

## Zweck

`lieferengpass` macht die öffentlich gemeldeten Arzneimittel-Lieferengpässe
der BfArM-Lieferengpassdatenbank (PharmNet.Bund) im Terminal nutzbar. Menschen
und Agenten sollen ohne Login, ohne Weboberfläche und ohne Nachschlagen von
IDs beantworten können, ob ein Medikament oder Wirkstoff gerade betroffen ist,
bis wann der Engpass voraussichtlich dauert und welche Alternativen gemeldet
wurden. Zusätzlich lassen sich die neuesten Meldungen verfolgen und eigene
Medikamente in einer lokalen Watchlist beobachten.

Das Werkzeug ist rein lesend. Es gibt keine Anmeldung, keine schreibende
Web-Aktion und keine Speicherung von Kontaktdaten der Zulassungsinhaber.

## Nutzer-Aufgaben

1. **Schneller Check:** „Ist mein Medikament (z. B. Amoxicillin) gerade von
   einem Lieferengpass betroffen und bis wann?“ → `lieferengpass pruefe
   Amoxicillin` antwortet mit ja/nein, den Treffern und dem voraussichtlichen
   Ende.
2. **Gezielt suchen:** nach Arzneimittelname, Wirkstoff, PZN oder ATC-Code
   suchen und nach Krankenhausrelevanz, Klassifikation, Grund, Meldungsart und
   Datum filtern. Die Treffer sind durchnummeriert, damit `zeige 1` ohne
   Bearbeitungsnummer funktioniert.
3. **Eine Meldung verstehen:** Beginn, voraussichtliches Ende, Grund,
   Darreichungsform, Klassifikation, Zulassungsinhaber und Alternativpräparat
   lesbar anzeigen; Telefon und E-Mail nie ausgeben.
4. **Neues im Blick behalten:** die jüngsten Erstmeldungen der letzten Tage
   listen.
5. **Eigene Watchlist:** Medikamente oder Wirkstoffe eintragen und bei jedem
   Lauf neue Meldungen sowie beendete Engpässe (Wegfall einer zuvor gesehenen
   Bearbeitungsnummer) melden.

Typische Agentenfrage: „Ist mein Medikament (Wirkstoff Amoxicillin) gerade von
einem Lieferengpass betroffen und bis wann?“

## Nachfrage

Stand: 01.12.2026 (Demand-Gate aus dem Tool-Brief).

- GitHub-Suche nach `lieferengpass`, `bfarm lieferengpass`,
  `lieferengpassmeldungen`, `bfarm mcp`: 0 passende CLI, 0 offener MCP-Server.
- PyPI: `lieferengpass`, `bfarm`, `bfarm-lieferengpass`, `lieferengpass-cli`
  liefern 404. npm `lieferengpass`: 0 Treffer.
- Glama: `bfarm` und `drug shortage` enthalten keinen deutschen Server, nur
  FDA-, Kanada- und Türkei-Shortage-MCPs (z. B. health-product-shortages Kanada,
  aktualisiert 27.11.2026; Drug Shortage List MCP FDA, 17.11.2026). Das belegt
  eine Muster-Nachfrage und die Lücke für Deutschland.
- Eigenbauten: `roelven/bfarm-monitor` (★1, 03/2026, Push bei neuen/beendeten
  Engpässen per Watchlist), `ergo70/LE_Meldungen_API` (FastAPI, 04/2025),
  `zdavatz/ymeteor` (★5, Parser inkl. Drugshortages),
  `benediktneumayer2-tech/lieferengpass-radar` (AT, 11/2026).
- Kommerziell: Apify-Actor `bakos_bence/bfarm-drug-shortage` (kostenpflichtig
  gehostet, nur über Apify-MCP mit Konto).
- Lücke: kein installierbares Such- und Watch-Werkzeug für die deutsche
  BfArM-Datenbank.

## Datenquelle

- Öffentliche CSV: `GET https://anwendungen.pharmnet-bund.de/lieferengpassmeldungen/public/csv`
  (Basis-URL überschreibbar über `LIEFERENGPASS_BASE_URL`).
- Semikolon-getrennt, Latin-1, 23 Spalten, Datumsformat `TT.MM.JJJJ`, Leerwert
  `N/A`. Eine Meldung kann mehrere PZN-Zeilen haben. Felder können Semikolons in
  Anführungszeichen und einzelne Zeilen können weniger Spalten enthalten; der
  Parser muss beides tolerieren.
- Beendete Engpässe verschwinden aus der CSV. Die Watchlist erkennt „beendet“
  deshalb am Wegfall einer zuvor gesehenen Bearbeitungsnummer.
- Die Quelle kennt keine Such- oder Filterparameter. Suche, Filter, Sortierung
  und Limit laufen vollständig clientseitig auf der geladenen CSV.
- Jede Meldung wird höchstens einmal pro Befehl geladen; die CSV wird 15
  Minuten lokal gecacht.

## Grenzen

- Inoffizielles Werkzeug: Die Schnittstelle ist nicht von BfArM oder PharmNet
  zugesagt und kann sich ändern.
- Live nur lesend getestet (GET auf öffentliche Seiten), kein Login, kein
  Captcha, keine schreibenden Aktionen.
- Keine medizinische Beratung: Die Daten sind Herstellermeldungen an das BfArM.
  Bei Fragen zur eigenen Versorgung sind Apotheke oder Arztpraxis zuständig.
- Telefon und E-Mail der Zulassungsinhaber werden weder ausgegeben noch
  gespeichert und kommen nicht in Fixtures.
- Wenn die Quelle HTML/Wartung, einen Redirect, einen fremden Inhaltstyp, eine
  fehlende Kopfzeile, 0 Datenzeilen oder einen Hinweis wie „zu viele Treffer“
  liefert, ist das ein Quellenfehler (Exit 3 mit nächstem Schritt). Niemals
  wird daraus stillschweigend „keine Engpässe“.
- Eine leere Trefferliste mit Exit 0 ist nur zulässig, wenn die CSV erfolgreich
  geladen wurde und die clientseitigen Filter wirklich keinen Treffer ergeben.
