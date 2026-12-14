"""Desktop der Station. Links die Werkzeuge, rechts die Programme des offenen
Workloads (Musik, Browser, Editor) - Doppelklick startet sie als echten Prozess.
"""
import os
import tkinter as tk

from ..aufbau import LEISTE_H, massstab, schrift, symbol, symbol_programm
from ..modell import offener_workload
from .fenster import oeffne
from .programmstart import starte_programm

PROGRAMM = "programm:"      # Prefix, z.B. "programm:Musik"

# Reihenfolge wie im Unterricht
PROGRAMME = [("aufgaben", "Aufgaben"), ("steuerung", "Steuerung"),
             ("taskmanager", "Taskmanager"), ("werkstatt", "Werkstatt")]

# Hintergrund-Verlauf (RGB)
FARBE_OBEN = (0x3F, 0x8F, 0xD8)
FARBE_UNTEN = (0x12, 0x4E, 0x96)
STREIFEN = 48

AUSWAHL_FLAECHE = "#3b82c9"
AUSWAHL_RAND = "#d6e8fb"


class Schreibtisch:
    def __init__(self):
        self.root = tk.Tk(className="schedlab-schreibtisch")
        self.root.title("Desktop")
        self.breite = self.root.winfo_screenwidth()
        self.hoehe = self.root.winfo_screenheight()
        self.root.geometry(f"{self.breite}x{self.hoehe}+0+0")
        try:
            self.root.attributes("-type", "desktop")
        except tk.TclError:
            self.root.overrideredirect(True)
        self.s = massstab(self.root)

        self.flaeche = tk.Canvas(self.root, width=self.breite, height=self.hoehe,
                                 highlightthickness=0, bd=0)
        self.flaeche.pack(fill="both", expand=True)

        self.gewaehlt = None
        self.rahmen = {}        # rolle -> Auswahlrahmen
        self.bilder = []        # Referenzen halten (GC)

        self.zeichne_hintergrund()
        for nummer, (rolle, titel) in enumerate(PROGRAMME):
            self.zeichne_symbol(nummer, rolle, titel)
        # rechte Spalte
        offen = offener_workload()
        programme = offen[1].get("prozesse", []) if offen else []
        for nummer, eintrag in enumerate(programme):
            self.zeichne_symbol(nummer, PROGRAMM + eintrag["name"], eintrag["name"],
                                rechts=True)

        self.flaeche.bind("<Button-1>", self.klick_auf_flaeche, add="+")
        self.root.bind("<Return>", self.eingabetaste)
        self.root.protocol("WM_DELETE_WINDOW", self.nichts_tun)

    def zeichne_hintergrund(self):
        s = self.s
        for i in range(STREIFEN):
            f = i / (STREIFEN - 1)
            r, g, b = (round(o + (u - o) * f) for o, u in zip(FARBE_OBEN, FARBE_UNTEN))
            oben = self.hoehe * i / STREIFEN
            unten = self.hoehe * (i + 1) / STREIFEN + 1
            self.flaeche.create_rectangle(0, oben, self.breite, unten,
                                          fill=f"#{r:02x}{g:02x}{b:02x}", outline="")

        station = os.environ.get("SCHEDLAB_STATION", "")
        if station:
            self.flaeche.create_text(self.breite - round(14 * s),
                                     self.hoehe - LEISTE_H - round(12 * s), anchor="se",
                                     text=f"Station {station}", fill="#dbe9f8",
                                     font=schrift(s, 15))

    def zeichne_symbol(self, nummer, rolle, titel, rechts=False):
        s = self.s
        flaeche = self.flaeche
        bild_groesse = min((32, 48, 64), key=lambda g: abs(g - 48 * s))
        feld_b = round(104 * s)
        feld_h = round(92 * s)
        x = self.breite - round(10 * s) - feld_b if rechts else round(10 * s)
        y = round(10 * s) + nummer * (feld_h + round(6 * s))
        tag = f"symbol-{rolle}"

        self.rahmen[rolle] = flaeche.create_rectangle(
            x, y, x + feld_b, y + feld_h, fill=AUSWAHL_FLAECHE, outline=AUSWAHL_RAND,
            state="hidden")
        # unsichtbares Rechteck drueber, das die Klicks abfaengt
        klickflaeche = flaeche.create_rectangle(x, y, x + feld_b, y + feld_h, fill="",
                                                outline="", tags=tag)
        try:
            if rolle.startswith(PROGRAMM):
                datei = symbol_programm(titel, bild_groesse)
            else:
                datei = symbol(rolle, bild_groesse)
            foto = tk.PhotoImage(file=datei)
            self.bilder.append(foto)
            flaeche.create_image(x + feld_b / 2, y + round(8 * s), image=foto, anchor="n",
                                 tags=tag)
        except tk.TclError:
            pass    # dann halt ohne Bild

        # weisse Schrift mit Schatten, sonst schlecht lesbar auf Blau
        text_y = y + round(8 * s) + bild_groesse + round(6 * s)
        text_schrift = schrift(s, 14)
        flaeche.create_text(x + feld_b / 2 + 1, text_y + 1, text=titel, anchor="n",
                            fill="#0c2f55", font=text_schrift, tags=tag)
        flaeche.create_text(x + feld_b / 2, text_y, text=titel, anchor="n", fill="white",
                            font=text_schrift, tags=tag)
        flaeche.tag_raise(klickflaeche)

        flaeche.tag_bind(tag, "<Button-1>", lambda e: self.klick(rolle))
        flaeche.tag_bind(tag, "<Double-Button-1>", lambda e: self.doppelklick(rolle))

    def waehle(self, rolle):
        self.gewaehlt = rolle
        for name, rahmen in self.rahmen.items():
            if name == rolle:
                self.flaeche.itemconfigure(rahmen, state="normal")
            else:
                self.flaeche.itemconfigure(rahmen, state="hidden")

    def starte(self, rolle):
        self.waehle(rolle)
        if rolle.startswith(PROGRAMM):
            starte_programm(rolle[len(PROGRAMM):])
        else:
            oeffne(rolle)

    def klick(self, rolle):
        self.waehle(rolle)
        return "break"

    def doppelklick(self, rolle):
        self.starte(rolle)
        return "break"

    def klick_auf_flaeche(self, event):
        # Klick ins Leere -> Auswahl weg
        if any(t.startswith("symbol-") for t in self.flaeche.gettags("current")):
            return
        self.waehle(None)

    def eingabetaste(self, event):
        if self.gewaehlt:
            self.starte(self.gewaehlt)

    def nichts_tun(self):
        pass    # Desktop darf man nicht schliessen


def main():
    schreibtisch = Schreibtisch()
    schreibtisch.root.mainloop()


if __name__ == "__main__":
    main()
