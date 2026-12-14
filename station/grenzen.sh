# Image-Name + Limits, wird von kurs.sh und tests/pruefe_station.sh gesourct
# shellcheck shell=bash disable=SC2034

IMAGE=schedlab:entwurf

# Limits pro Station (Papers R10, F13), cgroup v2. --cpuset-cpus kommt beim Start dazu,
# 1 Kern pro Station -> echte Konkurrenz um die CPU
GRENZEN=(
  --pids-limit=160                   # gegen Fork-Bomben
  --memory=1g --memory-swap=1g       # 1 GB, kein Swap
  --read-only --tmpfs /tmp
  --cap-drop=ALL
  --security-opt=no-new-privileges
  --init                             # raeumt Zombies ab
)
