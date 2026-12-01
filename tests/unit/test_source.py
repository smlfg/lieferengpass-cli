from pathlib import Path

import pytest

from lieferengpass.errors import AppError
from lieferengpass.model import Meldung, to_german_date, to_iso
from lieferengpass.source import parse_csv

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "ux"
HEADER = (
    "PZN;ENR;Bearbeitungsnummer;Referenzierte Erstmeldung;Meldungsart;Beginn;"
    "Ende;Datum der letzten Meldung;Art des Grundes;Arzneimittlbezeichnung;"
    "Atc Code;Wirkstoffe;Krankenhausrelevant;Zulassungsinhaber;Telefon;E-Mail;"
    "Grund;Anm. zum Grund;Alternativpräparat;Datum der Erstmeldung;"
    "Info an Fachkreise;Darreichungsform;klassifikation"
)


def test_hauptfixture_wird_vollstaendig_geparst():
    meldungen = parse_csv((FIXTURES / "lieferengpass.csv").read_bytes())
    assert len(meldungen) == 6
    erste = meldungen[0]
    assert isinstance(erste, Meldung)
    assert erste.pzn == "12345678"
    assert erste.bearbeitungsnummer == "LE2026004271"
    assert erste.beginn == "2026-05-01"
    assert erste.ende == "2027-01-27"
    assert erste.letzte_meldung == "2026-11-30"
    assert erste.erstmeldung == "2026-11-27"
    assert erste.krankenhausrelevant is True
    assert erste.art_des_grundes == "Sonstige"
    assert erste.to_dict()["krankenhausrelevant"] is True
    assert "Telefon" not in erste.to_dict()
    assert "E-Mail" not in erste.to_dict()


def test_leere_klassifikation_bleibt_leer():
    meldungen = parse_csv((FIXTURES / "lieferengpass.csv").read_bytes())
    ohne = next(m for m in meldungen if m.pzn == "56789012")
    assert ohne.klassifikation == ""


def test_latin1_und_semikolon_in_anfuehrungszeichen():
    row = (
        '12345678;1;LE2026009999;N/A;Erstmeldung;01.01.2026;01.02.2026;'
        '01.01.2026;Sonstige;"Müller; Beispiel 10 mg";A01AA01;Müllerstoff;nein;'
        'Beispiel Pharma GmbH;;;Grund;N/A;N/A;01.01.2026;Nein;Tablette;versrel'
    )
    payload = (HEADER + "\n" + row + "\n").encode("latin-1")
    meldungen = parse_csv(payload)
    assert len(meldungen) == 1
    assert meldungen[0].arzneimittel == "Müller; Beispiel 10 mg"
    assert meldungen[0].wirkstoffe == "Müllerstoff"


def test_kurze_zeile_wird_aufgefuellt():
    row = "12345678;1;LE2026009999;N/A;Erstmeldung;01.01.2026;01.02.2026;01.01.2026;Sonstige;Kurzmed"
    payload = (HEADER + "\n" + row + "\n").encode("utf-8")
    meldungen = parse_csv(payload)
    assert meldungen[0].arzneimittel == "Kurzmed"
    assert meldungen[0].klassifikation == ""


def test_quelle_mit_hinweis_ist_fehler():
    payload = (FIXTURES / "quelle_hinweis.html").read_bytes()
    with pytest.raises(AppError) as info:
        parse_csv(payload)
    assert info.value.code == 3
    assert "quelle" in info.value.message.lower()
    assert "lieferengpass" in info.value.message.lower()


def test_fehlende_kopfzeile_ist_fehler():
    with pytest.raises(AppError) as info:
        parse_csv(b"das ist keine csv\n")
    assert info.value.code == 3


def test_leere_csv_ist_quellenfehler():
    with pytest.raises(AppError) as info:
        parse_csv((HEADER + "\n").encode("utf-8"))
    assert info.value.code == 3
    assert "datenzeilen" in info.value.message.lower()


def test_datumsumwandlung():
    assert to_iso("31.01.2027") == "2027-01-31"
    assert to_iso("N/A") == ""
    assert to_iso("") == ""
    assert to_german_date("2027-01-31") == "31.01.2027"
    assert to_german_date("") == ""
