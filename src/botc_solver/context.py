import dataclasses
import enum
import typing

from botc_solver.setup import Character


@dataclasses.dataclass(frozen=True)
class GameContext:
    num_players: int
    characters: frozenset[Character]
