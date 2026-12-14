"""Reiter "Zustände": Zustandsgraph, Start/Schritt und Prozesskontext.

"Auf Start warten" -> neuer Lauf bleibt in "bereit" stehen bis jemand Start drueckt.
"""
import time
import tkinter as tk
from tkinter import ttk

from ..aufbau import schrift
from ..modell import ZEITSCHEIBE_MS
from ..status import lies_steuerung, schreibe_steuerung, setze_warten, soll_warten
from .gemeinsam import AKZENT, HINTERGRUND, RAND, TEXT
from .prozesskontext import Kontexttabelle
from .zustandsgraph import Zustandsgraph

BALKEN_MS = 50


class ReiterZustaende:
    def __init__(self, buch, s):
        self.status = None
        rand = round(8 * s)
        self.rahmen = tk.Frame(buch, bg=HINTERGRUND)
        buch.add(self.rahmen, text="Zustände")

        self.graph = Zustandsgraph(self.rahmen, s)
        self.graph.pack(pady=(rand // 2, 0))

        zeile = tk.Frame(self.rahmen, bg=HINTERGRUND)
        zeile.pack(fill="x", padx=rand, pady=round(6 * s))
        self.warten = tk.BooleanVar(value=soll_warten())
        tk.Checkbutton(zeile, text="Auf Start warten", variable=self.warten, bg=HINTERGRUND,
                       activebackground=HINTERGRUND, fg=TEXT, font=schrift(s, 15),
                       highlightthickness=0, command=lambda: setze_warten(self.warten.get())
                       ).pack(side="left")
        self.knopf_start = ttk.Button(zeile, text="Start", command=self.start,
                                      style="Haupt.TButton")
        self.knopf_schritt = ttk.Button(zeile, text="Schritt", command=self.schritt)
        for knopf in (self.knopf_start, self.knopf_schritt):
            knopf.pack(side="right", padx=(rand, 0))

        # Fortschrittsbalken der aktuellen Zeitscheibe
        self.balken_b = round(180 * s)
        self.balken = tk.Canvas(zeile, width=self.balken_b, height=round(14 * s), bg="white",
                                highlightthickness=1, highlightbackground=RAND)
        self.balken.pack(side="right", padx=(rand, 2 * rand))
        self.fuellung = self.balken.create_rectangle(0, 0, 0, 99, outline="", fill=AKZENT)
        self.scheibe = tk.Label(zeile, bg=HINTERGRUND, fg=TEXT, font=schrift(s, 15))
        self.scheibe.pack(side="right")

        self.kontext = Kontexttabelle(self.rahmen, s)
        self.kontext.pack()
        self.zeige_balken()

    def start(self):
        schreibe_steuerung({"modus": "lauf"})

    def schritt(self):
        if self.status:
            schreibe_steuerung({"modus": "schritt",
                                "schritt": self.status["entscheidungen"] + 1})

    def zeige(self, status):
        # status None = kein Lauf
        if status != self.status:
            self.status = status
            self.graph.zeige(status)
            self.kontext.zeige(status)

        laeuft = bool(status) and not status["fertig"]
        modus = lies_steuerung().get("modus")
        self.schalte(self.knopf_start, laeuft and modus != "lauf")
        self.schalte(self.knopf_schritt, laeuft and modus == "schritt" and status["wartet"])
        self.scheibe.configure(text=f"Zeitscheibe {status['t']}" if laeuft else "Zeitscheibe –")

    def schalte(self, btn, ein):
        btn.state(["!disabled" if ein else "disabled"])

    def zeige_balken(self):
        # geht nach der Uhr, ist also nur ungefaehr
        status = self.status
        anteil = 0.0
        if status and not status["fertig"] and status["laeuft_seit"]:
            dauer_s = ZEITSCHEIBE_MS * status["zeitlupe"] / 1000.0
            anteil = min(1.0, (time.time() - status["laeuft_seit"]) / dauer_s)
        self.balken.coords(self.fuellung, 0, 0, self.balken_b * anteil, 99)
        self.rahmen.after(BALKEN_MS, self.zeige_balken)
