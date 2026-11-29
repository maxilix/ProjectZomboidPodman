#!/usr/bin/env bash
# Run every unit test suite.
# Executed inside the dev tools image from the repository root (see Makefile).
set -Eeuo pipefail

# True if the directory exists and contains a file matching the pattern.
has_files() {
  [[ -d "$1" ]] && [[ -n "$(find "$1" -name "$2" -print -quit)" ]]
}

# Run both suites even if the first one fails, then report a global status.
status=0

if has_files tests/unit '*.bats'; then
  bats --recursive tests/unit || status=1
else
  echo "bats: no test files"
fi

if has_files tests/unit 'test_*.py'; then
  python3 -m pytest -p no:cacheprovider tests/unit || status=1
else
  echo "pytest: no test files"
fi

exit "$status"
