---
zweck: Arbeitsblatt 2 der Gruppe mit Lernanwendung (Doppelstunde 2): Aufwärmen (Auftrag 3 fertig machen), Auftrag 4 und 5, Einsatzfälle. Diese Datei zeigt das Fenster „Aufgaben“ der Lernanwendung (Blatt 2); gedruckt wird Arbeitsblatt 2.tex mit demselben Wortlaut
aufbau: Jeder Auftrag nennt Ziele und einen Leitauftrag, danach das nötige Wissen zum Werkzeug. Die Ergebnisse kommen ins Lückenprotokoll (Protokoll 2), die Schritte stehen als gestufte Hilfe auf den Hilfekarten (Hinweiskarten.md)
status: Entwurf; noch mit keiner Lerngruppe erprobt. Die Aufgaben sind mit Operatoren formuliert (Operatorenliste der EPA Berufliche Informatik, KMK 2007, Abschnitt 2.2.4)
---

# Welche Regel ist die beste?

Station: ____   Gruppe (keine Namen): ____

Heute vergleicht ihr Strategien, programmiert eigene und bringt das System absichtlich aus dem Tritt. Öffnet eure Station wie in der letzten Stunde. Verteilt die Rollen **Steuern**, **Protokollieren** und **Erklären** neu; nach Auftrag 4 wechselt ihr. Wer protokolliert, füllt heute **Protokoll 2** aus.

## Aufwärmen: Auftrag 3 fertig machen

Ihr bekommt Arbeitsblatt 1 und Protokoll 1 zurück. Euer Quelltext aus der letzten Stunde steht noch in der Werkstatt. Macht Auftrag 3 fertig: Eure Strategie soll genauso entscheiden wie Priorität, und ihr weist das mit einem Vergleich nach. Ergänzt dann Teil 3 in Protokoll 1. Seid ihr schon fertig, löst die Aufgabe „Für Schnelle“ von Auftrag 3.

## Auftrag 4: Vergleichen und verbessern

**Ziele.** Danach könnt ihr …

- die Kennzahlen Antwortzeit, Umlaufzeit und Wartezeit erklären und an einem Lauf ermitteln,
- Strategien an diesen Kennzahlen vergleichen und den Konvoi-Effekt erklären,
- eine eigene Strategie entwickeln, die ein Problem einer anderen behebt.

**Leitfrage:** Welche Regel ist die beste, und woran misst man das?

**Drei Kennzahlen.** Wie gut ein Lauf für einen Prozess war, messt ihr mit drei Kennzahlen. Jede beantwortet eine Frage. Alle Zeiten zählen in Zeitscheiben, also in Zeilen der Ablauftabelle.

- **Antwortzeit**: Wie lange wartet der Prozess nach seiner Ankunft, bis er zum ersten Mal rechnet? So lange reagiert ein Programm nach dem Start überhaupt nicht.
- **Umlaufzeit**: Wie lange dauert es von seiner Ankunft, bis er ganz fertig ist? Die Zeitscheibe, in der er zum letzten Mal rechnet, zählt mit.
- **Wartezeit**: Wie lange stand der Prozess insgesamt in „bereit“? So lange hätte er rechnen können, aber ein anderer war dran.

**Beispiel:** Prozess B kommt in Zeitscheibe 1 an und braucht 2 Zeitscheiben.

| Zeitscheibe | rechnend | bereit |
|---|---|---|
| 0 | A | – |
| 1 | A | B |
| 2 | A | B |
| 3 | B | – |
| 4 | B | – |

Für B gilt: Antwortzeit 2, denn die Zeitscheiben 1 und 2 vergehen, bevor B rechnet. Umlaufzeit 4, denn B ist von Zeitscheibe 1 bis 4 im System. Wartezeit 2, denn B steht in zwei Zeilen in „bereit“.

**Euer Werkzeug:** Nach jedem Lauf zeigt der Reiter „Auswertung“ im Taskmanager die Kennzahlen jedes Prozesses, in der letzten Zeile ihre **Mittelwerte** und darunter die Ablauftabelle. Stellt in der Steuerung **Zeit verlangsamen** auf **5-fach** statt 10-fach, dann sind die Läufe schneller fertig.

**Leitauftrag:** Im Workload **Konvoi** kommen ein langer Prozess (Riese, 6 Zeitscheiben) und zwei kurze Prozesse (KurzA und KurzB, je 2 Zeitscheiben) gleichzeitig an. Der Riese steht in der Warteschlange vorn.

1. Vergleicht **FCFS** und **Round Robin** mit diesem Workload an den Mittelwerten der drei Kennzahlen. Erklärt die Unterschiede.
2. Entwickelt eine eigene Strategie, bei der die beiden Kurzen nicht hinter dem Riesen warten müssen. Implementiert sie in der Werkstatt (eure Strategie aus Auftrag 3 steht im Protokoll und darf überschrieben werden). Weist an den Kennzahlen nach, dass die Kurzen bei eurer Strategie kürzer warten als bei FCFS und bei Round Robin.
3. Bestimmt zuerst auf dem Papier, wie eure Strategie beim Workload **Gestaffelt** entscheidet: Tragt in die Tabelle im Protokoll für jede Zeitscheibe ein, wer rechnet und wer in „bereit“ steht. Überprüft eure Vorhersage danach mit einem Lauf.

