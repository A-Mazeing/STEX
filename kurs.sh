#!/usr/bin/env bash
# kurs.sh - schedlab-Stationen bauen/starten/stoppen
#
#   bash kurs.sh bauen         Image bauen (braucht Internet, nach jeder Code-Aenderung)
#   bash kurs.sh pruefen       Rechner + Abschottung checken (vor der Stunde)
#   bash kurs.sh start         eine Station (Port 7001)
#   bash kurs.sh start 4       4 Stationen + Zugangskarten
#   bash kurs.sh neustart 3    Station 3 neu starten, Zugang + Quelltext bleiben
#   bash kurs.sh stopp         alles beenden, Quelltexte nach ergebnisse/<datum>
#
# Jede Station = ein Container mit eigenem Port und Kern, ohne Internet und ohne
# Sicht auf die anderen (Papers R7, R10). Bei "start" bekommt jede Station den
# Quelltext aus der letzten Sitzung zurueck (Gruppen muessen wieder am selben Platz sitzen).
# Einstellungen (KURS_IP, FEHLERHILFE) in einstellungen.conf.
set -euo pipefail
cd "$(dirname "$0")"

source station/grenzen.sh            # IMAGE und GRENZEN
NETZ=schedlab-kurs
PORT_BASIS=7000                      # Station n -> Port 7000+n
ZUGAENGE=kurs_zugaenge.txt           # "nr url" pro Zeile
KARTEN=kurs_zugaenge.html
DATEN=ergebnisse/aktuell

einstellung() {  # Wert aus einstellungen.conf (Kommentare/CRLF egal)
  { grep -E "^$1=" einstellungen.conf 2>/dev/null || true; } | tail -n 1 | cut -d= -f2- \
    | sed 's/#.*//; s/[[:space:]"]//g'
}
KURS_IP=$(einstellung KURS_IP)
FEHLERHILFE=$(einstellung FEHLERHILFE)

name_von()   { printf 'schedlab-station%02d' "$1"; }
ordner_von() { printf '%s/station%02d' "$DATEN" "$1"; }
ip_adresse() { echo "${KURS_IP:-$(hostname -I 2>/dev/null | awk '{print $1}')}"; }
kerne()      { docker info --format '{{.NCPU}}'; }
stationen()  { docker ps -a --format '{{.Names}}' | grep -E '^schedlab-station[0-9]{2}$' || true; }

kern_von() {  # Kern 0 fuers System, Rest reihum
  local k; k=$(kerne)
  if [ "$k" -gt 1 ]; then echo $(( 1 + ($1 - 1) % (k - 1) )); else echo 0; fi
}

netz() {
  # kein Masquerading (= kein Internet), kein ICC (= Stationen sehen sich nicht)
  docker network inspect "$NETZ" >/dev/null 2>&1 || docker network create \
    -o com.docker.network.bridge.enable_ip_masquerade=false \
    -o com.docker.network.bridge.enable_icc=false "$NETZ" >/dev/null
}

uebernimm_quelltext() {  # Quelltext der letzten Sitzung zurueckholen
  local nr=$1 ordner alt
  ordner=$(ordner_von "$nr")
  alt=$(ls -1d ergebnisse/[0-9]*/"$(printf 'station%02d' "$nr")"/meinscheduler.py 2>/dev/null | sort | tail -n 1) || true
  [ -n "$alt" ] || return 1
  mkdir -p "$ordner" && chmod 0777 "$ordner"
  cp "$alt" "$ordner/meinscheduler.py" && chmod 0666 "$ordner/meinscheduler.py"
}

starte_station() {  # Nummer
  local nr=$1 name ordner
  name=$(name_von "$nr"); ordner=$(ordner_von "$nr")
  mkdir -p "$ordner" && chmod 0777 "$ordner"      # Container-User muss schreiben duerfen
  docker rm -f "$name" >/dev/null 2>&1 || true
  # --restart falls was abstuerzt, Daten liegen ja draussen
  docker run -d --name "$name" --restart=unless-stopped --network "$NETZ" \
    -p "$((PORT_BASIS + nr)):6080" --cpuset-cpus="$(kern_von "$nr")" "${GRENZEN[@]}" \
    -v "$PWD/$ordner:/daten" -e SCHEDLAB_DATEN=/daten \
    -e SCHEDLAB_STATION="$nr" -e SCHEDLAB_FEHLERHILFE="$FEHLERHILFE" \
    "$IMAGE" >/dev/null
}

