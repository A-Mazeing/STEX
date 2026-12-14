---
zweck: Arbeitsblatt 1 der Gruppe mit Lernanwendung (Doppelstunde 1): Auftrag 1 bis 3; Auftrag 3 wird in Doppelstunde 2 fertig. Diese Datei zeigt das Fenster „Aufgaben“ der Lernanwendung (Blatt 1); gedruckt wird Arbeitsblatt 1.tex mit demselben Wortlaut
aufbau: Jeder Auftrag nennt Ziele und einen Leitauftrag, danach das nötige Wissen zum Werkzeug. Die Ergebnisse kommen ins Lückenprotokoll (Protokoll 1), die Schritte stehen als gestufte Hilfe auf den Hilfekarten (Hinweiskarten.md)
status: Entwurf; noch mit keiner Lerngruppe erprobt. Die Aufgaben sind mit Operatoren formuliert (Operatorenliste der EPA Berufliche Informatik, KMK 2007, Abschnitt 2.2.4)
---

# Wer darf rechnen?

Station: ____   Gruppe (keine Namen): ____

Eure Station ist ein kleiner Rechner mit **einem** Prozessorkern. Ein Doppelklick auf ein Symbol auf dem Desktop öffnet das passende Fenster:

- **Aufgaben**: dieses Blatt zum Mitlesen
- **Steuerung**: Hier wählt ihr eine Strategie und einen Workload und startet die Programme mit **Programme laden**.
- **Taskmanager**: Hier seht ihr, in welchem Zustand jeder Prozess gerade ist.
- **Werkstatt**: Hier programmiert ihr ab Auftrag 3 eine eigene Strategie.
- **Musik**, **Browser**, **Editor** (am rechten Rand): Ein Doppelklick startet das Programm.

Verdeckt ein Fenster ein anderes, holt ihr es über die Leiste am unteren Bildschirmrand nach vorn.

**Leitfrage:** Ein Prozessorkern, viele Programme: Wer darf rechnen?

Ihr arbeitet zu dritt. Jede Person hat eine Rolle, nach jedem Auftrag wechselt ihr.

- **Steuern**: bedient Maus und Tastatur.
- **Protokollieren**: füllt das Protokoll der Gruppe aus. Die Gruppe sagt an, was hineinkommt.
- **Erklären**: liest den Auftrag vor und fragt bei jeder Antwort: „Woran sehen wir das?“

Jeder Auftrag ist gleich aufgebaut: Zuerst stehen die **Ziele**, dann folgt der **Leitauftrag**. Wie ihr ihn löst, entscheidet ihr selbst. Kommt ihr nicht weiter, holt euch vorn eine **Hilfekarte**. Es gibt drei Stufen; beginnt immer mit Stufe 1.

## Auftrag 1: Beobachten

**Ziele.** Danach könnt ihr …

- beschreiben, was ein Prozess ist und was das Betriebssystem über ihn weiß,
- die Zustände eines Prozesses und die Übergänge zwischen ihnen nennen,
- erklären, warum ein Programm manchmal nicht sofort reagiert, obwohl es nicht abgestürzt ist.

**Leitauftrag:** Untersucht in drei Schritten, was passiert, wenn sich mehrere Programme einen Prozessorkern teilen.

- **A · Ein Programm allein.** Startet mit einem Doppelklick am rechten Rand nur **Musik**. Probiert im Fenster beide Knöpfe aus: Klickt mehrmals auf **Klick mich** und drückt einmal **Playlist laden**. Achtet auf den Balken und darauf, wann eure Klicks gezählt werden. Beschreibt, wie das Programm reagiert. Schließt das Fenster danach mit dem X.
- **B · Drei Programme gleichzeitig.** Öffnet die **Steuerung**. Wählt die Strategie **Round Robin** und den Workload **Schreibtisch** und drückt **Programme laden**. Jetzt laufen Musik, Browser und Editor gleichzeitig. Den Taskmanager lasst ihr noch geschlossen. Klickt in allen drei Fenstern auf **Klick mich** und drückt auch den zweiten Knopf (Playlist laden, Seite laden, Datei speichern). Vergleicht mit Schritt A: Was ist jetzt anders?
- **C · Hinter die Fenster schauen.** Wartet, bis alle drei Programme fertig sind, oder drückt in der Steuerung **Abbruch**. Öffnet dann den **Taskmanager** und drückt in der Steuerung noch einmal **Programme laden**. Im Reiter „Zustände“ seht ihr oben den **Zustandsgraphen**: Er zeigt, in welchem Zustand jeder Prozess gerade ist. Darunter steht der **Prozesskontext**: eine Tabelle mit allem, was das Betriebssystem über jeden Prozess weiß. Erklärt damit, was ihr in Schritt B beobachtet habt. Verfolgt dazu einen Prozess vom Start bis zum Ende.

