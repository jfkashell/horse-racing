#!/bin/bash
# БД TEST-сервера: постоянный контейнер PostgreSQL на ВМ test (10.0.2.3:5432).
# Создаётся при первом запуске, дальше используется как эталонная схема.
set -euo pipefail
if ! docker ps --format '{{.Names}}' | grep -qx races-test-db; then
  docker start races-test-db 2>/dev/null || docker run -d --name races-test-db --restart unless-stopped \
    -e POSTGRES_DB=races -e POSTGRES_USER=races -e POSTGRES_PASSWORD="$DB_PASSWORD" \
    -p 5432:5432 -v races-test-pgdata:/var/lib/postgresql/data postgres:16-alpine
fi
for i in $(seq 1 30); do docker exec races-test-db pg_isready -U races -d races && exit 0; sleep 2; done
exit 1
