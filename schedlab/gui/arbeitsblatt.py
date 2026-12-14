"""Mini-Markdown-Parser fuers Arbeitsblatt im Fenster "Aufgaben".

Kann: # Titel, ## Abschnitt (= Reiter), 1. Schritt, - Punkt, | Tabelle |, ```Code```.
Antwortlinien/Luecken (____) fliegen raus, Codebloecke werden durch einen Hinweis
ersetzt (im schmalen Fenster eh nicht lesbar). Vor dem ersten Auftrag bleibt nur
die erste Liste stehen (Programme der Station).

Block-Arten: absatz, nummer, punkt, tabelle  (einzug 0/1 = unter einem Schritt)
"""
import re

ANTWORTZEILE = r"[_\s]+"                    # nur ____
KOPFFELDER = r"(\S[^_]*:\s*_{2,}\s*)+"      # "Name: ____  Datum: ____"
TRENNZELLE = r":?-+:?"                      # |---|:--:|
LUECKE = r"\s*_{3,}"                        # "Wer rechnet zuerst? ______"
NUMMERIERT = r"(\d+)\.\s+(.*)"

STATT_QUELLTEXT = "(Der Quelltext steht auf dem Arbeitsblatt.)"


class Blattleser:
    def __init__(self):
        self.titel = "Aufgaben"
        self.abschnitte = [{"ueberschrift": "Start", "bloecke": []}]
        self.absatz = []        # angefangener Absatz
        self.tabelle = []       # angefangene Tabelle
        self.einzug = 0
        self.in_liste = False   # unter einem nummerierten Schritt?
        self.im_quelltext = False

    def lies(self, text):
        lines = self.ohne_kopf(text.replace("\r\n", "\n").split("\n"))
        for line in lines:
            self.lies_zeile(line)
        self.schliesse_ab()

    def ohne_kopf(self, zeilen):
        # Frontmatter zwischen "---" ueberspringen
        if not zeilen or zeilen[0].strip() != "---":
            return zeilen
        ende = 0
        for i in range(1, len(zeilen)):
            if zeilen[i].strip() == "---":
                ende = i
                break
        return zeilen[ende + 1:]

    def bloecke(self):
        return self.abschnitte[-1]["bloecke"]

    def schliesse_ab(self):
        if self.absatz:
            self.bloecke().append({"art": "absatz", "text": " ".join(self.absatz),
                                   "einzug": self.einzug})
            self.absatz = []
        if self.tabelle:
            self.bloecke().append({"art": "tabelle", "zeilen": self.tabelle,
                                   "einzug": self.einzug})
            self.tabelle = []

    def einzug_fuer(self, eingerueckt):
        if eingerueckt and self.in_liste:
            return 1
        return 0

    def lies_zeile(self, roh):
        zeile = roh.strip()
        eingerueckt = len(roh) - len(roh.lstrip(" ")) >= 2
        nummeriert = re.match(NUMMERIERT, zeile)

        if zeile.startswith("```"):
            self.schliesse_ab()
            if not self.im_quelltext:
                self.bloecke().append({"art": "absatz", "text": STATT_QUELLTEXT,
                                       "einzug": self.einzug_fuer(eingerueckt)})
            self.im_quelltext = not self.im_quelltext
        elif self.im_quelltext:
            pass
        elif not zeile:
            self.schliesse_ab()
        elif zeile.startswith("# "):
            self.titel = zeile[2:].strip()
        elif zeile.startswith("## "):
            self.schliesse_ab()
            self.abschnitte.append({"ueberschrift": zeile[3:].strip(), "bloecke": []})
            self.einzug = 0
            self.in_liste = False
        elif nummeriert and not eingerueckt:
            self.schliesse_ab()
            self.einzug = 1
            self.in_liste = True
            text = re.sub(LUECKE, "", nummeriert.group(2))
            self.bloecke().append({"art": "nummer", "nummer": nummeriert.group(1),
                                   "text": text})
        elif re.fullmatch(ANTWORTZEILE, zeile) or re.fullmatch(KOPFFELDER, zeile):
            # nur fuer Papier
            self.schliesse_ab()
        elif zeile.startswith("|"):
            self.lies_tabellenzeile(zeile, eingerueckt)
        elif zeile.startswith("- "):
            self.schliesse_ab()
            self.bloecke().append({"art": "punkt", "text": zeile[2:],
                                   "einzug": self.einzug_fuer(eingerueckt)})
        else:
            self.lies_absatzzeile(zeile, eingerueckt)

    def lies_tabellenzeile(self, zeile, eingerueckt):
        if self.absatz:
            self.schliesse_ab()
        self.einzug = self.einzug_fuer(eingerueckt)
        zellen = [c.strip() for c in zeile.strip("|").split("|")]
        if not all(re.fullmatch(TRENNZELLE, c) for c in zellen):
            self.tabelle.append(zellen)

    def lies_absatzzeile(self, zeile, eingerueckt):
        if self.tabelle:
            self.schliesse_ab()
        if not self.absatz:
            self.einzug = self.einzug_fuer(eingerueckt)
            if not eingerueckt:
                self.in_liste = False
        self.absatz.append(re.sub(LUECKE, "", zeile))


def lies_blatt(text):
    # -> (titel, abschnitte)
    parser = Blattleser()
    parser.lies(text)
    start = parser.abschnitte[0]
    start["bloecke"] = erste_liste(start["bloecke"])
    return parser.titel, [a for a in parser.abschnitte if a["bloecke"]]


def erste_liste(bloecke):
    liste = []
    for block in bloecke:
        if block["art"] == "punkt":
            liste.append(block)
        elif liste:
            break
    return liste


def reiter_name(ueberschrift):
    # "Auftrag 1: Beobachten (10 min)" -> "Auftrag 1"
    # "Für das Gespräch am Ende: ..."  -> "Gespräch am Ende"
    name = ueberschrift.split(":")[0].strip()
    for anfang in ("Für das ", "Für die ", "Für den "):
        if name.startswith(anfang):
            name = name[len(anfang):]
    return name
