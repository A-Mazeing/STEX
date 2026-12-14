# schedlab

Lernanwendung zum Thema **Scheduling** (Informatik, Leistungskurs Jgst. 11, Wahlbereich „Betriebssysteme“). Entsteht im Rahmen meiner Wissenschaftlichen Arbeit im Staatsexamen.

> **Work in Progress:** Software und Planung sind noch in Arbeit. Ansichten, Texte und Aufgaben sowie einzelne Teile der Stundenplanung können sich noch ändern. Die vier Schritte der Stunden bleiben im Groben aber so.

## Was die Software kann

- Jede Gruppe bekommt eine eigene **Station**: einen kleinen Linux-Desktop in einem Docker-Container, der im Browser läuft (ein Kern, kein Internet).
- Auf der Station laufen **echte Prozesse**. Ein Dispatcher hält sie mit `SIGSTOP`/`SIGCONT` an und setzt sie fort, je nachdem, welche Strategie gerade gilt.
- Eingebaut sind **FCFS, SJF, Round Robin und Priorität**, dazu feste Workloads (z. B. „Konvoi“) und ein offener Workload, bei dem man selbst Programme startet und blockieren lässt. Darunter ist ein endlos laufendes Programm („Spiel“), mit dem man Verhungern zeigen kann.
- Der **Taskmanager** zeigt live den Zustandsgraphen (neu, bereit, rechnend, blockiert, beendet), die Warteschlange und am Ende die Kennzahlen mit Ablauftabelle. Mit Einzelschritt kann man vorher raten, wer als Nächstes drankommt.
- In der **Werkstatt** schreiben die Schüler eine eigene Strategie als Klasse mit `pick_next(self, bereit, t)` und lassen sie direkt auf der Station laufen. Fehlermeldungen gibt es auf Wunsch auf Deutsch mit Tipp.
- `kurs.sh` startet mehrere Stationen für einen ganzen Kurs, mit Zugangskarten.

## Geplanter Einsatz im Unterricht

4 Unterrichtsstunden als zwei Doppelstunden, Leistungskurs Jgst. 11. Die Schüler arbeiten in Dreiergruppen an je einer Station mit festen Rollen (Steuern, Protokollieren, Erklären), die nach jedem Auftrag wechseln. Jeder Auftrag steht im Fenster „Aufgaben“, dazu gibt es gestufte Hilfekarten und ein Protokoll je Gruppe. Nach jedem Auftrag sichert die Lehrkraft die Ergebnisse.

**Was die Schüler vorher können müssen:** Definition und Aufgaben eines Betriebssystems (in der Doppelstunde davor, ohne die Software) und Python mit Klassen und Vererbung, so wie im Kurs üblich. Scheduling selbst ist neu.

### Stunde 1: Prozesse und ihre Zustände (Auftrag 1 „Beobachten“)

Einstieg mit einem Fenster, das „Keine Rückmeldung“ zeigt: abgestürzt oder nicht? Die Gruppen starten erst ein Programm, dann drei gleichzeitig, und öffnen danach den Taskmanager. Dort sehen sie, wie die Prozesse zwischen bereit, rechnend und blockiert wechseln.
*Danach können die Schüler* das Prozesszustandsmodell beschreiben und erklären, warum ein Programm hängt, ohne abgestürzt zu sein.

### Stunde 2: Strategien erforschen und selbst schreiben (Auftrag 2 und Beginn Auftrag 3)

Die Gruppen kombinieren Strategien (FCFS, Round Robin, Priorität) mit Workloads, sagen im Einzelschritt vorher, wer als Nächstes rechnet, und schreiben zu jeder Strategie einen Steckbrief. Dann bauen sie in der Werkstatt die Priorität selbst nach (`pick_next` überschreiben).
*Danach können die Schüler* die Wahl einer Strategie vorhersagen, ihre Regel in Worten formulieren und mit der Umsetzung als Methode beginnen.

### Stunde 3: Welche Regel ist die beste? (Auftrag 3 fertig, Auftrag 4 „Vergleichen und verbessern“)

