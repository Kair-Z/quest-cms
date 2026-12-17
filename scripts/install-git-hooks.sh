#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
git rev-parse --is-inside-work-tree >/dev/null
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit .githooks/pre-push scripts/*.sh
printf 'Git hooks installed: core.hooksPath=%s\n' "$(git config --get core.hooksPath)"
