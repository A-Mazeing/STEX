from schedlab import Scheduler


class MeinScheduler(Scheduler):     # erbt von der Basisklasse Scheduler
    """Unsere Regel in Worten: Als Nächstes rechnet der Prozess, ..."""
    name = "Meine Strategie"
    quantum = 1   # so viele Zeitscheiben rechnet der Gewählte am Stück
                  # None: er rechnet, bis er beendet ist

    def pick_next(self, bereit, t):     # überschreibt Scheduler.pick_next
        # bereit: Liste der bereiten Prozesse,
        #         vorn steht, wer am längsten wartet
        # t:      aktuelle Zeitscheibe (0, 1, 2, ...)
        return bereit[0]    # so entscheiden FCFS und Round Robin
