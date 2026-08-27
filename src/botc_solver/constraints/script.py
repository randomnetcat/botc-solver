import itertools
import typing

from z3 import *

from botc_solver.character import Character, CharacterDescriptor
from botc_solver.game_context import GameContext, GameElement


class CharacterDescriptorFactory(typing.Protocol):
    def __call__(self, game_ctx: GameContext) -> CharacterDescriptor: ...


class ScriptContext(GameElement):
    def __init__(self, game_ctx: GameContext, descriptor_fns: list[CharacterDescriptorFactory]):
        self.character_descriptors = tuple(f(game_ctx=game_ctx) for f in descriptor_fns)
        self._descriptor_by_character = {d.character(): d for d in self.character_descriptors}
        self.characters = frozenset(self._descriptor_by_character.keys())

        if len(self.characters) != len(self.character_descriptors):
            raise ValueError(
                f"Duplicate characters produced. "
                f"descriptors={self.character_descriptors!r}, "
                f"characters={self.characters!r}"
            )

    def character_descriptor_for(self, character: Character) -> CharacterDescriptor:
        return self._descriptor_by_character[character]

    def effects_for[T](self, effect_type: type[T]) -> list[T]:
        return list(itertools.chain.from_iterable(cd.effects_for(effect_type) for cd in self.character_descriptors))

    def constraints(self) -> ExprRef:
        return And(d.constraints() for d in self.character_descriptors)