**Protokoll:** Wer protokolliert, ergänzt im Protokoll Teil 4 (Kennzahlen): Begriffe, Messwerte, Regel und Vorhersage.

**Kommt ihr nicht weiter?** Holt euch vorn die Hilfekarte „Auftrag 4 · Stufe 1“. Reicht sie nicht, holt die nächste Stufe.

**Für Schnelle (Experiment zum Quantum):** Mit `return bereit[0]` entsteht bei `quantum = 1` Round Robin, bei `quantum = None` FCFS. Probiert dazwischen `quantum = 2` mit Konvoi und tragt die Mittelwerte in die letzte Zeile der Tabelle im Protokoll ein. Wertet die drei Läufe aus: Wie verändert ein längeres Quantum die Antwortzeit? Gibt es bei der Umlaufzeit eine klare Richtung?

## Auftrag 5: Zerbrechen und reparieren

Wechselt die Rollen.

**Ziele.** Danach könnt ihr …

- erklären, was Verhungern ist und wodurch es entsteht,
- beschreiben, was passiert, wenn der Scheduler selbst nicht mehr antwortet,
- eine Strategie entwickeln, die wichtige Prozesse bevorzugt und trotzdem keinen Prozess verhungern lässt.

**Leitauftrag:** Priorität bevorzugt wichtige Prozesse. Das hat einen Preis. Bringt das System absichtlich auf zwei Arten aus dem Tritt und repariert es danach.

- **A · Ein Programm verhungern lassen.** Wählt die Strategie **Priorität** und den Workload **Schreibtisch** und drückt **Programme laden**. Startet mit Doppelklicks am rechten Rand weitere Programme, bis der **Editor** gar nicht mehr drankommt. Ermittelt, welche Programme ihr dafür starten müsst. Erklärt mit der Regel von Priorität, was ihr seht. Brecht den Lauf danach in der Steuerung mit **Abbruch** ab.
- **B · Den Scheduler lahmlegen.** Ändert in der Werkstatt `pick_next` so, dass die Methode nie fertig wird und deshalb nie einen Prozess zurückgibt. Drückt **Speichern und anwenden**, aber nicht **Prüfen**. Ladet dann den Workload **Update**. Beschreibt, was die Programme tun und wie die Station reagiert. Entfernt eure Änderung danach wieder.
- **C · Reparieren.** Im Workload **Update** kommt ein Update mit niedriger Priorität an, während zwei wichtige Programme (Spiel und Video) rechnen. Messt zuerst: Ladet Update einmal mit **Priorität** und einmal mit **Round Robin** und lest im Reiter „Auswertung“ die Kennzahlen des Prozesses „Update“ ab. Entwickelt dann eine Strategie, die zweierlei schafft: Wichtige Prozesse werden weiter bevorzugt, und trotzdem wartet kein Prozess ewig. Implementiert sie und weist an den Kennzahlen von „Update“ nach, dass sie beides schafft. Überprüft sie zum Schluss auch an Schritt A: Kommt der Editor jetzt dran?

**Protokoll:** Wer protokolliert, ergänzt im Protokoll Teil 5 (Fairness): eure Beobachtungen, eure Messwerte, eure Regel und die Begriffe.

**Kommt ihr nicht weiter?** Holt euch vorn die Hilfekarte „Auftrag 5 · Stufe 1“. Reicht sie nicht, holt die nächste Stufe.

**Für Schnelle:** Gewichtet die Wartezeit mit einem Faktor `k`: Wählt den Prozess, bei dem `p.prioritaet + k * p.wartezeit` am größten ist. Probiert mit dem Workload Update verschiedene Werte, zum Beispiel `k = 0.25`, `0.5`, `1` und `2`. Ermittelt, bis zu welchem `k` sich die Strategie wie reine Priorität verhält und ab welchem fast wie Round Robin. Oder: Programmiert eine Strategie mit Gedächtnis. Zählt in einem Attribut von `self` mit, wie oft jeder Prozess schon gerechnet hat, und wählt den, der am seltensten dran war.

## Für das Gespräch am Ende: Welche Strategie wofür?

Entscheidet in der Gruppe für jeden der drei Einsatzfälle, welche Strategie am besten passt, bevor wir gemeinsam darüber sprechen. Begründet jede Wahl mit mindestens einer Kennzahl. Wer protokolliert, trägt eure Entscheidungen in Teil 6 des Protokolls ein.

- **A Rechenzentrum:** Über Nacht laufen 200 Auswertungen. Niemand sitzt davor. Wie lange jede dauert, ist bekannt.
- **B Schul-Laptop:** Jemand schreibt einen Text und klickt, im Hintergrund läuft ein Download.
- **C Smartphone:** Fotos werden gesichert, da kommt ein Anruf.
