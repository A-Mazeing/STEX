"""Eigene Strategie der SuS laden, pick_next aufrufen, Fehler abfangen.

meinscheduler.py liegt im Datenordner, die Werkstatt schreibt sie, der Dispatcher
laedt sie bei jedem Lauf neu. Egal was im Schuelercode schiefgeht, es wird immer
ein StrategieFehler (mit Zeile) draus - der Dispatcher selbst darf nicht abstuerzen.

Deutsche Erklaerungen/Tipps kommen aus fehlerhilfe.py (optional, FEHLERHILFE in
einstellungen.conf). Zeitlimit und Rueckgabe-Check sind immer aktiv.
"""
import ast
import signal
import threading
import traceback
from contextlib import contextmanager
from pathlib import Path

from .api import Prozessansicht, Scheduler
from .status import DATEN
from .strategien import MEINS_ANZEIGE

try:
    from . import fehlerhilfe
except ImportError:                 # geloescht -> geht auch ohne
    fehlerhilfe = None


def hilfe_an():
    return fehlerhilfe is not None and fehlerhilfe.eingeschaltet()


MEINS_DATEI = DATEN / "meinscheduler.py"
VORLAGE = Path(__file__).resolve().parent.parent / "vorlagen" / "meinscheduler.py"

ZEITLIMIT_S = 2.0           # max. Dauer fuer pick_next bzw. Laden der Datei
FEHLER_IN_STRATEGIE = 3     # Exitcode -> Steuerung holt die Werkstatt nach vorn

KOPFZEILE = "class MeinScheduler(Scheduler):"
SIGNATUR = "def pick_next(self, bereit, t):"


class StrategieFehler(Exception):
    # wo: z.B. "Zeitscheibe 3", quelle: Text der fehlerhaften Zeile

    def __init__(self, was, zeile=None, quelle=None, tipp="", wo=""):
        super().__init__(was)
        self.was = was
        self.zeile = zeile
        self.quelle = quelle
        self.tipp = tipp if hilfe_an() else ""      # Tipps nur mit Fehlerhilfe
        self.wo = wo

    def als_dict(self):
        return {"was": self.was, "zeile": self.zeile, "quelle": self.quelle,
                "tipp": self.tipp, "wo": self.wo}

    def als_text(self):
        return fehlertext(self.als_dict())


def fehlertext(fehler):
    # so steht's in der Werkstatt und auf der Konsole
    orte = []
    if fehler.get("zeile"):
        orte.append(f"Zeile {fehler['zeile']}")
    if fehler.get("wo"):
        orte.append(fehler["wo"])
    kopf = ", ".join(orte)

    zeilen = [f"{kopf}: {fehler['was']}" if kopf else fehler["was"]]
    if fehler.get("quelle"):
        zeilen.append(f"    {fehler['quelle']}")
    if fehler.get("tipp"):
        zeilen.append(f"Tipp: {fehler['tipp']}")
    return "\n".join(zeilen)


# BaseException, damit ein "except Exception" im Schuelercode das nicht schluckt
class Zeitueberschreitung(BaseException):
    pass


@contextmanager
def zeitlimit(sekunden):
    if threading.current_thread() is not threading.main_thread():
        # SIGALRM geht nur im Main-Thread (da laeuft der Dispatcher sowieso)
        yield
        return

    def on_alarm(signum, frame):
        raise Zeitueberschreitung

    old_handler = signal.signal(signal.SIGALRM, on_alarm)
    signal.setitimer(signal.ITIMER_REAL, sekunden)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)


def lies_quelltext(pfad=None):
    # fehlt die Datei, wird sie aus der Vorlage angelegt
    pfad = Path(pfad or MEINS_DATEI)
    if not pfad.exists():
        setze_zurueck(pfad)
    try:
        return pfad.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raise StrategieFehler(f"Die Datei {pfad.name} lässt sich nicht lesen.",
                              tipp="Öffnet die Werkstatt und drückt „Zurücksetzen“.") from None


def setze_zurueck(pfad=None):
    pfad = Path(pfad or MEINS_DATEI)
    text = VORLAGE.read_text(encoding="utf-8")
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(text, encoding="utf-8")
    return text


