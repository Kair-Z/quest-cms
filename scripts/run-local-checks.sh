#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

MODE="full"
case "${1:-}" in
  "") MODE="full" ;;
  --guard-only) MODE="guard-only" ;;
  --skip-guard) MODE="skip-guard" ;;
  *)
    echo "Usage: $0 [--guard-only|--skip-guard]" >&2
    exit 2
    ;;
esac

SELECTED_PYTHON_CMD=()
SELECTED_PYTHON_EXE=""
SELECTED_PYTHON_VERSION=""

is_windowsapps_alias() {
  local lower
  lower="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
  case "${lower}" in
    *microsoft/windowsapps/*|*microsoft\\windowsapps\\*) return 0 ;;
    *) return 1 ;;
  esac
}

try_python_candidate() {
  local -a candidate=("$@")
  local label="${candidate[*]}"
  if [[ -z "${candidate[0]:-}" ]]; then
    return 1
  fi
  if is_windowsapps_alias "${candidate[0]}"; then
    echo "Skipping ${label}: WindowsApps execution alias." >&2
    return 1
  fi
  if ! "${candidate[@]}" -c "import sys, jsonschema; assert sys.version_info[0] == 3" >/dev/null 2>&1; then
    echo "Skipping ${label}: cannot import jsonschema with Python 3." >&2
    return 1
  fi
  local info exe version
  info="$("${candidate[@]}" -c "import sys; print(sys.executable + '\t' + sys.version.split()[0])" 2>/dev/null || true)"
  IFS=$'\t' read -r exe version <<< "${info}"
  if [[ -z "${exe:-}" || -z "${version:-}" ]]; then
    echo "Skipping ${label}: failed to query interpreter path/version." >&2
    return 1
  fi
  if is_windowsapps_alias "${exe}"; then
    echo "Skipping ${label}: resolves to WindowsApps execution alias (${exe})." >&2
    return 1
  fi
  SELECTED_PYTHON_CMD=("${candidate[@]}")
  SELECTED_PYTHON_EXE="${exe}"
  SELECTED_PYTHON_VERSION="${version}"
  return 0
}

probe_named_launcher() {
  local name="$1"
  local extra_arg="${2:-}"
  local -A seen_paths=()
  local candidate_path
  while IFS= read -r candidate_path; do
    [[ -z "${candidate_path}" ]] && continue
    if [[ -n "${seen_paths[${candidate_path}]:-}" ]]; then
      continue
    fi
    seen_paths["${candidate_path}"]=1
    if [[ -n "${extra_arg}" ]]; then
      if try_python_candidate "${candidate_path}" "${extra_arg}"; then
        return 0
      fi
    else
      if try_python_candidate "${candidate_path}"; then
        return 0
      fi
    fi
  done < <(type -ap "${name}" 2>/dev/null || true)
  return 1
}

resolve_python() {
  probe_named_launcher "python" && return 0
  probe_named_launcher "py" "-3" && return 0
  probe_named_launcher "python3" && return 0
  return 1
}

if ! resolve_python; then
  echo "ERROR: No usable Python 3 interpreter with jsonschema found (tried python, py -3, python3; WindowsApps aliases ignored)." >&2
  exit 127
fi

printf 'Python interpreter: %s (Python %s)\n' "${SELECTED_PYTHON_EXE}" "${SELECTED_PYTHON_VERSION}"

run_python() {
  "${SELECTED_PYTHON_CMD[@]}" "$@"
}

run_guard() {
  echo "== Protocol validation =="
  node scripts/sync-protocol-schemas.mjs --check
  run_python scripts/validate_protocols.py

  echo "== Stack policy =="
  if ! command -v node >/dev/null 2>&1; then
    echo "ERROR: Node.js not found. Install Node.js 22 before running stack checks." >&2
    exit 127
  fi
  node scripts/check-stack.mjs --profile full
}

run_frontend_checks() {
  echo "== Frontend checks =="
  if [[ -f package.json && -f package-lock.json ]]; then
    npm ci
    for script_name in typecheck lint build; do
      if node -e "const p=require('./package.json'); process.exit(p.scripts && p.scripts['${script_name}'] ? 0 : 1)"; then
        npm run "${script_name}" --workspaces --if-present
      else
        echo "SKIP: root script '${script_name}' is not defined yet."
      fi
    done
  else
    for app in apps/public-web apps/admin-web; do
      if [[ -d "${app}" ]]; then
        echo "ERROR: ${app} exists but root package.json/package-lock.json is missing." >&2
        exit 1
      fi
      echo "SKIPPED: ${app} is not scaffolded yet (deferred to Batch C)."
    done
  fi
}

run_backend_checks() {
  echo "== Backend checks (Maven reactor) =="
  if [[ ! -f pom.xml || ! -f mvnw ]]; then
    echo "ERROR: root pom.xml or Maven Wrapper (mvnw) not found." >&2
    exit 1
  fi
  if [[ -x ./mvnw ]]; then
    ./mvnw -B verify
  else
    bash ./mvnw -B verify
  fi
}

if [[ "${MODE}" != "skip-guard" ]]; then
  run_guard
fi

if [[ "${MODE}" == "guard-only" ]]; then
  exit 0
fi

run_frontend_checks
run_backend_checks
echo "All available local checks completed."
