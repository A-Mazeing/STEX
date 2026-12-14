"""Reiter "Auswertung": Kennzahlen + Ablauftabelle nach dem Lauf.

Bewusst kein Gantt-/Zeitdiagramm, beide Gruppen arbeiten nur mit dem
Zustandsgraphen (Entscheidung 28.11.2026).
"""
import tkinter as tk

from ..aufbau import schrift
from ..kennzahlen import ablaufzeilen
from .fenster import baue_tabelle
from .gemeinsam import GEDAEMPFT, HINTERGRUND, TEXT

SPALTEN = {
    "name": ("Prozess", 190),
    "ankunft": ("Ankunft", 110),
    "bedienzeit": ("Bedienzeit", 130),
    "antwort": ("Antwortzeit", 130),
    "umlauf": ("Umlaufzeit", 130),
    "warten": ("Wartezeit", 130),
}
ABLAUF_SPALTEN = {
    "t": ("Zeitscheibe", 110),
    "rechnend": ("rechnend", 170),
    "bereit": ("bereit (Warteschlange, vorn zuerst)", 370),
    "blockiert": ("blockiert", 170),
}
ABLAUF_ZEILEN = 7

ERKLAERUNG = ("Antwortzeit: so viele Zeitscheiben vergehen ab der Ankunft, bis der Prozess "
              "zum ersten Mal rechnet. Umlaufzeit: so viele Zeitscheiben von der Ankunft, bis "
              "er fertig ist (die letzte Zeile in „rechnend“ zählt mit). Wartezeit: so viele "
              "Zeilen steht er in „bereit“.")


def mit_komma(x):
    return f"{x:.2f}".replace(".", ",")


class ReiterAuswertung:
    def __init__(self, buch, s, fensterbreite):
        self.ausgewertet = None     # id des Laufs in der Tabelle
        rand = round(8 * s)

        self.rahmen = tk.Frame(buch, bg=HINTERGRUND)
        buch.add(self.rahmen, text="Auswertung")

        self.ueberschrift = tk.Label(
            self.rahmen, bg=HINTERGRUND, font=schrift(s, 15), fg=GEDAEMPFT, anchor="w",
            text="Kennzahlen und Ablauftabelle erscheinen, wenn ein Lauf beendet ist.")
        self.ueberschrift.pack(fill="x", padx=rand, pady=(rand, 0))

        self.tabelle = baue_tabelle(self.rahmen, SPALTEN, 4, s)
        self.tabelle.pack(fill="x", padx=rand, pady=(rand // 2, rand // 2))

        tk.Label(self.rahmen, bg=HINTERGRUND, font=schrift(s, 15, True), fg=TEXT, anchor="w",
                 text="Ablauftabelle: der Zustandsgraph, Zeitscheibe für Zeitscheibe"
                 ).pack(fill="x", padx=rand)
        tk.Label(self.rahmen, bg=HINTERGRUND, font=schrift(s, 13), fg=GEDAEMPFT, anchor="w",
                 justify="left", wraplength=fensterbreite - 4 * rand, text=ERKLAERUNG
                 ).pack(fill="x", padx=rand)

        kasten = tk.Frame(self.rahmen, bg=HINTERGRUND)
        kasten.pack(fill="both", expand=True, padx=rand, pady=(rand // 2, rand // 2))
        self.ablauf = baue_tabelle(kasten, ABLAUF_SPALTEN, ABLAUF_ZEILEN, s)
        scroll = tk.Scrollbar(kasten, orient="vertical", command=self.ablauf.yview)
        self.ablauf.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.ablauf.pack(side="left", fill="both", expand=True)

    def zeige(self, status):
        if status and status["fertig"] and self.ausgewertet != status["lauf"]:
            self.ausgewertet = status["lauf"]
            self.werte_aus(status)

    def werte_aus(self, status):
        self.tabelle.delete(*self.tabelle.get_children())
        self.ablauf.delete(*self.ablauf.get_children())
        werte = status["kennzahlen"]
        if not werte:
            return
        self.ueberschrift.configure(
            text=f"{status['strategie']} mit Workload {status['workload']}. "
                 "Alle Zeiten in Zeitscheiben.")

        self.tabelle.configure(height=min(7, len(status["prozesse"]) + 1))
        for prozess in status["prozesse"]:
            w = werte[prozess["name"]]
            zeile = (prozess["name"], prozess["ankunft"], prozess["bedienzeit"],
                     w["antwort"], w["umlauf"], w["warten"])
            self.tabelle.insert("", "end", values=zeile)
        mittel = werte["mittel"]
        zeile = ("Mittelwert", "", "", mit_komma(mittel["antwort"]),
                 mit_komma(mittel["umlauf"]), mit_komma(mittel["warten"]))
        self.tabelle.insert("", "end", values=zeile)

        for zeile in ablaufzeilen(status["ablauf"], status["ablauf_schlange"],
                                  status["ablauf_blockiert"]):
            self.ablauf.insert("", "end", values=zeile)
