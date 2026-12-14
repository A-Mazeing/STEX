"""Steuerung: Strategie/Workload/Zeitlupe waehlen, Lauf starten und abbrechen.

Jeder Lauf ist ein eigener Prozess (python3 -m schedlab ... --fenster), "Abbruch"
schickt SIGTERM. Die Vorschau zeigt nur die Prozesse, nicht die Regel der Strategie -
die sollen die SuS ja selbst rausfinden.
"""
import subprocess
import sys
import tkinter as tk
from tkinter import ttk

from ..aufbau import platz_steuerung, schrift
from ..eigene import FEHLER_IN_STRATEGIE
from ..modell import FARBEN, bedienzeit_aus, workloads, zeit_text
from ..status import hole_programmstarts, hole_wunsch_meins
from ..strategien import MEINS, MEINS_ANZEIGE, STRATEGIEN
from .fenster import baue_tabelle, fenster, oeffne
from .gemeinsam import GEDAEMPFT, HINTERGRUND, TEXT

ZEITLUPEN = ["2-fach", "5-fach", "10-fach", "20-fach"]

# key -> (Titel, Breite)
VORSCHAU_SPALTEN = {
    "name": ("Prozess", 96),
    "ankunft": ("Ankunft", 66),
    "bedienzeit": ("Bedienzeit", 80),
    "prioritaet": ("Priorität", 70),
}