Die Lehrkraft führt Antwort-, Umlauf- und Wartezeit an einer Ablauftabelle ein. Die Gruppen vergleichen FCFS und Round Robin am Workload „Konvoi“ (ein langer Prozess vor zwei kurzen) und schreiben eine eigene Regel, die den Konvoi auflöst. Den Ablauf schreiben sie vorher als Tabelle auf und prüfen ihn dann am Lauf.
*Danach können die Schüler* Strategien mit Kennzahlen vergleichen, den Konvoi-Effekt erklären und den Zielkonflikt zwischen kurzen Antwort- und kurzen Umlaufzeiten benennen.

### Stunde 4: Zerbrechen und reparieren (Auftrag 5)

Die Gruppen bringen das System absichtlich aus dem Tritt: Bei Priorität starten sie das endlos laufende „Spiel“, und der Editor kommt nie mehr dran (er verhungert), und sie legen den Scheduler mit einer Endlosschleife in `pick_next` lahm. Danach reparieren sie das Verhungern mit einer eigenen Regel (z. B. Altern). Zum Schluss wählen sie für drei Einsatzfälle je eine Strategie, und die Lehrkraft nennt die Grenzen des Modells.
*Danach können die Schüler* Verhungern herbeiführen, erklären und beheben und die Wahl einer Strategie für einen Einsatzfall mit Kennzahlen begründen.

Die Vergleichsgruppe hat dieselben Ziele und Aufträge, arbeitet aber ohne die Software (Spielplan mit Prozesskarten, Abläufe auf Papier, `scheduling.py` in Thonny).

## Aufbau

```mermaid
flowchart LR
    B["Browser"] -- "noVNC / WebSocket" --> S
    subgraph S["Station (Docker-Container)"]
        G["Oberfläche (tkinter)<br/>Aufgaben, Steuerung,<br/>Taskmanager, Werkstatt"]
        D["Dispatcher<br/>+ Strategie"]
        P["Programme<br/>(echte Prozesse)"]
        F["status.json"]
        G -- "startet Lauf" --> D
        D -- "SIGSTOP / SIGCONT" --> P
        D -- "schreibt" --> F
        F -- "liest" --> G
    end
```

| Ordner | Inhalt |
|---|---|
| `schedlab/` | Dispatcher, Strategien, Oberfläche (`gui/`) |
| `station/` | Dockerfile und Desktop (IceWM) der Station |
| `workloads/` | feste Workloads als JSON |
| `vorlagen/` | Vorlage `meinscheduler.py` für die Werkstatt |
| `material/.md/` | die beiden Arbeitsblätter, die das Fenster „Aufgaben“ anzeigt |

## Die Fenster

**Desktop:** links die vier Werkzeuge, rechts Programme zum Selbststarten.

![Desktop](bilder/desktop.png)

**Aufgaben:** die Arbeitsblätter mit den Aufträgen, direkt auf der Station.

![Aufgaben](bilder/aufgaben.png)

**Steuerung:** Strategie und Workload wählen, Programme laden.

![Steuerung](bilder/steuerung.png)

**Taskmanager** während eines Laufs (Round Robin, Konvoi): Zustandsgraph, Warteschlange und die Programmfenster.

![Taskmanager](bilder/taskmanager-lauf.png)

**Werkstatt:** eigene Strategie schreiben, prüfen und anwenden.

![Werkstatt](bilder/werkstatt.png)

## Starten

```bash
bash kurs.sh bauen       # Image bauen
bash kurs.sh start       # eine Station, dann im Browser http://localhost:7001
```

Ohne Docker unter Linux zum Ausprobieren: `python3 -m schedlab rr konvoi` (Trockenlauf: `python3 -m schedlab.trockenlauf rr konvoi`).

## Hinweis

Die Shell-Skripte (`kurs.sh`, `station/einstieg.sh`, `station/grenzen.sh`) wurden mit KI erstellt (Claude Opus 5.5).
