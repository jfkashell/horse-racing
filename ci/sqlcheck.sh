#!/bin/bash
# Проверка безопасности SQL-файлов схемы (шаг конвейера для всех веток).
# Сборка падает, если найден антипаттерн высокого риска (HIGH RISK) или хранение
# паролей в открытом виде (Readable Passwords). Принятое исключение: Generic Primary Key —
# суррогатный ключ id используется во всех таблицах проекта осознанно.
# Сборка падает и в том случае, если сам анализатор не смог отработать.
set -uo pipefail
docker build -q -t horse-racing/sqlcheck:1.3 db/sqlcheck >/dev/null || exit 1
status=0
for f in $(find db -name '*.sql' | sort); do
  echo "=== $f"
  out=$(docker run --rm -i horse-racing/sqlcheck:1.3 -r 1 -v < "$f" 2>&1)
  echo "$out"
  if ! echo "$out" | grep -qE '=+ Results =+'; then
    echo ">>> ОШИБКА: SQLCheck не выполнил анализ $f"; status=1; continue
  fi
  bad=$(echo "$out" | grep -E '\(HIGH RISK\)|Readable Passwords' | grep -v 'Generic Primary Key')
  if [ -n "$bad" ]; then
    echo ">>> ОШИБКА в $f:"; echo "$bad"; status=1
  fi
done
[ $status -eq 0 ] && echo "SQLCheck: критичных проблем не найдено"
exit $status
