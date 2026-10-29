import unittest
from unittest.mock import Mock

from races.exceptions import NotFoundError, RacingError, ValidationError
from races.hooks import HookManager


class HookManagerTest(unittest.TestCase):
    def setUp(self):
        self.hooks = HookManager()

    def test_specific_hook_called_for_its_type(self):
        hook = Mock()
        self.hooks.subscribe(NotFoundError, hook)
        self.assertEqual(self.hooks.notify(NotFoundError("нет")), 1)
        hook.assert_called_once()

    def test_specific_hook_not_called_for_other_type(self):
        hook = Mock()
        self.hooks.subscribe(NotFoundError, hook)
        self.hooks.notify(ValidationError("плохо"))
        hook.assert_not_called()

    def test_base_hook_receives_all_subclasses(self):
        hook = Mock()
        self.hooks.subscribe(RacingError, hook)
        self.hooks.notify(NotFoundError("1"))
        self.hooks.notify(ValidationError("2"))
        self.assertEqual(hook.call_count, 2)

    def test_context_is_passed_to_hook(self):
        hook = Mock()
        self.hooks.subscribe(RacingError, hook)
        self.hooks.notify(RacingError("x"), {"operation": "add_horse"})
        self.assertEqual(hook.call_args.args[1], {"operation": "add_horse"})

    def test_failing_hook_does_not_stop_others(self):
        broken = Mock(side_effect=RuntimeError("сломался"))
        healthy = Mock()
        self.hooks.subscribe(RacingError, broken)
        self.hooks.subscribe(RacingError, healthy)
        with self.assertLogs("races.hooks", level="ERROR"):
            self.hooks.notify(RacingError("x"))
        healthy.assert_called_once()

    def test_unsubscribe(self):
        hook = Mock()
        self.hooks.subscribe(RacingError, hook)
        self.hooks.unsubscribe(RacingError, hook)
        self.hooks.notify(RacingError("x"))
        hook.assert_not_called()


if __name__ == "__main__":
    unittest.main()
