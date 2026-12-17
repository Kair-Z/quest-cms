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

resolve_python() {
  if command -v python3 >/dev/null 2>&1; then
    printf '%s\n' "python3"
  elif command -v python >/dev/null 2>&1; then
    printf '%s\n' "python"
  elif command -v py >/dev/null 2>&1; then
    printf '%s\n' "py -3"
  else
    return 1
  fi
}

PYTHON_CMD="${PYTHON_CMD:-$(resolve_python || true)}"
if [[ -z "${PYTHON_CMD}" ]]; then
  echo "ERROR: Python 3 not found. Install Python 3 or set PYTHON_CMD." >&2
  exit 127
fi

run_python() {
  if [[ "${PYTHON_CMD}" == "py -3" ]]; then
    py -3 "$@"
  else
    "${PYTHON_CMD}" "$@"
  fi
}

run_guard() {
  echo "== Protocol validation =="
  if ! run_python -c "import jsonschema" >/dev/null 2>&1; then
    echo "ERROR: Python package 'jsonschema' is missing. Run: ${PYTHON_CMD} -m pip install -r scripts/requirements.txt" >&2
    exit 1
  fi
  run_python scripts/validate_protocols.py

  echo "== Stack policy =="
  if ! command -v node >/dev/null 2>&1; then
    echo "ERROR: Node.js not found. Install Node.js 22 before running stack checks." >&2
    exit 127
  fi
  node scripts/check-stack.mjs --profile foundation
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
