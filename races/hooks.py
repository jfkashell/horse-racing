"""Хуки на пользовательские исключительные ситуации.

Паттерн «Наблюдатель» (Observer): HookManager — издатель, функции-хуки —
подписчики. Когда сервис ловит RacingError, он уведомляет всех
подписчиков, подписанных на этот тип исключения (или на его предков).
"""
import logging
from typing import Callable, Dict, List, Type

from .exceptions import RacingError

Hook = Callable[[RacingError, dict], None]

log = logging.getLogger(__name__)


class HookManager:
    def __init__(self) -> None:
        self._hooks: Dict[Type[RacingError], List[Hook]] = {}

    def subscribe(self, exc_type: Type[RacingError], hook: Hook) -> None:
        self._hooks.setdefault(exc_type, []).append(hook)

    def unsubscribe(self, exc_type: Type[RacingError], hook: Hook) -> None:
        if hook in self._hooks.get(exc_type, []):
            self._hooks[exc_type].remove(hook)

    def notify(self, error: RacingError, context: dict = None) -> int:
        """Вызвать все хуки, подходящие под тип ошибки. Возвращает число вызванных."""
        context = context or {}
        called = 0
        # MRO даёт порядок от конкретного класса к базовым
        for exc_type in type(error).__mro__:
            for hook in self._hooks.get(exc_type, []):
                try:
                    hook(error, context)
                    called += 1
                except Exception:  # хук не должен ронять приложение
                    log.exception("Ошибка внутри хука %r", hook)
        return called


def logging_hook(error: RacingError, context: dict) -> None:
    """Стандартный хук: записать пользовательскую ошибку в лог."""
    log.warning("%s: %s | контекст=%s", type(error).__name__, error, context)
