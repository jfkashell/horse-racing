"""Команды консольного меню. Паттерн «Команда» (Command).

Каждое действие пользователя — отдельный объект с методом execute().
Меню (Invoker, см. app.py) не знает, что делает команда, оно только
хранит список команд и вызывает выбранную. Новая функция = новый класс,
меню менять не нужно.
"""
from abc import ABC, abstractmethod
from datetime import date, datetime, time
from typing import Callable, List

from ..exceptions import ValidationError
from ..models import HORSE_SEXES, Horse, Jockey, Owner, Race, Result, ResultRow, parse_run_time
from ..service import RacingService


class IO:
    """Ввод-вывод вынесен в объект, чтобы команды можно было тестировать."""

    def __init__(self, input_fn: Callable[[str], str] = input, output_fn: Callable[[str], None] = print):
        self.input = input_fn
        self.output = output_fn

    def ask(self, prompt: str, default: str = None) -> str:
        suffix = f" [{default}]" if default is not None else ""
        value = self.input(f"{prompt}{suffix}: ").strip()
        return value if value else (default if default is not None else "")

    def ask_int(self, prompt: str, default: int = None) -> int:
        raw = self.ask(prompt, None if default is None else str(default))
        try:
            return int(raw)
        except ValueError:
            raise ValidationError(f"«{raw}» — не целое число")

    def ask_float(self, prompt: str, default: float = None) -> float:
        raw = self.ask(prompt, None if default is None else str(default))
        try:
            return float(raw.replace(",", "."))
        except ValueError:
            raise ValidationError(f"«{raw}» — не число")

    def ask_date(self, prompt: str) -> date:
        raw = self.ask(f"{prompt} (ДД.ММ.ГГГГ)")
        try:
            return datetime.strptime(raw, "%d.%m.%Y").date()
        except ValueError:
            raise ValidationError(f"«{raw}» — не дата в формате ДД.ММ.ГГГГ")

    def ask_time(self, prompt: str) -> time:
        raw = self.ask(f"{prompt} (ЧЧ:ММ)")
        try:
            return datetime.strptime(raw, "%H:%M").time()
        except ValueError:
            raise ValidationError(f"«{raw}» — не время в формате ЧЧ:ММ")


class Command(ABC):
    title = ""

    def __init__(self, service: RacingService, io: IO):
        self.service = service
        self.io = io

    @abstractmethod
    def execute(self) -> None: ...

    def print_rows(self, rows: List[ResultRow], empty: str) -> None:
        if not rows:
            self.io.output(empty)
        for row in rows:
            self.io.output(f"{row.race.label()}: {row.place} место, {row.horse} — {row.jockey}")


class RaceCardsCommand(Command):
    title = "Состязания: жокеи и лошади с занятыми местами"

    def execute(self) -> None:
        cards = self.service.all_race_cards()
        if not cards:
            self.io.output("Состязаний пока нет.")
        for card in cards:
            self.io.output(f"[{card.race.id}] {card.race.label()}")
            if not card.rows:
                self.io.output("    результаты не внесены")
            for row in card.rows:
                self.io.output(f"    {row}")


class AddRaceCommand(Command):
    title = "Добавить состязание"

    def execute(self) -> None:
        race = Race(
            race_date=self.io.ask_date("Дата"),
            start_time=self.io.ask_time("Время начала"),
            hippodrome=self.io.ask("Ипподром"),
            title=self.io.ask("Название (необязательно)", ""),
        )
        saved = self.service.add_race(race)
        self.io.output(f"Состязание добавлено, id={saved.id}")


class AddJockeyCommand(Command):
    title = "Добавить жокея"

    def execute(self) -> None:
        jockey = Jockey(
            name=self.io.ask("Имя"),
            age=self.io.ask_int("Возраст"),
            rating=self.io.ask_float("Рейтинг (0–100)", 0.0),
            address=self.io.ask("Адрес", ""),
        )
        saved = self.service.add_jockey(jockey)
        self.io.output(f"Жокей добавлен, id={saved.id}")