def lade_eigene(pfad=None):
    # gibt ein Objekt der Schuelerklasse zurueck, plus quelltext/datei/zeilen dran
    pfad = Path(pfad or MEINS_DATEI)
    text = lies_quelltext(pfad)
    quellzeilen = text.split("\n")
    datei = str(pfad)

    try:
        programm = compile(text, datei, "exec")
        baum = ast.parse(text)
    except SyntaxError as e:
        raise fehler_aus_syntax(e, quellzeilen) from None
    except ValueError:
        raise StrategieFehler("Im Quelltext steht ein Zeichen, das Python nicht lesen kann.",
                              tipp="Drückt „Zurücksetzen“ und schreibt die Regel neu.") from None

    namespace = {"__name__": "meinscheduler", "__file__": datei}
    try:
        with zeitlimit(ZEITLIMIT_S):
            exec(programm, namespace)
    except Zeitueberschreitung:
        raise StrategieFehler(
            f"Die Datei braucht zum Laden länger als {ZEITLIMIT_S:g} Sekunden.",
            tipp="Steht eine Schleife außerhalb der Klasse? Außerhalb der Klasse "
                 "gehört nur die Zeile mit import.") from None
    except Exception as e:
        raise fehler_aus_ausnahme(e, datei, quellzeilen) from None

    klasse = finde_klasse(namespace)
    zeilen = finde_zeilen(baum, klasse.__name__)
    pruefe_klasse(klasse, zeilen, quellzeilen)

    try:
        with zeitlimit(ZEITLIMIT_S):
            strategie = klasse()
    except Zeitueberschreitung:
        raise StrategieFehler(
            f"__init__ eurer Klasse braucht länger als {ZEITLIMIT_S:g} Sekunden.",
            zeile=zeilen.get("klasse"),
            tipp="Steckt eine Endlosschleife in __init__?") from None
    except Exception as e:
        gefunden = fehler_aus_ausnahme(e, datei, quellzeilen)
        if gefunden.zeile is None:
            gefunden = StrategieFehler(
                "Von eurer Klasse lässt sich kein Objekt anlegen "
                f"(Python meldet: {e}).", zeile=zeilen.get("klasse"),
                tipp="Hat __init__ außer self noch Parameter? Der Dispatcher ruft "
                     "die Klasse ohne Argumente auf.")
        raise gefunden from None

    strategie.quelltext = text
    strategie.datei = datei
    strategie.zeilen = zeilen
    if not isinstance(strategie.name, str) or not strategie.name.strip():
        strategie.name = MEINS_ANZEIGE
    strategie.name = strategie.name.strip()[:30]
    quantum_von(strategie)
    return strategie


def finde_klasse(namespace):
    # Unterklasse von Scheduler suchen, MeinScheduler bevorzugt
    klassen = [obj for obj in namespace.values()
               if isinstance(obj, type) and issubclass(obj, Scheduler)
               and obj.__module__ == "meinscheduler"]
    if not klassen:
        raise StrategieFehler(
            "In der Datei steht keine Klasse, die von Scheduler erbt.",
            tipp=f"Die Klasse beginnt mit der Zeile:  {KOPFZEILE}")
    for klasse in klassen:
        if klasse.__name__ == "MeinScheduler":
            return klasse
    return klassen[-1]


def finde_zeilen(baum, klassenname):
    # Zeilennummern von Klasse, quantum und pick_next
    zeilen = {}
    for node in ast.walk(baum):
        if not isinstance(node, ast.ClassDef) or node.name != klassenname:
            continue
        zeilen["klasse"] = node.lineno
        for teil in node.body:
            if isinstance(teil, ast.FunctionDef) and teil.name == "pick_next":
                zeilen["pick_next"] = teil.lineno
            elif isinstance(teil, ast.Assign):
                for ziel in teil.targets:
                    if isinstance(ziel, ast.Name) and ziel.id == "quantum":
                        zeilen["quantum"] = teil.lineno
    return zeilen


def pruefe_klasse(klasse, zeilen, quellzeilen):
    if klasse.pick_next is Scheduler.pick_next:
        raise StrategieFehler(
            "Eure Klasse hat keine Methode pick_next.", zeile=zeilen.get("klasse"),
            tipp=f"Die Methode steht eingerückt in der Klasse und beginnt mit:  {SIGNATUR}")

    code = getattr(klasse.pick_next, "__code__", None)
    if code is not None and (code.co_argcount != 3 or code.co_kwonlyargcount):
        zeile = zeilen.get("pick_next")
        raise StrategieFehler(
            "pick_next braucht genau drei Parameter.", zeile=zeile,
            quelle=quelle_von(quellzeilen, zeile), tipp=f"So muss die Zeile lauten:  {SIGNATUR}")


def quantum_von(strategie):
    # erlaubt: None oder int >= 1
    quantum = strategie.quantum
    if quantum is None:
        return None
    if isinstance(quantum, bool) or not isinstance(quantum, int) or quantum < 1:
        zeile = getattr(strategie, "zeilen", {}).get("quantum")
        raise StrategieFehler(
            f"quantum hat den Wert {quantum!r}. Erlaubt sind None oder eine ganze Zahl ab 1.",
            zeile=zeile,
            tipp="quantum = 1: Nach jeder Zeitscheibe wird neu gewählt. "
                 "quantum = None: Der Gewählte rechnet, bis er beendet ist.")
    return quantum


