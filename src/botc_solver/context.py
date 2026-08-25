import dataclasses
import enum
import typing
from functools import cached_property

from botc_solver.setup import Character, CharacterDescriptor


@dataclasses.dataclass(frozen=True)
class GameContext:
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
