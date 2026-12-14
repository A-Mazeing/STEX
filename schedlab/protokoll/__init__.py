"""Optionales Protokoll: eine JSON-Zeile pro Ereignis in $SCHEDLAB_DATEN/protokoll.jsonl
(im Kurs ergebnisse/aktuell/stationNN/). Keine Personennamen.

Arten: start, quelltext, scheibe, schritt, programmstart, programmstart_abgelehnt,
ea, abbruch, fehler, ende, pruefung

EIN = False -> es wird nichts geschrieben. Zum Einschalten EIN = True, dann
kurs.sh bauen/stopp/start. Der Ordner kann auch einfach geloescht werden.
"""
import json
import time

from ..eigene import StrategieFehler, lies_quelltext
from ..status import DATEN

EIN = False


def vermerke(art, **felder):
    if not EIN:
        return
    if art == "pruefung":
        try:
            felder["quelltext"] = lies_quelltext()
        except StrategieFehler:
            felder["quelltext"] = None
    DATEN.mkdir(parents=True, exist_ok=True)
    eintrag = {"zeit": time.strftime("%Y-%m-%d %H:%M:%S"), "art": art}
    eintrag.update(felder)
    with (DATEN / "protokoll.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
