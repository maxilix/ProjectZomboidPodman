# shellcheck shell=bash
# Defaults and validation of the PZP environment variables (CLAUDE.md §4.4).
# Source after log.sh. Mod lists, JVM_EXTRA_ARGS and PZ_INI_* are checked
# by the config step (M2).

# Export NAME=VALUE unless NAME is already set and non-empty.
_env_default() {
  if [[ -z "${!1:-}" ]]; then
    export "$1=$2"
  fi
}

# Give every variable its default, so later code can use them under set -u.
# Empty means "not set": BIND_IP, STEAM_BRANCH, MIN_MEMORY, TZ.
env_defaults() {
  # --- Server identity
  # World and config name: /data/Server/<name>.ini, <name>_SandboxVars.lua,
  # and the world save. Changing it starts a new world.
  _env_default SERVER_NAME servertest
  # Admin account created with the world (-adminusername). Game default.
  _env_default ADMIN_USERNAME admin

  # --- Passwords (CLAUDE.md §4.3.2). PZP never stores nor logs any. Give
  # them as Podman secrets, e.g.
  # Secret=pzp-admin,type=env,target=ADMIN_PASSWORD: Podman then sets the
  # variable, and podman inspect masks it. A plain value works too, but it
  # ends up in clear in config files, podman inspect and shell history.
  # The players' and RCON passwords have no variable of their own: they live
  # in the .ini, and PZ_INI_Password or PZ_INI_RCONPassword overwrite them at
  # every start (config step, M2). An empty RCON password is generated.
  #
  # Password of the admin account. Required to create the world, ignored
  # once the world exists: change it in game. The game takes it only as a
  # command-line option (-adminpassword), and a command line is readable by
  # every process of the host user (ps, podman top, /proc/<pid>/cmdline).
  # The game also applies the option at every start (F17), which would undo
  # a password changed in game. So it is passed only when the world is
  # created: in ps for about a minute, never while players are on the
  # server (idea from ARCHA1E).
  # UNVERIFIED (M1b): an existing world starts without -adminpassword and
  # without asking for one on stdin (F17 only covers a new world).
  _env_default ADMIN_PASSWORD ''

  # --- Network. Publish the same port inside and outside: the server
  # announces its own port to clients (F20).
  # UDP port for Steam clients (DefaultPort in the .ini).
  _env_default GAME_PORT 16261
  # UDP port for direct (RakNet) connections (UDPPort in the .ini).
  _env_default UDP_PORT 16262
  # TCP port of the RCON console, used by health checks and backups.
  # Stays inside the container: never published on the host.
  _env_default RCON_PORT 27015
  # Address the server binds to (-ip). Empty: no -ip option (F25).
  _env_default BIND_IP ''

  # --- Game installation (SteamCMD)
  # Steam branch to install, e.g. legacy41. Empty: public, i.e. B42 (F1).
  _env_default STEAM_BRANCH ''
  # Update the game at each start. Off: updates only when asked, never a
  # surprise version change on restart (defect 5).
  _env_default UPDATE_ON_START false
  # Verify every game file on update. Slow, and rewrites
  # ProjectZomboid64.json (F14); for repairing a broken install.
  _env_default STEAMCMD_VALIDATE false

  # --- Steam mode
  # true: Steam server. false: -nosteam, players join without Steam.
  _env_default USE_STEAM true
  # Valve Anti-Cheat on Steam clients (-steamvac).
  _env_default STEAM_VAC true
  # Download Workshop mods with SteamCMD before start: faster than the
  # server's own downloader (F11).
  _env_default MODS_PREDOWNLOAD true

  # --- JVM. These settings are re-applied to ProjectZomboid64.json at each
  # start, since a validate overwrites the file (F14).
  # Maximum heap (-Xmx), e.g. 6g. Required: no good value fits every host.
  _env_default MAX_MEMORY ''
  # Initial heap (-Xms). Empty: the JVM grows the heap on demand (F13).
  _env_default MIN_MEMORY ''
  # Garbage collector: G1GC (heap grows on demand) or ZGC (game default,
  # reserves the whole heap when -Xms equals -Xmx, F13).
  _env_default JVM_GC G1GC
  # Extra JVM options, appended as is. Checked by the config step (M2).
  _env_default JVM_EXTRA_ARGS ''

  # --- Mods, checked by the config step (M2, M5)
  # Workshop item IDs to download, e.g. 2392709985;2487022075.
  _env_default WORKSHOP_ITEMS ''
  # Mod IDs to load (Mods= in the .ini); the missing \ prefix is added (F9).
  _env_default MODS ''
  # Map folders to load (Map= in the .ini). Empty: keep the .ini value.
  _env_default MAPS ''

  # --- Shutdown and startup timeouts, in seconds
  # Wait for the server to exit after "quit", then SIGTERM, then SIGKILL.
  # Quadlet StopTimeout must be at least this value + 30 (§4.6).
  _env_default SHUTDOWN_TIMEOUT 120
  # Warn connected players this long before stopping. 0: no warning.
  _env_default SHUTDOWN_WARN_SECONDS 0
  # Maximum time for the first start, which generates the world and the
  # config files (about 76 s on a small world, F18).
  _env_default FIRST_RUN_TIMEOUT 900
  # Pause before exiting on a fatal error, so restart loops stay slow and
  # the error stays visible at the end of the log.
  _env_default FATAL_DELAY 60

  # --- Logs
  # Minimum level of [pzp] lines: debug, info, warn or error. The game's
  # own output is never filtered.
  _env_default LOG_LEVEL info
  # Time zone for all timestamps, e.g. Europe/Paris. Empty: UTC.
  _env_default TZ ''
}

