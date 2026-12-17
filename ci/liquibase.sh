#!/bin/bash
# Запуск Liquibase (Docker-образ liquibase/liquibase, драйвер PostgreSQL внутри) на агенте TeamCity.
# Использование: ci/liquibase.sh <хост БД> <команда> ; для diff задать REF_HOST — хост эталонной БД.
# Changelog передаётся в контейнер архивом через stdin (каталог агента нельзя смонтировать),
# параметры подключения — переменными окружения LIQUIBASE_COMMAND_*.
set -euo pipefail
HOST=$1; shift
REF_ARGS=()
if [ -n "${REF_HOST:-}" ]; then
  REF_ARGS=(-e LIQUIBASE_COMMAND_REFERENCE_URL="jdbc:postgresql://$REF_HOST:5432/races"
            -e LIQUIBASE_COMMAND_REFERENCE_USERNAME=races
            -e LIQUIBASE_COMMAND_REFERENCE_PASSWORD="$DB_PASSWORD")
fi
tar -c db/changelog | docker run --rm -i \
  -e LIQUIBASE_COMMAND_URL="jdbc:postgresql://$HOST:5432/races" \
  -e LIQUIBASE_COMMAND_USERNAME=races \
  -e LIQUIBASE_COMMAND_PASSWORD="$DB_PASSWORD" \
  -e LIQUIBASE_COMMAND_CHANGELOG_FILE=db/changelog/db.changelog-master.yaml \
  -e LIQUIBASE_SEARCH_PATH=/tmp/w \
  -e LIQUIBASE_SHOW_BANNER=false \
  "${REF_ARGS[@]}" \
  --entrypoint sh liquibase/liquibase:4.29 \
  -c "mkdir -p /tmp/w && tar -x -C /tmp/w && cd /tmp/w && /liquibase/liquibase $*"
