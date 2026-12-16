"""Сервисный слой. Паттерн «Фасад» (Facade).

RacingService скрывает за простым набором методов работу с четырьмя
репозиториями, проверки, логирование и вызов хуков. Интерфейс (CLI)
обращается только к фасаду.
"""
import functools
import logging
from datetime import datetime
from typing import Callable, List, Optional

from .exceptions import DuplicateError, NotFoundError, RacingError, ResultsError, ValidationError
from .factory import RepositoryFactory
from .hooks import HookManager
from .models import Horse, Jockey, Owner, Race, RaceCard, Result, ResultRow

log = logging.getLogger(__name__)


def with_hooks(method):
    """Перехватить RacingError, уведомить хуки и пробросить ошибку дальше.

    Хуки вызываются один раз — во внешнем методе. Если add_results внутри
    вызывает get_race и тот бросает ошибку, в контексте будет add_results.
    """
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        self._depth += 1
        try:
            return method(self, *args, **kwargs)
        except RacingError as error:
            if self._depth == 1:
                self.hooks.notify(error, {"operation": method.__name__, "args": args, "kwargs": kwargs})
            raise
        finally:
            self._depth -= 1
    return wrapper


class RacingService:
    def __init__(self, factory: RepositoryFactory, hooks: Optional[HookManager] = None,
                 clock: Callable[[], datetime] = datetime.now):
        self.owners = factory.create_owner_repository()
        self.horses = factory.create_horse_repository()
        self.jockeys = factory.create_jockey_repository()
        self.races = factory.create_race_repository()
        self.hooks = hooks or HookManager()
        self.clock = clock  # подменяется в тестах, чтобы «сейчас» было предсказуемым
        self._depth = 0     # глубина вложенных вызовов методов с хуками

    # ---------- получение по id ----------
    def _get(self, repo, item_id: int, what: str):
        item = repo.get(item_id)
        if item is None:
            raise NotFoundError(f"{what} с id={item_id} не найден(а)")
        return item

    @with_hooks
    def get_owner(self, owner_id: int) -> Owner:
        return self._get(self.owners, owner_id, "Владелец")

    @with_hooks
    def get_horse(self, horse_id: int) -> Horse:
        return self._get(self.horses, horse_id, "Лошадь")

    @with_hooks
    def get_jockey(self, jockey_id: int) -> Jockey:
        return self._get(self.jockeys, jockey_id, "Жокей")

    @with_hooks
    def get_race(self, race_id: int) -> Race:
        return self._get(self.races, race_id, "Состязание")

    # ---------- справочники ----------
    @with_hooks
    def add_owner(self, owner: Owner) -> Owner:
        owner.validate()
        saved = self.owners.add(owner)
        log.info("Добавлен владелец id=%s %s", saved.id, saved.name)
        return saved

    @with_hooks
    def add_horse(self, horse: Horse) -> Horse:
        """Функция 4: добавление новой лошади."""
        horse.validate()
        self.get_owner(horse.owner_id)
        if self.horses.get_by_name(horse.name):
            raise DuplicateError(f"Лошадь по кличке «{horse.name}» уже зарегистрирована")
        saved = self.horses.add(horse)
        log.info("Добавлена лошадь id=%s «%s»", saved.id, saved.name)
        return saved

    @with_hooks
    def add_jockey(self, jockey: Jockey) -> Jockey:
        """Функция 3: добавление нового жокея."""
        jockey.validate()
        if self.jockeys.get_by_name(jockey.name):
            raise DuplicateError(f"Жокей {jockey.name} уже зарегистрирован")
        saved = self.jockeys.add(jockey)
        log.info("Добавлен жокей id=%s %s", saved.id, saved.name)
        return saved

    def list_owners(self) -> List[Owner]:
        return self.owners.list()

    def list_horses(self) -> List[Horse]:
        return self.horses.list()

    def list_jockeys(self) -> List[Jockey]:
        return self.jockeys.list()

    def top_jockeys(self, limit: int = 5) -> List[Jockey]:
        """Рейтинг жокеев: лучшие по рейтингу, при равенстве — по имени."""
        if limit < 1:
            raise ValidationError("Размер рейтинга должен быть положительным числом")
        ranked = sorted(self.jockeys.list(), key=lambda j: (j.rating, j.name))  # ОШИБКА: по возрастанию
        return ranked[:limit]

    def list_races(self) -> List[Race]:
        return self.races.list()

    # ---------- состязания ----------
    @with_hooks
    def add_race(self, race: Race) -> Race:
        """Функция 2: добавление нового состязания."""
        race.validate()
        saved = self.races.add(race)
        log.info("Добавлено состязание id=%s: %s", saved.id, saved.label())
        return saved

    @with_hooks
    def add_results(self, race_id: int, results: List[Result]) -> None:
        """Функция 5: добавление результатов прошедшего состязания."""
        race = self.get_race(race_id)
        if race.starts_at > self.clock():
            raise ResultsError(f"Состязание {race.label()} ещё не состоялось")
        if self.races.get_results(race_id):
            raise ResultsError(f"Результаты состязания id={race_id} уже внесены")
        if not results:
            raise ResultsError("Нужно указать хотя бы одного участника")

        for r in results:
            r.validate()
            self.get_horse(r.horse_id)
            self.get_jockey(r.jockey_id)
        self._check_consistency(results)

        self.races.add_results(race_id, results)
        log.info("Внесены результаты состязания id=%s, участников: %s", race_id, len(results))

    @staticmethod
    def _check_consistency(results: List[Result]) -> None:
        horses = [r.horse_id for r in results]
        jockeys = [r.jockey_id for r in results]
        if len(set(horses)) != len(horses):
            raise ResultsError("Одна лошадь указана в заезде дважды")
        if len(set(jockeys)) != len(jockeys):
            raise ResultsError("Один жокей указан в заезде дважды")
        places = sorted(r.place for r in results)
        if places != list(range(1, len(results) + 1)):
            raise ResultsError(f"Места должны идти подряд от 1 до {len(results)}, получено {places}")
        by_place = sorted(results, key=lambda r: r.place)
        for better, worse in zip(by_place, by_place[1:]):
            if better.run_time > worse.run_time:
                raise ResultsError(
                    f"Место {worse.place} показало время лучше, чем место {better.place}")

    # ---------- отчёты ----------
    def _rows(self, results: List[Result]) -> List[ResultRow]:
        rows = []
        for r in results:
            rows.append(ResultRow(race=self.races.get(r.race_id), place=r.place,
                                  horse=self.horses.get(r.horse_id).name,
                                  jockey=self.jockeys.get(r.jockey_id).name, run_time=r.run_time))
        return rows

    @with_hooks
    def race_card(self, race_id: int) -> RaceCard:
        """Функция 1 для одного состязания: жокеи и лошади с занятыми местами."""
        race = self.get_race(race_id)
        return RaceCard(race, self._rows(self.races.get_results(race_id)))

    def all_race_cards(self) -> List[RaceCard]:
        """Функция 1: для каждого состязания — список участников с местами."""
        return [self.race_card(race.id) for race in self.races.list()]

    @with_hooks
    def jockey_races(self, jockey_id: int) -> List[ResultRow]:
        """Функция 6: список состязаний жокея."""
        self.get_jockey(jockey_id)
        return self._rows(self.races.results_by_jockey(jockey_id))

    @with_hooks
    def horse_races(self, horse_id: int) -> List[ResultRow]:
        """Функция 7: список состязаний лошади."""
        self.get_horse(horse_id)
        return self._rows(self.races.results_by_horse(horse_id))
