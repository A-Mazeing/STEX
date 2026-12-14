"""Hauptfenster + gemeinsamer ttk-Stil. Jedes Fenster laeuft nur einmal:
Lock auf schedlab-<rolle>.sperre, ein zweiter Aufruf legt nur schedlab-<rolle>.ruf an
und das offene Fenster kommt nach vorn.
"""
import fcntl
import os
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from ..aufbau import massstab, schrift, symbol
from .gemeinsam import (AKZENT, AUSWAHL, BLASS, FLAECHE, GEDAEMPFT, HINTERGRUND, RAND, TEXT)

ABLAGE = Path(tempfile.gettempdir())
VERBORGEN = "--verborgen"     # ohne sichtbares Fenster starten

_locks = []     # Dateien muessen offen bleiben, sonst ist der Lock weg


def einmalig(rolle, rufen=True):
    # False, wenn schon eins laeuft (das wird dann ggf. nach vorn gerufen)
    f = open(ABLAGE / f"schedlab-{rolle}.sperre", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        if rufen:
            (ABLAGE / f"schedlab-{rolle}.ruf").touch()
        return False
    _locks.append(f)
    return True


def oeffne(rolle, verborgen=False):
    # rolle: aufgaben, steuerung, taskmanager, werkstatt
    logfile = ABLAGE / f"{rolle}.log"
    script = 'log="$1"; shift; exec "$0" "$@" >> "$log" 2>&1 &'
    cmd = ["sh", "-c", script, sys.executable, str(logfile), "-m", f"schedlab.gui.{rolle}"]
    if verborgen:
        cmd.append(VERBORGEN)
    subprocess.run(cmd, check=False)


def vorholen(root):
    root.deiconify()
    root.lift()
    # kurz topmost, sonst ignoriert IceWM das manchmal
    root.attributes("-topmost", True)
    root.after(150, lambda: root.attributes("-topmost", False))
    root.focus_force()


def fenster(titel, rolle):
    verborgen = VERBORGEN in sys.argv
    if not einmalig(rolle, rufen=not verborgen):
        sys.exit(0)

    root = tk.Tk(className=f"schedlab-{rolle}")
    if verborgen:
        root.withdraw()
    root.title(titel)
    root.configure(bg=HINTERGRUND)
    s = massstab(root)

    _setze_symbol(root, rolle)
    _achte_auf_ruf(root, rolle)
    _richte_stil_ein(root, s)
    return root, s


def _setze_symbol(root, rolle):
    try:
        # Referenz am root halten, sonst raeumt der GC die Bilder weg
        root.symbole = [tk.PhotoImage(file=symbol(rolle, 16)),
                        tk.PhotoImage(file=symbol(rolle, 32))]
        root.iconphoto(False, *root.symbole)
    except tk.TclError:
        pass


def _achte_auf_ruf(root, rolle):
    ruf = ABLAGE / f"schedlab-{rolle}.ruf"

    def nachsehen():        # alle 200 ms
        if ruf.exists():
            try:
                os.remove(ruf)
            except OSError:
                pass
            vorholen(root)
        root.after(200, nachsehen)

    nachsehen()


def _richte_stil_ein(root, s):
    normal = schrift(s, 15)
    fett = schrift(s, 15, True)
    klein = schrift(s, 13)
    grau = "#cfd6dd"            # Hauptknopf disabled
    dunkler = "#155a9e"         # Hauptknopf hover

    stil = ttk.Style(root)
    stil.theme_use("clam")
    stil.configure(".", font=normal, background=HINTERGRUND, foreground=TEXT,
                   bordercolor=RAND, lightcolor=FLAECHE, darkcolor=FLAECHE,
                   troughcolor=HINTERGRUND, focuscolor=AKZENT)

    stil.configure("TButton", padding=(round(12 * s), round(4 * s)), background=FLAECHE,
                   relief="flat")
    stil.map("TButton",
             background=[("disabled", HINTERGRUND), ("pressed", "#e3e7eb"), ("active", "#eaf2fb")],
             foreground=[("disabled", BLASS)],
             bordercolor=[("active", AKZENT)])
    stil.configure("Klein.TButton", padding=(round(10 * s), 0), font=klein)
    stil.configure("Haupt.TButton", background=AKZENT, foreground="white", font=fett,
                   bordercolor=AKZENT, lightcolor=AKZENT, darkcolor=AKZENT)
    stil.map("Haupt.TButton",
             background=[("disabled", grau), ("pressed", "#134f8c"), ("active", dunkler)],
             foreground=[("disabled", "#f4f6f8")],
             bordercolor=[("disabled", grau)],
             lightcolor=[("disabled", grau), ("active", dunkler)],
             darkcolor=[("disabled", grau), ("active", dunkler)])

    stil.configure("TCombobox", fieldbackground=FLAECHE, background=FLAECHE, arrowcolor=TEXT,
                   padding=(round(6 * s), round(3 * s)))
    stil.map("TCombobox",
             fieldbackground=[("readonly", FLAECHE), ("disabled", HINTERGRUND)],
             foreground=[("disabled", BLASS)],
             bordercolor=[("focus", AKZENT)],
             selectbackground=[("readonly", FLAECHE)],
             selectforeground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.font", normal)
    root.option_add("*TCombobox*Listbox.background", FLAECHE)
    root.option_add("*TCombobox*Listbox.selectBackground", AUSWAHL)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT)

    stil.configure("Treeview", rowheight=round(26 * s), font=normal, fieldbackground=FLAECHE,
                   background=FLAECHE)
    stil.map("Treeview", background=[("selected", AUSWAHL)], foreground=[("selected", TEXT)])
    stil.configure("Treeview.Heading", font=fett, background=HINTERGRUND, relief="flat")
    stil.configure("Klein.Treeview", rowheight=round(23 * s), font=schrift(s, 14))
    stil.configure("Klein.Treeview.Heading", font=schrift(s, 12, True))

    stil.configure("TNotebook", background=HINTERGRUND,
                   tabmargins=(round(4 * s), round(2 * s), 0, 0))
    stil.configure("TNotebook.Tab", padding=(round(14 * s), round(3 * s)), font=normal,
                   background=HINTERGRUND)
    stil.map("TNotebook.Tab", background=[("selected", FLAECHE)],
             foreground=[("selected", AKZENT)])

    stil.configure("TScrollbar", background="#c4cad1", troughcolor=HINTERGRUND,
                   bordercolor=HINTERGRUND, arrowcolor=GEDAEMPFT, relief="flat")


def frage(root, s, titel, text, ja, nein):
    # einfacher Ja/Nein-Dialog, True bei "ja"
    dialog = tk.Toplevel(root)
    dialog.title(titel)
    dialog.configure(bg=HINTERGRUND)
    dialog.transient(root)
    dialog.resizable(False, False)
    if hasattr(root, "symbole"):
        dialog.iconphoto(False, *root.symbole)
    antwort = []

    def waehle(wert):
        antwort.append(wert)
        dialog.destroy()

    rand = round(18 * s)
    tk.Label(dialog, text=text, bg=HINTERGRUND, fg=TEXT, font=schrift(s, 15), justify="left",
             anchor="w", wraplength=round(360 * s)).pack(padx=rand, pady=(rand, round(14 * s)))
    zeile = tk.Frame(dialog, bg=HINTERGRUND)
    zeile.pack(fill="x", padx=rand, pady=(0, rand))
    knopf_nein = ttk.Button(zeile, text=nein, command=lambda: waehle(False))
    knopf_nein.pack(side="right")
    ttk.Button(zeile, text=ja, command=lambda: waehle(True)).pack(side="right",
                                                                  padx=(0, round(8 * s)))
    dialog.bind("<Escape>", lambda e: waehle(False))
    dialog.protocol("WM_DELETE_WINDOW", lambda: waehle(False))

    # mittig im oberen Drittel, dann modal machen
    dialog.update_idletasks()
    links = root.winfo_rootx() + (root.winfo_width() - dialog.winfo_reqwidth()) // 2
    oben = root.winfo_rooty() + (root.winfo_height() - dialog.winfo_reqheight()) // 3
    dialog.geometry(f"+{max(0, links)}+{max(0, oben)}")
    dialog.wait_visibility()
    dialog.grab_set()
    knopf_nein.focus_set()
    root.wait_window(dialog)
    return bool(antwort and antwort[0])


def baue_tabelle(eltern, spalten, zeilen, s, stil="Treeview"):
    tabelle = ttk.Treeview(eltern, columns=list(spalten), show="headings", selectmode="browse",
                           height=zeilen, style=stil)
    for key, (titel, breite) in spalten.items():
        tabelle.heading(key, text=titel, anchor="w")
        tabelle.column(key, width=round(breite * s), anchor="w")
    return tabelle
