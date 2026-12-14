"""Basisklasse Scheduler und die Sicht einer Strategie auf einen Prozess.

    class MeinScheduler(Scheduler):
        quantum = 1

        def pick_next(self, bereit, t):
            return bereit[0]
"""

# wie auf dem Arbeitsblatt (Auftrag 3)
ATTRIBUT_NAMEN = ["name", "prioritaet", "ankunft", "bedienzeit", "restzeit", "wartezeit"]


class Scheduler:
    """Basisklasse aller Strategien.

    quantum = None: der Gewaehlte rechnet bis er fertig ist
    quantum = n:    nach n Zeitscheiben stellt er sich wieder hinten an
    """
    name = "namenlos"
    quantum = None

    def pick_next(self, bereit, t):
        """bereit: bereite Prozesse (vorn wartet am laengsten), t: aktuelle Zeitscheibe"""
        raise NotImplementedError


class ProzessAttributFehler(AttributeError):
    # meistens ein Tippfehler im Attributnamen
    def __init__(self, attribut):
        super().__init__(f"Ein Prozess hat kein Attribut '{attribut}'.")
        self.attribut = attribut


class ProzessSchreibFehler(AttributeError):
    def __init__(self, attribut):
        super().__init__(f"'{attribut}' eines Prozesses laesst sich nur lesen.")
        self.attribut = attribut


class Prozessansicht:
    # read-only Kopie fuer pick_next, wird fuer jede Entscheidung neu gebaut.
    # Den echten Prozess behaelt der Dispatcher.
    __slots__ = ATTRIBUT_NAMEN

    def __init__(self, prozess):
        values = {
            "name": prozess.name,
            "prioritaet": prozess.prioritaet,
            "ankunft": prozess.ankunft,
            "bedienzeit": prozess.bedienzeit,
            "restzeit": prozess.bedienzeit - prozess.scheiben,
            "wartezeit": prozess.wartezeit,
        }
        for key, val in values.items():
            object.__setattr__(self, key, val)

    def __getattr__(self, attribut):
        # kommt nur, wenn es das Attribut nicht gibt
        raise ProzessAttributFehler(attribut)

    def __setattr__(self, attribut, wert):
        raise ProzessSchreibFehler(attribut)

    def __delattr__(self, attribut):
        raise ProzessSchreibFehler(attribut)

    # gleicher Name = gleicher Prozess, damit man sich Prozesse in einem dict/set merken kann
    def __eq__(self, other):
        return isinstance(other, Prozessansicht) and other.name == self.name

    def __hash__(self):
        return hash(self.name)

    def __repr__(self):
        felder = ", ".join(f"{a}={getattr(self, a)!r}" for a in ATTRIBUT_NAMEN[1:])
        return f"<Prozess {self.name}: {felder}>"


# in Python-Fehlermeldungen soll "Prozess" stehen
Prozessansicht.__name__ = Prozessansicht.__qualname__ = "Prozess"
