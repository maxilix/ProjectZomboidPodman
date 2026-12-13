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

# Python tests live next to the code they test: tests/unit for PZP, mods/tools for the mod tools.
py_test_dirs=()
for dir in tests/unit mods/tools; do
  if has_files "$dir" 'test_*.py'; then
    py_test_dirs+=("$dir")
  fi
done
if ((${#py_test_dirs[@]} > 0)); then
  python3 -m pytest -p no:cacheprovider -- "${py_test_dirs[@]}" || status=1
else
  echo "pytest: no test files"
fi

exit "$status"
