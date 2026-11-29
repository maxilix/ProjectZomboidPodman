#!/usr/bin/env bash
# PZP container entrypoint, started by tini.
# Milestone M1 in progress: only the configuration checks are wired so far.
set -Eeuo pipefail

lib="${BASH_SOURCE[0]%/*}/lib"
# shellcheck source=container/lib/log.sh
source "$lib/log.sh"
# shellcheck source=container/lib/env.sh
source "$lib/env.sh"

env_defaults
if ! env_validate; then
  fatal 'invalid configuration, see the errors above'
fi
log_info "configuration valid for server '$SERVER_NAME'"

log_error 'server lifecycle not implemented yet (milestone M1)'
exit 1
