"""Prozessmodell: Zustaende und Felder eines Prozesses.

Alle Zeiten in Zeitscheiben (t = 0, 1, 2, ...), eine Scheibe = ZEITSCHEIBE_MS CPU-Zeit.

E/A ist nur nachgespielt: hat ein Eintrag im Workload "ea", bekommt das Programmfenster
einen Knopf mit dieser Aufschrift. Wer ihn drueckt, schickt den Prozess am Ende der
Zeitscheibe fuer ea_dauer Scheiben nach "blockiert". Die festen Workloads (Auftrag 2-5)
haben kein "ea", damit der Ablauf immer gleich ist.
"offen": true -> Workload ist gleichzeitig Katalog fuer die Desktop-Symbole.
"""
import json
from pathlib import Path

NEU = "neu"
BEREIT = "bereit"
RECHNEND = "rechnend"
BLOCKIERT = "blockiert"
BEENDET = "beendet"

WORKLOADS = Path(__file__).resolve().parent.parent / "workloads"

ZEITSCHEIBE_MS = 100    # Handrechnung/Loesungsblatt zaehlen nur Scheiben
EA_DAUER = 3            # Default, falls im Workload nichts steht

# gleiche Farbe in Programmfenster und Taskmanager, weisse Schrift drauf gut lesbar.
# Rot/Gruen absichtlich nicht dabei, die sind fuer Rueckmeldungen reserviert
FARBEN = ["#1b6ec2", "#b85c00", "#7d3c98", "#0b7a6a", "#b0246e", "#3d4f60"]


class Prozess:
    # Werte aus dem Workload, der Rest wird vom Dispatcher waehrend des Laufs gesetzt

    def __init__(self, name, ankunft, bedienzeit, prioritaet=0, farbe=FARBEN[0],
                 ea=None, ea_dauer=EA_DAUER):
        self.name = name
        self.ankunft = ankunft
        self.bedienzeit = bedienzeit        # Scheiben insgesamt
        self.prioritaet = prioritaet        # groesser = wichtiger
        self.farbe = farbe
        self.ea = ea                        # Knopfaufschrift oder None
        self.ea_dauer = ea_dauer

        self.pid = None
        self.zustand = NEU
        self.cpu_ms = 0.0                   # gemessen, ohne Zeitlupe
        self.scheiben = 0                   # schon gerechnete Scheiben
        self.wartezeit = 0                  # Scheiben in "bereit"
        self.bereit_seit = None
        self.erste_cpu = None
        self.ende = None
        self.blockiert_bis = None
        self.ea_datei = None                # Merkdatei, wenn E/A-Knopf gedrueckt


def workloads():
    found = []
    for datei in WORKLOADS.glob("*.json"):
        try:
            daten = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        nr = daten.get("nr", 99)
        if not isinstance(nr, int):
            nr = 99                     # kaputte Nummer -> ans Ende
        found.append((nr, datei.stem, daten))

    found.sort(key=lambda x: (x[0], x[1]))
    return {name: daten for _, name, daten in found}


def prozess_aus(eintrag, nummer, ankunft=None, name=None):
    if ankunft is None:
        ankunft = int(eintrag.get("ankunft", 0))
    return Prozess(
        name=name or eintrag["name"],
        ankunft=ankunft,
        bedienzeit=int(eintrag["bedienzeit"]),
        prioritaet=int(eintrag.get("prioritaet", 0)),
        farbe=FARBEN[nummer % len(FARBEN)],
        ea=eintrag.get("ea") or None,
        ea_dauer=int(eintrag.get("ea_dauer", EA_DAUER)),
    )


def lade_workload(angabe):
    # angabe: Pfad oder nur der Name aus workloads/
    pfad = Path(angabe)
    if not pfad.exists():
        pfad = WORKLOADS / (pfad.stem + ".json")

    daten = json.loads(pfad.read_text(encoding="utf-8"))
    name = daten.get("name", pfad.stem)
    prozesse = [prozess_aus(e, nr) for nr, e in enumerate(daten["prozesse"])]

    katalog = None
    if daten.get("offen"):
        katalog = {e["name"]: e for e in daten["prozesse"]}
    return name, prozesse, katalog


def offener_workload():
    # (Dateiname, Daten) vom mitgelieferten offenen Workload, sonst None
    for datei, daten in workloads().items():
        if daten.get("offen"):
            return datei, daten
    return None
