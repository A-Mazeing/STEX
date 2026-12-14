"""Optionale Fehlerhilfe: deutsche Erklaerungen + Tipps zu Python-Fehlern.

An/aus ueber FEHLERHILFE in einstellungen.conf (Default aus). Ist sie aus oder die
Datei geloescht, sieht man nur die normale Python-Meldung - wie in Thonny bei der
Vergleichsgruppe.
"""
import difflib
import os

from .api import ATTRIBUT_NAMEN, ProzessAttributFehler, ProzessSchreibFehler, Scheduler

SIGNATUR = "def pick_next(self, bereit, t):"


def eingeschaltet():
    val = os.environ.get("SCHEDLAB_FEHLERHILFE", "aus").strip().lower()
    return val in ("an", "ein", "ja", "1")


def erklaere(ausnahme):
    # -> (was, tipp) fuer die typischen Fehler
    text = str(ausnahme)
    name = getattr(ausnahme, "name", None)

    if isinstance(ausnahme, ProzessAttributFehler):
        aehnlich = difflib.get_close_matches(ausnahme.attribut, ATTRIBUT_NAMEN, 1, 0.5)
        tipp = "Ein Prozess hat: " + ", ".join(ATTRIBUT_NAMEN) + "."
        if aehnlich:
            tipp = f"Meint ihr „{aehnlich[0]}“? " + tipp
        return f"Ein Prozess hat kein Attribut „{ausnahme.attribut}“.", tipp

    if isinstance(ausnahme, ProzessSchreibFehler):
        return (f"pick_next versucht, „{ausnahme.attribut}“ eines Prozesses zu ändern. "
                "Die Werte eines Prozesses lassen sich nur lesen.",
                "Was sich eure Strategie merken soll, gehört in ein Attribut von self.")

    if isinstance(ausnahme, UnboundLocalError):
        return (f"Die Variable „{name}“ wird gelesen, bevor sie einen Wert hat.",
                "Gebt ihr vor der Schleife oder dem if einen Startwert.")

    if isinstance(ausnahme, NameError):
        return (f"Python kennt den Namen „{name}“ nicht.",
                "Ist er richtig geschrieben (auch Groß- und Kleinschreibung)? "
                "Attribute der Klasse erreicht ihr mit self., die Prozesse über bereit.")

    if isinstance(ausnahme, AttributeError):
        objekt = getattr(ausnahme, "obj", None)
        if isinstance(objekt, (list, tuple)):
            return (f"Eine Liste hat kein Attribut „{name}“.",
                    "bereit ist eine Liste von Prozessen. Einen einzelnen Prozess bekommt "
                    "ihr mit bereit[0] oder in einer Schleife:  for p in bereit:")
        if isinstance(objekt, Scheduler):
            return (f"Eure Strategie hat kein Attribut „{name}“.",
                    "Legt es an, bevor ihr es lest, zum Beispiel als Zeile in der Klasse "
                    "unter quantum.")
        return f"Dieses Attribut gibt es nicht (Python meldet: {text}).", ""

    if isinstance(ausnahme, IndexError):
        return ("Ein Index liegt außerhalb der Liste.",
                "bereit enthält nur die Prozesse, die gerade bereit sind, manchmal nur "
                "einen. Gültig sind bereit[0] bis bereit[len(bereit) - 1].")

    if isinstance(ausnahme, KeyError):
        return (f"Im Wörterbuch fehlt der Schlüssel {text}.",
                "Prüft vorher mit „in“, ob es den Schlüssel schon gibt, oder lest mit "
                ".get(schluessel, 0).")

    if isinstance(ausnahme, ZeroDivisionError):
        return ("Hier wird durch null geteilt.",
                "Welcher Wert kann 0 sein? p.wartezeit ist am Anfang 0.")

    if isinstance(ausnahme, RecursionError):
        return ("Eine Methode ruft sich immer wieder selbst auf.",
                "Ruft pick_next nicht in pick_next auf.")

    if isinstance(ausnahme, ImportError):
        return (f"Der Import klappt nicht (Python meldet: {text}).",
                "Die erste Zeile lautet:  from schedlab import Scheduler")

    if isinstance(ausnahme, TypeError):
        return (f"Hier passen die Typen nicht zusammen (Python meldet: {text}).",
                tipp_zum_typfehler(text))

    if isinstance(ausnahme, ValueError) and "empty" in text:
        return ("min oder max bekommt eine leere Liste.",
                "Bleibt nach eurem Filtern kein Prozess übrig? Dann braucht die Regel "
                "einen zweiten Fall, zum Beispiel bereit[0].")

    return f"Python meldet: {type(ausnahme).__name__}: {text}", ""