def frage_strategie(strategie, bereit, t):
    # pick_next bekommt nur Ansichten, zurueckgegeben wird der echte Prozess dazu
    ansichten = [Prozessansicht(p) for p in bereit]
    datei = getattr(strategie, "datei", None)
    quellzeilen = (getattr(strategie, "quelltext", None) or "").split("\n")
    zeile_pick = getattr(strategie, "zeilen", {}).get("pick_next")
    wo = f"Zeitscheibe {t}"

    try:
        with zeitlimit(ZEITLIMIT_S):
            wahl = strategie.pick_next(list(ansichten), t)
    except Zeitueberschreitung:
        raise StrategieFehler(
            f"pick_next hat nach {ZEITLIMIT_S:g} Sekunden noch nicht entschieden.",
            zeile=zeile_pick, wo=wo,
            tipp="Steckt eine Endlosschleife in der Methode? Eine while-Schleife "
                 "braucht eine Bedingung, die irgendwann falsch wird.") from None
    except NotImplementedError:
        raise StrategieFehler(
            "pick_next ist noch leer.", zeile=zeile_pick, wo=wo,
            tipp="Die Methode muss einen Prozess aus bereit zurückgeben, "
                 "zum Beispiel:  return bereit[0]") from None
    except Exception as e:
        raise fehler_aus_ausnahme(e, datei, quellzeilen, wo) from None

    if wahl is None:
        raise StrategieFehler(
            f"pick_next hat nichts zurückgegeben (None), obwohl {anzahl_bereit(len(bereit))}.",
            zeile=zeile_pick, wo=wo,
            tipp="Fehlt ein return? Oder steht es in einem if, dessen Bedingung "
                 "für keinen Prozess gilt?")

    if not isinstance(wahl, Prozessansicht):
        raise StrategieFehler(
            f"pick_next hat {beschreibe(wahl)} zurückgegeben. "
            "Erwartet wird ein Prozess aus der Liste bereit.",
            zeile=zeile_pick, wo=wo, tipp=tipp_zur_rueckgabe(wahl, ansichten))

    for ansicht, prozess in zip(ansichten, bereit):
        if ansicht == wahl:
            return prozess
    raise StrategieFehler(
        f"pick_next hat den Prozess „{wahl.name}“ gewählt, aber der steht nicht "
        "in der Liste bereit.", zeile=zeile_pick, wo=wo,
        tipp="Wählt nur aus der Liste, die pick_next bei diesem Aufruf bekommt. "
             "Ein Prozess aus einem früheren Aufruf kann inzwischen beendet sein.")


def anzahl_bereit(anzahl):
    return "ein Prozess bereit ist" if anzahl == 1 else f"{anzahl} Prozesse bereit sind"


def beschreibe(wert):
    # falscher Rueckgabewert in Worten
    if isinstance(wert, bool):
        return f"den Wahrheitswert {wert}"
    if isinstance(wert, str):
        return f"den Text „{wert}“"
    if isinstance(wert, (int, float)):
        return f"die Zahl {wert}"
    if isinstance(wert, (list, tuple)):
        return "eine Liste"
    return f"einen Wert vom Typ {type(wert).__name__}"


def tipp_zur_rueckgabe(wert, ansichten):
    if hilfe_an():
        return fehlerhilfe.tipp_zur_rueckgabe(wert, ansichten)
    return ""


def quelle_von(quellzeilen, zeile):
    if zeile and 1 <= zeile <= len(quellzeilen):
        return quellzeilen[zeile - 1].strip() or None
    return None


def fehler_aus_ausnahme(ausnahme, datei, quellzeilen, wo=""):
    zeile = None
    if datei:
        # innerste Stelle im Schuelercode suchen
        for frame in reversed(traceback.extract_tb(ausnahme.__traceback__)):
            if frame.filename == datei:
                zeile = frame.lineno
                break
    if hilfe_an():
        was, tipp = fehlerhilfe.erklaere(ausnahme)
    else:
        # ohne Fehlerhilfe einfach die Python-Meldung, wie in Thonny
        art = type(ausnahme)
        if art.__module__.startswith("schedlab"):
            art = art.__mro__[1]        # z.B. ProzessAttributFehler -> AttributeError
        was, tipp = f"{art.__name__}: {ausnahme}", ""
    return StrategieFehler(was, zeile, quelle_von(quellzeilen, zeile), tipp, wo)


def fehler_aus_syntax(err, quellzeilen):
    if hilfe_an():
        was, tipp = fehlerhilfe.erklaere_syntax(err)
    else:
        was, tipp = f"{type(err).__name__}: {err.msg}", ""
    return StrategieFehler(was, err.lineno, quelle_von(quellzeilen, err.lineno), tipp)
