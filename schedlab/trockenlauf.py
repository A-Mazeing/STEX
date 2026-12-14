"""Trockenlauf = Dispatcher ohne echte Prozesse (fuer "Prüfen" in der Werkstatt).

    python3 -m schedlab.trockenlauf              eigene Strategie an allen Workloads
    python3 -m schedlab.trockenlauf rr konvoi    eine Strategie, ein Workload

Gibt genau eine Zeile JSON aus ({"ok": ...}), prints der Strategie werden geschluckt.
"""
import contextlib
import io
import json
import sys

from .dispatcher import Dispatcher, vermerke
from .eigene import StrategieFehler, lade_eigene
from .kennzahlen import kennzahlen
from .modell import ZEITSCHEIBE_MS, lade_workload, workloads
from .strategien import MEINS, STRATEGIEN

MAX_SCHEIBEN = 10_000   # Schutz gegen Endlos-Workloads, real braucht keiner so viele


class Trockenlauf(Dispatcher):
    # kein echtes Programm, keine Wartezeiten, kein Status - nur mitzaehlen

    def _starte(self, p, warten=True):
        p.pid = 0               # Dummy-PID

    def _lasse_rechnen(self, p):
        if self.t >= MAX_SCHEIBEN:
            raise StrategieFehler(f"Der Lauf dauert länger als {MAX_SCHEIBEN} Zeitscheiben.")
        p.cpu_ms = (p.scheiben + 1) * ZEITSCHEIBE_MS
        return p.scheiben + 1 >= p.bedienzeit

    def _cleanup(self):
        pass

    def _warte(self, sekunden):
        pass

    def _setze_modus(self):
        pass

    def _warte_auf_freigabe(self, nr):
        pass

    def _schreibe_status(self, **angaben):
        pass

    def _vermerke(self, art, **felder):
        pass


def spiele_durch(strategie, workload):
    # -> (ablauf, kennzahlen), wirft StrategieFehler
    name, prozesse, _ = lade_workload(workload)
    lauf = Trockenlauf(prozesse, strategie, name)
    lauf.lauf()
    if lauf.fehler is not None:
        if lauf.fehler.wo:
            lauf.fehler.wo = f"Workload „{name}“, {lauf.fehler.wo}"
        else:
            lauf.fehler.wo = f"Workload „{name}“"
        raise lauf.fehler
    return lauf.ablauf, kennzahlen(prozesse)


def pruefe_eigene(pfad=None):
    namen = []
    try:
        for datei, daten in workloads().items():
            # pro Workload ein frisches Objekt, wie im echten Lauf
            strategie = lade_eigene(pfad)
            spiele_durch(strategie, datei)
            namen.append(daten.get("name", datei))
        if not namen:
            lade_eigene(pfad)
    except StrategieFehler as fehler:
        return {"ok": False, "fehler": fehler.als_dict()}
    return {"ok": True, "workloads": namen}


def main():
    argv = sys.argv[1:]
    with contextlib.redirect_stdout(io.StringIO()):
        if not argv:
            ergebnis = pruefe_eigene()
            vermerke("pruefung", ok=ergebnis["ok"], fehler=ergebnis.get("fehler"))
        else:
            kurzname, workload = argv[0], argv[1]
            try:
                strategie = lade_eigene() if kurzname == MEINS else STRATEGIEN[kurzname]
                ablauf, werte = spiele_durch(strategie, workload)
                ergebnis = {"ok": True, "ablauf": ablauf, "kennzahlen": werte}
            except StrategieFehler as fehler:
                ergebnis = {"ok": False, "fehler": fehler.als_dict()}

    print(json.dumps(ergebnis, ensure_ascii=False))
    return 0 if ergebnis["ok"] else 3


if __name__ == "__main__":
    sys.exit(main())
