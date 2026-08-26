import abc
import dataclasses
import enum
import typing
import z3

from functools import cached_property
from z3 import ExprRef

from botc_solver.setup import Character, CharacterDescriptor


@dataclasses.dataclass(frozen=True)
class GameConfig:
    num_players: int
    _descriptor_by_character: dict[Character, CharacterDescriptor]

    @cached_property
    def characters(self) -> frozenset[Character]:
        return frozenset(self._descriptor_by_character.keys())

    @cached_property
    def character_descriptors(self) -> tuple[CharacterDescriptor, ...]:
        return tuple(self._descriptor_by_character.values())

    def character_descriptor_for(self, character: Character) -> CharacterDescriptor:
        return self._descriptor_by_character[character]
