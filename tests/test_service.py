"""Модульные тесты фасада RacingService.

Сервис тестируется в изоляции от базы данных: вместо SQLite подставляется
InMemoryRepositoryFactory (подмена реализации через абстрактную фабрику),
а «текущее время» фиксируется, чтобы тесты не зависели от даты запуска.
"""
import unittest
from datetime import date, datetime, time
from unittest.mock import Mock

from races.exceptions import DuplicateError, NotFoundError, RacingError, ResultsError, ValidationError
from races.factory import InMemoryRepositoryFactory
from races.hooks import HookManager
from races.models import Owner, Race, Result
from races.service import RacingService
from tests.test_models import make_horse, make_jockey, make_race

NOW = datetime(2026, 10, 29, 12, 0)


class RacingServiceTest(unittest.TestCase):
    def setUp(self):
        self.hooks = HookManager()
        self.service = RacingService(InMemoryRepositoryFactory(), self.hooks, clock=lambda: NOW)
        s = self.service
        self.owner = s.add_owner(Owner("Конный завод «Восход»"))
        self.buran = s.add_horse(make_horse(name="Буран", owner_id=self.owner.id))
        self.grom = s.add_horse(make_horse(name="Гром", sex="мерин", owner_id=self.owner.id))
        self.hasanov = s.add_jockey(make_jockey(name="Хасанов"))
        self.smirnov = s.add_jockey(make_jockey(name="Смирнов"))
        self.past = s.add_race(make_race())                                  # 20.09.2026
        self.future = s.add_race(make_race(race_date=date(2026, 12, 13), title="Зимний приз"))

    def results(self, *rows):
        return [Result(h, j, place, t) for h, j, place, t in rows]

    def two_results(self):
        return self.results((self.buran.id, self.hasanov.id, 1, 118.4),
                            (self.grom.id, self.smirnov.id, 2, 119.1))

    # --- функции 3, 4: жокеи и лошади ---
    def test_add_horse_and_jockey(self):
        self.assertEqual([h.name for h in self.service.list_horses()], ["Буран", "Гром"])
        self.assertEqual(len(self.service.list_jockeys()), 2)

    def test_top_jockeys_sorted_by_rating(self):
        self.service.add_jockey(make_jockey(name="Петров", rating=97.5))
        top = self.service.top_jockeys(2)
        self.assertEqual([j.name for j in top], ["Петров", "Смирнов"])  # 97.5, затем 91 (по имени)

    def test_top_jockeys_limit_must_be_positive(self):
        with self.assertRaises(ValidationError):
            self.service.top_jockeys(0)

    def test_horse_name_must_be_unique(self):
        with self.assertRaises(DuplicateError):
            self.service.add_horse(make_horse(name="Буран", owner_id=self.owner.id))

    def test_horse_needs_existing_owner(self):
        with self.assertRaises(NotFoundError):
            self.service.add_horse(make_horse(name="Ветер", owner_id=99))

    def test_jockey_name_must_be_unique(self):
        with self.assertRaises(DuplicateError):
            self.service.add_jockey(make_jockey(name="Смирнов"))

    def test_invalid_jockey_not_saved(self):
        with self.assertRaises(ValidationError):
            self.service.add_jockey(make_jockey(name="Юный", age=12))
        self.assertEqual(len(self.service.list_jockeys()), 2)

    # --- функция 2: состязания ---
    def test_races_listed_chronologically(self):
        early = self.service.add_race(make_race(race_date=date(2026, 5, 1), title="Весенний"))
        self.assertEqual([r.id for r in self.service.list_races()],
                         [early.id, self.past.id, self.future.id])

    # --- функция 5: результаты ---
    def test_add_results(self):
        self.service.add_results(self.past.id, self.two_results())
        card = self.service.race_card(self.past.id)
        self.assertEqual([(r.place, r.horse, r.jockey) for r in card.rows],
                         [(1, "Буран", "Хасанов"), (2, "Гром", "Смирнов")])

    def test_results_for_future_race_rejected(self):
        with self.assertRaises(ResultsError):
            self.service.add_results(self.future.id, self.two_results())

    def test_results_cannot_be_added_twice(self):
        self.service.add_results(self.past.id, self.two_results())
        with self.assertRaises(ResultsError):
            self.service.add_results(self.past.id, self.two_results())

    def test_empty_results_rejected(self):
        with self.assertRaises(ResultsError):
            self.service.add_results(self.past.id, [])

    def test_same_horse_twice_rejected(self):
        with self.assertRaises(ResultsError):
            self.service.add_results(self.past.id, self.results(
                (self.buran.id, self.hasanov.id, 1, 118.0), (self.buran.id, self.smirnov.id, 2, 119.0)))

    def test_same_jockey_twice_rejected(self):
        with self.assertRaises(ResultsError):
            self.service.add_results(self.past.id, self.results(
                (self.buran.id, self.hasanov.id, 1, 118.0), (self.grom.id, self.hasanov.id, 2, 119.0)))

    def test_places_must_be_consecutive(self):
        with self.assertRaises(ResultsError):
            self.service.add_results(self.past.id, self.results(
                (self.buran.id, self.hasanov.id, 1, 118.0), (self.grom.id, self.smirnov.id, 3, 119.0)))

    def test_slower_horse_cannot_take_higher_place(self):
        with self.assertRaises(ResultsError):
            self.service.add_results(self.past.id, self.results(
                (self.buran.id, self.hasanov.id, 1, 121.0), (self.grom.id, self.smirnov.id, 2, 119.0)))

    def test_unknown_horse_in_results(self):
        with self.assertRaises(NotFoundError):
            self.service.add_results(self.past.id, self.results((404, self.hasanov.id, 1, 118.0)))

    def test_failed_results_are_not_saved(self):
        with self.assertRaises(ResultsError):
            self.service.add_results(self.past.id, self.results(
                (self.buran.id, self.hasanov.id, 2, 118.0)))
        self.assertEqual(self.service.race_card(self.past.id).rows, [])

    # --- функция 1: все состязания с местами ---
    def test_all_race_cards(self):
        self.service.add_results(self.past.id, self.two_results())
        cards = self.service.all_race_cards()
        self.assertEqual([len(c.rows) for c in cards], [2, 0])

    # --- функции 6, 7: состязания жокея и лошади ---
    def test_jockey_and_horse_races(self):
        self.service.add_results(self.past.id, self.two_results())
        later = self.service.add_race(make_race(race_date=date(2026, 10, 11), title=""))
        self.service.add_results(later.id, self.results(
            (self.grom.id, self.hasanov.id, 1, 97.2), (self.buran.id, self.smirnov.id, 2, 97.8)))

        hasanov = self.service.jockey_races(self.hasanov.id)
        self.assertEqual([(r.race.id, r.place, r.horse) for r in hasanov],
                         [(self.past.id, 1, "Буран"), (later.id, 1, "Гром")])
        buran = self.service.horse_races(self.buran.id)
        self.assertEqual([(r.race.id, r.place) for r in buran], [(self.past.id, 1), (later.id, 2)])

    def test_jockey_without_races(self):
        self.assertEqual(self.service.jockey_races(self.smirnov.id), [])

    def test_races_of_unknown_horse(self):
        with self.assertRaises(NotFoundError):
            self.service.horse_races(999)

    # --- хуки на пользовательские исключения ---
    def test_hook_called_once_with_outer_operation(self):
        hook = Mock()
        self.hooks.subscribe(RacingError, hook)
        with self.assertRaises(NotFoundError):
            self.service.add_results(777, self.two_results())  # внутри вызывается get_race
        hook.assert_called_once()
        error, context = hook.call_args.args
        self.assertIsInstance(error, NotFoundError)
        self.assertEqual(context["operation"], "add_results")

    def test_specific_hook_for_results_errors(self):
        results_hook, notfound_hook = Mock(), Mock()
        self.hooks.subscribe(ResultsError, results_hook)
        self.hooks.subscribe(NotFoundError, notfound_hook)
        with self.assertRaises(ResultsError):
            self.service.add_results(self.future.id, self.two_results())
        results_hook.assert_called_once()
        notfound_hook.assert_not_called()

    def test_hook_not_called_on_success(self):
        hook = Mock()
        self.hooks.subscribe(RacingError, hook)
        self.service.add_results(self.past.id, self.two_results())
        hook.assert_not_called()


