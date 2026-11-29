#!/usr/bin/env bats
# Tests for tests/fake-pz/ProjectZomboid64: later lifecycle tests trust it,
# so each scenario it simulates is checked here.

# Needed for run !, which fails the test when the command succeeds.
bats_require_minimum_version 1.5.0

setup() {
  bats_load_library bats-support
  bats_load_library bats-assert
  FAKE="$BATS_TEST_DIRNAME/../fake-pz/ProjectZomboid64"
  DATA="$BATS_TEST_TMPDIR/data"
  OUT="$BATS_TEST_TMPDIR/out"
}

teardown() {
  if [[ -n "${FAKE_PID:-}" ]]; then
    kill -KILL "$FAKE_PID" 2>/dev/null || true
    # Reap it here, so bash does not print a "Killed" job notice.
    wait "$FAKE_PID" 2>/dev/null || true
  fi
}

# Start the fake in the background. Its stdin is a FIFO kept open on
# $FAKE_IN, like the entrypoint will do. 3>&- releases the bats TAP stream,
# otherwise bats waits for the fake to exit.
start_fake() {
  rm -f "$BATS_TEST_TMPDIR/stdin"
  mkfifo "$BATS_TEST_TMPDIR/stdin"
  "$FAKE" -cachedir="$DATA" -servername test "$@" \
    <"$BATS_TEST_TMPDIR/stdin" >"$OUT" 2>&1 3>&- &
  FAKE_PID=$!
  exec {FAKE_IN}<>"$BATS_TEST_TMPDIR/stdin"
}

send() {
  printf '%s\n' "$1" >&"$FAKE_IN"
}

# Wait up to 5 s for a line containing $1 in the fake's output.
wait_for() {
  local _
  for _ in {1..50}; do
    if grep -qF -- "$1" "$OUT"; then
      return 0
    fi
    sleep 0.1
  done
  echo "timeout waiting for: $1" >&2
  cat "$OUT" >&2
  return 1
}

# Wait up to $1 seconds for the fake to exit; its exit code goes to $status.
wait_exit() {
  local _
  for _ in $(seq "$(($1 * 10))"); do
    if ! kill -0 "$FAKE_PID" 2>/dev/null; then
      status=0
      wait "$FAKE_PID" || status=$?
      FAKE_PID=''
      return 0
    fi
    sleep 0.1
  done
  return 1
}

@test "new world without -adminpassword blocks on the password prompt" {
  start_fake
  wait_for 'Enter new administrator password'
  sleep 0.3
  run grep -F 'SERVER STARTED' "$OUT"
  assert_failure
  send secret
  wait_for '*** SERVER STARTED ***'
}

@test "first run creates the .ini without final newline and SandboxVars" {
  start_fake -adminpassword secret
  wait_for 'SERVER STARTED'
  run grep -F 'Enter new administrator password' "$OUT"
  assert_failure
  [[ -f "$DATA/Server/test_SandboxVars.lua" ]]
  # $(...) strips a trailing newline: a non-empty last byte means none.
  [[ -n "$(tail -c 1 "$DATA/Server/test.ini")" ]]
}

@test "existing world does not prompt again" {
  start_fake -adminpassword secret
  wait_for 'SERVER STARTED'
  send quit
  wait_exit 5
  start_fake
  wait_for 'SERVER STARTED'
  run grep -F 'Enter new administrator password' "$OUT"
  assert_failure
}

@test "save prints World saved, quit exits 0" {
  start_fake -adminpassword secret
  wait_for 'SERVER STARTED'
  send save
  wait_for 'World saved'
  send quit
  wait_exit 5
  assert_equal "$status" 0
}

@test "RCON line appears only with an RCON password" {
  mkdir -p "$DATA/Server"
  printf 'RCONPort=27999\nRCONPassword=x' >"$DATA/Server/test.ini"
  start_fake -adminpassword secret
  wait_for 'RCON: listening on port 27999'
}

@test "SIGTERM kills it without saving" {
  start_fake -adminpassword secret
  wait_for 'SERVER STARTED'
  kill -TERM "$FAKE_PID"
  wait_exit 5
  assert_equal "$status" 143
  run grep -F 'World saved' "$OUT"
  assert_failure
}

@test "FAKE_PZ_SIGTERM=ignore survives SIGTERM, not SIGKILL" {
  FAKE_PZ_SIGTERM=ignore start_fake -adminpassword secret
  wait_for 'SERVER STARTED'
  kill -TERM "$FAKE_PID"
  run ! wait_exit 1
  kill -KILL "$FAKE_PID"
  wait_exit 5
  assert_equal "$status" 137
}

@test "FAKE_PZ_QUIT=hang does not exit on quit, but on SIGTERM" {
  FAKE_PZ_QUIT=hang start_fake -adminpassword secret
  wait_for 'SERVER STARTED'
  send quit
  wait_for 'fake-pz: quitting'
  run ! wait_exit 1
  kill -TERM "$FAKE_PID"
  wait_exit 5
  assert_equal "$status" 143
}

@test "FAKE_PZ_CRASH_AFTER exits 1 after start, unrequested" {
  FAKE_PZ_CRASH_AFTER=0 start_fake -adminpassword secret
  wait_exit 5
  assert_equal "$status" 1
  assert_equal "$(grep -c 'SERVER STARTED' "$OUT")" 1
}

@test "unknown knob value is rejected" {
  FAKE_PZ_QUIT=typo run "$FAKE" -cachedir="$DATA"
  assert_equal "$status" 2
  assert_output --partial 'bad FAKE_PZ_QUIT: typo'
}
