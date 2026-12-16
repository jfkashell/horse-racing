#!/bin/bash
# Сверка схем: эталон (БД TEST) и целевая БД. С флагом --strict сборка падает при любом расхождении.
# Использование: ci/db-diff.sh <хост TEST> <хост цели> [--strict]
set -euo pipefail
REF=$1; TARGET=$2; MODE=${3:-}
echo "Сверка схем: эталон $REF (TEST) -> $TARGET"
out=$(REF_HOST=$REF bash ci/liquibase.sh "$TARGET" diff 2>&1)
echo "$out"
if [ "$MODE" = "--strict" ]; then
  if echo "$out" | grep -qE '(Missing|Unexpected|Changed) [A-Za-z ]+\(s\): *$'; then
    echo ">>> Схемы $REF и $TARGET различаются"; exit 1
  fi
  echo ">>> Схемы $REF и $TARGET идентичны"
fi
