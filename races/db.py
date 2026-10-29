"""Подключение к SQLite. Паттерн «Одиночка» (Singleton).

На одну базу данных (один путь к файлу) создаётся ровно одно подключение,
которое разделяют все репозитории.
"""
import logging
import sqlite3
import threading
from typing import Dict

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS owners (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS horses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    sex TEXT NOT NULL,
    age INTEGER NOT NULL,
    owner_id INTEGER NOT NULL REFERENCES owners(id)
);
CREATE TABLE IF NOT EXISTS jockeys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    age INTEGER NOT NULL,
    rating REAL NOT NULL DEFAULT 0,
    address TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS races (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    race_date TEXT NOT NULL,          -- ГГГГ-ММ-ДД
    start_time TEXT NOT NULL,         -- ЧЧ:ММ
    hippodrome TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS results (
    race_id INTEGER NOT NULL REFERENCES races(id) ON DELETE CASCADE,
    horse_id INTEGER NOT NULL REFERENCES horses(id),
    jockey_id INTEGER NOT NULL REFERENCES jockeys(id),
    place INTEGER NOT NULL CHECK (place >= 1),
    run_time REAL NOT NULL CHECK (run_time > 0),
    PRIMARY KEY (race_id, horse_id),
    UNIQUE (race_id, jockey_id),
    UNIQUE (race_id, place)
);
"""


class Database:
    _instances: Dict[str, "Database"] = {}
    _lock = threading.Lock()

    def __new__(cls, path: str = "races.db"):
        with cls._lock:
            if path not in cls._instances:
                instance = super().__new__(cls)
                instance._init(path)
                cls._instances[path] = instance
            return cls._instances[path]

    def _init(self, path: str) -> None:
        self.path = path
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(SCHEMA)
        log.info("Подключение к базе %s открыто", path)

    def close(self) -> None:
        self.connection.close()
        Database._instances.pop(self.path, None)
        log.info("Подключение к базе %s закрыто", self.path)
