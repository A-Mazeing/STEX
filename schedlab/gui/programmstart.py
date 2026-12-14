"""Programm vom Desktop/Startmenue starten:  python3 -m schedlab.gui.programmstart Musik

offener Lauf aktiv -> Dispatcher nimmt es dazu
kein Lauf          -> Steuerung (ggf. unsichtbar) startet einen offenen Lauf damit
fester Workload    -> wird abgelehnt, der Ablauf soll reproduzierbar bleiben
"""
import sys

from ..status import lies_status, schreibe_programmstart
from .fenster import oeffne


def starte_programm(name):
    schreibe_programmstart(name)
    status = lies_status()
    if status is None or status["fertig"]:
        oeffne("steuerung", verborgen=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        starte_programm(sys.argv[1])