class AddHorseCommand(Command):
    title = "Добавить лошадь"

    def execute(self) -> None:
        horse = Horse(
            name=self.io.ask("Кличка"),
            sex=self.io.ask(f"Пол ({'/'.join(HORSE_SEXES)})").lower(),
            age=self.io.ask_int("Возраст"),
            owner_id=self.io.ask_int("id владельца"),
        )
        saved = self.service.add_horse(horse)
        self.io.output(f"Лошадь добавлена, id={saved.id}")


class AddResultsCommand(Command):
    title = "Внести результаты прошедшего состязания"

    def execute(self) -> None:
        race_id = self.io.ask_int("id состязания")
        count = self.io.ask_int("Сколько участников")
        results = []
        for i in range(1, count + 1):
            self.io.output(f"Участник {i}:")
            results.append(Result(
                horse_id=self.io.ask_int("  id лошади"),
                jockey_id=self.io.ask_int("  id жокея"),
                place=self.io.ask_int("  Занятое место"),
                run_time=parse_run_time(self.io.ask("  Время (м:сс.сс)")),
            ))
        self.service.add_results(race_id, results)
        self.io.output("Результаты сохранены")


class JockeyRacesCommand(Command):
    title = "Состязания жокея"

    def execute(self) -> None:
        jockey = self.service.get_jockey(self.io.ask_int("id жокея"))
        self.io.output(f"Жокей {jockey.name}:")
        self.print_rows(self.service.jockey_races(jockey.id), "Жокей ещё не участвовал в состязаниях.")


class HorseRacesCommand(Command):
    title = "Состязания лошади"

    def execute(self) -> None:
        horse = self.service.get_horse(self.io.ask_int("id лошади"))
        self.io.output(f"Лошадь «{horse.name}»:")
        self.print_rows(self.service.horse_races(horse.id), "Лошадь ещё не участвовала в состязаниях.")


class ListHorsesCommand(Command):
    title = "Список лошадей"

    def execute(self) -> None:
        horses = self.service.list_horses()
        if not horses:
            self.io.output("Лошадей пока нет.")
        for h in horses:
            owner = self.service.get_owner(h.owner_id)
            self.io.output(f"{h.id}. «{h.name}», {h.sex}, {h.age} лет; владелец: {owner.name}")


class ListJockeysCommand(Command):
    title = "Список жокеев"

    def execute(self) -> None:
        jockeys = self.service.list_jockeys()
        if not jockeys:
            self.io.output("Жокеев пока нет.")
        for j in jockeys:
            self.io.output(f"{j.id}. {j.name}, {j.age} лет, рейтинг {j.rating:g}")


class ListOwnersCommand(Command):
    title = "Список владельцев"

    def execute(self) -> None:
        owners = self.service.list_owners()
        if not owners:
            self.io.output("Владельцев пока нет.")
        for o in owners:
            self.io.output(f"{o.id}. {o.name}, {o.address}, тел. {o.phone}")


class AddOwnerCommand(Command):
    title = "Добавить владельца"

    def execute(self) -> None:
        owner = Owner(name=self.io.ask("Имя"), address=self.io.ask("Адрес", ""),
                      phone=self.io.ask("Телефон", ""))
        saved = self.service.add_owner(owner)
        self.io.output(f"Владелец добавлен, id={saved.id}")


class TopJockeysCommand(Command):
    title = "Рейтинг жокеев (топ)"

    def execute(self) -> None:
        limit = self.io.ask_int("Сколько жокеев показать", 5)
        jockeys = self.service.top_jockeys(limit)
        if not jockeys:
            self.io.output("Жокеев пока нет.")
        for place, j in enumerate(jockeys, 1):
            self.io.output(f"{place}. {j.name} — рейтинг {j.rating:g}")


ALL_COMMANDS = [
    RaceCardsCommand, AddRaceCommand, AddJockeyCommand, AddHorseCommand, AddResultsCommand,
    JockeyRacesCommand, HorseRacesCommand,
    ListHorsesCommand, ListJockeysCommand, ListOwnersCommand, AddOwnerCommand,
    TopJockeysCommand,
]
