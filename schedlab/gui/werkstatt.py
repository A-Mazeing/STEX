"""Werkstatt: kleiner Editor fuer die eigene Strategie (meinscheduler.py).

Prüfen -> Trockenlauf in eigenem Prozess. "Speichern und anwenden" prueft absichtlich
nicht, Fehler sollen im Lauf auftauchen (Auftrag "Zerbrechen").
Autosave nach jeder Aenderung, Fehler aus Laeufen kommen ueber fehler.json.
"""
import json
import keyword
import re
import subprocess
import sys
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ..aufbau import MIN_FONT_PX, SCHRIFT_MONO, platz_werkstatt, schrift
from ..eigene import MEINS_DATEI, StrategieFehler, fehlertext, lies_quelltext, setze_zurueck
from ..status import lies_fehler, wuensche_meins
from .fenster import fenster, frage
from .gemeinsam import (FEHLER_HINTERGRUND, FEHLER_TEXT, FLAECHE, GEDAEMPFT, HINTERGRUND, LINIE,
                        RAND, TEXT, TREFFER_HINTERGRUND, TREFFER_TEXT)

POLL_MS = 300
AUTOSAVE_MS = 600           # nach der letzten Aenderung
PRUEFUNG_TIMEOUT_S = 30
EINZUG = "    "
SPALTEN = 73                # so viele Zeichen sollen ohne Scrollen in eine Zeile passen

# Syntax-Highlighting (ohne Rot/Gruen, die sind fuer Meldungen)
FARBE_SCHLUESSELWORT = "#1b6ec2"
FARBE_TEXT = "#7d3c98"
FARBE_ZAHL = "#b85c00"
FARBE_KOMMENTAR = "#6a7785"
NUMMERN_HINTERGRUND = "#e9ecef"

# Reihenfolge wichtig: # in einem String ist kein Kommentar, Keywords im Kommentar bleiben grau
MUSTER = re.compile(
    r'(?P<text>"""[\s\S]*?(?:"""|\Z)|\'\'\'[\s\S]*?(?:\'\'\'|\Z)|"[^"\n]*"?|\'[^\'\n]*\'?)'
    r"|(?P<kommentar>#[^\n]*)"
    r"|(?P<zahl>\b\d+(?:\.\d+)?\b)"
    r"|(?P<schluesselwort>\b(?:" + "|".join(keyword.kwlist) + r")\b)")
ARTEN = ("text", "kommentar", "zahl", "schluesselwort")


