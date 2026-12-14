"""Zustandsgraph mit Bereit-Warteschlange (F20).

Prozesse = farbige Marken in den Knoten, vorn in der Warteschlange ist rechts (an
der CPU). Bei einem Zustandswechsel wandert die Marke animiert den Pfeil entlang.
Koordinaten unten sind fuer Massstab 1, px() skaliert.
"""
import math
import time
import tkinter as tk
from tkinter import font as tkfont

from ..aufbau import schrift
from ..modell import BEENDET, BEREIT, BLOCKIERT, NEU, RECHNEND, ZEITSCHEIBE_MS
from .gemeinsam import AKZENT, BLASS, GEDAEMPFT, LINIE, TEXT, gekuerzt

GRAPH_B = 944
GRAPH_H = 266
MARKE_B = 100               # grosse Marke (bereit/rechnend), mit PID
MARKE_H = 40
KLEIN_B = 80                # kleine Marke (neu/beendet/blockiert), nur Name
KLEIN_H = 22
JE_REIHE = 4                # Marken pro Reihe in der Warteschlange
JE_SPALTE = 6               # in neu/beendet
KOPF_H = 22

OBEN, UNTEN = 38, 214
MITTE_Y = (OBEN + UNTEN) / 2
BAHN_Y = 20                 # y der Rueckleitung "Zeitscheibe abgelaufen"
BLOCK_Y = 247               # y der Leitungen zu/von "blockiert"
HINTEN_X = 198              # hinten in der Warteschlange
CPU_X = 748
TITEL_B = 84                # Platz fuer "blockiert"

# Zustand -> (links, oben, rechts, unten)
KNOTEN = {
    NEU:       (4, OBEN, 96, UNTEN),
    BEREIT:    (172, OBEN, 606, UNTEN),
    RECHNEND:  (690, OBEN, 806, UNTEN),
    BEENDET:   (848, OBEN, 940, UNTEN),
    BLOCKIERT: (250, 232, 700, 262),
}
TITEL = {NEU: "neu", BEREIT: "bereit (Warteschlange)", RECHNEND: "rechnend",
         BEENDET: "beendet"}

# Pfeil -> Eckpunkte (x, y, x, y, ...)
PFEILE = {
    "gestartet":  [96, MITTE_Y, 172, MITTE_Y],
    "gewaehlt":   [606, MITTE_Y, 690, MITTE_Y],
    "fertig":     [806, MITTE_Y, 848, MITTE_Y],
    "abgelaufen": [CPU_X, OBEN, CPU_X, BAHN_Y, HINTEN_X, BAHN_Y, HINTEN_X, OBEN],
    "wartet":     [CPU_X, UNTEN, CPU_X, BLOCK_Y, 700, BLOCK_Y],
    "ea-fertig":  [250, BLOCK_Y, HINTEN_X, BLOCK_Y, HINTEN_X, UNTEN],
}
# Pfeil -> (Text, x, y, Anker)
PFEILTEXTE = {
    "gestartet":  ("gestartet", 134, MITTE_Y - 6, "s"),
    "gewaehlt":   ("von der\nStrategie\ngewählt", 648, MITTE_Y - 6, "s"),
    "fertig":     ("fertig", 827, MITTE_Y - 6, "s"),
    "abgelaufen": ("Zeitscheibe abgelaufen: hinten anstellen", (CPU_X + HINTEN_X) / 2,
                   BAHN_Y - 3, "s"),
    "wartet":     ("wartet auf\nEin-/Ausgabe", CPU_X + 8, 236, "w"),
    "ea-fertig":  ("Ein-/Ausgabe\nfertig", HINTEN_X - 8, 236, "e"),
}
# (von, nach) -> Pfeil
UEBERGANG = {
    (NEU, BEREIT): "gestartet",
    (BEREIT, RECHNEND): "gewaehlt",
    (RECHNEND, BEREIT): "abgelaufen",
    (RECHNEND, BEENDET): "fertig",
    (RECHNEND, BLOCKIERT): "wartet",
    (BLOCKIERT, BEREIT): "ea-fertig",
}

