# Базовый образ: официальный Python 3.12 на Debian, урезанная версия (slim) — меньше размер
FROM python:3.12-slim

# Рабочая папка внутри контейнера
WORKDIR /app

# Не создавать .pyc, сразу выводить print в консоль, кириллица в UTF-8
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    LANG=C.UTF-8

# Сначала только зависимости: этот слой кэшируется и не пересобирается при правке кода
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Затем исходный код проекта
COPY . .

# Тесты в образ включены, но запускаются отдельными шагами конвейера TeamCity (ЛР7):
# юнит-тесты и интеграционные тесты с PostgreSQL выполняются в контейнере из этого образа

# Настройки по умолчанию: SQLite в /app/data, логи в /app/logs
# (docker-compose переопределяет их и переключает приложение на PostgreSQL)
ENV STORAGE=sqlite \
    DB_PATH=/app/data/races.db \
    LOG_DIR=/app/logs
RUN mkdir -p /app/data /app/logs

# Команда запуска контейнера: консольное меню с демо-данными
CMD ["python", "main.py", "--demo"]
