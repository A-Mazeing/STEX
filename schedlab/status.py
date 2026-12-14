"""Dateien, ueber die Dispatcher und GUI kommunizieren (Ordner: $SCHEDLAB_DATEN oder /tmp/schedlab).

status.json     Dispatcher -> GUI, aktueller Stand
steuer.json     {"modus": "lauf" | "halt" | "schritt", "schritt": n}
warten          existiert -> neuer Lauf wartet auf "Start"
fehler.json     letzter Fehler der eigenen Strategie (fuer die Werkstatt)
anwenden        Werkstatt -> Steuerung: "Meine Strategie" auswaehlen
programmstarts/ eine Datei pro Doppelklick auf ein Desktop-Symbol
"""
import json
import os
import time
from pathlib import Path

DATEN = Path(os.environ.get("SCHEDLAB_DATEN", "/tmp/schedlab"))
STATUS = DATEN / "status.json"
STEUER = DATEN / "steuer.json"
WARTEN = DATEN / "warten"
FEHLER = DATEN / "fehler.json"
ANWENDEN = DATEN / "anwenden"
PROGRAMMSTARTS = DATEN / "programmstarts"
EA = DATEN / "ea"       # Merkdateien fuer gedrueckte E/A-Knoepfe


def _write(pfad, daten):
    DATEN.mkdir(parents=True, exist_ok=True)
    # erst .tmp schreiben, dann atomar ersetzen -> niemand liest eine halbe Datei
    tmp = pfad.with_suffix(".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, pfad)


def _read(pfad):
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _remove(pfad):
    # True, wenn die Datei da war
    try:
        os.remove(pfad)
    except OSError:
        return False
    return True


FASSUNG = 3     # Version von status.json, alte Versionen zaehlen als "kein Lauf"


def schreibe_status(daten):
    daten["fassung"] = FASSUNG
    _write(STATUS, daten)


def lies_status():
    status = _read(STATUS)
    if not status or status.get("fassung") != FASSUNG:
        return None
    return status


def schreibe_steuerung(daten):
    _write(STEUER, daten)


def lies_steuerung():
    return _read(STEUER) or {"modus": "lauf"}


def setze_warten(ein):
    # Haken "Auf Start warten", gilt ab dem naechsten Lauf
    if ein:
        DATEN.mkdir(parents=True, exist_ok=True)
        WARTEN.touch()
    else:
        _remove(WARTEN)


def soll_warten():
    return WARTEN.exists()


def schreibe_fehler(fehler):
    eintrag = dict(fehler)
    eintrag["nr"] = time.time()         # damit die Werkstatt merkt, dass er neu ist
    _write(FEHLER, eintrag)


def lies_fehler():
    return _read(FEHLER)


def loesche_fehler():
    _remove(FEHLER)


def wuensche_meins():
    DATEN.mkdir(parents=True, exist_ok=True)
    ANWENDEN.touch()


def hole_wunsch_meins():
    # holt den Wunsch ab (Datei wird geloescht)
    return _remove(ANWENDEN)


# Programmstarts ueber die Desktop-Symbole

def schreibe_programmstart(name):
    PROGRAMMSTARTS.mkdir(parents=True, exist_ok=True)
    (PROGRAMMSTARTS / f"{time.time_ns()}.json").write_text(
        json.dumps({"name": name}, ensure_ascii=False), encoding="utf-8")


def hole_programmstarts():
    # Namen in Klick-Reihenfolge, danach sind sie abgeholt
    namen = []
    for datei in sorted(PROGRAMMSTARTS.glob("*.json")):
        wunsch = _read(datei)
        if _remove(datei) and wunsch:
            namen.append(wunsch.get("name"))
    return namen
