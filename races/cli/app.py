"""Консольное меню (Invoker для паттерна «Команда»)."""
import logging

from ..exceptions import RacingError
from ..service import RacingService
from .commands import ALL_COMMANDS, IO

log = logging.getLogger(__name__)


class CLIApp:
    def __init__(self, service: RacingService, io: IO = None):
        self.io = io or IO()
        self.commands = [cmd(service, self.io) for cmd in ALL_COMMANDS]

    def menu(self) -> str:
        lines = ["", "=== Скачки ==="]
        lines += [f"{i}. {c.title}" for i, c in enumerate(self.commands, 1)]
        lines.append("0. Выход")
        return "\n".join(lines)

    def run_once(self, choice: str) -> bool:
        """Выполнить один пункт меню. Возвращает False, если нужно выйти."""
        if choice == "0":
            return False
        if not choice.isdigit() or not 1 <= int(choice) <= len(self.commands):
            self.io.output("Нет такого пункта меню")
            return True
        command = self.commands[int(choice) - 1]
        try:
            command.execute()
        except (EOFError, KeyboardInterrupt):
            raise  # конец ввода или Ctrl+C — выходим из программы, а не считаем это ошибкой
        except RacingError as error:
            # ошибки из сервиса уже переданы хукам, здесь только сообщение пользователю
            self.io.output(f"Ошибка: {error}")
        except Exception:
            log.exception("Непредвиденная ошибка в команде %s", type(command).__name__)
            self.io.output("Непредвиденная ошибка, подробности в logs/races.log")
        return True

    def run(self) -> None:
        log.info("Приложение запущено")
        try:
            while True:
                self.io.output(self.menu())
                if not self.run_once(self.io.ask("Выберите пункт")):
                    break
        except (EOFError, KeyboardInterrupt):
            self.io.output("")
        log.info("Приложение завершено")
