"""Kommandozeile des Scheduling-Kerns. Die Steuerung startet Laeufe mit demselben Aufruf.

    python3 -m schedlab fcfs konvoi                  Strategie und Workload
    python3 -m schedlab rr gestaffelt --zeitlupe 5   jede Zeitscheibe fuenfmal so lang
    python3 -m schedlab sjf konvoi --fenster --zeitlupe 10
                                                     mit Programmfenstern
    python3 -m schedlab meins konvoi                 die eigene Strategie aus der Werkstatt

Rueckgabe: 0 = Lauf beendet, 1 = abgebrochen, 3 = Fehler in der eigenen Strategie.
"""
import argparse
import signal
import sys

from .dispatcher import Dispatcher, vermerke
from .eigene import FEHLER_IN_STRATEGIE, StrategieFehler, lade_eigene
from .kennzahlen import ablauftabelle, tabelle
from .modell import lade_workload
from .status import loesche_fehler, schreibe_fehler
from .strategien import MEINS, STRATEGIEN


def parse_args():
    parser = argparse.ArgumentParser(prog="python3 -m schedlab", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("strategie", choices=list(STRATEGIEN) + [MEINS])
    parser.add_argument("workload",
                        help="Name aus dem Ordner workloads oder Pfad zu einer JSON-Datei")
    parser.add_argument("--zeitlupe", type=float, default=1.0,
                        help="Faktor; unter 1 läuft es schneller")
    parser.add_argument("--fenster", action="store_true",
                        help="Programme mit Fenster (braucht DISPLAY)")
    parser.add_argument("--nur", nargs="+", default=[], metavar="PROGRAMM",
                        help="offener Workload: Der Lauf beginnt nur mit diesen Programmen")
    parser.add_argument("--einzelschritt", action="store_true",
                        help="vor jeder Entscheidung auf „Schritt“ im Taskmanager warten")
    return parser.parse_args()


def melde_zeitscheibe(t, warteschlange, rechnet, gewaehlt):
    schlange = ", ".join(warteschlange) or "-"
    wer = rechnet or "(CPU frei)"
    hinweis = "gewählt" if gewaehlt else ""
    print(f"  {t:>3}   {schlange:<34}{wer:<12}{hinweis}", flush=True)


def on_sigterm(signum, frame):
    # "Abbruch" in der Steuerung schickt SIGTERM -> wie Strg+C behandeln
    raise KeyboardInterrupt


def melde_fehler(fehler):
    # Konsole + Werkstatt
    print("\n  Fehler in eurer Strategie:\n")
    for zeile in fehler.als_text().split("\n"):
        print(f"  {zeile}")
    print()
    schreibe_fehler(fehler.als_dict())


def main():
    args = parse_args()
    signal.signal(signal.SIGTERM, on_sigterm)

    if args.strategie == MEINS:
        try:
            strategie = lade_eigene()
        except StrategieFehler as fehler:
            # schon das Laden geht schief, also gar nicht erst starten
            vermerke("fehler", lauf=None, **fehler.als_dict())
            melde_fehler(fehler)
            return FEHLER_IN_STRATEGIE
        loesche_fehler()
    else:
        strategie = STRATEGIEN[args.strategie]
    # katalog != None -> offener Workload (Programme per Desktop-Symbol)
    workload_name, prozesse, katalog = lade_workload(args.workload)
    if args.nur and katalog is not None:
        prozesse = []       # vom Desktop gestartet, nur die angeklickten

    print(f"\n  Strategie: {strategie.name}   Workload: {workload_name}   "
          f"Zeitlupe: {args.zeitlupe:g}")
    print()
    print(f"  {'t':>3}   {'Warteschlange (vorn zuerst)':<34}{'rechnet':<12}")

    dispatcher = Dispatcher(prozesse, strategie, workload_name, args.zeitlupe, melde_zeitscheibe,
                            fenster=args.fenster, einzelschritt=args.einzelschritt,
                            katalog=katalog, zuerst=args.nur)
    if not dispatcher.lauf():
        if dispatcher.fehler is not None:
            melde_fehler(dispatcher.fehler)
            return FEHLER_IN_STRATEGIE
        print("\n  Der Lauf wurde abgebrochen.\n")
        return 1

    print()
    print(ablauftabelle(dispatcher.ablauf, dispatcher.ablauf_schlange,
                        dispatcher.ablauf_blockiert))
    print()
    print(tabelle(dispatcher.prozesse))
    print("  Bedienzeit, Antwort, Umlauf und Warten in Zeitscheiben\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
