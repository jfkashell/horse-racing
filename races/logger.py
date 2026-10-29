"""Настройка логирования в файл (стандартный модуль logging).

- в файл logs/races.log пишется всё от уровня INFO, с ротацией (1 МБ × 3 файла);
- в консоль выводятся только ошибки, чтобы не мешать пользователю.
"""
import logging
import os
from logging.handlers import RotatingFileHandler

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def setup_logging(log_dir: str = "logs", level: int = logging.INFO,
                  filename: str = "races.log") -> str:
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, filename)

    root = logging.getLogger()
    root.setLevel(level)
    # убрать обработчики от предыдущих вызовов (важно для тестов)
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()

    file_handler = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    file_handler.setLevel(level)

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    console.setLevel(logging.ERROR)

    root.addHandler(file_handler)
    root.addHandler(console)
    return path