bereit() {  # max. 30 s auf noVNC warten
  local i
  for i in $(seq 30); do
    docker exec "$1" python3 -c 'import urllib.request
urllib.request.urlopen("http://127.0.0.1:6080/vnc.html", timeout=5)' >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

schreibe_karten() {
  {
    echo '<!doctype html><meta charset="utf-8"><title>schedlab Zugangskarten</title>'
    echo '<style>body{font-family:sans-serif}div{display:inline-block;border:1px dashed #999;'
    echo 'padding:14px 20px;margin:6px;width:300px}b{font-size:1.4em}code{font-size:1.2em}</style>'
    while read -r nr url; do
      echo "<div><b>Station $nr</b><br>Im Browser öffnen:<br><code>$url</code></div>"
    done < "$ZUGAENGE"
  } > "$KARTEN"
}

befehl_bauen() { docker build -t "$IMAGE" -f station/Dockerfile .; }

befehl_start() {
  local anzahl=${1:-1} nr ip k uebernommen=0
  [[ "$anzahl" =~ ^[1-9][0-9]?$ ]] || { echo "Anzahl der Stationen angeben, z. B.: bash kurs.sh start 4"; exit 2; }
  [ ! -e "$ZUGAENGE" ] || { echo "Es laufen noch Stationen. Erst beenden: bash kurs.sh stopp"; exit 1; }
  docker image inspect "$IMAGE" >/dev/null 2>&1 || { echo "Image fehlt, wird gebaut ..."; befehl_bauen; }
  k=$(kerne)
  [ "$anzahl" -lt "$k" ] || echo "Hinweis: $anzahl Stationen auf $k Kernen. Stationen teilen sich Kerne; Laeufe dauern laenger, die Ablaeufe bleiben gleich."
  netz
  ip=$(ip_adresse)
  echo "Starte $anzahl Station(en) ..."
  for nr in $(seq "$anzahl"); do
    if uebernimm_quelltext "$nr"; then uebernommen=$((uebernommen + 1)); fi
    starte_station "$nr"
    echo "$nr http://${ip:-IP-DES-LAPTOPS}:$((PORT_BASIS + nr))" >> "$ZUGAENGE"
  done
  schreibe_karten
  while read -r nr url; do
    if bereit "$(name_von "$nr")"; then echo "  Station $nr   $url"
    else echo "  Station $nr   ANTWORTET NICHT  (docker logs $(name_von "$nr"))"; fi
  done < "$ZUGAENGE"
  echo "Auf diesem Rechner: http://localhost:$((PORT_BASIS + 1)) (Station 1)"
  echo "Zugangskarten zum Drucken: $KARTEN"
  [ "$uebernommen" -eq 0 ] || echo "Werkstatt: $uebernommen Station(en) beginnen mit ihrem Quelltext der letzten Sitzung."
  echo "Beenden: bash kurs.sh stopp"
}

befehl_neustart() {
  local nr=${1:-}
  awk -v n="$nr" '$1 == n {gefunden = 1} END {exit !gefunden}' "$ZUGAENGE" 2>/dev/null \
    || { echo "Station '$nr' laeuft nicht. Aufruf: bash kurs.sh neustart 3"; exit 1; }
  starte_station "$nr"
  if bereit "$(name_von "$nr")"; then echo "Station $nr laeuft wieder (gleicher Zugang, Quelltext erhalten)."
  else echo "Station $nr antwortet nicht (docker logs $(name_von "$nr"))."; exit 1; fi
}

befehl_stopp() {
  local ziel
  stationen | xargs -r docker rm -f >/dev/null
  rm -f "$ZUGAENGE" "$KARTEN"
  if [ -d "$DATEN" ]; then
    ziel="ergebnisse/$(date +%Y%m%d-%H%M%S)"
    while [ -e "$ziel" ]; do sleep 1; ziel="ergebnisse/$(date +%Y%m%d-%H%M%S)"; done
    mv "$DATEN" "$ziel"
    echo "Alle Stationen beendet. Quelltexte der Werkstatt:"
    ls "$ziel"/*/meinscheduler.py 2>/dev/null | sed 's/^/  /' || echo "  (keine Station hat die Werkstatt benutzt)"
  else
    echo "Es lief keine Station."
  fi
}

befehl_pruefen() {
  local probleme=0 k frei_mb ip a b ip_b
  ok()      { echo "  OK       $*"; }
  hinweis() { echo "  HINWEIS  $*"; }
  problem() { echo "  PROBLEM  $*"; probleme=$((probleme + 1)); }

  echo "Rechner:"
  docker info >/dev/null 2>&1 || { problem "Docker laeuft nicht oder ist ohne sudo nicht erreichbar"; exit 1; }
  ok "Docker laeuft"
  if docker image inspect "$IMAGE" >/dev/null 2>&1; then ok "Image $IMAGE vorhanden"
  else problem "Image $IMAGE fehlt -> bash kurs.sh bauen"; exit 1; fi
  if [ "$(docker info --format '{{.CgroupVersion}}')" = 2 ]; then ok "cgroup v2"
  else problem "cgroup v1; die Grenzen der Stationen sind fuer cgroup v2 gebaut"; fi
  k=$(kerne)
  ok "$k Kerne -> bis zu $(( k > 1 ? k - 1 : 1 )) Stationen mit eigenem Kern"
  frei_mb=$(docker run --rm --entrypoint awk "$IMAGE" '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
  ok "$frei_mb MB Arbeitsspeicher frei -> reicht sicher fuer $(( frei_mb / 1024 )) Stationen (je hoechstens 1 GB)"
  ip=$(ip_adresse)
  if [ -n "$ip" ]; then ok "Adresse im Netz: $ip (sonst KURS_IP in einstellungen.conf eintragen)"
  else hinweis "keine Netzadresse gefunden -> KURS_IP in einstellungen.conf eintragen"; fi

  echo
  echo "Abschottung (zwei Probestationen im Kursnetz):"
  netz
  a=schedlab-probe1; b=schedlab-probe2
  docker rm -f $a $b >/dev/null 2>&1 || true
  docker run -d --name $a --network "$NETZ" --cpuset-cpus=0 "${GRENZEN[@]}" "$IMAGE" >/dev/null
  docker run -d --name $b --network "$NETZ" --cpuset-cpus=0 "${GRENZEN[@]}" "$IMAGE" >/dev/null
  if bereit $a && bereit $b; then ok "Stationen starten im Kursnetz"
  else problem "Probestationen antworten nicht"; fi
  ip_b=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' $b)
  verbindet() { docker exec $a python3 -c "import socket; socket.create_connection(('$1', $2), 3)" 2>/dev/null; }
  if verbindet 1.1.1.1 53; then problem "Station erreicht das Internet"
  else ok "kein Zugang zum Internet"; fi
  if verbindet "$ip_b" 6080; then problem "Station erreicht eine andere Station ($ip_b)"
  else ok "Stationen sehen einander nicht"; fi
  docker rm -f $a $b >/dev/null

  echo
  if [ "$probleme" -eq 0 ]; then
    echo "Alles bereit."
    if [ -f tests/pruefe_station.sh ]; then
      echo "Einzelne Station gruendlich pruefen: bash tests/pruefe_station.sh"
    fi
  else echo "$probleme Problem(e) -- bitte vor der Stunde beheben."; exit 1; fi
}

case "${1:-}" in
  bauen)    befehl_bauen ;;
  pruefen)  befehl_pruefen ;;
  start)    [ $# -le 2 ] || { echo "Aufruf: bash kurs.sh start  oder  bash kurs.sh start 4"; exit 2; }
            befehl_start "${2:-}" ;;
  neustart) befehl_neustart "${2:-}" ;;
  stopp)    befehl_stopp ;;
  *) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
