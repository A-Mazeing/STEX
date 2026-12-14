"""Taskmanager mit den Reitern "Zustände" und "Auswertung" (pollt status.json)."""
from tkinter import ttk

from ..aufbau import platz_taskmanager
from ..status import lies_status
from .fenster import fenster, vorholen
from .reiter_auswertung import ReiterAuswertung
from .reiter_zustaende import ReiterZustaende

POLL_MS = 100


class Taskmanager:
    def __init__(self):
        self.root, s = fenster("Taskmanager", "taskmanager")
        links, oben, breite, hoehe = platz_taskmanager(self.root, s)
        self.root.geometry(f"{breite}x{hoehe}+{links}+{oben}")
        self.lauf = None        # id des angezeigten Laufs

        self.buch = ttk.Notebook(self.root)
        self.buch.pack(fill="both", expand=True, padx=4, pady=4)
        self.zustaende = ReiterZustaende(self.buch, s)
        self.auswertung = ReiterAuswertung(self.buch, s, breite)
        self.auffrischen()

    def auffrischen(self):
        status = lies_status()
        if status and status["lauf"] != self.lauf:
            # neuer Lauf -> nach vorn holen. Aber nicht, wenn beim Oeffnen nur
            # ein alter, fertiger Lauf in status.json steht
            if self.lauf is not None or not status["fertig"]:
                vorholen(self.root)
                self.buch.select(self.zustaende.rahmen)
            self.lauf = status["lauf"]
        self.zustaende.zeige(status)
        self.auswertung.zeige(status)
        self.root.after(POLL_MS, self.auffrischen)


def main():
    tm = Taskmanager()
    tm.root.mainloop()


if __name__ == "__main__":
    main()
