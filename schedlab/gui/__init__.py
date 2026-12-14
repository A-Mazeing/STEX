"""GUI (tkinter), jedes Fenster ist ein eigener Prozess:

    python3 -m schedlab.gui.schreibtisch     Desktop mit den Symbolen
    python3 -m schedlab.gui.aufgaben         Arbeitsblatt zum Mitlesen
    python3 -m schedlab.gui.steuerung        Lauf einstellen, Programme laden, abbrechen
    python3 -m schedlab.gui.taskmanager      Lauf beobachten, Start und Einzelschritt, Auswertung
    python3 -m schedlab.gui.werkstatt        eigene Strategie schreiben, pruefen, anwenden

Kommunikation mit dem Dispatcher nur ueber Dateien (status.py).
"""
