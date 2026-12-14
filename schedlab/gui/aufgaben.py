"""Fenster "Aufgaben": zeigt material/Arbeitsblatt N.md (dieselben Dateien wie
fuer den Druck). Jeder ##-Abschnitt wird ein Reiter, bei mehreren Blaettern
kommt oben noch "Blatt 1 / Blatt 2" dazu.
"""
import re
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import ttk

from ..aufbau import SCHRIFT_MONO, platz_aufgaben, schrift
from .arbeitsblatt import lies_blatt, reiter_name
from .fenster import ABLAGE, fenster
from .gemeinsam import AKZENT, FLAECHE, HINTERGRUND, LINIE, TEXT

ORDNER_MATERIAL = Path(__file__).resolve().parents[2] / "material"


def finde_blaetter():
    return (sorted(ORDNER_MATERIAL.glob("Arbeitsblatt [0-9].md"))
            or [ORDNER_MATERIAL / "Arbeitsblatt 1.md"])


# zuletzt offenes Blatt + Reiter
MERKER = ABLAGE / "schedlab-aufgaben.stand"


class Aufgaben:
    def __init__(self):
        self.root, self.s = fenster("Aufgaben", "aufgaben")
        s = self.s
        links, oben, breite, hoehe = platz_aufgaben(self.root, s)
        self.root.geometry(f"{breite}x{hoehe}+{links}+{oben}")
        self.root.minsize(round(240 * s), round(200 * s))
        self.rand = round(10 * s)
        self.einzug = round(22 * s)

        self.normal = schrift(s, 14)
        self.fett = schrift(s, 14, True)
        self.klein = schrift(s, 12)
        self.mass_zelle = tkfont.Font(font=self.klein)
        self.mass_kopfzelle = tkfont.Font(font=schrift(s, 12, True))

        self.blaetter = [self.lade_blatt(f) for f in finde_blaetter()]    # [(titel, abschnitte)]
        self.bogen, gemerkt = self.gemerkter_stand()        # bogen = Index des Blatts
        self.titel, self.abschnitte = self.blaetter[self.bogen]
        self.nummer = 0             # aktueller Abschnitt
        self.reiter_knoepfe = []    # (label, strich)
        self.bogen_knoepfe = []

        self.baue_fenster()
        self.baue_reiter()
        self.richte_bedienung_ein()

        # Breite ist erst nach update_idletasks bekannt (brauchen die Tabellen)
        self.root.update_idletasks()
        self.blatt_breite = self.blatt.winfo_width()
        self.zeige(min(gemerkt, len(self.abschnitte) - 1))
        self.blatt.bind("<Configure>", self.breite_geaendert)

    def lade_blatt(self, datei):
        try:
            return lies_blatt(datei.read_text(encoding="utf-8"))
        except OSError:
            hinweis = {"art": "absatz", "text": f"Das Arbeitsblatt fehlt ({datei}).",
                       "einzug": 0}
            return "Aufgaben", [{"ueberschrift": "Start", "bloecke": [hinweis]}]

    def baue_fenster(self):
        s, rand = self.s, self.rand
        root = self.root

        if len(self.blaetter) > 1:
            self.baue_auswahl_der_blaetter()
        self.reiterzeile = tk.Frame(root, bg=HINTERGRUND)
        self.reiterzeile.pack(fill="x", padx=rand // 2, pady=(round(4 * s), 0))
        tk.Frame(root, bg=LINIE, height=1).pack(fill="x")

        rahmen = tk.Frame(root, bg=FLAECHE)
        rahmen.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(rahmen, orient="vertical")
        scroll.pack(side="right", fill="y")
        self.blatt = tk.Text(rahmen, wrap="word", bg=FLAECHE, fg=TEXT, font=self.normal, bd=0,
                             highlightthickness=0, padx=rand, pady=rand, cursor="arrow",
                             yscrollcommand=scroll.set, spacing1=round(2 * s),
                             spacing3=round(6 * s), insertwidth=0)
        self.blatt.pack(side="left", fill="both", expand=True)
        scroll.configure(command=self.blatt.yview)

        # lmargin1 = erste Zeile, lmargin2 = Folgezeilen
        einzug = self.einzug
        punkt_einzug = round(14 * s)
        self.blatt.tag_configure("kopf", font=schrift(s, 17, True), spacing3=round(8 * s))
        self.blatt.tag_configure("fett", font=self.fett)
        self.blatt.tag_configure("code", font=schrift(s, 13, familie=SCHRIFT_MONO))
        self.blatt.tag_configure("nummer", lmargin1=0, lmargin2=einzug, tabs=(einzug,))
        self.blatt.tag_configure("innen", lmargin1=einzug, lmargin2=einzug)
        self.blatt.tag_configure("punkt0", lmargin1=0, lmargin2=punkt_einzug,
                                 tabs=(punkt_einzug,))
        self.blatt.tag_configure("punkt1", lmargin1=einzug, lmargin2=einzug + punkt_einzug,
                                 tabs=(einzug + punkt_einzug,))

    def baue_auswahl_der_blaetter(self):
        s = self.s
        zeile = tk.Frame(self.root, bg=HINTERGRUND)
        zeile.pack(fill="x", padx=self.rand, pady=(round(5 * s), 0))
        for i in range(len(self.blaetter)):
            btn = tk.Label(zeile, text=f"Blatt {i + 1}", font=self.klein,
                           padx=round(9 * s), pady=round(2 * s), bd=0)
            btn.pack(side="left", padx=(0, round(4 * s)))
            btn.bind("<Button-1>", lambda e, n=i: self.zeige_bogen(n))
            self.bogen_knoepfe.append(btn)
        self.markiere_bogen()

    def markiere_bogen(self):
        for i, btn in enumerate(self.bogen_knoepfe):
            if i == self.bogen:
                btn.configure(bg=AKZENT, fg="white")
            else:
                btn.configure(bg=FLAECHE, fg=TEXT)

    def zeige_bogen(self, bogen):
        if bogen == self.bogen:
            return
        self.bogen = bogen
        self.titel, self.abschnitte = self.blaetter[bogen]
        self.markiere_bogen()
        for w in self.reiterzeile.winfo_children():
            w.destroy()
        self.reiter_knoepfe = []
        self.baue_reiter()
        self.zeige(0)

    def baue_reiter(self):
        s = self.s
        for nummer, abschnitt in enumerate(self.abschnitte):
            halter = tk.Frame(self.reiterzeile, bg=HINTERGRUND)
            halter.pack(side="left")
            knopf = tk.Label(halter, text=reiter_name(abschnitt["ueberschrift"]),
                             bg=HINTERGRUND, font=self.normal,
                             padx=round(8 * s), pady=round(4 * s))
            knopf.pack()
            strich = tk.Frame(halter, bg=HINTERGRUND, height=max(2, round(3 * s)))
            strich.pack(fill="x", padx=round(6 * s))
            knopf.bind("<Button-1>", lambda e, n=nummer: self.zeige(n))
            self.reiter_knoepfe.append((knopf, strich))

    def richte_bedienung_ein(self):
        self.root.bind_all("<Button-4>", self.mausrad)
        self.root.bind_all("<Button-5>", self.mausrad)
        self.root.bind("<Next>", lambda e: self.blatt.yview_scroll(1, "pages"))
        self.root.bind("<Prior>", lambda e: self.blatt.yview_scroll(-1, "pages"))

    def mausrad(self, event):
        # X11: Button-4 = hoch, Button-5 = runter
        if event.num == 4:
            self.blatt.yview_scroll(-3, "units")
        else:
            self.blatt.yview_scroll(3, "units")
        return "break"

    def breite_geaendert(self, event):
        # neu zeichnen, damit die Tabellen wieder passen
        if event.widget is self.blatt and abs(event.width - self.blatt_breite) > 8:
            self.blatt_breite = event.width
            self.zeige(self.nummer)

    def gemerkter_stand(self):
        # -> (blatt, abschnitt)
        try:
            bogen, nummer = [int(x) for x in MERKER.read_text().split()]
        except (OSError, ValueError):
            return 0, 0
        if not 0 <= bogen < len(self.blaetter):
            return 0, 0
        return bogen, max(0, nummer)

    def merke_abschnitt(self, nummer):
        try:
            MERKER.write_text(f"{self.bogen} {nummer}")
        except OSError:
            pass

    def zeige(self, nummer):
        self.nummer = nummer
        self.markiere_reiter(nummer)
        abschnitt = self.abschnitte[nummer]
        blatt = self.blatt

        blatt.configure(state="normal")
        blatt.delete("1.0", "end")

        ueberschrift = abschnitt["ueberschrift"]
        if nummer == 0 and ueberschrift == "Start":
            ueberschrift = self.titel
        self.schreibe(ueberschrift + "\n", ["kopf"])

        for block in abschnitt["bloecke"]:
            if block["art"] == "absatz":
                tags = ["innen"] if block["einzug"] else []
                self.schreibe(block["text"] + "\n", tags)
            elif block["art"] == "nummer":
                blatt.insert("end", block["nummer"] + ".\t", ("nummer", "fett"))
                self.schreibe(block["text"] + "\n", ["nummer"])
            elif block["art"] == "punkt":
                tag = f"punkt{block['einzug']}"
                blatt.insert("end", "•\t", (tag,))
                self.schreibe(block["text"] + "\n", [tag])
            elif block["art"] == "tabelle":
                tags = ("innen",) if block["einzug"] else ()
                # Zero-Width-Space, sonst greift der Einzug bei der Tabelle nicht
                blatt.insert("end", "​", tags)
                tabelle = self.baue_tabelle(block["zeilen"], block["einzug"])
                blatt.window_create("end", window=tabelle, pady=round(2 * self.s))
                blatt.insert("end", "\n")

        blatt.configure(state="disabled")
        blatt.yview_moveto(0)
        self.merke_abschnitt(nummer)

    def markiere_reiter(self, nummer):
        for i, (knopf, strich) in enumerate(self.reiter_knoepfe):
            if i == nummer:
                knopf.configure(fg=AKZENT, font=self.fett)
                strich.configure(bg=AKZENT)
            else:
                knopf.configure(fg=TEXT, font=self.normal)
                strich.configure(bg=HINTERGRUND)

    def schreibe(self, text, tags):
        # **fett** und `code` umsetzen
        for teil in re.split(r"(\*\*.+?\*\*|`[^`]+`)", text):
            if not teil:
                continue
            if teil.startswith("**"):
                self.blatt.insert("end", teil[2:-2].replace("`", ""), tuple(tags) + ("fett",))
            elif teil.startswith("`"):
                self.blatt.insert("end", teil[1:-1], tuple(tags) + ("code",))
            else:
                self.blatt.insert("end", teil, tuple(tags))

    def baue_tabelle(self, zeilen, eingerueckt):
        # Tabelle als Grid aus Labels, erste Zeile = Kopf
        s = self.s
        polster = round(5 * s)

        spalten = max(len(zeile) for zeile in zeilen)
        zeilen = [zeile + [""] * (spalten - len(zeile)) for zeile in zeilen]
        breiten = self.spaltenbreiten(zeilen, spalten, eingerueckt, polster)

        gitter = tk.Frame(self.blatt, bg=LINIE)
        for r, zeile in enumerate(zeilen):
            ist_kopf = (r == 0)
            for c, zelle in enumerate(zeile):
                feld = tk.Label(gitter, text=zelle.replace("**", "").replace("`", ""),
                                bg=HINTERGRUND if ist_kopf else FLAECHE, fg=TEXT,
                                font=schrift(s, 12, ist_kopf), anchor="w", justify="left",
                                padx=polster, pady=round(3 * s),
                                wraplength=max(20, breiten[c] - 2 * polster))
                # 1px Abstand -> grauer Hintergrund scheint durch = Tabellenlinien
                abstand_links = 1 if c == 0 else 0
                abstand_oben = 1 if r == 0 else 0
                feld.grid(row=r, column=c, sticky="nsew", padx=(abstand_links, 1),
                          pady=(abstand_oben, 1))
            gitter.grid_rowconfigure(r, minsize=round(24 * s))
        for c, breite in enumerate(breiten):
            gitter.grid_columnconfigure(c, minsize=breite)
        return gitter

    def spaltenbreiten(self, zeilen, spalten, eingerueckt, polster):
        s = self.s
        mindestens = round(26 * s)

        platz = self.blatt.winfo_width() - 2 * self.rand - spalten - 3
        if eingerueckt:
            platz -= self.einzug
        platz = max(platz, round(200 * s))

        wunsch = []     # alles in einer Zeile
        knapp = []      # nur laengstes Wort
        for c in range(spalten):
            breite_ganz = mindestens
            breite_wort = mindestens
            for r, zeile in enumerate(zeilen):
                ist_kopf = (r == 0)
                breite_ganz = max(breite_ganz,
                                  self.zellenbreite(zeile[c], ist_kopf, False, polster))
                breite_wort = max(breite_wort,
                                  self.zellenbreite(zeile[c], ist_kopf, True, polster))
            wunsch.append(breite_ganz)
            knapp.append(breite_wort)

        if sum(wunsch) <= platz:
            return wunsch

        # zu breit: erst jede Spalte knapp, Rest anteilig nach dem was fehlt
        frei = max(0, platz - sum(knapp))
        fehlt = [w - k for w, k in zip(wunsch, knapp)]
        fehlt_gesamt = max(1, sum(fehlt))
        return [k + frei * f // fehlt_gesamt for k, f in zip(knapp, fehlt)]

    def zellenbreite(self, zelle, ist_kopf, nur_laengstes_wort, polster):
        mass = self.mass_kopfzelle if ist_kopf else self.mass_zelle
        text = zelle.replace("*", "").replace("`", "")
        if nur_laengstes_wort:
            teile = text.split() or [""]
        else:
            teile = [text]
        return max(mass.measure(t) for t in teile) + 2 * polster + 4


def main():
    aufgaben = Aufgaben()
    aufgaben.root.mainloop()


if __name__ == "__main__":
    main()
