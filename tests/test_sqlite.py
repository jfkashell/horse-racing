"""Тесты SQLite-репозиториев на временной базе (отдельный файл на каждый тест)."""
import os
import sqlite3
import tempfile
import unittest
from datetime import date, datetime

from races.db import Database
from races.factory import InMemoryRepositoryFactory, SQLiteRepositoryFactory, get_factory
from races.models import Owner, Result
from races.service import RacingService
from tests.test_models import make_horse, make_jockey, make_race

NOW = datetime(2026, 10, 29, 12, 0)


class SQLiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "test.db")
        self.service = RacingService(SQLiteRepositoryFactory(self.path), clock=lambda: NOW)
        owner = self.service.add_owner(Owner("Завод"))
        self.h1 = self.service.add_horse(make_horse(name="Буран", owner_id=owner.id))
        self.h2 = self.service.add_horse(make_horse(name="Гром", sex="мерин", owner_id=owner.id))
        self.j1 = self.service.add_jockey(make_jockey(name="Хасанов"))
        self.j2 = self.service.add_jockey(make_jockey(name="Смирнов"))
        self.race = self.service.add_race(make_race())

    def tearDown(self):
        Database(self.path).close()
        self.tmp.cleanup()

    def test_database_is_singleton_per_file(self):
        self.assertIs(Database(self.path), Database(self.path))

    def test_race_roundtrip_keeps_date_and_time(self):
        self.assertEqual(self.service.get_race(self.race.id), self.race)

    def test_results_roundtrip_ordered_by_place(self):
        self.service.add_results(self.race.id, [Result(self.h2.id, self.j2.id, 2, 119.1),
                                                Result(self.h1.id, self.j1.id, 1, 118.4)])
        rows = self.service.race_card(self.race.id).rows
        self.assertEqual([(r.place, r.horse, r.run_time) for r in rows], [(1, "Буран", 118.4), (2, "Гром", 119.1)])

    def test_unique_place_enforced_by_database(self):
        repo = SQLiteRepositoryFactory(self.path).create_race_repository()
        with self.assertRaises(sqlite3.IntegrityError):
            repo.add_results(self.race.id, [Result(self.h1.id, self.j1.id, 1, 1.0),
                                            Result(self.h2.id, self.j2.id, 1, 2.0)])
        self.assertEqual(repo.get_results(self.race.id), [])  # транзакция откатилась

    def test_data_survives_reconnect(self):
        Database(self.path).close()
        service2 = RacingService(SQLiteRepositoryFactory(self.path))
        self.assertEqual(service2.get_horse(self.h1.id).name, "Буран")
        self.assertEqual(service2.list_races()[0].race_date, date(2026, 9, 20))


class FactoryMethodTest(unittest.TestCase):
    def test_memory_factory(self):
        self.assertIsInstance(get_factory("memory"), InMemoryRepositoryFactory)

    def test_unknown_storage(self):
        with self.assertRaises(ValueError):
            get_factory("oracle")


if __name__ == "__main__":
    unittest.main()
