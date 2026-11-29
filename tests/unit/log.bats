#!/usr/bin/env bats
# Tests for container/lib/log.sh.

# Needed for flags on run, such as --separate-stderr.
bats_require_minimum_version 1.5.0

setup() {
  bats_load_library bats-support
  bats_load_library bats-assert
  # shellcheck source=container/lib/log.sh
  source "$BATS_TEST_DIRNAME/../../container/lib/log.sh"
}

@test "line has prefix, ISO timestamp, level and message" {
  run log_info hello world
  assert_success
  assert_output --regexp \
    '^\[pzp\] [0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}[+-][0-9]{2}:[0-9]{2} INFO hello world$'
}

@test "logs go to stderr, not stdout" {
  run --separate-stderr log_warn careful
  assert_success
  assert_output ''
  # shellcheck disable=SC2154 # $stderr is set by bats run.
  [[ "$stderr" == *' WARN careful' ]]
}

@test "timezone offset keeps its minutes" {
  # POSIX TZ string: works without tzdata in the image.
  TZ=XXX-5:30 run log_info x
  assert_output --regexp '^\[pzp\] [^ ]+\+05:30 INFO x$'
}

@test "message is printed literally, not as a printf format" {
  run log_info '100% done %s \n'
  assert_output --partial 'INFO 100% done %s \n'
}

@test "debug is hidden by default" {
  run log_debug secret details
  assert_success
  assert_output ''
}

@test "LOG_LEVEL=debug shows debug" {
  LOG_LEVEL=debug run log_debug details
  assert_output --partial 'DEBUG details'
}

@test "LOG_LEVEL=error hides warn but shows error" {
  LOG_LEVEL=error run log_warn hidden
  assert_output ''
  LOG_LEVEL=error run log_error shown
  assert_output --partial 'ERROR shown'
}

@test "closed stderr does not make the caller fail" {
  # bats runs tests with errexit: a non-zero status here fails the test.
  log_error lost 2>&-
}
