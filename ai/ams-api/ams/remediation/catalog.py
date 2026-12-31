"""What AMS can do by itself. Everything else is done by people, also when it is approved."""

from typing import Any, Protocol

from ams.actions.models import ActionKind
from ams.remediation.executor import Executor, Refused


class Command(Protocol):
    """A change that can perhaps be taken back (Command)."""

    reversible: bool

    def describe(self, target: str) -> str:
        """What people read before they approve. It comes from us and not from the AI."""

    def run(self, executor: Executor, target: str, before: dict[str, Any]) -> None: ...

    def undo(self, executor: Executor, target: str, before: dict[str, Any]) -> None: ...


class Restart:
    reversible = False

    def describe(self, target: str) -> str:
        return f"Restarts the container of {target}. It does not answer for up to two minutes."

    def run(self, executor: Executor, target: str, before: dict[str, Any]) -> None:
        executor.restart(target)


class MoreCpu:
    reversible = True

    def describe(self, target: str) -> str:
        return f"Gives {target} 50 % more CPU, without a restart. Taken back if it does not help."

    def run(self, executor: Executor, target: str, before: dict[str, Any]) -> None:
        if before["cpus"] == 0:
            raise Refused("The container has no CPU limit, so it cannot get more")
        executor.set_cpus(target, before["cpus"] * 1.5)

    def undo(self, executor: Executor, target: str, before: dict[str, Any]) -> None:
        executor.set_cpus(target, before["cpus"])


CATALOG: dict[ActionKind, Command] = {ActionKind.RESTART: Restart(), ActionKind.SCALE: MoreCpu()}
