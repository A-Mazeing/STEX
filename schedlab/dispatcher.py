"""Dispatcher: laesst die echten Prozesse abwechselnd rechnen.

Der Dispatcher ist nur der Mechanismus (wie wird umgeschaltet). Wer drankommt,
entscheidet die Strategie ueber pick_next (strategien.py bzw. eigene.py).

Ablauf pro Zeitscheibe t:
  1. neue Prozesse (ankunft <= t) starten und stellen sich hinten an
  1b. blockierte Prozesse mit fertiger E/A stellen sich hinten an
  2. Quantum abgelaufen -> rechnender Prozess wieder hinten an
  3. CPU frei -> Strategie waehlt aus der Warteschlange
  4. Gewaehlter rechnet eine Zeitscheibe CPU-Zeit, dann SIGSTOP
     (in seiner letzten Scheibe rechnet er bis er sich selbst beendet)
  5. E/A angefordert (Knopf im Fenster) -> blockiert, CPU wird frei

Gemessen wird CPU-Zeit, nicht Uhrzeit (ZEITSCHEIBE_MS in modell.py). Bei gleichen
Eingaben kommt also immer derselbe Ablauf raus. zeitlupe=n macht jede Scheibe n-mal laenger.
"""
import os
import sys
import time

from . import plattform
from .eigene import StrategieFehler, frage_strategie, quantum_von
from .kennzahlen import kennzahlen
from .modell import (BEENDET, BEREIT, BLOCKIERT, RECHNEND, ZEITSCHEIBE_MS, prozess_aus,
                     zeit_text)
from .status import (EA, hole_programmstarts, lies_steuerung, schreibe_status, schreibe_steuerung,
                     soll_warten)

try:
    from .protokoll import vermerke     # optionaler Zusatz; fehlt der Ordner, geschieht nichts <- TO DELTE
except ImportError:
    def vermerke(art, **felder):
        pass

PROGRAMM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "programm.py")

MAX_PROGRAMME = 6   # mehr gleichzeitig passen nicht auf den Desktop
PAUSE_S = 0.8       # so lange bleibt der Gewaehlte hervorgehoben (nur mit Fenstern)
NEU_S = 0.6         # so lange sieht man einen neuen Prozess in "neu" (nur mit Fenstern)
POLL_S = 0.1        # Abstand zwischen zwei Blicken nach neuen Programmen


def _no_output(t, warteschlange, rechnet, gewaehlt):
    pass


