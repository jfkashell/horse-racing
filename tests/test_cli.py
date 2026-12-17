"""Тесты команд меню с подменённым вводом-выводом."""
import unittest
from datetime import datetime

from races.cli import CLIApp, IO
from races.factory import InMemoryRepositoryFactory
from races.models import Owner
from races.service import RacingService
from tests.test_models import make_horse, make_jockey, make_race

NOW = datetime(2026, 10, 29, 12, 0)


class FakeIO(IO):
    def __init__(self, answers):
        self.answers = list(answers)
        self.printed = []
        super().__init__(input_fn=self._next_answer, output_fn=self.printed.append)

    def _next_answer(self, prompt: str) -> str:
        if not self.answers:
            raise EOFError  # как настоящий input(), когда ввод закончился
        return self.answers.pop(0)


class CLITest(unittest.TestCase):
    def setUp(self):
        self.service = RacingService(InMemoryRepositoryFactory(), clock=lambda: NOW)

    def app(self, answers):
        self.io = FakeIO(answers)
        return CLIApp(self.service, self.io)

    def seed(self):
        owner = self.service.add_owner(Owner("Завод"))
        self.service.add_horse(make_horse(name="Буран", owner_id=owner.id))
        self.service.add_horse(make_horse(name="Гром", sex="мерин", owner_id=owner.id))
        self.service.add_jockey(make_jockey(name="Хасанов"))
        self.service.add_jockey(make_jockey(name="Смирнов"))
        self.service.add_race(make_race())

    def test_add_race_via_menu(self):
        self.app(["20.09.2026", "14:00", "Центральный Московский ипподром", ""]).run_once("2")
        self.assertEqual(self.service.list_races()[0].hippodrome, "Центральный Московский ипподром")
        self.assertIn("Состязание добавлено, id=1", self.io.printed)

    def test_bad_date_is_reported(self):
        self.app(["31.02.2026"]).run_once("2")
        self.assertTrue(any("не дата" in line for line in self.io.printed))

    def test_add_results_and_show_card(self):
        self.seed()
        answers = ["1", "2", "1", "1", "1", "1:58.40", "2", "2", "2", "1:59.10"]
        self.app(answers).run_once("5")
        self.assertIn("Результаты сохранены", self.io.printed)
        self.app([]).run_once("1")
        self.assertIn("    1. Буран — Хасанов, 1:58.40", self.io.printed)

    def test_user_error_is_shown_not_raised(self):
        self.seed()
        answers = ["1", "1", "1", "1", "2", "1:58.40"]  # одно место 2 — места не с 1
        self.assertTrue(self.app(answers).run_once("5"))
        self.assertTrue(any(line.startswith("Ошибка: Места должны идти подряд") for line in self.io.printed))

    def test_exit_and_wrong_item(self):
        app = self.app([])
        self.assertFalse(app.run_once("0"))
        self.assertTrue(app.run_once("99"))
        self.assertIn("Нет такого пункта меню", self.io.printed)

    def test_eof_ends_program_quietly(self):
        self.app([]).run()  # ввод сразу закончился — программа должна просто завершиться

    def test_top_jockeys_via_menu(self):
        self.seed()
        self.app(["1"]).run_once("12")
        self.assertIn("1. Смирнов — рейтинг 91", self.io.printed)


if __name__ == "__main__":
    unittest.main()
