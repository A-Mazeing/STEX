"""Fensterlayout der Station (Positionen/Groessen bei Massstab 1).

Taskmanager oben links, Programme darunter, Aufgaben rechts, Steuerung dazwischen,
Werkstatt links neben der Steuerung.
Kein tkinter-Import hier, programm.py laedt die Datei direkt.
"""
from pathlib import Path

SCHRIFT_NORMAL = "Open Sans"
SCHRIFT_MONO = "DejaVu Sans Mono"
MIN_FONT_PX = 11

SYMBOLE = Path(__file__).resolve().parent / "gui" / "symbole"
SYMBOL_GROESSEN = (16, 24, 32, 48, 64)

LEISTE_H = 45                   # IceWM-Taskleiste unten
RAHMEN_H = 32                   # Titelleiste + Rahmen
ABSTAND = 12                    # zwischen Taskmanager und Steuerung
RAND_FENSTER = 3                # Fensterrand von IceWM
TASKMANAGER_B = 960             # Innenmasse
TASKMANAGER_H = 536
STEUERUNG_B = 340
PROGRAMM_B = 204
PROGRAMM_H = 104


def massstab(root):
    # Skalierung, damit alles den Bildschirm fuellt
    platz_b = root.winfo_screenwidth() - 2 * ABSTAND - 20
    platz_h = root.winfo_screenheight() - 2 * RAHMEN_H - LEISTE_H - ABSTAND
    nach_breite = platz_b / (TASKMANAGER_B + STEUERUNG_B)
    nach_hoehe = platz_h / (TASKMANAGER_H + PROGRAMM_H)
    return min(1.6, max(0.75, min(nach_breite, nach_hoehe)))


def schrift(s, groesse, fett=False, familie=None):
    punkte = max(MIN_FONT_PX, round(groesse * s))
    if fett:
        return (familie or SCHRIFT_NORMAL, -punkte, "bold")
    return (familie or SCHRIFT_NORMAL, -punkte)


def symbol(name, groesse):
    passend = min(SYMBOL_GROESSEN, key=lambda g: abs(g - groesse))
    return str(SYMBOLE / f"{name}-{passend}.png")


def symbol_programm(name, groesse):
    # "Musik 2" -> musik-32.png, sonst Standardsymbol
    eigenes = symbol(name.split(" ")[0].lower(), groesse)
    return eigenes if Path(eigenes).exists() else symbol("programm", groesse)


# platz_*: (links, oben, breite, hoehe)

def platz_taskmanager(root, s):
    return 4, 0, round(TASKMANAGER_B * s), round(TASKMANAGER_H * s)


def platz_aufgaben(root, s):
    tm_links, tm_oben, tm_breite, _ = platz_taskmanager(root, s)
    screen_w = root.winfo_screenwidth()
    min_b = round(STEUERUNG_B * s)

    links = tm_links + tm_breite + ABSTAND
    links = max(0, min(links, screen_w - min_b - 8))
    breite = max(min_b, screen_w - links - 4)      # bis zum rechten Rand
    hoehe = root.winfo_screenheight() - LEISTE_H - RAHMEN_H - 6
    return links, tm_oben, breite, hoehe


def platz_steuerung(root, s):
    tm_links, tm_oben, _, tm_hoehe = platz_taskmanager(root, s)
    breite = round(STEUERUNG_B * s)
    aufgaben_links = platz_aufgaben(root, s)[0]
    links = max(tm_links, aufgaben_links - 4 - breite)
    # etwas hoeher als der Taskmanager, damit unter den Knoepfen noch 2 Zeilen Meldung passen
    hoehe = min(tm_hoehe + round(40 * s), root.winfo_screenheight() - LEISTE_H - RAHMEN_H - 6)
    return links, tm_oben, breite, hoehe


def platz_werkstatt(root, s):
    # links neben der Steuerung, verdeckt den Taskmanager teilweise
    tm_links, tm_oben, _, _ = platz_taskmanager(root, s)
    steuerung_links = platz_steuerung(root, s)[0]
    breite = max(round(480 * s), steuerung_links - tm_links - 2 * RAND_FENSTER)
    hoehe = root.winfo_screenheight() - LEISTE_H - RAHMEN_H - 6
    return tm_links, tm_oben, breite, hoehe


def platz_programm(root, s, nummer):
    tm_links, tm_oben, _, tm_hoehe = platz_taskmanager(root, s)
    breite = round(PROGRAMM_B * s)
    links = tm_links + nummer * (breite + 14)
    links = max(tm_links, min(links, root.winfo_screenwidth() - breite - 20))
    oben = tm_oben + tm_hoehe + RAHMEN_H + 4
    return links, oben, breite, round(PROGRAMM_H * s)