# The check helpers below read ${!1} without fallback: under set -u, a
# variable checked but missing from env_defaults fails loudly as unbound.

_env_error() {
  _env_errors+=("$1")
}

# _env_regex NAME REGEX DESCRIPTION
_env_regex() {
  local value="${!1}"
  if [[ ! "$value" =~ $2 ]]; then
    _env_error "$1 must be $3, got '$value'"
  fi
}

# _env_int NAME MIN MAX. No leading zero, at most 9 digits: no octal
# surprise, no overflow, and equal numbers are equal strings.
_env_int() {
  local value="${!1}"
  if [[ ! "$value" =~ ^(0|[1-9][0-9]{0,8})$ ]] || ((value < $2 || value > $3)); then
    _env_error "$1 must be an integer from $2 to $3, got '$value'"
  fi
}

# _env_enum NAME ALLOWED...
_env_enum() {
  local name="$1" value="${!1}" allowed
  shift
  for allowed in "$@"; do
    if [[ "$value" == "$allowed" ]]; then
      return 0
    fi
  done
  _env_error "$name must be one of: $*, got '$value'"
}

# Print a JVM size such as 512m or 6g in MiB.
_env_mib() {
  local number="${1:0:-1}"
  case "${1: -1}" in
    g | G) echo "$((number * 1024))" ;;
    *) echo "$number" ;;
  esac
}

# Check every variable and log all errors at once. Returns 1 if any.
env_validate() {
  _env_errors=()
  local name
  local octet='(25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])'
  local memory='^[1-9][0-9]{0,5}[mMgG]$'

  _env_regex SERVER_NAME '^[A-Za-z0-9_-]+$' 'letters, digits, _ or -'
  # UNVERIFIED: the game may accept more characters; stay conservative.
  _env_regex ADMIN_USERNAME '^[A-Za-z0-9_-]+$' 'letters, digits, _ or -'
  # A line break would split the command line. The value is never part of
  # the message.
  if [[ "$ADMIN_PASSWORD" == *[[:cntrl:]]* ]]; then
    _env_error 'ADMIN_PASSWORD must not contain control characters such as a line break'
  fi

  # The pzp user cannot bind ports below 1024 inside the container.
  for name in GAME_PORT UDP_PORT RCON_PORT; do
    _env_int "$name" 1024 65535
  done
  if [[ "$GAME_PORT" == "$UDP_PORT" ]]; then
    _env_error "GAME_PORT and UDP_PORT must differ, both are '$GAME_PORT'"
  fi
  if [[ -n "$BIND_IP" ]]; then
    _env_regex BIND_IP "^$octet\\.$octet\\.$octet\\.$octet\$" 'an IPv4 address'
  fi
  _env_regex STEAM_BRANCH '^[A-Za-z0-9._-]*$' 'a Steam branch name'

  for name in UPDATE_ON_START STEAMCMD_VALIDATE USE_STEAM STEAM_VAC MODS_PREDOWNLOAD; do
    _env_enum "$name" true false
  done

  if [[ -z "$MAX_MEMORY" ]]; then
    _env_error 'MAX_MEMORY is required, e.g. MAX_MEMORY=6g'
  else
    _env_regex MAX_MEMORY "$memory" 'a JVM size such as 4096m or 6g'
  fi
  if [[ -n "$MIN_MEMORY" ]]; then
    _env_regex MIN_MEMORY "$memory" 'a JVM size such as 4096m or 6g'
    if [[ "$MIN_MEMORY" =~ $memory && "$MAX_MEMORY" =~ $memory ]] &&
      (($(_env_mib "$MIN_MEMORY") > $(_env_mib "$MAX_MEMORY"))); then
      _env_error "MIN_MEMORY ($MIN_MEMORY) must not exceed MAX_MEMORY ($MAX_MEMORY)"
    fi
  fi
  _env_enum JVM_GC G1GC ZGC

  _env_int SHUTDOWN_TIMEOUT 10 3600
  _env_int SHUTDOWN_WARN_SECONDS 0 600
  _env_int FIRST_RUN_TIMEOUT 60 7200
  _env_int FATAL_DELAY 0 3600
  _env_enum LOG_LEVEL debug info warn error

  # glibc silently falls back to UTC on an unknown zone (defect 15).
  if [[ -n "$TZ" && ! -f "${TZDIR:-/usr/share/zoneinfo}/$TZ" ]]; then
    _env_error "TZ must be a zone from tzdata such as Europe/Paris, got '$TZ'"
  fi

  if ((${#_env_errors[@]} == 0)); then
    return 0
  fi
  local error
  for error in "${_env_errors[@]}"; do
    log_error "$error"
  done
  return 1
}