def tipp_zum_typfehler(text):
    if "not supported between" in text:
        return ("Vergleicht nicht die Prozesse selbst, sondern einen ihrer Werte, "
                "zum Beispiel p.prioritaet.")
    if "unsupported operand" in text:
        return "Rechnet ihr mit einem Prozess oder mit None statt mit einer Zahl?"
    if "not callable" in text:
        return "Steht hinter einem Wert ein Klammerpaar zu viel, etwa p.prioritaet()?"
    if "positional argument" in text:
        return f"Stimmt die Zahl der Argumente? pick_next beginnt mit:  {SIGNATUR}"
    if "not subscriptable" in text:
        return "Eckige Klammern gehören hinter eine Liste: bereit[0], nicht p[0]."
    if "not iterable" in text:
        return "Eine for-Schleife läuft über eine Liste: for p in bereit:"
    return ""


def tipp_zur_rueckgabe(wert, ansichten):
    if isinstance(wert, str) and any(a.name == wert for a in ansichten):
        return "Gebt den Prozess selbst zurück, nicht seinen Namen: p statt p.name."
    if isinstance(wert, bool):
        return "Ein Vergleich ergibt True oder False. Zurückgegeben wird der Prozess."
    if isinstance(wert, (int, float)):
        return ("Gebt den Prozess selbst zurück, nicht einen seiner Werte: "
                "p statt p.prioritaet. Eine Stelle der Liste ist bereit[i], nicht i.")
    if isinstance(wert, (list, tuple)):
        return "Gebt genau einen Prozess zurück, zum Beispiel das erste Element der Liste."
    return "Zum Beispiel:  return bereit[0]"


def erklaere_syntax(err):
    meldung = err.msg or ""
    stufen = "Rückt nur mit Leerzeichen ein, vier je Stufe (Tabulatortaste)."

    if isinstance(err, TabError):
        was, tipp = "In der Einrückung sind Tabulatoren und Leerzeichen gemischt.", stufen
    elif isinstance(err, IndentationError):
        if "expected an indented block" in meldung:
            was = "Nach einer Zeile mit Doppelpunkt fehlt ein eingerückter Block."
            tipp = "Rückt diese Zeile vier Leerzeichen weiter ein als die Zeile darüber."
        elif "unexpected indent" in meldung:
            was = "Diese Zeile ist weiter eingerückt, als Python erwartet."
            tipp = "Zeilen, die zusammengehören, beginnen in derselben Spalte."
        else:
            was, tipp = "Die Einrückung dieser Zeile passt zu keiner Zeile darüber.", stufen
    elif "expected ':'" in meldung:
        was = "Am Ende der Zeile fehlt ein Doppelpunkt."
        tipp = "Nach def, class, if, else, for und while endet die Zeile mit einem Doppelpunkt."
    elif "was never closed" in meldung:
        was = "Eine Klammer wird geöffnet, aber nicht geschlossen."
        tipp = "Zählt in dieser Zeile die öffnenden und die schließenden Klammern."
    elif "unmatched" in meldung or "does not match" in meldung:
        was = "Hier passt eine schließende Klammer nicht zur öffnenden."
        tipp = "Zählt in dieser Zeile die öffnenden und die schließenden Klammern."
    elif "unterminated triple-quoted" in meldung:
        was = "Ein Text mit drei Anführungszeichen (Docstring) wird nicht beendet."
        tipp = 'Der Docstring beginnt und endet mit """.'
    elif "unterminated string" in meldung:
        was = "Ein Text in Anführungszeichen wird nicht beendet."
        tipp = "Jeder Text braucht am Ende dasselbe Anführungszeichen wie am Anfang."
    elif "outside function" in meldung:
        was = "return steht außerhalb der Methode."
        tipp = "return gehört eingerückt in pick_next."
    elif "'=='" in meldung:
        was = "In einer Bedingung steht ein einzelnes Gleichheitszeichen."
        tipp = "Verglichen wird mit ==, zugewiesen mit =."
    else:
        was = f"Python versteht diese Zeile nicht (Python meldet: {meldung})."
        tipp = ("Prüft Klammern, Doppelpunkte und Anführungszeichen in dieser Zeile "
                "und in der Zeile davor.")
    return was, tipp