class Steuerung:
    def __init__(self):
        self.root, self.s = fenster("Steuerung", "steuerung")
        s = self.s
        links, oben, self.breite, hoehe = platz_steuerung(self.root, s)
        self.root.geometry(f"{self.breite}x{hoehe}+{links}+{oben}")
        self.rand = round(12 * s)
        self.normal = schrift(s, 15)
        self.klein = schrift(s, 13)

        # Combobox zeigt Anzeigenamen, der Dispatcher will Kurz-/Dateinamen
        self.strategien = {st.name: key for key, st in STRATEGIEN.items()}
        self.strategien[MEINS_ANZEIGE] = MEINS
        self.alle = workloads()     # Dateiname -> Daten
        self.workloads = {daten.get("name", datei): datei for datei, daten in self.alle.items()}

        self.lauf = None        # Popen vom Dispatcher
        self.gemeldet = None    # Lauf, dessen Fehler schon an die Werkstatt ging

        self.baue_auswahl()
        self.baue_vorschau()
        self.baue_knoepfe()

        self.root.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.zeige_vorschau()
        self.beobachte_lauf()

    def baue_auswahl(self):
        self.feld_strategie = self.baue_feld("Scheduler-Strategie", list(self.strategien), 0)
        self.feld_workload = self.baue_feld("Workload (Programme)", list(self.workloads), 0)
        self.feld_zeitlupe = self.baue_feld("Zeit verlangsamen", ZEITLUPEN, 2)
        self.auswahlfelder = [self.feld_strategie, self.feld_workload, self.feld_zeitlupe]
        self.feld_workload.bind("<<ComboboxSelected>>", self.zeige_vorschau)

    def baue_feld(self, titel, werte, vorgabe):
        rand = self.rand
        tk.Label(self.root, text=titel, bg=HINTERGRUND, font=self.normal, anchor="w"
                 ).pack(fill="x", padx=rand, pady=(rand // 2, 0))
        feld = ttk.Combobox(self.root, values=werte, state="readonly", font=self.normal)
        feld.current(vorgabe)
        feld.pack(fill="x", padx=rand)
        return feld

    def baue_vorschau(self):
        s, rand = self.s, self.rand
        tk.Label(self.root, text="Ausgewählter Workload", bg=HINTERGRUND,
                 font=schrift(s, 15, True), anchor="w").pack(fill="x", padx=rand, pady=(rand, 0))
        self.pointe = tk.Label(self.root, bg=HINTERGRUND, fg=GEDAEMPFT, font=self.klein,
                               anchor="w", justify="left", wraplength=self.breite - 2 * rand)
        self.pointe.pack(fill="x", padx=rand)
        self.vorschau = baue_tabelle(self.root, VORSCHAU_SPALTEN, 3, s, "Klein.Treeview")
        self.vorschau.pack(fill="x", padx=rand, pady=(round(4 * s), 0))
        tk.Label(self.root, text="Zeiten in Zeitscheiben", bg=HINTERGRUND, fg=GEDAEMPFT,
                 font=self.klein, anchor="w").pack(fill="x", padx=rand)

    def baue_knoepfe(self):
        s, rand = self.s, self.rand
        self.einzelschritt = tk.BooleanVar(value=False)
        self.haken = tk.Checkbutton(self.root, text="Einzelschritt",
                                    variable=self.einzelschritt, bg=HINTERGRUND,
                                    activebackground=HINTERGRUND, fg=TEXT, font=self.normal,
                                    anchor="w", highlightthickness=0)
        self.haken.pack(fill="x", padx=rand - 4, pady=(rand // 2, 0))

        self.knopf_start = ttk.Button(self.root, text="Programme laden",
                                      command=self.lade_programme, style="Haupt.TButton")
        self.knopf_start.pack(fill="x", padx=rand, pady=(rand // 2, round(4 * s)))
        self.knopf_abbruch = ttk.Button(self.root, text="Abbruch", command=self.brich_ab)
        self.knopf_abbruch.pack(fill="x", padx=rand)

        self.meldung = tk.Label(self.root, bg=HINTERGRUND, fg=GEDAEMPFT, font=schrift(s, 14),
                                anchor="nw", justify="left", wraplength=self.breite - 2 * rand)
        self.meldung.pack(fill="both", expand=True, padx=rand, pady=(round(6 * s), 0))

    def zeitlupe(self):
        # "10-fach" -> 10
        return int(self.feld_zeitlupe.get().split("-")[0])

    def workload_datei(self):
        return self.workloads[self.feld_workload.get()]

    def zeige_vorschau(self, event=None):
        daten = self.alle[self.workload_datei()]
        self.pointe.configure(text=daten.get("pointe", ""))
        tabelle = self.vorschau
        tabelle.delete(*tabelle.get_children())
        prozesse = [e for e in daten["prozesse"] if not e.get("nur_symbol")]
        tabelle.configure(height=len(prozesse))
        for i, prozess in enumerate(prozesse):
            farbe = FARBEN[i % len(FARBEN)]
            tabelle.tag_configure(farbe, foreground=farbe)
            tabelle.insert("", "end", tags=(farbe,), values=(
                prozess["name"], prozess.get("ankunft", 0),
                zeit_text(bedienzeit_aus(prozess["bedienzeit"])),
                prozess.get("prioritaet", 0)))

    def lauf_laeuft(self):
        return self.lauf is not None and self.lauf.poll() is None

    def lade_programme(self):
        # Taskmanager geht absichtlich nicht automatisch auf, den sollen die SuS selbst oeffnen
        self.starte_lauf()

    def starte_lauf(self, nur=()):
        # nur: offener Lauf startet nur mit diesen Programmen
        cmd = [sys.executable, "-m", "schedlab",
                  self.strategien[self.feld_strategie.get()],
                  self.workload_datei(),
                  "--zeitlupe", str(self.zeitlupe()),
                  "--fenster"]
        if self.einzelschritt.get():
            cmd.append("--einzelschritt")
        if nur:
            cmd += ["--nur"] + list(nur)
        self.lauf = subprocess.Popen(cmd, stdout=subprocess.DEVNULL)

    def starte_vom_desktop(self, programme):
        # Doppelklick auf Desktop-Symbol, waehrend nichts laeuft
        for anzeigename, dateiname in self.workloads.items():
            if self.alle[dateiname].get("offen"):
                self.feld_workload.set(anzeigename)
                self.zeige_vorschau()
                self.starte_lauf(programme)
                return

    def brich_ab(self):
        if self.lauf_laeuft():
            self.lauf.terminate()   # SIGTERM, Dispatcher raeumt selbst auf

    def beobachte_lauf(self):
        # alle 300 ms
        if hole_wunsch_meins():     # "Speichern und anwenden" in der Werkstatt
            self.feld_strategie.set(MEINS_ANZEIGE)
        laeuft = self.lauf_laeuft()
        if not laeuft:
            programme = hole_programmstarts()
            if programme:
                self.starte_vom_desktop(programme)
                laeuft = True

        # waehrend eines Laufs geht nur "Abbruch"
        if laeuft:
            self.knopf_start.state(["disabled"])
            self.knopf_abbruch.state(["!disabled"])
            self.haken.configure(state="disabled")
            for feld in self.auswahlfelder:
                feld.configure(state="disabled")
        else:
            self.knopf_start.state(["!disabled"])
            self.knopf_abbruch.state(["disabled"])
            self.haken.configure(state="normal")
            for feld in self.auswahlfelder:
                feld.configure(state="readonly")

        if self.lauf is None:
            text = "Bereit."
        elif laeuft:
            text = "Die Programme sind geladen."
        elif self.lauf.returncode == 0:
            text = "Der Lauf ist beendet."
        elif self.lauf.returncode == 1:
            text = "Der Lauf wurde abgebrochen."
        elif self.lauf.returncode == FEHLER_IN_STRATEGIE:
            text = "Fehler in eurer Strategie. Die Meldung steht in der Werkstatt."
            if self.gemeldet is not self.lauf:
                self.gemeldet = self.lauf
                oeffne("werkstatt")     # nach vorn holen
        else:
            text = f"Der Lauf ist mit einem Fehler beendet (Code {self.lauf.returncode})."
        self.meldung.configure(text=text)

        self.root.after(300, self.beobachte_lauf)

    def schliessen(self):
        self.brich_ab()
        self.root.destroy()


def main():
    steuerung = Steuerung()
    steuerung.root.mainloop()


if __name__ == "__main__":
    main()
