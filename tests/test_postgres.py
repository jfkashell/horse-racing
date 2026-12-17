"""Интеграционные тесты PostgreSQL-репозиториев.

Запускаются, только если задана переменная TEST_DATABASE_URL, например:
  TEST_DATABASE_URL=postgresql://races:races@localhost:5432/races
Без неё тесты пропускаются (skip), поэтому обычный прогон не требует СУБД.
"""
import os
import unittest
from datetime import date, datetime, time

from races.models import Owner, Result
from races.service import RacingService
from tests.test_models import make_horse, make_jockey, make_race

DSN = os.getenv("TEST_DATABASE_URL", "")
NOW = datetime(2026, 10, 29, 12, 0)


@unittest.skipUnless(DSN, "TEST_DATABASE_URL не задана — PostgreSQL недоступен")
class PostgresTest(unittest.TestCase):
    def setUp(self):
        from races.db_postgres import PostgresDatabase
        from races.factory import PostgresRepositoryFactory
        self.db = PostgresDatabase(DSN)
        with self.db.connection, self.db.connection.cursor() as cur:   # чистая база на каждый тест
            cur.execute("TRUNCATE results, races, horses, jockeys, owners RESTART IDENTITY CASCADE")
        self.service = RacingService(PostgresRepositoryFactory(DSN), clock=lambda: NOW)
        owner = self.service.add_owner(Owner("Завод"))
        self.h1 = self.service.add_horse(make_horse(name="Буран", owner_id=owner.id))
        self.h2 = self.service.add_horse(make_horse(name="Гром", sex="мерин", owner_id=owner.id))
        self.j1 = self.service.add_jockey(make_jockey(name="Хасанов"))
        self.j2 = self.service.add_jockey(make_jockey(name="Смирнов"))
        self.race = self.service.add_race(make_race())

    def test_race_roundtrip_keeps_date_and_time(self):
        loaded = self.service.get_race(self.race.id)
        self.assertEqual(loaded.race_date, date(2026, 9, 20))
        self.assertEqual(loaded.start_time, time(14, 0))

    def test_results_saved_and_ordered(self):
        self.service.add_results(self.race.id, [Result(self.h2.id, self.j2.id, 2, 119.1),
                                                Result(self.h1.id, self.j1.id, 1, 118.4)])
        rows = self.service.race_card(self.race.id).rows
        self.assertEqual([(r.place, r.horse) for r in rows], [(1, "Буран"), (2, "Гром")])

    def test_unique_place_rolls_back_whole_protocol(self):
        import psycopg2
        repo = self.service.races
        with self.assertRaises(psycopg2.IntegrityError):
            repo.add_results(self.race.id, [Result(self.h1.id, self.j1.id, 1, 1.0),
                                            Result(self.h2.id, self.j2.id, 1, 2.0)])
        self.assertEqual(repo.get_results(self.race.id), [])

    def test_jockey_history(self):
        self.service.add_results(self.race.id, [Result(self.h1.id, self.j1.id, 1, 118.4)])
        self.assertEqual(len(self.service.jockey_races(self.j1.id)), 1)


    def test_top_jockeys_from_database(self):
        self.service.add_jockey(make_jockey(name="Петров", rating=97.5))
        top = self.service.top_jockeys(2)
        self.assertEqual([j.name for j in top], ["Петров", "Смирнов"])

    def test_horse_history(self):
        self.service.add_results(self.race.id, [Result(self.h1.id, self.j1.id, 1, 118.4),
                                                Result(self.h2.id, self.j2.id, 2, 119.1)])
        rows = self.service.horse_races(self.h2.id)
        self.assertEqual([(r.place, r.jockey) for r in rows], [(2, "Смирнов")])

    def test_data_visible_to_new_connection(self):
        from races.factory import PostgresRepositoryFactory
        other = RacingService(PostgresRepositoryFactory(DSN), clock=lambda: NOW)
        self.assertEqual(sorted(h.name for h in other.list_horses()), ["Буран", "Гром"])
        self.assertEqual(len(other.list_owners()), 1)

if __name__ == "__main__":
    unittest.main()
