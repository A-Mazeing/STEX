"""Die eingebauten Strategien. Gleich aufgebaut wie die eigene der SuS.

Bei Gleichstand gewinnt der vordere in der Warteschlange (min/max nehmen das erste).
"""
from .api import Scheduler


class FCFS(Scheduler):
    name = "FCFS"
    quantum = None

    def pick_next(self, bereit, t):
        return bereit[0]


class SJF(Scheduler):
    name = "SJF"
    quantum = None

    def pick_next(self, bereit, t):
        return min(bereit, key=lambda p: p.bedienzeit)


class RoundRobin(Scheduler):
    name = "Round Robin"
    quantum = 1

    def pick_next(self, bereit, t):
        return bereit[0]


class Prioritaet(Scheduler):
    name = "Priorität"
    quantum = 1

    def pick_next(self, bereit, t):
        return max(bereit, key=lambda p: p.prioritaet)


# Kurzname (Kommandozeile) -> Strategie
STRATEGIEN = {
    "fcfs": FCFS(),
    "sjf": SJF(),
    "rr": RoundRobin(),
    "prio": Prioritaet(),
}

MEINS = "meins"
MEINS_ANZEIGE = "Meine Strategie"