**Protokoll:** Wer protokolliert, ergänzt im Protokoll Teil 1 (Prozesse und Zustände).

**Kommt ihr nicht weiter?** Holt euch vorn die Hilfekarte „Auftrag 1 · Stufe 1“. Reicht sie nicht, holt die nächste Stufe.

## Auftrag 2: Strategien erforschen

Wechselt die Rollen.

**Ziele.** Danach könnt ihr …

- erklären, was Scheduling ist und welche Aufgabe der Scheduler hat,
- die Regeln von FCFS, Round Robin und Priorität beschreiben: wen sie wählen, woran sie sich orientieren und wie lange der Gewählte rechnet,
- zu jeder Strategie einen Workload nennen, bei dem sie ein Problem hat, und das Problem begründen.

**Leitauftrag:** In Auftrag 1 habt ihr gesehen: Immer nur ein Prozess rechnet, die anderen warten in „bereit“. Wer als Nächstes rechnen darf, legt die gewählte **Strategie** fest. Erforscht die Strategien **FCFS**, **Round Robin** und **Priorität**. Ermittelt zu jeder:

1. **Wen** wählt sie als Nächstes, und an welcher Angabe im Prozesskontext orientiert sie sich?
2. **Wie lange** rechnet der Gewählte, bevor neu entschieden wird?
3. Bei welchem Workload hat sie ein **Problem**: Wer muss lange warten, und warum?

Welche Strategie ihr mit welchem Workload ausprobiert, entscheidet ihr selbst. Geht dabei vor wie Forschende:

- **Vermuten:** Stellt eine Vermutung auf, nach welcher Regel die Strategie wählt.
- **Vorhersagen:** Sagt im Einzelschritt vor jeder Entscheidung vorher, wer als Nächstes rechnet.
- **Überprüfen:** Drückt erst dann **Schritt** und vergleicht mit eurer Vorhersage.
- **Verbessern:** Lagt ihr falsch, ändert eure Vermutung und prüft sie erneut.

**Euer Werkzeug:**

- **Workload**: eine feste Auswahl von Prozessen. Wählt ihr in der Steuerung einen Workload, zeigt sie darunter seine Prozesse: wann jeder ankommt (Ankunft), wie viele Zeitscheiben er zum Rechnen braucht (Bedienzeit) und wie wichtig er ist (Priorität, größere Zahl = wichtiger).
- **Einzelschritt**: Setzt in der Steuerung den Haken **Einzelschritt**, bevor ihr **Programme laden** drückt. Dann hält die Station vor jeder Entscheidung an. Mit dem Knopf **Schritt** im Taskmanager gebt ihr die nächste Entscheidung frei.
- **Prozesskontext**: die Tabelle unter dem Zustandsgraphen. Hier lest ihr ab, an welchem Platz der Warteschlange jeder Prozess steht und welche Angaben das Betriebssystem über ihn hat.
- **Ablauftabelle**: Nach einem Lauf zeigt der Taskmanager im Reiter „Auswertung“ für jede Zeitscheibe eine Zeile: wer gerechnet hat und wer in „bereit“ stand.

**Protokoll:** Wer protokolliert, ergänzt im Protokoll Teil 2 (Scheduling und Strategien): die Begriffe und zu jeder Strategie einen Steckbrief.

**Kommt ihr nicht weiter?** Holt euch vorn die Hilfekarte „Auftrag 2 · Stufe 1“. Reicht sie nicht, holt die nächste Stufe.

