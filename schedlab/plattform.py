"""Echte Linux-Prozesse: starten, SIGSTOP/SIGCONT, CPU-Zeit aus /proc/<pid>/schedstat."""
import ctypes
import os
import signal
import subprocess
import time

PR_SET_PDEATHSIG = 1


def starte(cmd, timeout_s):
    # startet und wartet, bis das Programm an der Startlinie steht (angehalten)
    pid = starte_im_hintergrund(cmd)
    deadline = time.time() + timeout_s
    while not ist_angehalten(pid):
        if not lebt(pid) or time.time() > deadline:
            raise RuntimeError("Das Programm hat die Startlinie nicht erreicht.")
        time.sleep(0.002)
    return pid


def starte_im_hintergrund(cmd):
    prctl = ctypes.CDLL("libc.so.6").prctl

    def die_with_parent():
        # laeuft im Kindprozess: stirbt der Dispatcher, kommt SIGKILL -> keine Waisen
        prctl(PR_SET_PDEATHSIG, signal.SIGKILL)

    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            preexec_fn=die_with_parent)
    return proc.pid


def zustand_laut_kern(pid):
    # Zustandsbuchstabe aus /proc/<pid>/stat, None wenn weg
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            inhalt = f.read().decode("utf-8", "replace")
    except OSError:
        return None
    # "PID (Name) Zustand ..." - Name kann Leerzeichen haben, also ab letzter Klammer
    rest = inhalt[inhalt.rfind(")") + 2:]
    return rest.split()[0]


def ist_angehalten(pid):
    return zustand_laut_kern(pid) in ("T", "t")


def lebt(pid):
    # Z = Zombie, also schon beendet
    return zustand_laut_kern(pid) not in (None, "Z", "X")


def anhalten(pid):
    os.kill(pid, signal.SIGSTOP)


def fortsetzen(pid):
    os.kill(pid, signal.SIGCONT)


def beenden(pid):
    os.kill(pid, signal.SIGKILL)


def cpu_zeit_ms(pid):
    try:
        with open(f"/proc/{pid}/schedstat", "rb") as f:
            ns = int(f.read().split()[0])
    except (OSError, IndexError, ValueError):
        return 0.0
    return ns / 1e6


def abholen(pid):
    # (beendet?, CPU-Zeit in ms oder None)
    try:
        fertig_pid, _, usage = os.wait4(pid, os.WNOHANG)
    except ChildProcessError:
        return True, None
    if fertig_pid != pid:
        return False, None
    return True, (usage.ru_utime + usage.ru_stime) * 1000.0


def aufraeumen(pid):
    # auch wenn er gerade angehalten ist
    try:
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)
    except (ProcessLookupError, ChildProcessError):
        pass
