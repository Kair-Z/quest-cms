#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
echo '== Protocol validation =='
python3 -m pip install -q -r scripts/requirements.txt
python3 scripts/validate_protocols.py
echo '== Stack policy =='
node scripts/check-stack.mjs
for app in apps/public-web apps/admin-web; do
  if [[ -f "$app/package.json" ]]; then
    echo "== $app =="
    if [[ -f "$app/package-lock.json" ]]; then (cd "$app" && npm ci)
    elif [[ -f package-lock.json ]]; then npm ci
    else echo "WARNING: no npm lockfile found for $app; install step skipped."; fi
    node -e "const p=require('./$app/package.json'); for (const s of ['typecheck','lint','build']) if (p.scripts?.[s]) console.log(s)" | while read -r script; do
      (cd "$app" && npm run "$script")
    done
  else
    echo "WARNING: $app/package.json not found; frontend checks skipped."
  fi
done
if [[ -f backend/mvnw ]]; then (cd backend && ./mvnw -B verify)
elif [[ -f backend/pom.xml ]] && command -v mvn >/dev/null 2>&1; then (cd backend && mvn -B verify)
else echo 'WARNING: backend Maven project/wrapper not found; backend checks skipped.'; fi
echo 'All available local checks completed.'
