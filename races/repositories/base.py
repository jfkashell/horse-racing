"""Абстрактные репозитории (паттерн «Репозиторий», Фаулер).

Сервис работает только с этими интерфейсами и не знает, где лежат данные:
в SQLite, в памяти или в другой СУБД. Это и делает проект расширяемым.
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from ..models import Horse, Jockey, Owner, Race, Result


class OwnerRepository(ABC):
    @abstractmethod
    def add(self, owner: Owner) -> Owner: ...

    @abstractmethod
    def get(self, owner_id: int) -> Optional[Owner]: ...

    @abstractmethod
    def list(self) -> List[Owner]: ...


class HorseRepository(ABC):
    @abstractmethod
    def add(self, horse: Horse) -> Horse: ...

    @abstractmethod
    def get(self, horse_id: int) -> Optional[Horse]: ...

    @abstractmethod
    def get_by_name(self, name: str) -> Optional[Horse]: ...

    @abstractmethod
    def list(self) -> List[Horse]: ...


class JockeyRepository(ABC):
    @abstractmethod
    def add(self, jockey: Jockey) -> Jockey: ...

    @abstractmethod
    def get(self, jockey_id: int) -> Optional[Jockey]: ...

    @abstractmethod
    def get_by_name(self, name: str) -> Optional[Jockey]: ...

    @abstractmethod
    def list(self) -> List[Jockey]: ...


class RaceRepository(ABC):
    """Состязания и их результаты."""

    @abstractmethod
    def add(self, race: Race) -> Race: ...

    @abstractmethod
    def get(self, race_id: int) -> Optional[Race]: ...

    @abstractmethod
    def list(self) -> List[Race]:
        """Все состязания в хронологическом порядке."""

    @abstractmethod
    def add_results(self, race_id: int, results: List[Result]) -> None:
        """Сохранить все результаты заезда разом (всё или ничего)."""

    @abstractmethod
    def get_results(self, race_id: int) -> List[Result]:
        """Результаты заезда по возрастанию места."""

    @abstractmethod
    def results_by_jockey(self, jockey_id: int) -> List[Result]: ...

    @abstractmethod
    def results_by_horse(self, horse_id: int) -> List[Result]: ...