class Werkstatt:
    def __init__(self):
        self.root, self.s = fenster("Werkstatt", "werkstatt")
        s = self.s
        links, oben, breite, hoehe = platz_werkstatt(self.root, s)
        self.root.geometry(f"{breite}x{hoehe}+{links}+{oben}")
        self.root.minsize(round(420 * s), round(360 * s))
        self.rand = round(8 * s)
        self.mono = schrift(s, 13, familie=SCHRIFT_MONO)
        self.normal = schrift(s, 14)

        self.pruefung = None            # Popen vom Trockenlauf
        self.pruefung_seit = 0.0
        self.pruefung_zu_lang = False
        self.save_job = None            # after()-id
        self.fehlerzeile = None

        # alten Fehler aus fehler.json nicht nochmal anzeigen
        alter_fehler = lies_fehler()
        self.gezeigter_fehler = None
        if alter_fehler and time.time() - alter_fehler.get("nr", 0) > 20:
            self.gezeigter_fehler = alter_fehler.get("nr")

        self.baue_knoepfe()
        self.baue_meldungen()           # vor dem Editor, sonst bekommt der den ganzen Platz
        self.baue_editor()
        self.richte_bedienung_ein()
        self.passe_schrift_an()

        self.lade()
        self.root.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.takt()

    def baue_knoepfe(self):
        s, rand = self.s, self.rand
        leiste = tk.Frame(self.root, bg=HINTERGRUND)
        leiste.pack(fill="x", padx=rand, pady=(rand, round(6 * s)))
        self.knopf_pruefen = ttk.Button(leiste, text="Prüfen", command=self.pruefe)
        self.knopf_pruefen.pack(side="left")
        self.knopf_anwenden = ttk.Button(leiste, text="Speichern und anwenden",
                                         command=self.speichere_und_wende_an,
                                         style="Haupt.TButton")
        self.knopf_anwenden.pack(side="left", padx=(rand, 0))
        self.knopf_zurueck = ttk.Button(leiste, text="Zurücksetzen", command=self.setze_zurueck)
        self.knopf_zurueck.pack(side="right")

    def baue_editor(self):
        s, rand = self.s, self.rand
        rahmen = tk.Frame(self.root, bg=RAND, bd=0)
        rahmen.pack(fill="both", expand=True, padx=rand)
        rahmen.grid_rowconfigure(0, weight=1)
        rahmen.grid_columnconfigure(1, weight=1)

        self.nummern = tk.Text(rahmen, width=2, font=self.mono, bg=NUMMERN_HINTERGRUND,
                               fg=GEDAEMPFT, bd=0, highlightthickness=0, padx=round(5 * s),
                               pady=round(4 * s), takefocus=0, cursor="arrow", state="disabled")
        self.nummern.tag_configure("rechts", justify="right")
        self.nummern.tag_configure("fehlerzeile", background=FEHLER_HINTERGRUND,
                                   foreground=FEHLER_TEXT)
        self.nummern.grid(row=0, column=0, sticky="ns", padx=(1, 0), pady=1)

        self.editor = tk.Text(rahmen, wrap="none", undo=True, maxundo=-1, font=self.mono,
                              bg=FLAECHE, fg=TEXT, insertbackground=TEXT, bd=0,
                              highlightthickness=0, padx=round(6 * s), pady=round(4 * s),
                              selectbackground="#cfe3f8", selectforeground=TEXT,
                              inactiveselectbackground="#e3e7eb")
        self.editor.grid(row=0, column=1, sticky="nsew", pady=1)
        self.yscroll = ttk.Scrollbar(rahmen, orient="vertical", command=self.rolle)
        self.yscroll.grid(row=0, column=2, sticky="ns", padx=(0, 1), pady=1)
        # horizontal nur bei Bedarf (siehe quer_gerollt)
        self.xscroll = ttk.Scrollbar(rahmen, orient="horizontal", command=self.editor.xview)
        self.editor.configure(yscrollcommand=self.gerollt, xscrollcommand=self.quer_gerollt)

        self.editor.tag_configure("schluesselwort", foreground=FARBE_SCHLUESSELWORT)
        self.editor.tag_configure("zahl", foreground=FARBE_ZAHL)
        self.editor.tag_configure("text", foreground=FARBE_TEXT)
        self.editor.tag_configure("kommentar", foreground=FARBE_KOMMENTAR)
        self.editor.tag_configure("fehlerzeile", background=FEHLER_HINTERGRUND)
        self.editor.tag_lower("fehlerzeile")        # sonst sieht man die Auswahl nicht

    def passe_schrift_an(self):
        # Schrift so lange kleiner machen bis SPALTEN Zeichen reinpassen
        self.root.update_idletasks()
        platz = self.editor.winfo_width() - 2 * int(self.editor.cget("padx")) - 2
        groesse = -self.mono[1]
        while groesse > MIN_FONT_PX:
            breite = tkfont.Font(family=SCHRIFT_MONO, size=-groesse).measure("0" * SPALTEN)
            if breite <= platz:
                break
            groesse -= 1
        if groesse != -self.mono[1]:
            kleiner = (SCHRIFT_MONO, -groesse)
            self.editor.configure(font=kleiner)
            self.nummern.configure(font=kleiner)

    def baue_meldungen(self):
        s, rand = self.s, self.rand
        rahmen = tk.Frame(self.root, bg=LINIE)
        rahmen.pack(side="bottom", fill="x", padx=rand, pady=(round(6 * s), rand))
        self.meldung = tk.Text(rahmen, height=4, wrap="word", font=self.normal, bd=0,
                               highlightthickness=0, padx=round(8 * s), pady=round(5 * s),
                               cursor="arrow", takefocus=0, state="disabled",
                               spacing1=round(1 * s), spacing3=round(1 * s))
        self.meldung.pack(fill="x", padx=1, pady=1)
        self.meldung.tag_configure("quelle", font=self.mono, lmargin1=round(16 * s),
                                   lmargin2=round(16 * s))
        self.meldung.tag_configure("fett", font=schrift(s, 14, True))
        self.meldung.bind("<Button-1>", self.meldung_angeklickt)

    def richte_bedienung_ein(self):
        editor = self.editor
        editor.bind("<<Modified>>", self.geaendert)
        editor.bind("<Tab>", self.taste_tab)
        editor.bind("<ISO_Left_Tab>", self.taste_tab_zurueck)       # Shift+Tab unter X11
        editor.bind("<Shift-Tab>", self.taste_tab_zurueck)
        editor.bind("<Return>", self.taste_eingabe)
        editor.bind("<BackSpace>", self.taste_rueck)
        editor.bind("<Control-a>", self.alles_auswaehlen)
        self.root.bind("<Control-s>", lambda e: self.speichere())
        self.root.bind("<F5>", lambda e: self.speichere_und_wende_an())
        self.root.bind("<F4>", lambda e: self.pruefe())

    def lade(self):
        try:
            text = lies_quelltext()
        except StrategieFehler:
            text = ""
        self.setze_text(text, rueckgaengig=False)

    def setze_text(self, text, rueckgaengig):
        # rueckgaengig=True: mit Strg+Z kommt der alte Text wieder
        editor = self.editor
        if not rueckgaengig:
            editor.configure(undo=False)
        editor.delete("1.0", "end")
        editor.insert("1.0", text.rstrip("\n") + "\n")
        editor.mark_set("insert", "1.0")
        if not rueckgaengig:
            editor.configure(undo=True)
            editor.edit_reset()
        editor.edit_modified(False)
        self.faerbe()
        self.zeige_nummern()

    def quelltext(self):
        lines = self.editor.get("1.0", "end-1c").split("\n")
        return "\n".join(l.rstrip() for l in lines).rstrip("\n") + "\n"

    def speichere(self):
        if self.save_job is not None:
            self.root.after_cancel(self.save_job)
            self.save_job = None
        try:
            MEINS_DATEI.parent.mkdir(parents=True, exist_ok=True)
            MEINS_DATEI.write_text(self.quelltext(), encoding="utf-8")
        except OSError as e:
            self.melde(f"Speichern nicht möglich: {e}", "fehler")
            return False
        return True

    def geaendert(self, event=None):
        if not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        self.faerbe()
        self.zeige_nummern()
        self.markiere_zeile(None)       # alte Fehlerzeile passt evtl. nicht mehr
        if self.save_job is not None:
            self.root.after_cancel(self.save_job)
        self.save_job = self.root.after(AUTOSAVE_MS, self.speichere)

    def setze_zurueck(self):
        text = ("Euren Quelltext durch die Vorlage ersetzen?\n\n"
                "Mit Strg+Z holt ihr ihn danach wieder zurück.")
        if not frage(self.root, self.s, "Zurücksetzen", text, "Ersetzen", "Abbrechen"):
            return
        try:
            vorlage = setze_zurueck()
        except OSError as e:
            self.melde(f"Die Vorlage lässt sich nicht lesen: {e}", "fehler")
            return
        self.editor.edit_separator()
        self.setze_text(vorlage, rueckgaengig=True)
        self.editor.edit_separator()
        self.speichere()
        self.melde("")

    def faerbe(self):
        editor = self.editor
        text = editor.get("1.0", "end-1c")
        for art in ARTEN:
            editor.tag_remove(art, "1.0", "end")
        for m in MUSTER.finditer(text):
            editor.tag_add(m.lastgroup, f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def zeige_nummern(self):
        zeilen = int(self.editor.index("end-1c").split(".")[0])
        nummern = self.nummern
        nummern.configure(state="normal", width=max(2, len(str(zeilen))))
        nummern.delete("1.0", "end")
        nummern.insert("1.0", "\n".join(str(nr) for nr in range(1, zeilen + 1)), "rechts")
        if self.fehlerzeile:
            nummern.tag_add("fehlerzeile", f"{self.fehlerzeile}.0", f"{self.fehlerzeile}.end")
        nummern.configure(state="disabled")
        nummern.yview_moveto(self.editor.yview()[0])

    def rolle(self, *args):
        self.editor.yview(*args)
        self.nummern.yview_moveto(self.editor.yview()[0])

    def gerollt(self, first, last):
        self.yscroll.set(first, last)
        self.nummern.yview_moveto(first)    # Zeilennummern mitscrollen

    def quer_gerollt(self, first, last):
        self.xscroll.set(first, last)
        if float(first) <= 0.0 and float(last) >= 1.0:
            self.xscroll.grid_remove()
        else:
            self.xscroll.grid(row=1, column=1, sticky="ew")

    def markiere_zeile(self, zeile):
        self.fehlerzeile = zeile
        self.editor.tag_remove("fehlerzeile", "1.0", "end")
        self.nummern.tag_remove("fehlerzeile", "1.0", "end")
        if zeile:
            self.editor.tag_add("fehlerzeile", f"{zeile}.0", f"{zeile}.end+1c")
            self.nummern.tag_add("fehlerzeile", f"{zeile}.0", f"{zeile}.end")
            self.editor.see(f"{zeile}.0")

    # Tastatur: Tab = 4 Leerzeichen, Auto-Einrueckung usw.

    def taste_tab(self, event):
        # bei mehrzeiliger Auswahl alle Zeilen einruecken
        zeilen = self.gewaehlte_zeilen()
        if zeilen:
            for zeile in zeilen:
                self.editor.insert(f"{zeile}.0", EINZUG)
        else:
            self.editor.insert("insert", EINZUG)
        return "break"

    def taste_tab_zurueck(self, event):
        zeilen = self.gewaehlte_zeilen() or [int(self.editor.index("insert").split(".")[0])]
        for zeile in zeilen:
            anfang = self.editor.get(f"{zeile}.0", f"{zeile}.{len(EINZUG)}")
            leer = len(anfang) - len(anfang.lstrip(" "))
            if leer:
                self.editor.delete(f"{zeile}.0", f"{zeile}.{leer}")
        return "break"

    def gewaehlte_zeilen(self):
        # nur bei Auswahl ueber mehrere Zeilen, sonst []
        try:
            erste = int(self.editor.index("sel.first").split(".")[0])
            letzte, spalte = self.editor.index("sel.last").split(".")
        except tk.TclError:
            return []
        letzte = int(letzte)
        if spalte == "0":
            letzte -= 1         # Auswahl endet am Zeilenanfang -> Zeile zaehlt nicht
        if letzte <= erste:
            return []
        return list(range(erste, letzte + 1))

    def taste_eingabe(self, event):
        # Einrueckung uebernehmen, nach ":" eine Stufe mehr, nach return/pass/... eine weniger
        editor = self.editor
        try:
            editor.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        davor = editor.get("insert linestart", "insert")
        einzug = davor[:len(davor) - len(davor.lstrip(" "))]
        inhalt = davor.split("#")[0].strip()
        if inhalt.endswith(":"):
            einzug += EINZUG
        elif inhalt.split(" ")[0] in ("return", "pass", "break", "continue"):
            einzug = einzug[:-len(EINZUG)]
        editor.insert("insert", "\n" + einzug)
        editor.see("insert")
        return "break"

    def taste_rueck(self, event):
        # in der Einrueckung gleich eine ganze Stufe loeschen
        editor = self.editor
        if editor.tag_ranges("sel"):
            return None
        davor = editor.get("insert linestart", "insert")
        if davor and not davor.strip(" "):
            zuviel = len(davor) % len(EINZUG) or len(EINZUG)
            editor.delete(f"insert-{zuviel}c", "insert")
            return "break"
        return None

    def alles_auswaehlen(self, event):
        self.editor.tag_add("sel", "1.0", "end-1c")
        return "break"

    def melde(self, text, art="", quelle=None, zeile=None):
        # art: "", "gut" oder "fehler"
        farben = {"": (FLAECHE, GEDAEMPFT), "gut": (TREFFER_HINTERGRUND, TREFFER_TEXT),
                  "fehler": (FEHLER_HINTERGRUND, FEHLER_TEXT)}
        hintergrund, schriftfarbe = farben[art]
        feld = self.meldung
        feld.configure(state="normal", bg=hintergrund, fg=schriftfarbe)
        feld.delete("1.0", "end")
        for i, absatz in enumerate(text.split("\n")):
            tags = ()
            if absatz.startswith("    "):
                tags = ("quelle",)              # Codezeile
                absatz = absatz.strip()
            elif i == 0 and art:
                tags = ("fett",)
            if i:
                feld.insert("end", "\n")
            feld.insert("end", absatz, tags)
        feld.configure(state="disabled")
        feld.yview_moveto(0)
        self.markiere_zeile(zeile)

    def zeige_fehler(self, fehler):
        self.melde(fehlertext(fehler), "fehler", zeile=fehler.get("zeile"))

    def meldung_angeklickt(self, event):
        # Klick auf Meldung -> Cursor in die Fehlerzeile
        if self.fehlerzeile:
            self.editor.mark_set("insert", f"{self.fehlerzeile}.end")
            self.editor.see("insert")
            self.editor.focus_set()

    def pruefe(self):
        if self.pruefung is not None or not self.speichere():
            return
        self.pruefung_seit = time.time()
        self.pruefung_zu_lang = False
        self.pruefung = subprocess.Popen([sys.executable, "-m", "schedlab.trockenlauf"],
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for knopf in (self.knopf_pruefen, self.knopf_anwenden, self.knopf_zurueck):
            knopf.state(["disabled"])

    def speichere_und_wende_an(self):
        # absichtlich ohne Pruefung, s. oben
        if self.pruefung is None and self.speichere():
            wuensche_meins()
            self.melde("Gespeichert. In der Steuerung ist „Meine Strategie“ gewählt.")

    def pruefung_beendet(self):
        out, err = self.pruefung.communicate()
        self.pruefung = None
        for knopf in (self.knopf_pruefen, self.knopf_anwenden, self.knopf_zurueck):
            knopf.state(["!disabled"])

        if self.pruefung_zu_lang:
            self.melde(f"Die Prüfung hat länger als {PRUEFUNG_TIMEOUT_S} Sekunden gedauert "
                       "und wurde beendet.", "fehler")
            return
        try:
            # letzte Zeile ist das JSON vom Trockenlauf
            ergebnis = json.loads(out.decode("utf-8", "replace").strip().split("\n")[-1])
        except (ValueError, IndexError):
            letzte = err.decode("utf-8", "replace").strip().split("\n")[-1]
            self.melde(f"Die Prüfung selbst ist gescheitert: {letzte}", "fehler")
            return

        if not ergebnis["ok"]:
            self.zeige_fehler(ergebnis["fehler"])
            return
        self.melde("Kein Fehler gefunden.", "gut")

    def takt(self):
        if self.pruefung is not None:
            if self.pruefung.poll() is not None:
                self.pruefung_beendet()
            elif time.time() - self.pruefung_seit > PRUEFUNG_TIMEOUT_S:
                self.pruefung_zu_lang = True
                self.pruefung.kill()

        # Fehler aus einem echten Lauf
        fehler = lies_fehler()
        if fehler and fehler.get("nr") != self.gezeigter_fehler:
            self.gezeigter_fehler = fehler.get("nr")
            self.zeige_fehler(fehler)

        self.root.after(POLL_MS, self.takt)

    def schliessen(self):
        self.speichere()
        if self.pruefung is not None:
            self.pruefung.kill()
        self.root.destroy()


def main():
    werkstatt = Werkstatt()
    werkstatt.root.mainloop()


if __name__ == "__main__":
    main()
