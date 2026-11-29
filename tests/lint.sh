#!/usr/bin/env bash
# Run every linter on the repository.
# Executed inside the dev tools image from the repository root (see Makefile).
set -Eeuo pipefail

sh_files=()
py_files=()
container_files=()

# Tracked and untracked files, minus those matched by .gitignore.
# Bash scripts are recognised by extension or by shebang, since
# executables such as pzp-console have no extension.
while IFS= read -r -d '' file; do
  [[ -f "$file" ]] || continue
  first_line=''
  IFS= read -r first_line < "$file" || true
  case "${file##*/}" in
    Containerfile | Containerfile.*)
      container_files+=("$file")
      continue
      ;;
  esac
  case "$file" in
    *.py) py_files+=("$file") ;;
    *.sh | *.bats) sh_files+=("$file") ;;
    *)
      if [[ "$first_line" == '#!/usr/bin/env bash' ]]; then
        sh_files+=("$file")
      fi
      ;;
  esac
done < <(git ls-files -z --cached --others --exclude-standard)

# Run all linters even if one fails, then report a global status.
status=0

echo "shellcheck: ${#sh_files[@]} file(s)"
if ((${#sh_files[@]} > 0)); then
  shellcheck -- "${sh_files[@]}" || status=1
fi

echo "ruff and mypy: ${#py_files[@]} file(s)"
if ((${#py_files[@]} > 0)); then
  ruff check --no-cache -- "${py_files[@]}" || status=1
  mypy --strict --cache-dir=/dev/null -- "${py_files[@]}" || status=1
fi

echo "hadolint: ${#container_files[@]} file(s)"
if ((${#container_files[@]} > 0)); then
  hadolint -- "${container_files[@]}" || status=1
fi

exit "$status"
