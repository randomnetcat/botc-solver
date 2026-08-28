import dataclasses
import functools
import itertools
import typing

from z3 import *

from botc_solver.character import Character, CharacterDescriptor
from botc_solver.game_context import GameContext, GameElement


class CharacterDescriptorFactory(typing.Protocol):
    def __call__(self, game_ctx: GameContext) -> CharacterDescriptor: ...


@dataclasses.dataclass(frozen=True)
class _LateInitState:
    character_descriptors: tuple[CharacterDescriptor, ...]
    descriptor_by_character: dict[Character, CharacterDescriptor]
    characters: frozenset[Character]

    def __post_init__(self):
        if len(self.characters) != len(self.character_descriptors):
            raise ValueError(
                f"Duplicate characters produced. "
                f"descriptors={self.character_descriptors!r}, "
                f"characters={self.characters!r}"
            )


class ScriptContext(GameElement):
    def __init__(self, game_ctx: GameContext, descriptor_fns: list[CharacterDescriptorFactory]):
        self._game_ctx = game_ctx
        self._descriptor_fns = list(descriptor_fns)

    @functools.cached_property
    def _late_state(self):
        # CharacterDescriptors can only be constructed once we have access to everything in GameContext, so we have
        # to cache them on first use rather than computing them in __init__.
        character_descriptors = tuple(f(game_ctx=self._game_ctx) for f in self._descriptor_fns)
        descriptor_by_character = {d.character(): d for d in character_descriptors}
        characters = frozenset(descriptor_by_character.keys())

        return _LateInitState(
            character_descriptors=character_descriptors,
            descriptor_by_character=descriptor_by_character,
            characters=characters,
        )

    def characters(self) -> frozenset[Character]:
        return self._late_state.characters

    def character_descriptors(self) -> tuple[CharacterDescriptor, ...]:
        return self._late_state.character_descriptors

    def character_descriptor_for(self, character: Character) -> CharacterDescriptor:
        return self._late_state.descriptor_by_character[character]

    def effects_for[T](self, effect_type: type[T]) -> list[T]:
        return list(
            itertools.chain.from_iterable(cd.effects_for(effect_type) for cd in self._late_state.character_descriptors)
        )

    def constraints(self) -> ExprRef:
        return And(d.constraints() for d in self._late_state.character_descriptors)