FRAME_MS = 33               # ~30 fps
TEMPO = 1600                # px/s bei Massstab 1
MIN_WANDERUNG_S = 0.25
WANDERN_AB_MS = 500         # bei kuerzeren Scheiben keine Animation, wird eh nicht fertig

GESTRICHELT = (4, 3)


class Platz:
    # gross = mit PID in zweiter Zeile

    def __init__(self, x, y, breite, hoehe, gross):
        self.x = x
        self.y = y
        self.breite = breite
        self.hoehe = hoehe
        self.gross = gross

    def mitte(self):
        return (self.x + self.breite / 2, self.y + self.hoehe / 2)

    def um(self, mitte):
        return Platz(mitte[0] - self.breite / 2, mitte[1] - self.hoehe / 2, self.breite,
                     self.hoehe, self.gross)


def platz_cpu():
    return Platz(CPU_X - MARKE_B / 2, OBEN + KOPF_H + 8, MARKE_B, MARKE_H, True)


def berechne_plaetze(status):
    plaetze = {}

    # gleiche Reihenfolge wie die Liste fuer pick_next, vorderster rechts an der CPU
    rechts = KNOTEN[BEREIT][2]
    for i, name in enumerate(status["warteschlange"]):
        x = rechts - (i % JE_REIHE + 1) * (MARKE_B + 6)
        y = OBEN + KOPF_H + 8 + (i // JE_REIHE) * (MARKE_H + 6)
        plaetze[name] = Platz(x, y, MARKE_B, MARKE_H, True)

    # neu/beendet untereinander, ab dem 7. in mehreren Spalten
    for zustand in (NEU, BEENDET):
        links, rechts = KNOTEN[zustand][0], KNOTEN[zustand][2]
        namen = [p["name"] for p in status["prozesse"] if p["zustand"] == zustand]
        spalten = max(1, math.ceil(len(namen) / JE_SPALTE))
        breite = (rechts - links - 6) / spalten - 6
        for i, name in enumerate(namen):
            x = links + 6 + (i // JE_SPALTE) * (breite + 6)
            y = OBEN + KOPF_H + 3 + (i % JE_SPALTE) * (KLEIN_H + 3)
            plaetze[name] = Platz(x, y, breite, KLEIN_H, False)

    # blockiert nebeneinander, werden bei vielen schmaler
    links, oben, rechts, _ = KNOTEN[BLOCKIERT]
    namen = [p["name"] for p in status["prozesse"] if p["zustand"] == BLOCKIERT]
    breite = min(KLEIN_B, (rechts - links - TITEL_B) / max(1, len(namen)) - 4)
    for i, name in enumerate(namen):
        plaetze[name] = Platz(links + TITEL_B + i * (breite + 4), oben + 4, breite, KLEIN_H, False)

    for prozess in status["prozesse"]:
        if prozess["zustand"] == RECHNEND:
            plaetze[prozess["name"]] = platz_cpu()
    return plaetze


def weg_zwischen(von, nach, wechsel):
    # bei Zustandswechsel am Pfeil entlang, sonst (Aufruecken) direkt
    punkte = PFEILE.get(UEBERGANG.get(wechsel), [])
    return [von.mitte()] + list(zip(punkte[0::2], punkte[1::2])) + [nach.mitte()]


def laenge(weg):
    return sum(math.dist(weg[i], weg[i + 1]) for i in range(len(weg) - 1))


def punkt_auf_weg(weg, anteil):
    # anteil 0..1 der Gesamtlaenge
    rest = anteil * laenge(weg)
    for (ax, ay), (bx, by) in zip(weg, weg[1:]):
        stueck = math.dist((ax, ay), (bx, by))
        if rest <= stueck and stueck > 0:
            return (ax + (bx - ax) * rest / stueck, ay + (by - ay) * rest / stueck)
        rest -= stueck
    return weg[-1]


class Zustandsgraph:
    def __init__(self, eltern, s):
        self.s = s
        self.flaeche = tk.Canvas(eltern, width=self.px(GRAPH_B), height=self.px(GRAPH_H),
                                 bg="white", highlightthickness=0)
        self.fett = schrift(s, 14, True)
        self.normal = schrift(s, 14)
        self.klein = schrift(s, 13)
        self.eng = schrift(s, 13, True)             # fuer kleine Marken
        self.mass_fett = tkfont.Font(font=self.fett)
        self.mass_eng = tkfont.Font(font=self.eng)

        self.lauf = None
        self.alte_plaetze = {}
        self.alte_zustaende = {}
        self.anim_job = None                        # after()-id
        self.leuchtend = set()

        self.zeichne_geruest()

    def px(self, v):
        return round(v * self.s)

    def pack(self, **kw):
        self.flaeche.pack(**kw)

    # statischer Teil, wird nur einmal gezeichnet

    def zeichne_geruest(self):
        flaeche, px = self.flaeche, self.px
        for zustand, (links, oben, rechts, unten) in KNOTEN.items():
            dicke = 3 if zustand == RECHNEND else 2
            flaeche.create_rectangle(px(links), px(oben), px(rechts), px(unten),
                                     outline=GEDAEMPFT, fill="#f7f9fb", width=dicke)
            if zustand == BLOCKIERT:
                flaeche.create_text(px(links + 8), px((oben + unten) / 2), text="blockiert",
                                    font=self.fett, fill=TEXT, anchor="w")
            else:
                flaeche.create_text(px((links + rechts) / 2), px(oben + KOPF_H / 2 + 1),
                                    text=TITEL[zustand], font=self.fett, fill=TEXT)

        links, _, rechts, _ = KNOTEN[BEREIT]
        flaeche.create_text(px(links + 8), px(OBEN + KOPF_H / 2 + 1), text="hinten",
                            font=self.klein, fill=GEDAEMPFT, anchor="w")
        flaeche.create_text(px(rechts - 8), px(OBEN + KOPF_H / 2 + 1), text="vorn",
                            font=self.klein, fill=GEDAEMPFT, anchor="e")

        # CPU-Platz, "frei" nur wenn keiner rechnet
        platz = platz_cpu()
        flaeche.create_rectangle(px(platz.x), px(platz.y), px(platz.x + MARKE_B),
                                 px(platz.y + MARKE_H), outline=LINIE, dash=GESTRICHELT,
                                 fill="white")
        flaeche.create_text(px(CPU_X), px(platz.y + MARKE_H / 2), text="frei",
                            font=self.klein, fill=BLASS, tags="frei")
        flaeche.create_text(px(CPU_X), px(platz.y + MARKE_H + 14), text="1 Kern",
                            font=self.klein, fill=GEDAEMPFT)

        for name, punkte in PFEILE.items():
            text, x, y, anker = PFEILTEXTE[name]
            flaeche.create_line(*[px(v) for v in punkte], arrow="last", width=2,
                                fill=GEDAEMPFT, tags=f"pf:{name}")
            flaeche.create_text(px(x), px(y), text=text, font=self.klein, fill=GEDAEMPFT,
                                justify="center", anchor=anker, tags=f"pt:{name}")

    def zeige(self, status):
        self.beende_wanderung()
        if not status:
            self.flaeche.delete("marke")
            self.flaeche.itemconfigure("frei", state="normal")
            self.lauf = None
            self.alte_plaetze = {}
            self.alte_zustaende = {}
            return

        plaetze = berechne_plaetze(status)
        zustaende = {p["name"]: p["zustand"] for p in status["prozesse"]}

        # wer hat sich seit dem letzten Mal bewegt (nur im selben Lauf)?
        # wege: name -> (punkte, dauer_s, pfeil oder None)
        wege = {}
        if status["lauf"] == self.lauf:
            for name, platz in plaetze.items():
                alt = self.alte_plaetze.get(name)
                if alt and alt.mitte() != platz.mitte():
                    wechsel = (self.alte_zustaende.get(name), zustaende[name])
                    weg = weg_zwischen(alt, platz, wechsel)
                    dauer = max(MIN_WANDERUNG_S, laenge(weg) / TEMPO)
                    wege[name] = (weg, dauer, UEBERGANG.get(wechsel))
        self.lauf = status["lauf"]
        self.alte_plaetze = plaetze
        self.alte_zustaende = zustaende

        if wege and ZEITSCHEIBE_MS * status["zeitlupe"] >= WANDERN_AB_MS:
            self.wandere(time.time(), status, plaetze, wege)
        else:
            self.zeichne_marken(status, plaetze)

    def zeichne_marken(self, status, plaetze, unterwegs=()):
        self.flaeche.delete("marke")
        schlange = status["warteschlange"]
        zwei_reihen = len(schlange) > JE_REIHE
        cpu_frei = True

        for prozess in status["prozesse"]:
            name = prozess["name"]
            platz = plaetze.get(name)
            if not platz:
                continue
            if prozess["zustand"] == RECHNEND:
                cpu_frei = False
            gewaehlt = name == status["gewaehlt"] and name in schlange and name not in unterwegs
            self.zeichne_marke(prozess, platz, gewaehlt, zwei_reihen)

        self.flaeche.itemconfigure("frei", state="normal" if cpu_frei else "hidden")

    def zeichne_marke(self, prozess, platz, gewaehlt, zwei_reihen):
        # gewaehlt -> dicker Rand
        flaeche, px = self.flaeche, self.px
        x, y, breite, hoehe = platz.x, platz.y, platz.breite, platz.hoehe
        mitte_x = px(x + breite / 2)

        flaeche.create_rectangle(px(x), px(y), px(x + breite), px(y + hoehe),
                                 fill=prozess["farbe"], outline=TEXT if gewaehlt else "white",
                                 width=3 if gewaehlt else 1, tags="marke")

        zweite_zeile = None
        if platz.gross and prozess["pid"] is not None:
            zweite_zeile = f"PID {prozess['pid']}"
        if gewaehlt and zwei_reihen:
            zweite_zeile = "gewählt"        # drunter ist kein Platz, da liegt die 2. Reihe

        mass = self.mass_fett if platz.gross else self.mass_eng
        name = gekuerzt(prozess["name"], mass, px(breite - 8))
        if zweite_zeile:
            flaeche.create_text(mitte_x, px(y + hoehe / 2 - 8), text=name, fill="white",
                                font=self.fett, tags="marke")
            flaeche.create_text(mitte_x, px(y + hoehe / 2 + 9), text=zweite_zeile, fill="white",
                                font=self.klein, tags="marke")
        else:
            flaeche.create_text(mitte_x, px(y + hoehe / 2), text=name, fill="white",
                                font=self.fett if platz.gross else self.eng, tags="marke")

        if gewaehlt and not zwei_reihen:
            flaeche.create_text(mitte_x, px(y + hoehe + 5), text="▲\ngewählt", fill=TEXT,
                                font=self.normal, anchor="n", justify="center", tags="marke")

    # Animation

    def wandere(self, beginn, status, plaetze, wege):
        self.anim_job = None
        vergangen = time.time() - beginn
        zwischenstand = dict(plaetze)
        unterwegs = set()
        pfeile = set()
        for name, (weg, dauer, pfeil) in wege.items():
            if vergangen < dauer:
                unterwegs.add(name)
                if pfeil:
                    pfeile.add(pfeil)
                zwischenstand[name] = plaetze[name].um(punkt_auf_weg(weg, vergangen / dauer))
        self.leuchte(pfeile)
        self.zeichne_marken(status, zwischenstand, unterwegs)
        if unterwegs:
            self.anim_job = self.flaeche.after(
                FRAME_MS, lambda: self.wandere(beginn, status, plaetze, wege))

    def beende_wanderung(self):
        if self.anim_job is not None:
            self.flaeche.after_cancel(self.anim_job)
            self.anim_job = None
        self.leuchte(set())

    def leuchte(self, pfeile):
        if pfeile == self.leuchtend:
            return
        self.leuchtend = pfeile
        for name in PFEILE:
            farbe, dicke = (AKZENT, 4) if name in pfeile else (GEDAEMPFT, 2)
            self.flaeche.itemconfigure(f"pf:{name}", fill=farbe, width=dicke)
            self.flaeche.itemconfigure(f"pt:{name}", fill=farbe)
