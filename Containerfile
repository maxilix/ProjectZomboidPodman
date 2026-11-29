# PZP server image: SteamCMD and the lifecycle scripts for a Project Zomboid
# dedicated server. The game itself is not in the image: it is installed at
# runtime into the /opt/pz volume.
FROM docker.io/library/debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0

ARG STEAMCMD_SHA256=cebf0046bfd08cf45da6bc094ae47aa39ebf4155e5ede41373b579b8f1071e7c
ARG RCON_VERSION=0.10.3
ARG RCON_SHA256=6962a641ebf9a5957bd0cda1b8acf3e34a23686ae709f6c6a14ac3898521a5cc
ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates lib32gcc-s1 lib32stdc++6 locales procps python3 tini tzdata \
 && rm -rf /var/lib/apt/lists/* \
 && localedef --inputfile=en_US --charmap=UTF-8 en_US.UTF-8

# gorcon/rcon-cli (MIT): RCON client for health checks and backups.
# The upstream checksum list is MD5 only, so we pin our own SHA256.
ADD --checksum=sha256:${RCON_SHA256} \
    https://github.com/gorcon/rcon-cli/releases/download/v${RCON_VERSION}/rcon-${RCON_VERSION}-amd64_linux.tar.gz \
    /tmp/rcon.tar.gz
RUN mkdir /tmp/rcon \
 && tar -xzf /tmp/rcon.tar.gz -C /tmp/rcon --strip-components=1 \
 && install -m 0755 /tmp/rcon/rcon /usr/local/bin/rcon \
 && install -D -m 0644 /tmp/rcon/LICENSE /usr/share/doc/rcon-cli/LICENSE \
 && rm -rf /tmp/rcon /tmp/rcon.tar.gz

# Fixed UID/GID 1000. Directories created here are owned by pzp, so empty
# named volumes mounted on them inherit that ownership.
RUN useradd --uid 1000 --user-group --create-home pzp \
 && install -d -o pzp -g pzp /opt/steamcmd /opt/pz /data

ADD --chown=pzp:pzp --checksum=sha256:${STEAMCMD_SHA256} \
    https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz \
    /tmp/steamcmd.tar.gz

# Numeric form, so tools can check the image runs as non-root without
# resolving the name in its /etc/passwd.
USER 1000:1000
# SteamCMD requests en_US.UTF-8 and falls back to "C" without it.
ENV LANG=en_US.UTF-8

# SteamCMD updates itself on first run: do it at build time, not at every
# container start. The game server looks for the 64-bit Steam client library
# in ~/.steam/sdk64.
RUN tar -xzf /tmp/steamcmd.tar.gz -C /opt/steamcmd \
 && rm /tmp/steamcmd.tar.gz \
 && /opt/steamcmd/steamcmd.sh +quit \
 && mkdir -p /home/pzp/.steam/sdk64 \
 && ln -s /opt/steamcmd/linux64/steamclient.so /home/pzp/.steam/sdk64/steamclient.so

# Lifecycle scripts stay owned by root: the pzp user can run but not modify them.
COPY container/ /opt/pzp/

STOPSIGNAL SIGTERM
# tini reaps zombies and forwards signals to the entrypoint only (no -g): the
# entrypoint runs the JVM in its own process group and stops it itself.
ENTRYPOINT ["/usr/bin/tini", "--", "/opt/pzp/entrypoint.sh"]
