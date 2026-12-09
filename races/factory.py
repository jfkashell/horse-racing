"""Фабрики репозиториев. Паттерн «Абстрактная фабрика» + «Фабричный метод».

RepositoryFactory описывает семейство связанных объектов (четыре репозитория),
а конкретные фабрики создают это семейство для конкретного хранилища.
Чтобы добавить, например, PostgreSQL, достаточно написать ещё одну фабрику:
сервис и интерфейс менять не придётся.
"""
from abc import ABC, abstractmethod

from .db import Database
from .db_postgres import PostgresDatabase
from .repositories import (
    PostgresHorseRepository, PostgresJockeyRepository, PostgresOwnerRepository, PostgresRaceRepository,
    HorseRepository, JockeyRepository, OwnerRepository, RaceRepository,
    InMemoryHorseRepository, InMemoryJockeyRepository, InMemoryOwnerRepository, InMemoryRaceRepository,
    SQLiteHorseRepository, SQLiteJockeyRepository, SQLiteOwnerRepository, SQLiteRaceRepository,
)


class RepositoryFactory(ABC):
    @abstractmethod
    def create_owner_repository(self) -> OwnerRepository: ...

    @abstractmethod
    def create_horse_repository(self) -> HorseRepository: ...

    @abstractmethod
    def create_jockey_repository(self) -> JockeyRepository: ...

    @abstractmethod
    def create_race_repository(self) -> RaceRepository: ...


class SQLiteRepositoryFactory(RepositoryFactory):
    def __init__(self, db_path: str = "races.db"):
        self.db = Database(db_path)  # Singleton: одно подключение на файл

    def create_owner_repository(self) -> OwnerRepository:
        return SQLiteOwnerRepository(self.db)

    def create_horse_repository(self) -> HorseRepository:
        return SQLiteHorseRepository(self.db)

    def create_jockey_repository(self) -> JockeyRepository:
        return SQLiteJockeyRepository(self.db)

    def create_race_repository(self) -> RaceRepository:
        return SQLiteRaceRepository(self.db)


class InMemoryRepositoryFactory(RepositoryFactory):
    def create_owner_repository(self) -> OwnerRepository:
        return InMemoryOwnerRepository()

    def create_horse_repository(self) -> HorseRepository:
        return InMemoryHorseRepository()

    def create_jockey_repository(self) -> JockeyRepository:
        return InMemoryJockeyRepository()

    def create_race_repository(self) -> RaceRepository:
        return InMemoryRaceRepository()


class PostgresRepositoryFactory(RepositoryFactory):
    """Добавлена для ЛР3 (Docker): сервис и меню при этом не менялись."""

    def __init__(self, dsn: str):
        self.db = PostgresDatabase(dsn)  # Singleton: одно подключение на строку подключения

    def create_owner_repository(self) -> OwnerRepository:
        return PostgresOwnerRepository(self.db)

    def create_horse_repository(self) -> HorseRepository:
        return PostgresHorseRepository(self.db)

    def create_jockey_repository(self) -> JockeyRepository:
        return PostgresJockeyRepository(self.db)

    def create_race_repository(self) -> RaceRepository:
        return PostgresRaceRepository(self.db)


def get_factory(storage: str, db_path: str = "races.db", dsn: str = "") -> RepositoryFactory:
    """Фабричный метод: выбрать конкретную фабрику по названию хранилища."""
    if storage == "sqlite":
        return SQLiteRepositoryFactory(db_path)
    if storage == "memory":
        return InMemoryRepositoryFactory()
    if storage == "postgres":
        if not dsn:
            raise ValueError("Для PostgreSQL нужна строка подключения (переменная DATABASE_URL)")
        return PostgresRepositoryFactory(dsn)
    raise ValueError(f"Неизвестный тип хранилища: {storage}")