**Für Schnelle:** Nehmt Priorität mit dem Workload **Gestaffelt**. Bestimmt, bevor ihr die Programme ladet, in welcher Reihenfolge die drei Prozesse fertig werden. Überprüft eure Vorhersage dann im Einzelschritt.

## Auftrag 3: Programmieren

Wechselt die Rollen.

**Ziele.** Danach könnt ihr …

- erklären, wie der Dispatcher und die Methode `pick_next` zusammenarbeiten,
- eine Strategie als Klasse implementieren, die von der Basisklasse `Scheduler` erbt,
- überprüfen, ob eure Strategie so entscheidet, wie ihr es beabsichtigt.

**Die Idee:** Bisher habt ihr Strategien erforscht, jetzt programmiert ihr selbst eine.

- In Python ist eine Strategie eine Klasse. Sie erbt von der Basisklasse `Scheduler`.
- Vor jeder Entscheidung ruft der **Dispatcher** die Methode `pick_next(bereit, t)` dieser Klasse auf. `bereit` ist die Liste der Prozesse in „bereit“; vorn steht, wer am längsten wartet. `t` ist die aktuelle Zeitscheibe.
- `pick_next` gibt den Prozess aus der Liste zurück, der als Nächstes rechnen soll.

**Leitauftrag:** Öffnet mit einem Doppelklick auf dem Desktop die **Werkstatt**. Dort steht eine Vorlage: die Klasse `MeinScheduler`. Lest sie gemeinsam und klärt, was jede Zeile tut. Implementiert dann `pick_next` so, dass eure Strategie genauso entscheidet wie die eingebaute Strategie **Priorität**. Weist nach, dass sie das tut: Ladet denselben Workload einmal mit **Priorität** und einmal mit **Meine Strategie** und vergleicht die beiden Ablauftabellen. Wählt dafür einen Workload, bei dem die Vorlage anders entscheiden würde als Priorität; sonst beweist der Vergleich nichts.

**Was ein Prozess mitbringt:** Jeder Prozess `p` in `bereit` hat diese Attribute. Ihr könnt sie lesen, aber nicht ändern. Alle Zeiten zählen in Zeitscheiben.

| Attribut | Bedeutung |
|---|---|
| `p.name` | sein Name |
| `p.prioritaet` | wie wichtig er ist (größere Zahl = wichtiger) |
| `p.ankunft` | Zeitscheibe, in der er angekommen ist |
| `p.bedienzeit` | so viele Zeitscheiben braucht er insgesamt |
| `p.restzeit` | so viele Zeitscheiben fehlen ihm noch (im Prozesskontext: „Rest“) |
| `p.wartezeit` | so viele Zeitscheiben stand er schon in „bereit“ |

**So bedient ihr die Werkstatt:**

- Was ihr tippt, wird sofort gespeichert. Euer Quelltext ist auch in der nächsten Stunde noch da.
- **Prüfen** testet eure Strategie an allen Workloads, ohne Programme zu starten. Findet es einen Fehler, nennt es die Zeile.
- **Speichern und anwenden** wählt in der Steuerung **Meine Strategie** aus. Gestartet wird erst mit **Programme laden**.
- **Zurücksetzen** ersetzt euren Quelltext durch die Vorlage.

Wer tippt, schreibt nur, was die beiden anderen ansagen. Schreibt keine Namen von Personen in den Quelltext. Ihr fangt heute an und macht in der nächsten Stunde weiter.

**Protokoll:** Wer protokolliert, ergänzt im Protokoll Teil 3 (eigene Strategie): Regel, Quelltext und Nachweis.

**Kommt ihr nicht weiter?** Holt euch vorn die Hilfekarte „Auftrag 3 · Stufe 1“. Reicht sie nicht, holt die nächste Stufe.

**Für Schnelle:** Sichert euren Quelltext für Priorität im Protokoll. Programmiert dann „kürzeste **Restzeit** zuerst“ mit `quantum = 1` und lasst es mit **Gestaffelt** laufen. Nennt die Prozesse, die früher fertig werden als bei Round Robin.
