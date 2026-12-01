#!/usr/bin/env bats
# Tests for container/lib/env.sh, fatal() and the entrypoint config checks.

setup() {
  bats_load_library bats-support
  bats_load_library bats-assert
  CONTAINER="$BATS_TEST_DIRNAME/../../container"
  LIB="$CONTAINER/lib"
  # shellcheck source=container/lib/log.sh
  source "$LIB/log.sh"
  # shellcheck source=container/lib/env.sh
  source "$LIB/env.sh"
  # The only required variable; each test then breaks one thing.
  export MAX_MEMORY=4g
}

# Apply the defaults, then validate.
validate() {
  env_defaults
  env_validate
}

# Validate with one NAME=value assignment, local to this call only.
validate_with() {
  local "$1"
  validate
}

@test "defaults are applied and exported" {
  env_defaults
  assert_equal "$SERVER_NAME" servertest
  assert_equal "$GAME_PORT" 16261
  assert_equal "$UPDATE_ON_START" false
  run bash -c 'echo "$RCON_PORT $JVM_GC"'
  assert_output '27015 G1GC'
}

@test "validation reads only variables that have a default" {
  # Empty environment and set -u: a variable checked by env_validate but
  # missing from env_defaults fails as unbound.
  # shellcheck disable=SC2016 # $1 is expanded by the inner bash.
  run env -i PATH="$PATH" MAX_MEMORY=4g bash -c \
    'set -u; source "$1/log.sh"; source "$1/env.sh"; env_defaults; env_validate' \
    _ "$LIB"
  assert_success
  assert_output ''
}

@test "every upper-case variable used in container/ has a default" {
  # Shell and system variables: not PZP settings.
  local -a system=(BASH_SOURCE EPOCHSECONDS HOME PATH TZDIR)
  local -a defaults used missing=()
  local name
  mapfile -t defaults < <(sed -nE 's/^ *_env_default ([A-Z][A-Z0-9_]*) .*/\1/p' "$LIB/env.sh")
  mapfile -t used < <(grep -rhoE '\$\{?[A-Z][A-Z0-9_]*' "$CONTAINER" | tr -d '{$' | sort -u)
  for name in "${used[@]}"; do
    if [[ " ${defaults[*]} ${system[*]} " != *" $name "* ]]; then
      missing+=("$name")
    fi
  done
  assert_equal "${missing[*]}" ''
}

@test "values set by the user are kept, empty ones get the default" {
  export GAME_PORT=17000 JVM_GC=''
  env_defaults
  assert_equal "$GAME_PORT" 17000
  assert_equal "$JVM_GC" G1GC
}

@test "defaults with MAX_MEMORY are valid" {
  run validate
  assert_success
  assert_output ''
}

@test "MAX_MEMORY is required" {
  unset MAX_MEMORY
  run validate
  assert_failure
  assert_output --partial 'MAX_MEMORY is required'
}

@test "bad formats are rejected with the variable name and value" {
  local case
  for case in 'SERVER_NAME=my server' 'ADMIN_USERNAME=a;b' 'MAX_MEMORY=6gb' \
    'MAX_MEMORY=0g' 'BIND_IP=256.1.1.1' 'BIND_IP=10.0.0' 'STEAM_BRANCH=a b' \
    'USE_STEAM=yes' 'STEAM_VAC=TRUE' 'JVM_GC=Shenandoah' 'LOG_LEVEL=WARN'; do
    run validate_with "$case"
    assert_failure
    assert_output --partial "${case%%=*} must be"
    assert_output --partial "got '${case#*=}'"
  done
}

@test "ports must be integers from 1024 to 65535, without leading zero" {
  local port
  for port in 80 65536 016261 16261.0 -1 ''; do
    GAME_PORT="$port" UDP_PORT=16262 run validate
    if [[ -z "$port" ]]; then
      assert_success # empty means default
    else
      assert_failure
      assert_output --partial "GAME_PORT must be an integer from 1024 to 65535, got '$port'"
    fi
  done
}

@test "GAME_PORT and UDP_PORT must differ" {
  GAME_PORT=16262 run validate
  assert_failure
  assert_output --partial 'GAME_PORT and UDP_PORT must differ'
}

@test "valid optional values pass" {
  BIND_IP=192.168.1.10 STEAM_BRANCH=legacy41 MIN_MEMORY=2048m \
    JVM_GC=ZGC LOG_LEVEL=debug run validate
  assert_success
}

@test "ADMIN_PASSWORD accepts any printable character" {
  ADMIN_PASSWORD='=p@ss w0rd;$"é' run validate
  assert_success
}

@test "ADMIN_PASSWORD with control characters is rejected, value not shown" {
  ADMIN_PASSWORD=$'zq9a\nzq9b' run validate
  assert_failure
  assert_output --partial 'ADMIN_PASSWORD must not contain control characters'
  refute_output --partial zq9
}

@test "MIN_MEMORY must not exceed MAX_MEMORY, units compared" {
  MIN_MEMORY=4097m run validate
  assert_failure
  assert_output --partial 'MIN_MEMORY (4097m) must not exceed MAX_MEMORY (4g)'
  MIN_MEMORY=4096m run validate
  assert_success
}

@test "unknown TZ is rejected instead of silently becoming UTC" {
  # The dev image has no tzdata: use a fake zone directory.
  mkdir -p "$BATS_TEST_TMPDIR/zoneinfo/Europe"
  touch "$BATS_TEST_TMPDIR/zoneinfo/Europe/Paris"
  export TZDIR="$BATS_TEST_TMPDIR/zoneinfo"
  TZ=Europe/Paris run validate
  assert_success
  TZ=Europe/Pariss run validate
  assert_failure
  assert_output --partial "TZ must be a zone from tzdata such as Europe/Paris, got 'Europe/Pariss'"
}

@test "all errors are reported at once" {
  SERVER_NAME='a b' USE_STEAM=yes run validate
  assert_failure
  assert_output --partial 'SERVER_NAME must be'
  assert_output --partial 'USE_STEAM must be'
}

@test "fatal logs the error and exits 1 after FATAL_DELAY" {
  FATAL_DELAY=0 run fatal boom
  assert_equal "$status" 1
  assert_line --partial 'ERROR boom'
  assert_line --partial 'ERROR exiting in 0s'
}

@test "fatal falls back to 60 s on an invalid FATAL_DELAY" {
  # A function shadows the sleep command: no real 60 s wait.
  sleep() { echo "slept $1"; }
  FATAL_DELAY=abc run fatal boom
  assert_equal "$status" 1
  assert_line --partial 'ERROR exiting in 60s'
  assert_line 'slept 60'
}

@test "entrypoint refuses an invalid configuration" {
  FATAL_DELAY=0 MAX_MEMORY='' run "$BATS_TEST_DIRNAME/../../container/entrypoint.sh"
  assert_failure
  assert_output --partial 'MAX_MEMORY is required'
  assert_output --partial 'invalid configuration'
}