class Dispatcher:
    # katalog: nur im offenen Lauf (Schreibtisch), {Name: Eintrag} der Programme,
    #          die man ueber die Desktop-Symbole starten kann
    # zuerst:  Programme, mit denen ein vom Desktop gestarteter Lauf beginnt
    # Gewartet (Pause/Halt/Einzelschritt) wird nur zwischen zwei Zeitscheiben,
    # damit sich Ablauf und Kennzahlen dadurch nicht aendern.

    def __init__(self, prozesse, strategie, workload="", zeitlupe=1.0, melde=None,
                 fenster=False, einzelschritt=False, katalog=None, zuerst=()):
        self.prozesse = prozesse
        self.katalog = katalog
        self.zuerst = zuerst
        self.strategie = strategie
        self.workload = workload
        self.zeitlupe = zeitlupe
        self.echt_ms = ZEITSCHEIBE_MS * zeitlupe
        self.melde = melde or _no_output
        self.fenster = fenster
        self.pause_s = PAUSE_S if fenster else 0.0
        self.neu_s = NEU_S if fenster else 0.0
        self.einzelschritt = einzelschritt

        self.lauf_id = time.strftime("%Y%m%d-%H%M%S")
        self.t = 0
        self.warteschlange = []     # bereite Prozesse, vorn zuerst
        self.rechnet = None
        self.quantum_rest = None    # None = darf rechnen bis er fertig ist
        self.blockiert = []
        # pro Zeitscheibe: wer rechnet, wer wartet, wer blockiert ist
        self.ablauf = []
        self.ablauf_schlange = []
        self.ablauf_blockiert = []
        self.entscheidungen = 0
        self.fehler = None          # StrategieFehler, falls die eigene Strategie crasht

        self._startkosten = {}      # pid -> CPU-Zeit beim Start (zaehlt nicht mit)
        self._lage = {}             # letzte Angaben fuer den Status
        self._next_poll = 0.0
        self._pending = []          # (Prozess, bereit_ab) fuer Programme, die noch starten

    def lauf(self):
        # False bei Abbruch oder Fehler der eigenen Strategie (-> self.fehler)
        quelltext = getattr(self.strategie, "quelltext", None)
        self._setze_modus()
        self._vermerke("start", strategie=self.strategie.name, eigene=quelltext is not None,
                       workload=self.workload, zeitscheibe_ms=ZEITSCHEIBE_MS,
                       zeitlupe=self.zeitlupe, einzelschritt=self.einzelschritt)
        if quelltext is not None:
            self._vermerke("quelltext", quelltext=quelltext)
        try:
            for name in self.zuerst:
                self._starte_programm(name)
            while not self._all_done():
                self._tick()
        except KeyboardInterrupt:
            self.rechnet = None
            self._vermerke("abbruch", t=self.t, ablauf=self.ablauf)
            self._schreibe_status(fertig=True, abgebrochen=True)
            return False
        except StrategieFehler as e:
            self.fehler = e
            self._vermerke("fehler", t=self.t, ablauf=self.ablauf, **e.als_dict())
            self._schreibe_status(fertig=True, abgebrochen=True)
            return False
        finally:
            self._cleanup()

        self._vermerke("ende", ablauf=self.ablauf, schlangen=self.ablauf_schlange,
                       blockierte=self.ablauf_blockiert, kennzahlen=kennzahlen(self.prozesse))
        self._schreibe_status(fertig=True)
        return True

    def _all_done(self):
        return all(p.zustand == BEENDET for p in self.prozesse)

    def _tick(self):
        # eine Zeitscheibe, Schritte 1-5 siehe oben
        t = self.t
        self._lasse_ankommen()
        self._wecke_blockierte()
        self._pruefe_quantum()

        queue_before = [p.name for p in self.warteschlange]
        entschieden = False
        if self.rechnet is None and self.warteschlange:
            queue_before = self._teile_cpu_zu()
            entschieden = True

        name = self.rechnet.name if self.rechnet else None
        self.melde(t, queue_before, name, entschieden)
        self._vermerke("scheibe", t=t, warteschlange=queue_before, rechnet=name, entscheidung=entschieden)
        self._schreibe_status(laeuft_seit=time.time())

        beendet = False
        if self.rechnet is None:
            self._warte(self.echt_ms / 1000.0)      # idle, keiner ist bereit
        else:
            beendet = self._lasse_rechnen(self.rechnet)
            self.rechnet.scheiben += 1
            if self.quantum_rest is not None:
                self.quantum_rest -= 1

        self.ablauf.append(name)
        self.ablauf_schlange.append([p.name for p in self.warteschlange])
        self.ablauf_blockiert.append([p.name for p in self.blockiert])
        for p in self.warteschlange:
            p.wartezeit += 1
        self.t = t + 1

        if beendet:
            self.rechnet.zustand = BEENDET
            self.rechnet.ende = self.t
            self._clear_io_request(self.rechnet)
            self.rechnet = None
        elif self.rechnet is not None and self._wants_io(self.rechnet):
            self._blockiere(self.rechnet)
            self.rechnet = None

    def _lasse_ankommen(self):
        neue = [p for p in self.prozesse if p.pid is None and p.ankunft <= self.t]
        if neue:
            # spaetere Ankuenfte lagen schon seit Beginn sichtbar in "neu"
            self._starte_und_stelle_an(neue, zeigen=self.t == 0)

    def _starte_und_stelle_an(self, neue, zeigen):
        # zeigen: mit Fenstern kurz in "neu" anzeigen (Zeit liegt ausserhalb der Zeitscheiben)
        zeigen = zeigen and self.neu_s > 0
        if zeigen:
            self._schreibe_status(**self._lage)
        for p in neue:
            self._starte(p)
        if zeigen:
            time.sleep(self.neu_s)
        for p in neue:
            self._enqueue(p)

    def _poll_programmstarts(self, rechnend=None):
        # offener Lauf: per Desktop-Symbol gestartete Programme aufnehmen
        if time.time() < self._next_poll:
            return
        self._next_poll = time.time() + POLL_S
        self._stelle_gestartete_an()
        for name in hole_programmstarts():
            self._starte_programm(name, rechnend)

    def _starte_programm(self, name, rechnend=None):
        eintrag = (self.katalog or {}).get(name)
        laufende = [p for p in self.prozesse if p.zustand != BEENDET]
        if eintrag is None or len(laufende) >= MAX_PROGRAMME:
            self._vermerke("programmstart_abgelehnt", t=self.t, programm=name)
            return
        # zweimal dasselbe Programm -> "Musik", "Musik 2"
        gleiche = [p for p in self.prozesse if p.name.split(" ")[0] == name]
        eigener_name = name if not gleiche else f"{name} {len(gleiche) + 1}"
        p = prozess_aus(eintrag, len(self.prozesse), self.t, eigener_name)
        self.prozesse.append(p)
        if rechnend is None:
            self._starte_und_stelle_an([p], zeigen=True)
            self._vermerke("programmstart", t=self.t, prozess=p.name)
        else:
            # jemand rechnet gerade -> im Hintergrund starten, damit er nicht stehen bleibt
            self._starte(p, warten=False)
            self._pending.append((p, time.time() + self.neu_s))
        self._schreibe_status(**self._lage)

    def _stelle_gestartete_an(self):
        for eintrag in list(self._pending):
            p, bereit_ab = eintrag
            if not plattform.lebt(p.pid):       # Fenster schon beim Start geschlossen
                self._pending.remove(eintrag)
                p.zustand = BEENDET
                p.ende = self.t
            elif time.time() >= bereit_ab and plattform.ist_angehalten(p.pid):
                self._pending.remove(eintrag)
                self._startkosten[p.pid] = plattform.cpu_zeit_ms(p.pid)
                p.ankunft = self.t
                self._enqueue(p)
                self._vermerke("programmstart", t=self.t, prozess=p.name)
            else:
                continue
            self._schreibe_status(**self._lage)

    def _warte(self, sekunden):
        ende = time.time() + sekunden
        while time.time() < ende:
            self._poll_programmstarts()
            time.sleep(min(0.02, max(0.0, ende - time.time())))

    # E/A bzw. Zustand "blockiert"

    def _wants_io(self, p):
        return p.ea_datei is not None and os.path.exists(p.ea_datei)

    def _blockiere(self, p):
        p.zustand = BLOCKIERT
        p.blockiert_bis = self.t + p.ea_dauer
        self.blockiert.append(p)
        self._vermerke("ea", t=self.t, prozess=p.name, dauer=p.ea_dauer)

    def _wecke_blockierte(self):
        for p in list(self.blockiert):
            if p.blockiert_bis <= self.t:
                self.blockiert.remove(p)
                p.blockiert_bis = None
                # Merkdatei weg = Signal ans Programm, dass die E/A fertig ist
                self._clear_io_request(p)
                self._enqueue(p)

    @staticmethod
    def _clear_io_request(p):
        if p.ea_datei is not None:
            try:
                os.remove(p.ea_datei)
            except OSError:
                pass

    def _pruefe_quantum(self):
        if self.rechnet is None or self.quantum_rest is None:
            return
        if self.quantum_rest <= 0:
            self._enqueue(self.rechnet)
            self.rechnet = None

    def _teile_cpu_zu(self):
        # gibt die Warteschlange (Namen) vor der Wahl zurueck
        nr = self.entscheidungen + 1
        self._warte_auf_freigabe(nr)

        # pick_next sieht nur Ansichten der Prozesse (api.py), zurueck kommt der echte
        vorher = [p.name for p in self.warteschlange]
        gewaehlt = frage_strategie(self.strategie, self.warteschlange, self.t)
        quantum = quantum_von(self.strategie)
        self.entscheidungen = nr
        self._vermerke("schritt", t=self.t, nr=nr, warteschlange=vorher, gewaehlt=gewaehlt.name)
        if self.pause_s:
            self._schreibe_status(gewaehlt=gewaehlt)
            self._warte(self.pause_s)

        self.warteschlange.remove(gewaehlt)
        gewaehlt.zustand = RECHNEND
        if gewaehlt.erste_cpu is None:
            gewaehlt.erste_cpu = self.t
        self.rechnet = gewaehlt
        self.quantum_rest = quantum
        return vorher

    def _enqueue(self, p):
        p.zustand = BEREIT
        p.bereit_seit = self.t
        self.warteschlange.append(p)

    # Halt / Einzelschritt

    def _setze_modus(self):
        if self.einzelschritt:
            schreibe_steuerung({"modus": "schritt", "schritt": 0})
        elif soll_warten():
            schreibe_steuerung({"modus": "halt"})
        else:
            schreibe_steuerung({"modus": "lauf"})

    def _warte_auf_freigabe(self, nr):
        # weiter bei "Start" oder im Einzelschritt, wenn Schritt nr freigegeben ist
        gemeldet = False
        while True:
            st = lies_steuerung()
            modus = st.get("modus")
            if modus == "lauf" or (modus == "schritt" and st.get("schritt", 0) >= nr):
                return
            if not gemeldet:
                self._schreibe_status(wartet=True)
                gemeldet = True
            self._poll_programmstarts()
            time.sleep(0.05)

    # echte Prozesse

    def _starte(self, p, warten=True):
        cmd = [sys.executable, PROGRAMM, str(p.bedienzeit * self.echt_ms)]
        timeout_s = 5
        if self.fenster:
            platz = self.prozesse.index(p) % MAX_PROGRAMME
            cmd += [p.name, p.farbe, str(platz)]
            timeout_s = 20      # Fenster aufmachen dauert
            if p.ea:
                # das Programm legt diese Datei an, sobald der E/A-Knopf gedrueckt wird
                EA.mkdir(parents=True, exist_ok=True)
                p.ea_datei = str(EA / f"{self.lauf_id}-{self.prozesse.index(p)}")
                self._clear_io_request(p)
                cmd += [p.ea, p.ea_datei]
        if not warten:
            p.pid = plattform.starte_im_hintergrund(cmd)
            return
        try:
            p.pid = plattform.starte(cmd, timeout_s)
        except RuntimeError:
            raise RuntimeError(f"Das Programm '{p.name}' konnte nicht starten.") from None
        self._startkosten[p.pid] = plattform.cpu_zeit_ms(p.pid)

    def _ist_beendet(self, p):
        beendet, gesamt_ms = plattform.abholen(p.pid)
        if not beendet:
            return False
        if gesamt_ms is not None:
            p.cpu_ms = max(0.0, gesamt_ms - self._startkosten[p.pid]) / self.zeitlupe
        return True

    def _lasse_rechnen(self, p):
        # True, wenn p fertig ist (Bedienzeit um oder Fenster geschlossen)
        ist_letzte = p.scheiben + 1 >= p.bedienzeit     # bei unendlich nie
        # Grenze auf die gesamte CPU-Zeit -> ein paar ms zu viel gleichen sich
        # in der naechsten Scheibe wieder aus
        grenze_ms = self._startkosten[p.pid] + (p.scheiben + 1) * self.echt_ms
        notbremse = time.time() + 5 + self.echt_ms / 1000.0 * 50

        plattform.fortsetzen(p.pid)
        while True:
            if self._ist_beendet(p):
                return True
            if time.time() > notbremse:
                plattform.beenden(p.pid)    # haengt -> lieber abschiessen
            elif not ist_letzte and plattform.cpu_zeit_ms(p.pid) >= grenze_ms:
                plattform.anhalten(p.pid)
                p.cpu_ms = (plattform.cpu_zeit_ms(p.pid) - self._startkosten[p.pid]) / self.zeitlupe
                return False
            self._poll_programmstarts(p)
            time.sleep(0.001)

    def _cleanup(self):
        for p in self.prozesse:
            if p.pid and p.zustand != BEENDET:
                plattform.aufraeumen(p.pid)
            self._clear_io_request(p)

    # Status fuer die GUI (status.json)

    def _vermerke(self, art, **felder):
        vermerke(art, lauf=self.lauf_id, **felder)

    def _schreibe_status(self, gewaehlt=None, fertig=False, abgebrochen=False,
                         wartet=False, laeuft_seit=None):
        self._lage = {"gewaehlt": gewaehlt, "wartet": wartet, "laeuft_seit": laeuft_seit}
        prozesse = [{
            "pid": p.pid,
            "name": p.name,
            "zustand": p.zustand,
            "prioritaet": p.prioritaet,
            "ankunft": p.ankunft,
            "bedienzeit": zeit_text(p.bedienzeit),
            "restzeit": zeit_text(p.bedienzeit - p.scheiben),
            "wartezeit": p.wartezeit,
            "bereit_seit": p.bereit_seit,
            "farbe": p.farbe,
        } for p in self.prozesse]

        werte = kennzahlen(self.prozesse) if fertig and not abgebrochen else None
        fehler = self.fehler.als_dict() if self.fehler is not None else None

        schreibe_status({
            "lauf": self.lauf_id,
            "strategie": self.strategie.name,
            "eigene": hasattr(self.strategie, "quelltext"),
            "workload": self.workload,
            "offen": self.katalog is not None,
            "zeitlupe": self.zeitlupe,
            "t": self.t,
            "fertig": fertig,
            "abgebrochen": abgebrochen,
            "fehler": fehler,
            "wartet": wartet,
            "laeuft_seit": laeuft_seit,
            "entscheidungen": self.entscheidungen,
            "gewaehlt": gewaehlt.name if gewaehlt else None,
            "warteschlange": [p.name for p in self.warteschlange],
            "prozesse": prozesse,
            "ablauf": self.ablauf,
            "ablauf_schlange": self.ablauf_schlange,
            "ablauf_blockiert": self.ablauf_blockiert,
            "kennzahlen": werte,
        })
