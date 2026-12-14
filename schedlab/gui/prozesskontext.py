"""Prozesskontext-Tabelle (F21). Oben die bereiten Prozesse in Warteschlangen-
Reihenfolge, darunter der Rest. Ab 6 Prozessen wird gescrollt.
"""
import tkinter as tk
from tkinter import ttk

from ..modell import BEENDET, BLOCKIERT, NEU, RECHNEND
from .fenster import baue_tabelle
from .gemeinsam import HINTERGRUND

# key -> (Titel, Breite)
SPALTEN = {
    "platz": ("Platz", 82),
    "name": ("Prozess", 130),
    "pid": ("PID", 80),
    "zustand": ("Zustand", 100),
    "prioritaet": ("Priorität", 90),
    "ankunft": ("Ankunft", 90),
    "bedienzeit": ("Bedienzeit", 100),
    "rest": ("Rest", 70),
    "wartet": ("wartet seit", 100),
    "wartezeit": ("Wartezeit", 86),
}
ZEILEN = 6

# Sortierung unterhalb der Warteschlange
RANG = {RECHNEND: 0, BLOCKIERT: 1, NEU: 2, BEENDET: 3}


def kontext_zeilen(status):
    # -> [(farbe, werte), ...]
    schlange = status["warteschlange"]
    by_name = {p["name"]: p for p in status["prozesse"]}
    bereite = [by_name[name] for name in schlange]
    uebrige = [p for p in status["prozesse"] if p["name"] not in schlange]
    uebrige.sort(key=lambda p: RANG.get(p["zustand"], 4))

    zeilen = []
    for nummer, prozess in enumerate(bereite + uebrige):
        platz = "–"
        wartet_seit = "–"
        if nummer < len(schlange):
            platz = "1 (vorn)" if nummer == 0 else str(nummer + 1)
            wartet_seit = status["t"] - prozess["bereit_seit"]
        pid = "–" if prozess["pid"] is None else prozess["pid"]
        zeilen.append((prozess["farbe"], (
            platz, prozess["name"], pid, prozess["zustand"], prozess["prioritaet"],
            prozess["ankunft"], prozess["bedienzeit"], prozess["restzeit"], wartet_seit,
            prozess["wartezeit"])))
    return zeilen


class Kontexttabelle:
    def __init__(self, eltern, s):
        self.rahmen = tk.Frame(eltern, bg=HINTERGRUND)
        self.tabelle = baue_tabelle(self.rahmen, SPALTEN, ZEILEN, s)
        self.tabelle.configure(selectmode="none")
        scroll = ttk.Scrollbar(self.rahmen, orient="vertical", command=self.tabelle.yview)
        self.tabelle.configure(yscrollcommand=scroll.set)
        self.tabelle.pack(side="left")
        scroll.pack(side="left", fill="y")

    def pack(self, **kw):
        self.rahmen.pack(**kw)

    def zeige(self, status):
        # Zeilen nur updaten/verschieben statt neu anlegen, sonst springt der Scroll
        tabelle = self.tabelle
        zeilen = kontext_zeilen(status) if status else []
        namen = [werte[1] for _, werte in zeilen]
        for name in tabelle.get_children():
            if name not in namen:
                tabelle.delete(name)
        for nummer, (farbe, werte) in enumerate(zeilen):
            name = werte[1]
            if not tabelle.exists(name):
                tabelle.tag_configure(farbe, foreground=farbe)
                tabelle.insert("", "end", iid=name, tags=(farbe,))
            tabelle.item(name, values=werte)
            tabelle.move(name, "", nummer)
