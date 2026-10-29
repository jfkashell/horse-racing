"""Проверка, что логи действительно пишутся в файл."""
import logging
import os
import tempfile
import unittest

from races.exceptions import NotFoundError, RacingError
from races.factory import InMemoryRepositoryFactory
from races.hooks import HookManager, logging_hook
from races.logger import setup_logging
from races.service import RacingService
from tests.test_models import make_jockey


class LoggingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log_path = setup_logging(self.tmp.name)

    def tearDown(self):
        for handler in list(logging.getLogger().handlers):
            logging.getLogger().removeHandler(handler)
            handler.close()
        self.tmp.cleanup()

    def read_log(self) -> str:
        for handler in logging.getLogger().handlers:
            handler.flush()
        with open(self.log_path, encoding="utf-8") as f:
            return f.read()

    def test_log_file_created(self):
        self.assertTrue(os.path.exists(self.log_path))

    def test_successful_operation_logged_as_info(self):
        RacingService(InMemoryRepositoryFactory()).add_jockey(make_jockey(name="Хасанов"))
        content = self.read_log()
        self.assertIn("INFO", content)
        self.assertIn("Добавлен жокей id=1 Хасанов", content)

    def test_user_error_logged_by_hook(self):
        hooks = HookManager()
        hooks.subscribe(RacingError, logging_hook)
        service = RacingService(InMemoryRepositoryFactory(), hooks)
        with self.assertRaises(NotFoundError):
            service.horse_races(404)
        content = self.read_log()
        self.assertIn("WARNING", content)
        self.assertIn("NotFoundError", content)
        self.assertIn("horse_races", content)

    def test_debug_not_written_at_info_level(self):
        logging.getLogger("races").debug("секретная отладка")
        self.assertNotIn("секретная отладка", self.read_log())


if __name__ == "__main__":
    unittest.main()
