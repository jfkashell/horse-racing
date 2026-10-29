"""Реализация репозиториев в оперативной памяти.

Используется в модульных тестах и для быстрого запуска без базы данных.
Сервис не замечает подмены, потому что работает через интерфейсы из base.py.
"""
import copy
from typing import Dict, List, Optional

from ..models import Horse, Jockey, Owner, Race, Result
from .base import HorseRepository, JockeyRepository, OwnerRepository, RaceRepository


class _InMemoryBase:
    def __init__(self) -> None:
        self._items: Dict[int, object] = {}
        self._next_id = 1

    def add(self, item):
        item.id = self._next_id
        self._next_id += 1
        self._items[item.id] = copy.deepcopy(item)
        return item

    def get(self, item_id: int):
        item = self._items.get(item_id)
        return copy.deepcopy(item) if item else None

    def list(self) -> list:
        return [copy.deepcopy(i) for i in self._items.values()]

    def get_by_name(self, name: str):
        for item in self._items.values():
            if item.name == name:
                return copy.deepcopy(item)
        return None


class InMemoryOwnerRepository(_InMemoryBase, OwnerRepository):
    pass


class InMemoryHorseRepository(_InMemoryBase, HorseRepository):
    pass


class InMemoryJockeyRepository(_InMemoryBase, JockeyRepository):
    pass


class InMemoryRaceRepository(_InMemoryBase, RaceRepository):
    def __init__(self) -> None:
        super().__init__()
        self._results: List[Result] = []

    def list(self) -> List[Race]:
        return sorted(super().list(), key=lambda r: (r.starts_at, r.id))

    def add_results(self, race_id: int, results: List[Result]) -> None:
        for r in results:
            saved = copy.deepcopy(r)
            saved.race_id = race_id
            self._results.append(saved)

    def _select(self, predicate) -> List[Result]:
        chosen = [copy.deepcopy(r) for r in self._results if predicate(r)]
        return sorted(chosen, key=lambda r: (self._items[r.race_id].starts_at, r.place))

    def get_results(self, race_id: int) -> List[Result]:
        return self._select(lambda r: r.race_id == race_id)

    def results_by_jockey(self, jockey_id: int) -> List[Result]:
        return self._select(lambda r: r.jockey_id == jockey_id)

    def results_by_horse(self, horse_id: int) -> List[Result]:
        return self._select(lambda r: r.horse_id == horse_id)
