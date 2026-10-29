"""Модели предметной области."""
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import List, Optional

from .exceptions import ValidationError

HORSE_SEXES = ("жеребец", "кобыла", "мерин")


def parse_run_time(text: str) -> float:
    """Время в заезде «м:сс.сс» или «сс.сс» -> секунды."""
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d{1,2}(?:[.,]\d+)?)\s*", text or "")
    if not m:
        raise ValidationError(f"Время «{text}» должно быть в формате м:сс.сс")
    minutes = int(m.group(1) or 0)
    seconds = float(m.group(2).replace(",", "."))
    if m.group(1) is not None and seconds >= 60:
        raise ValidationError(f"Секунд не может быть {seconds}")
    return round(minutes * 60 + seconds, 2)


def format_run_time(seconds: float) -> str:
    minutes, sec = divmod(seconds, 60)
    return f"{int(minutes)}:{sec:05.2f}"


@dataclass
class Owner:
    name: str
    address: str = ""
    phone: str = ""
    id: Optional[int] = None

    def validate(self) -> None:
        if not self.name or not self.name.strip():
            raise ValidationError("Имя владельца не может быть пустым")
        if self.phone and not re.fullmatch(r"[+\d][\d\s()-]{4,}", self.phone):
            raise ValidationError(f"Некорректный телефон: {self.phone}")


@dataclass
class Horse:
    name: str          # кличка
    sex: str
    age: int
    owner_id: int
    id: Optional[int] = None

    def validate(self) -> None:
        if not self.name or not self.name.strip():
            raise ValidationError("Кличка лошади не может быть пустой")
        if self.sex not in HORSE_SEXES:
            raise ValidationError(f"Пол лошади должен быть одним из: {', '.join(HORSE_SEXES)}")
        if not 2 <= self.age <= 30:
            raise ValidationError(f"Возраст лошади {self.age} вне допустимого диапазона 2–30 лет")


@dataclass
class Jockey:
    name: str
    age: int
    rating: float = 0.0
    address: str = ""
    id: Optional[int] = None

    def validate(self) -> None:
        if not self.name or not self.name.strip():
            raise ValidationError("Имя жокея не может быть пустым")
        if not 16 <= self.age <= 80:
            raise ValidationError(f"Возраст жокея {self.age} вне допустимого диапазона 16–80 лет")
        if not 0 <= self.rating <= 100:
            raise ValidationError("Рейтинг жокея должен быть от 0 до 100")


@dataclass
class Race:
    """Состязание (скачки)."""
    race_date: date
    start_time: time
    hippodrome: str
    title: str = ""     # название, если есть
    id: Optional[int] = None

    @property
    def starts_at(self) -> datetime:
        return datetime.combine(self.race_date, self.start_time)

    def validate(self) -> None:
        if not self.hippodrome or not self.hippodrome.strip():
            raise ValidationError("Нужно указать ипподром")

    def label(self) -> str:
        name = f"«{self.title}» " if self.title else ""
        return f"{name}{self.race_date:%d.%m.%Y} {self.start_time:%H:%M}, {self.hippodrome}"


@dataclass
class Result:
    """Результат одной пары «лошадь + жокей» в заезде."""
    horse_id: int
    jockey_id: int
    place: int
    run_time: float  # секунды
    race_id: Optional[int] = None

    def validate(self) -> None:
        if self.place < 1:
            raise ValidationError("Занятое место должно быть не меньше 1")
        if self.run_time <= 0:
            raise ValidationError("Время в заезде должно быть больше нуля")


@dataclass
class ResultRow:
    """Строка отчёта: результат с именами вместо идентификаторов."""
    race: Race
    place: int
    horse: str
    jockey: str
    run_time: float

    def __str__(self) -> str:
        return f"{self.place}. {self.horse} — {self.jockey}, {format_run_time(self.run_time)}"


@dataclass
class RaceCard:
    """Состязание вместе с таблицей результатов (функция 1)."""
    race: Race
    rows: List[ResultRow] = field(default_factory=list)
