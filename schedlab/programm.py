"""Programm mit fester Bedienzeit (echter Prozess, optional mit Fenster).

    python3 programm.py <ms>
    python3 programm.py <ms> <Name> <Farbe> <Platz> [<Knopftext> <Merkdatei>]

<ms> = inf -> rechnet endlos, bis das Fenster geschlossen wird.

Stoppt sich nach dem Start selbst (SIGSTOP) und rechnet erst, wenn der Dispatcher
SIGCONT schickt. Solange es angehalten ist, friert auch das Fenster ein - Klicks
(auch aufs X) werden erst nachgeholt, wenn es wieder rechnen darf.

E/A-Knopf: legt die Merkdatei an, der Dispatcher blockiert das Programm dann und
loescht die Datei, wenn die E/A fertig ist.
Laeuft als Skript, aufbau.py wird als Nachbardatei importiert.
"""
import os
import signal
import sys
import time

HINTERGRUND = "#f3f3f3"     # wie die anderen Fenster (gui/gemeinsam.py)
RAND = "#9aa5b1"
CHUNK_S = 0.008             # so lange rechnen, dann Fenster updaten
RUNDE_S = 1.0               # endlos: Balken laeuft pro Sekunde CPU-Zeit einmal durch


class Programmfenster:
    def __init__(self, name, farbe, platz, ea_text=None, ea_datei=None):
        import tkinter as tk
        from aufbau import massstab, platz_programm, schrift, symbol_programm

        self.root = tk.Tk(className="schedlab-programm")
        self.root.title(f"{name} (PID {os.getpid()})")
        s = massstab(self.root)

        try:
            self.bilder = [tk.PhotoImage(file=symbol_programm(name, 16)),
                           tk.PhotoImage(file=symbol_programm(name, 32))]
            self.root.iconphoto(False, *self.bilder)
        except tk.TclError:
            pass

        links, oben, breite, hoehe = platz_programm(self.root, s, platz)
        self.root.geometry(f"{breite}x{hoehe}+{links}+{oben}")
        self.root.resizable(False, False)
        self.root.configure(bg=HINTERGRUND)
        self.geschlossen = False        # X gedrueckt
        self.root.protocol("WM_DELETE_WINDOW", self.schliesse)

        tk.Label(self.root, text=name, bg=farbe, fg="white", font=schrift(s, 15, True),
                 anchor="w", padx=8, pady=2).pack(fill="x")

        # E/A-Knopf nur, wenn der Workload einen vorsieht
        self.ea_text = ea_text
        self.ea_datei = ea_datei
        self.ea_laeuft = False
        self.ea_knopf = None
        if ea_text and ea_datei:
            self.ea_knopf = tk.Button(self.root, text=ea_text, font=schrift(s, 13), pady=0,
                                      bg="white", activebackground="#eaf2fb", relief="flat",
                                      bd=0, highlightthickness=1, highlightbackground=RAND,
                                      command=self.fordere_ea)
            self.ea_knopf.pack(anchor="w", padx=8, pady=(4, 0))

        self.balken_breite = breite - 16
        self.leiste = tk.Canvas(self.root, width=self.balken_breite, height=round(12 * s),
                                highlightthickness=1, highlightbackground=RAND, bg="white")
        self.leiste.pack(padx=8, pady=3)
        self.balken = self.leiste.create_rectangle(0, 0, 0, 60, outline="", fill=farbe)

        unten = tk.Frame(self.root, bg=HINTERGRUND)
        unten.pack(fill="x", padx=8)
        self.klicks = tk.IntVar(value=0)
        knopf = tk.Button(unten, text="Klick mich", font=schrift(s, 13), pady=0, bg="white",
                          activebackground="#eaf2fb", relief="flat", bd=0,
                          highlightthickness=1, highlightbackground=RAND,
                          command=self.zaehle_klick)
        knopf.pack(side="left")
        tk.Label(unten, textvariable=self.klicks, width=2, bg=HINTERGRUND,
                 font=schrift(s, 13, True)).pack(side="left")
        tk.Label(unten, text="Klicks", bg=HINTERGRUND, font=schrift(s, 13)).pack(side="left")

        # Fenster einmal zeichnen, bevor wir uns selbst stoppen
        for _ in range(3):
            self.root.update()
            time.sleep(0.05)

    def schliesse(self):
        self.geschlossen = True

    def zaehle_klick(self):
        self.klicks.set(self.klicks.get() + 1)

    def fordere_ea(self):
        if self.ea_laeuft:
            return
        try:
            with open(self.ea_datei, "w", encoding="utf-8"):
                pass
        except OSError:
            return
        self.ea_laeuft = True
        self.ea_knopf.configure(text="lädt …", state="disabled")

    def pruefe_ea(self):
        # Merkdatei weg -> E/A fertig
        if self.ea_laeuft and not os.path.exists(self.ea_datei):
            self.ea_laeuft = False
            self.ea_knopf.configure(text=self.ea_text, state="normal")

    def zeige_fortschritt(self, anteil):
        self.pruefe_ea()
        self.leiste.coords(self.balken, 0, 0, self.balken_breite * anteil, 60)
        self.root.update()


def rechne(bedienzeit_ms, fenster):
    start = time.process_time()
    ziel = start + bedienzeit_ms / 1000.0

    # an der Startlinie warten bis zum SIGCONT
    os.kill(os.getpid(), signal.SIGSTOP)

    x = 0.0
    while time.process_time() < ziel:
        chunk_end = min(time.process_time() + CHUNK_S, ziel)
        while time.process_time() < chunk_end:
            for i in range(2_000):
                x += i * 0.5
        if fenster is not None:
            gerechnet = time.process_time() - start
            if ziel == float("inf"):
                anteil = (gerechnet % RUNDE_S) / RUNDE_S
            else:
                anteil = min(1.0, gerechnet / (ziel - start))
            fenster.zeige_fortschritt(anteil)
            if fenster.geschlossen:
                return


def main():
    bedienzeit_ms = float(sys.argv[1])
    fenster = None
    if len(sys.argv) > 2:
        name, farbe, platz = sys.argv[2], sys.argv[3], int(sys.argv[4])
        ea_text = sys.argv[5] if len(sys.argv) > 6 else None
        ea_datei = sys.argv[6] if len(sys.argv) > 6 else None
        fenster = Programmfenster(name, farbe, platz, ea_text, ea_datei)
    rechne(bedienzeit_ms, fenster)


if __name__ == "__main__":
    main()
