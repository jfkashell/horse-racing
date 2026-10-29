"""Реализация репозиториев поверх SQLite."""
from datetime import date, time
from typing import List, Optional

from ..db import Database
from ..models import Horse, Jockey, Owner, Race, Result
from .base import HorseRepository, JockeyRepository, OwnerRepository, RaceRepository


class _SQLiteBase:
    def __init__(self, db: Database):
        self.conn = db.connection

    def _insert(self, sql: str, params: tuple) -> int:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur.lastrowid


class SQLiteOwnerRepository(_SQLiteBase, OwnerRepository):
    @staticmethod
    def _row(r) -> Owner:
        return Owner(id=r["id"], name=r["name"], address=r["address"], phone=r["phone"])

    def add(self, owner: Owner) -> Owner:
        owner.id = self._insert("INSERT INTO owners (name, address, phone) VALUES (?, ?, ?)",
                                (owner.name, owner.address, owner.phone))
        return owner

    def get(self, owner_id: int) -> Optional[Owner]:
        r = self.conn.execute("SELECT * FROM owners WHERE id=?", (owner_id,)).fetchone()
        return self._row(r) if r else None

    def list(self) -> List[Owner]:
        return [self._row(r) for r in self.conn.execute("SELECT * FROM owners ORDER BY id")]


class SQLiteHorseRepository(_SQLiteBase, HorseRepository):
    @staticmethod
    def _row(r) -> Horse:
        return Horse(id=r["id"], name=r["name"], sex=r["sex"], age=r["age"], owner_id=r["owner_id"])

    def add(self, horse: Horse) -> Horse:
        horse.id = self._insert("INSERT INTO horses (name, sex, age, owner_id) VALUES (?, ?, ?, ?)",
                                (horse.name, horse.sex, horse.age, horse.owner_id))
        return horse

    def get(self, horse_id: int) -> Optional[Horse]:
        r = self.conn.execute("SELECT * FROM horses WHERE id=?", (horse_id,)).fetchone()
        return self._row(r) if r else None

    def get_by_name(self, name: str) -> Optional[Horse]:
        r = self.conn.execute("SELECT * FROM horses WHERE name=?", (name,)).fetchone()
        return self._row(r) if r else None

    def list(self) -> List[Horse]:
        return [self._row(r) for r in self.conn.execute("SELECT * FROM horses ORDER BY id")]


class SQLiteJockeyRepository(_SQLiteBase, JockeyRepository):
    @staticmethod
    def _row(r) -> Jockey:
        return Jockey(id=r["id"], name=r["name"], age=r["age"], rating=r["rating"], address=r["address"])

    def add(self, jockey: Jockey) -> Jockey:
        jockey.id = self._insert("INSERT INTO jockeys (name, age, rating, address) VALUES (?, ?, ?, ?)",
                                 (jockey.name, jockey.age, jockey.rating, jockey.address))
        return jockey

    def get(self, jockey_id: int) -> Optional[Jockey]:
        r = self.conn.execute("SELECT * FROM jockeys WHERE id=?", (jockey_id,)).fetchone()
        return self._row(r) if r else None

    def get_by_name(self, name: str) -> Optional[Jockey]:
        r = self.conn.execute("SELECT * FROM jockeys WHERE name=?", (name,)).fetchone()
        return self._row(r) if r else None

    def list(self) -> List[Jockey]:
        return [self._row(r) for r in self.conn.execute("SELECT * FROM jockeys ORDER BY id")]


class SQLiteRaceRepository(_SQLiteBase, RaceRepository):
    @staticmethod
    def _race(r) -> Race:
        return Race(id=r["id"], race_date=date.fromisoformat(r["race_date"]),
                    start_time=time.fromisoformat(r["start_time"]),
                    hippodrome=r["hippodrome"], title=r["title"])

    @staticmethod
    def _result(r) -> Result:
        return Result(race_id=r["race_id"], horse_id=r["horse_id"], jockey_id=r["jockey_id"],
                      place=r["place"], run_time=r["run_time"])

    def add(self, race: Race) -> Race:
        race.id = self._insert(
            "INSERT INTO races (race_date, start_time, hippodrome, title) VALUES (?, ?, ?, ?)",
            (race.race_date.isoformat(), race.start_time.strftime("%H:%M"), race.hippodrome, race.title))
        return race

    def get(self, race_id: int) -> Optional[Race]:
        r = self.conn.execute("SELECT * FROM races WHERE id=?", (race_id,)).fetchone()
        return self._race(r) if r else None

    def list(self) -> List[Race]:
        rows = self.conn.execute("SELECT * FROM races ORDER BY race_date, start_time, id")
        return [self._race(r) for r in rows]

    def add_results(self, race_id: int, results: List[Result]) -> None:
        with self.conn:  # транзакция: либо все строки, либо ни одной
            self.conn.executemany(
                "INSERT INTO results (race_id, horse_id, jockey_id, place, run_time) VALUES (?, ?, ?, ?, ?)",
                [(race_id, r.horse_id, r.jockey_id, r.place, r.run_time) for r in results])

    def _results(self, where: str, value: int) -> List[Result]:
        sql = ("SELECT res.* FROM results res JOIN races r ON r.id = res.race_id "
               f"WHERE res.{where} = ? ORDER BY r.race_date, r.start_time, res.place")
        return [self._result(r) for r in self.conn.execute(sql, (value,))]

    def get_results(self, race_id: int) -> List[Result]:
        return self._results("race_id", race_id)

    def results_by_jockey(self, jockey_id: int) -> List[Result]:
        return self._results("jockey_id", jockey_id)

    def results_by_horse(self, horse_id: int) -> List[Result]:
        return self._results("horse_id", horse_id)
