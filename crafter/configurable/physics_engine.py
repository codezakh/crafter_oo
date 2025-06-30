from typing import Protocol
from ..state_export import WorldState
from typing import Type
from dataclasses import dataclass


@dataclass
class Event:
    pass


class WorldLaw(Protocol):
    def scope(self, state: WorldState, action: str) -> bool:
        """Return true if the law is applicable to the given state and action."""
        ...

    def apply(self, state: WorldState, action: str) -> tuple[WorldState, Event]:
        """Apply the law to the given state and action."""
        ...

    def likelihood(
        self, state: WorldState, action: str, next_state: WorldState
    ) -> float:
        """Return the likelihood of the next state being reached given the current state and action."""
        ...
