"""Kennzahlen + Ablauftabelle (alles in Zeitscheiben).

Antwortzeit = erste CPU - Ankunft, Umlaufzeit = Ende - Ankunft,
Wartezeit = Scheiben in "bereit" (blockiert zaehlt nicht).
"""
from .modell import zeit_text


def kennzahlen(prozesse):
    # {"Riese": {"antwort": 0, "umlauf": 6, "warten": 0, "cpu_ms": 600.0}, ..., "mittel": {...}}
    werte = {}
    for p in prozesse:
        werte[p.name] = {
            "antwort": p.erste_cpu - p.ankunft,
            "umlauf": p.ende - p.ankunft,
            "warten": p.wartezeit,
            "cpu_ms": round(p.cpu_ms, 1),
        }

    mittel = {}
    for key in ("antwort", "umlauf", "warten"):
        total = sum(werte[p.name][key] for p in prozesse)
        mittel[key] = round(total / max(1, len(prozesse)), 2)
    werte["mittel"] = mittel
    return werte


def tabelle(prozesse):
    werte = kennzahlen(prozesse)
    kopf = (f"  {'Prozess':<12}{'Ankunft':>8}{'Bedienzeit':>12}{'gemessen':>10}"
            f"{'Antwort':>9}{'Umlauf':>8}{'Warten':>8}")
    strich = "  " + "-" * (len(kopf) - 2)

    zeilen = [kopf, strich]
    for p in prozesse:
        w = werte[p.name]
        zeilen.append(f"  {p.name:<12}{p.ankunft:>8}{zeit_text(p.bedienzeit):>12}"
                      f"{w['cpu_ms']:>7.0f} ms"
                      f"{w['antwort']:>9}{w['umlauf']:>8}{w['warten']:>8}")
    m = werte["mittel"]
    zeilen.append(strich)
    zeilen.append(f"  {'Mittelwert':<12}{'':>30}"
                  f"{m['antwort']:>9.2f}{m['umlauf']:>8.2f}{m['warten']:>8.2f}")
    return "\n".join(zeilen)


def ablaufzeilen(ablauf, schlangen, blockierte):
    # eine Zeile (t, rechnend, bereit, blockiert) pro Zeitscheibe
    zeilen = []
    for t, name in enumerate(ablauf):
        zeilen.append((t, name or "(CPU frei)", ", ".join(schlangen[t]) or "–",
                       ", ".join(blockierte[t]) or "–"))
    return zeilen


def ablauftabelle(ablauf, schlangen, blockierte):
    zeilen = ablaufzeilen(ablauf, schlangen, blockierte)
    titel = "Bereit-Warteschlange (vorn zuerst)"
    breite = max([len(titel)] + [len(zeile[2]) for zeile in zeilen]) + 2
    kopf = f"  {'t':>3}  {'rechnend':<12}{titel:<{breite}}blockiert"
    text = [kopf, "  " + "-" * (len(kopf) - 2)]
    for t, rechnend, bereit, blockiert in zeilen:
        text.append(f"  {t:>3}  {rechnend:<12}{bereit:<{breite}}{blockiert}")
    return "\n".join(text)
