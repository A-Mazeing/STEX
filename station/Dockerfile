# schedlab Entwurf -- Station: Desktop im Browser
# Bauen im Ordner des Prototyps:   bash kurs.sh bauen
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      python3 python3-tk procps \
      tigervnc-standalone-server python3-websockify \
      icewm fonts-dejavu-core fonts-open-sans \
 && cd /tmp && apt-get download novnc \
 && dpkg-deb -x novnc_*.deb /tmp/novnc && mv /tmp/novnc/usr/share/novnc /usr/share/novnc \
 && rm -rf /tmp/novnc* /var/lib/apt/lists/*
# noVNC nur entpacken statt installieren, sonst kommen >100 Abhaengigkeiten (Node.js usw.) mit

# User mit UID 1000 (ersetzt den Standard-User "ubuntu")
RUN userdel --remove ubuntu 2>/dev/null; \
    useradd --uid 1000 --create-home --shell /bin/bash schueler

WORKDIR /lab
COPY station/ /lab/station/
COPY schedlab/ /lab/schedlab/
COPY workloads/ /lab/workloads/
COPY vorlagen/ /lab/vorlagen/
COPY ["material/.md/Arbeitsblatt 1.md", "material/.md/Arbeitsblatt 2.md", "/lab/material/"]
RUN cp /lab/station/novnc-index.html /usr/share/novnc/index.html \
 && chmod 755 /lab/station/einstieg.sh
# Code steckt im Image (kein Volume) -> nach Aenderungen neu bauen.
# Aus material/ nur die Arbeitsblaetter, kein Loesungsblatt; tests/ und entwicklung/ bleiben draussen

# HOME nach /tmp, Rootfs ist read-only
ENV PYTHONPATH=/lab PYTHONDONTWRITEBYTECODE=1 HOME=/tmp LANG=C.UTF-8 \
    ICEWM_PRIVCFG=/lab/station/icewm
# deutsche Zeit ohne tzdata
ENV TZ=CET-1CEST,M3.5.0,M10.5.0/3
USER schueler
EXPOSE 6080
ENTRYPOINT ["/lab/station/einstieg.sh"]
