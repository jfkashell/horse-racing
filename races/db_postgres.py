"""Подключение к PostgreSQL. Паттерн «Одиночка» (Singleton), как и для SQLite.

Используется при запуске в Docker (docker-compose.yaml): приложение и СУБД
работают в разных контейнерах. Модуль psycopg2 импортируется только здесь,
поэтому режимы sqlite и memory по-прежнему работают без внешних библиотек.
"""
import logging
import threading
import time
from typing import Dict

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS owners (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    address TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS horses (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    sex TEXT NOT NULL,
    age INTEGER NOT NULL,
    owner_id INTEGER NOT NULL REFERENCES owners(id)
);
CREATE TABLE IF NOT EXISTS jockeys (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    age INTEGER NOT NULL,
    rating DOUBLE PRECISION NOT NULL DEFAULT 0,
    address TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS races (
    id SERIAL PRIMARY KEY,
    race_date DATE NOT NULL,
    start_time TIME NOT NULL,
    hippodrome TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS results (
    race_id INTEGER NOT NULL REFERENCES races(id) ON DELETE CASCADE,
    horse_id INTEGER NOT NULL REFERENCES horses(id),
    jockey_id INTEGER NOT NULL REFERENCES jockeys(id),
    place INTEGER NOT NULL CHECK (place >= 1),
    run_time DOUBLE PRECISION NOT NULL CHECK (run_time > 0),
    PRIMARY KEY (race_id, horse_id),
    UNIQUE (race_id, jockey_id),
    UNIQUE (race_id, place)
);
"""


class PostgresDatabase:
    _instances: Dict[str, "PostgresDatabase"] = {}
    _lock = threading.Lock()

    def __new__(cls, dsn: str, retries: int = 15, delay: float = 1.0):
        with cls._lock:
            if dsn not in cls._instances:
                instance = super().__new__(cls)
                instance._init(dsn, retries, delay)
                cls._instances[dsn] = instance
            return cls._instances[dsn]

    def _init(self, dsn: str, retries: int, delay: float) -> None:
        import psycopg2                      # внешняя зависимость нужна только здесь
        import psycopg2.extras
        self.dsn = dsn
        # контейнер с СУБД может стартовать дольше приложения — пробуем несколько раз
        for attempt in range(1, retries + 1):
            try:
                self.connection = psycopg2.connect(dsn, cursor_factory=psycopg2.extras.RealDictCursor)
                break
            except psycopg2.OperationalError as error:
                if attempt == retries:
                    raise
                log.warning("PostgreSQL недоступен (попытка %s/%s): %s", attempt, retries, error)
                time.sleep(delay)
        with self.connection:                # транзакция: создать таблицы, если их нет
            with self.connection.cursor() as cur:
                cur.execute(SCHEMA)
        log.info("Подключение к PostgreSQL открыто")

    def close(self) -> None:
        self.connection.close()
        PostgresDatabase._instances.pop(self.dsn, None)
        log.info("Подключение к PostgreSQL закрыто")
