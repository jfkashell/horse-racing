"""Реализация репозиториев поверх PostgreSQL (для запуска в Docker).

Интерфейсы те же, что у SQLite и in-memory, поэтому сервис и меню
работают без изменений. Отличия от SQLite: плейсхолдеры %s вместо ?,
id возвращается через RETURNING, дата и время хранятся типами DATE и TIME.
"""
from typing import List, Optional

from ..models import Horse, Jockey, Owner, Race, Result
from .base import HorseRepository, JockeyRepository, OwnerRepository, RaceRepository


class _PostgresBase:
    def __init__(self, db):
        self.conn = db.connection

    def _insert(self, sql: str, params: tuple) -> int:
        with self.conn:                                  # commit или rollback
            with self.conn.cursor() as cur:
                cur.execute(sql + " RETURNING id", params)
                return cur.fetchone()["id"]

    def _one(self, sql: str, params: tuple):
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchone()

    def _all(self, sql: str, params: tuple = ()):
        with self.conn:
            with self.conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchall()


class PostgresOwnerRepository(_PostgresBase, OwnerRepository):
    @staticmethod
    def _row(r) -> Owner:
        return Owner(id=r["id"], name=r["name"], address=r["address"], phone=r["phone"])

    def add(self, owner: Owner) -> Owner:
        owner.id = self._insert("INSERT INTO owners (name, address, phone) VALUES (%s, %s, %s)",
                                (owner.name, owner.address, owner.phone))
        return owner

    def get(self, owner_id: int) -> Optional[Owner]:
        r = self._one("SELECT * FROM owners WHERE id=%s", (owner_id,))
        return self._row(r) if r else None

    def list(self) -> List[Owner]:
        return [self._row(r) for r in self._all("SELECT * FROM owners ORDER BY id")]


class PostgresHorseRepository(_PostgresBase, HorseRepository):
    @staticmethod
    def _row(r) -> Horse:
        return Horse(id=r["id"], name=r["name"], sex=r["sex"], age=r["age"], owner_id=r["owner_id"])

    def add(self, horse: Horse) -> Horse:
        horse.id = self._insert("INSERT INTO horses (name, sex, age, owner_id) VALUES (%s, %s, %s, %s)",
                                (horse.name, horse.sex, horse.age, horse.owner_id))
        return horse

    def get(self, horse_id: int) -> Optional[Horse]:
        r = self._one("SELECT * FROM horses WHERE id=%s", (horse_id,))
        return self._row(r) if r else None

    def get_by_name(self, name: str) -> Optional[Horse]:
        r = self._one("SELECT * FROM horses WHERE name=%s", (name,))
        return self._row(r) if r else None

    def list(self) -> List[Horse]:
        return [self._row(r) for r in self._all("SELECT * FROM horses ORDER BY id")]


class PostgresJockeyRepository(_PostgresBase, JockeyRepository):
    @staticmethod
    def _row(r) -> Jockey:
        return Jockey(id=r["id"], name=r["name"], age=r["age"], rating=r["rating"], address=r["address"])

    def add(self, jockey: Jockey) -> Jockey:
        jockey.id = self._insert("INSERT INTO jockeys (name, age, rating, address) VALUES (%s, %s, %s, %s)",
                                 (jockey.name, jockey.age, jockey.rating, jockey.address))
        return jockey

    def get(self, jockey_id: int) -> Optional[Jockey]:
        r = self._one("SELECT * FROM jockeys WHERE id=%s", (jockey_id,))
        return self._row(r) if r else None

    def get_by_name(self, name: str) -> Optional[Jockey]:
        r = self._one("SELECT * FROM jockeys WHERE name=%s", (name,))
        return self._row(r) if r else None

    def list(self) -> List[Jockey]:
        return [self._row(r) for r in self._all("SELECT * FROM jockeys ORDER BY id")]


class PostgresRaceRepository(_PostgresBase, RaceRepository):
    @staticmethod
    def _race(r) -> Race:
        return Race(id=r["id"], race_date=r["race_date"], start_time=r["start_time"],
                    hippodrome=r["hippodrome"], title=r["title"])

    @staticmethod
    def _result(r) -> Result:
        return Result(race_id=r["race_id"], horse_id=r["horse_id"], jockey_id=r["jockey_id"],
                      place=r["place"], run_time=r["run_time"])

    def add(self, race: Race) -> Race:
        race.id = self._insert(
            "INSERT INTO races (race_date, start_time, hippodrome, title) VALUES (%s, %s, %s, %s)",
            (race.race_date, race.start_time, race.hippodrome, race.title))
        return race

    def get(self, race_id: int) -> Optional[Race]:
        r = self._one("SELECT * FROM races WHERE id=%s", (race_id,))
        return self._race(r) if r else None

    def list(self) -> List[Race]:
        return [self._race(r) for r in self._all("SELECT * FROM races ORDER BY race_date, start_time, id")]

    def add_results(self, race_id: int, results: List[Result]) -> None:
        with self.conn:      # транзакция: либо все строки, либо ни одной
            with self.conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO results (race_id, horse_id, jockey_id, place, run_time) VALUES (%s, %s, %s, %s, %s)",
                    [(race_id, r.horse_id, r.jockey_id, r.place, r.run_time) for r in results])

    def _results(self, where: str, value: int) -> List[Result]:
        sql = ("SELECT res.* FROM results res JOIN races r ON r.id = res.race_id "
               f"WHERE res.{where} = %s ORDER BY r.race_date, r.start_time, res.place")
        return [self._result(r) for r in self._all(sql, (value,))]

    def get_results(self, race_id: int) -> List[Result]:
        return self._results("race_id", race_id)

    def results_by_jockey(self, jockey_id: int) -> List[Result]:
        return self._results("jockey_id", jockey_id)

    def results_by_horse(self, horse_id: int) -> List[Result]:
        return self._results("horse_id", horse_id)
