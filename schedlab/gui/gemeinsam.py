# Farben fuer alle Fenster. Rot/Gruen nur fuer Werkstatt-Meldungen,
# Prozessfarben stehen in modell.FARBEN

HINTERGRUND = "#f3f3f3"
FLAECHE = "#ffffff"         # Felder, Tabellen, Buttons
RAND = "#c9ced4"
TEXT = "#1d2733"
GEDAEMPFT = "#4f5d6b"       # Nebentexte
BLASS = "#8a96a3"           # ausgegraut
LINIE = "#9aa5b1"
AKZENT = "#1b6ec2"
AUSWAHL = "#e1edf9"         # ausgewaehlte Zeile

TREFFER_HINTERGRUND = "#e3f4e8"
TREFFER_TEXT = "#14592f"
FEHLER_HINTERGRUND = "#fbe9e7"
FEHLER_TEXT = "#8e1b10"


def gekuerzt(text, font, breite):
    # mit "…" abschneiden, bis es passt
    if font.measure(text) <= breite:
        return text
    while len(text) > 1 and font.measure(text + "…") > breite:
        text = text[:-1]
    return text + "…"