class RacingServiceWithMocksTest(unittest.TestCase):
    """Сервис с mock-репозиториями: проверяем взаимодействие, а не данные."""

    def setUp(self):
        self.factory = Mock()
        self.owners, self.horses, self.jockeys, self.races = Mock(), Mock(), Mock(), Mock()
        self.factory.create_owner_repository.return_value = self.owners
        self.factory.create_horse_repository.return_value = self.horses
        self.factory.create_jockey_repository.return_value = self.jockeys
        self.factory.create_race_repository.return_value = self.races
        self.service = RacingService(self.factory, clock=lambda: NOW)

    def test_service_takes_repositories_from_factory(self):
        for method in ("create_owner_repository", "create_horse_repository",
                       "create_jockey_repository", "create_race_repository"):
            getattr(self.factory, method).assert_called_once()

    def test_invalid_horse_never_reaches_repository(self):
        with self.assertRaises(ValidationError):
            self.service.add_horse(make_horse(age=0))
        self.horses.add.assert_not_called()

    def test_duplicate_check_asks_repository_by_name(self):
        self.owners.get.return_value = Owner("Завод", id=1)
        self.horses.get_by_name.return_value = None
        self.service.add_horse(make_horse(name="Ветер"))
        self.horses.get_by_name.assert_called_once_with("Ветер")
        self.horses.add.assert_called_once()

    def test_results_saved_in_one_call(self):
        self.races.get.return_value = make_race(id=1)
        self.races.get_results.return_value = []
        self.horses.get.return_value = make_horse(id=1)
        self.jockeys.get.return_value = make_jockey(id=1)
        results = [Result(1, 1, 1, 100.0), Result(2, 2, 2, 101.0)]
        self.service.add_results(1, results)
        self.races.add_results.assert_called_once_with(1, results)

    def test_future_race_checked_before_touching_results(self):
        self.races.get.return_value = make_race(id=1, race_date=date(2027, 1, 1), start_time=time(12, 0))
        with self.assertRaises(ResultsError):
            self.service.add_results(1, [Result(1, 1, 1, 100.0)])
        self.races.get_results.assert_not_called()
        self.races.add_results.assert_not_called()


if __name__ == "__main__":
    unittest.main()
