#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "=== TRIAD Repository Hygiene Check ==="

BRANCH="$(git rev-parse --abbrev-ref HEAD)"
if [[ "$BRANCH" != "main" ]]; then
  echo "ERROR: Expected branch 'main', found '$BRANCH'" >&2
  exit 1
fi

BRANCH_COUNT="$(git branch --format='%(refname:short)' | wc -l | tr -d ' ')"
if [[ "$BRANCH_COUNT" != "1" ]]; then
  echo "ERROR: Repository must contain only 'main' branch." >&2
  exit 1
fi

if git ls-files | grep -E '(^|/)\.env($|\.)' | grep -v '\.env\.example$' >/dev/null; then
  echo "ERROR: Tracked .env file detected." >&2
  exit 1
fi

if git ls-files | grep -E '(^|/)(node_modules|\.venv|__pycache__|frontend/dist|\.pytest_cache|\.ruff_cache|\.mypy_cache)(/|$)' >/dev/null; then
  echo "ERROR: Tracked generated or dependency directory detected." >&2
  exit 1
fi

if git grep -nE '(AIza[0-9A-Za-z_-]{25,}|-----BEGIN (RSA |EC |)PRIVATE KEY-----)' -- . ':!.env.example' >/dev/null; then
  echo "ERROR: Potential credential literal detected." >&2
  exit 1
fi

TRACKED_BYTES=0
while IFS= read -r file; do
  if [[ -f "$file" ]]; then
    SIZE="$(wc -c < "$file")"
    TRACKED_BYTES=$((TRACKED_BYTES + SIZE))
    if [[ "$SIZE" -gt 2097152 ]]; then
      echo "ERROR: Tracked file exceeds 2 MB: $file" >&2
      exit 1
    fi
  fi
done < <(git ls-files)

GIT_BYTES="$(du -sb .git | awk '{print $1}')"
TOTAL_BYTES=$((TRACKED_BYTES + GIT_BYTES))
echo "Tracked bytes: $TRACKED_BYTES | .git bytes: $GIT_BYTES | Total: $TOTAL_BYTES"

if [[ "$TOTAL_BYTES" -ge 10485760 ]]; then
  echo "ERROR: Repository size exceeds 10 MB limit." >&2
  exit 1
fi

git status --short
echo "Repository check PASSED."
