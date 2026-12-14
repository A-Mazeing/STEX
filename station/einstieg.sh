#!/bin/sh
# Entrypoint der Station (User "schueler"). Mit Argumenten wird nur der Befehl ausgefuehrt.
#
# Browser -> websockify (6080) -> Xvnc (5900, nur localhost). Kein Login,
# wer die Adresse kennt sieht den Desktop.
[ $# -gt 0 ] && exec "$@"

export DISPLAY=:1
mkdir -p /tmp/.X11-unix
chmod 1777 /tmp/.X11-unix

# 1280x720, darauf ist das Layout in aufbau.py ausgelegt
Xvnc :1 -geometry 1280x720 -depth 24 -rfbport 5900 -localhost -SecurityTypes None \
     -AlwaysShared -desktop "schedlab Station ${SCHEDLAB_STATION:-}" > /tmp/xvnc.log 2>&1 &

# max. 10 s auf den X-Server warten
i=0
while [ ! -S /tmp/.X11-unix/X1 ] && [ $i -lt 100 ]; do sleep 0.1; i=$((i + 1)); done
if [ ! -S /tmp/.X11-unix/X1 ]; then
    echo "Xvnc ist nicht gestartet:" >&2
    cat /tmp/xvnc.log >&2
    exit 1
fi

# IceWM, bei Absturz neu starten
( while true; do icewm > /tmp/icewm.log 2>&1; sleep 1; done ) &
# ohne icewmbg bleibt der Hintergrund schwarz (beendet sich danach selbst)
( icewmbg > /tmp/icewmbg.log 2>&1 & )

# nur der Desktop, alles andere oeffnen die SuS selbst
( while true; do python3 -m schedlab.gui.schreibtisch > /tmp/schreibtisch.log 2>&1; sleep 1; done ) &

# Ausgabe bleibt auf der Konsole -> docker logs zeigt Verbindungen
exec python3 -m websockify --web /usr/share/novnc 6080 localhost:5900
