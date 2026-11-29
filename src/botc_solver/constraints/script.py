import dataclasses
import functools
import itertools
import typing

from z3 import *

from botc_solver.character import Character
from botc_solver.character_descriptor import CharacterDescriptor, CharacterHeader
from botc_solver.game_context import GameContext, GameElement


@dataclasses.dataclass(frozen=True)
class _LateInitState:
    character_descriptors: tuple[CharacterDescriptor, ...]
    descriptor_by_character: dict[Character, CharacterDescriptor]


class ScriptContext(GameElement):
    def __init__(self, game_ctx: GameContext, headers: list[CharacterHeader]):
        self._game_ctx = game_ctx
        self._headers = list(headers)
        self._header_by_character = {h.character(): h for h in self._headers}
        self._characters = frozenset(self._header_by_character.keys())

        if len(self._characters) != len(self._headers):
            raise ValueError(f"Duplicate characters produced. headers={self._headers!r}characters={self._characters!r}")

    @functools.cached_property
    def _late_state(self):
        # CharacterDescriptors can only be constructed once we have access to everything in GameContext, so we have
        # to cache them on first use rather than computing them in __init__.
        descriptor_by_character = {k: h.descriptor(self._game_ctx) for k, h in self._header_by_character.items()}

        return _LateInitState(
            descriptor_by_character=descriptor_by_character,
            character_descriptors=tuple(descriptor_by_character.values()),
        )

    def characters(self) -> frozenset[Character]:
        return self._characters

    def character_descriptors(self) -> tuple[CharacterDescriptor, ...]:
        return self._late_state.character_descriptors

    def character_descriptor_for(self, character: Character) -> CharacterDescriptor:
        return self._late_state.descriptor_by_character[character]

    def effects_for[T](self, effect_type: type[T]) -> list[T]:
        return list(
            itertools.chain.from_iterable(cd.effects_for(effect_type) for cd in self._late_state.character_descriptors)
        )

    def constraints(self) -> list[ExprRef]:
        return list(itertools.chain.from_iterable(d.constraints() for d in self._late_state.character_descriptors))
