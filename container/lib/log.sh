# shellcheck shell=bash
# Logging helpers for PZP scripts. Source this file, do not execute it.
#
# Every line goes to stderr, so functions can still return data on stdout:
#   [pzp] 2026-11-29T20:51:10+01:00 INFO message
# LOG_LEVEL (debug, info, warn or error; default info) hides lower levels.

# Print one log line: _pzp_log LEVEL message...
_pzp_log() {
  local level="$1"
  shift
  case "${LOG_LEVEL:-info}:$level" in
    info:DEBUG | warn:DEBUG | warn:INFO | error:DEBUG | error:INFO | error:WARN)
      return 0
      ;;
  esac
  local now
  printf -v now '%(%Y-%m-%dT%H:%M:%S%z)T' -1
  # %z gives +0100: insert the colon required by RFC 3339 (+01:00).
  now="${now:0:-2}:${now: -2}"
  # A failed write must never abort the caller, e.g. the shutdown sequence.
  printf '[pzp] %s %s %s\n' "$now" "$level" "$*" >&2 || true
}

log_debug() { _pzp_log DEBUG "$@"; }
log_info() { _pzp_log INFO "$@"; }
log_warn() { _pzp_log WARN "$@"; }
log_error() { _pzp_log ERROR "$@"; }

# Log an error, then exit 1 after FATAL_DELAY seconds (default 60). A restart
# policy would otherwise restart at once, in a loop that buries the message.
# Idea from romainlts.
fatal() {
  log_error "$@"
  local delay="${FATAL_DELAY:-60}"
  if [[ ! "$delay" =~ ^[0-9]{1,4}$ ]]; then
    delay=60
  fi
  log_error "exiting in ${delay}s"
  # In the background, so a SIGTERM trap runs at once, not after the sleep.
  sleep "$delay" &
  wait "$!" || true
  exit 1
}
