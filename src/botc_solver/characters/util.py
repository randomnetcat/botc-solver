import typing

from z3 import *

from botc_solver.character import Character, CharacterDescriptor, CharacterHeader, CharacterKind
from botc_solver.constraints.time import NightEffect, NightStep, TimeContext
from botc_solver.game_context import GameContext


class DescriptorFactory(typing.Protocol):
    def __call__(self, *, header: CharacterHeader, game_ctx: GameContext) -> CharacterDescriptor: ...


class CommonHeader(CharacterHeader):
    def __init__(self, character: Character, kind: CharacterKind, descriptor_fn: DescriptorFactory):
        super().__init__()
        self._character = character
        self._kind = kind
        self._descriptor_fn = descriptor_fn

    def character(self) -> Character:
        return self._character

    def kind(self) -> CharacterKind:
        return self._kind

    def descriptor(self, game_ctx: GameContext) -> CharacterDescriptor:
        return self._descriptor_fn(header=self, game_ctx=game_ctx)


class CommonDescriptor(CharacterDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(game_ctx=game_ctx)
        self._header = header

    def header(self) -> CharacterHeader:
        return self._header


class NightCharacterDescriptorMixin(CharacterDescriptor, NightEffect):
    def _is_time_for_step(self, time: ExprRef, step: int):
        return self._game_ctx[TimeContext].is_time_for_night_step(
            time, NightStep(character=self.character(), index=step)
        )
