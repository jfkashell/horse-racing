"""Точка входа: python main.py [--storage sqlite|memory|postgres] [--db races.db] [--demo]

Параметры можно задать и переменными окружения (так их передаёт docker-compose):
STORAGE, DB_PATH, DATABASE_URL, LOG_DIR.
"""
import argparse
import os
from datetime import date, time

from races.cli import CLIApp
from races.exceptions import RacingError
from races.factory import get_factory
from races.hooks import HookManager, logging_hook
from races.logger import setup_logging
from races.models import Horse, Jockey, Owner, Race, Result
from races.service import RacingService


def load_demo(service: RacingService) -> None:
    if service.list_horses():
        return
    o1 = service.add_owner(Owner("Конный завод «Восход»", "Рязанская обл., с. Константиново", "+7 900 111-22-33"))
    o2 = service.add_owner(Owner("Иванов Пётр Сергеевич", "Москва, ул. Беговая, 22", "+7 900 444-55-66"))
    h1 = service.add_horse(Horse("Буран", "жеребец", 4, o1.id))
    h2 = service.add_horse(Horse("Ласточка", "кобыла", 3, o1.id))
    h3 = service.add_horse(Horse("Гром", "мерин", 5, o2.id))
    j1 = service.add_jockey(Jockey("Алексей Смирнов", 27, 84.5, "Москва"))
    j2 = service.add_jockey(Jockey("Дарья Кузнецова", 23, 78.0, "Москва"))
    j3 = service.add_jockey(Jockey("Ильдар Хасанов", 31, 91.0, "Казань"))
    r1 = service.add_race(Race(date(2026, 9, 20), time(14, 0), "Центральный Московский ипподром", "Кубок осени"))
    r2 = service.add_race(Race(date(2026, 10, 11), time(15, 30), "Центральный Московский ипподром"))
    service.add_race(Race(date(2026, 12, 13), time(13, 0), "Казанский ипподром", "Зимний приз"))
    service.add_results(r1.id, [Result(h1.id, j3.id, 1, 118.4), Result(h3.id, j1.id, 2, 119.1),
                                Result(h2.id, j2.id, 3, 120.65)])
    service.add_results(r2.id, [Result(h2.id, j3.id, 1, 97.2), Result(h1.id, j1.id, 2, 97.8)])


def main() -> None:
    parser = argparse.ArgumentParser(description="Информационная система клуба любителей скачек")
    parser.add_argument("--storage", choices=["sqlite", "memory", "postgres"],
                        default=os.getenv("STORAGE", "sqlite"))
    parser.add_argument("--db", default=os.getenv("DB_PATH", "races.db"), help="путь к файлу SQLite")
    parser.add_argument("--dsn", default=os.getenv("DATABASE_URL", ""),
                        help="строка подключения к PostgreSQL")
    parser.add_argument("--demo", action="store_true", help="заполнить пустую базу демо-данными")
    args = parser.parse_args()

    log_path = setup_logging(os.getenv("LOG_DIR", "logs"))
    hooks = HookManager()
    hooks.subscribe(RacingError, logging_hook)

    service = RacingService(get_factory(args.storage, args.db, args.dsn), hooks)
    if args.demo:
        load_demo(service)
    print(f"Хранилище: {args.storage}. Лог пишется в {log_path}")
    CLIApp(service).run()


if __name__ == "__main__":
    main()
