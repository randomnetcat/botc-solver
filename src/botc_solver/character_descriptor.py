import abc
from abc import abstractmethod

from z3 import *

from botc_solver.character import Character, CharacterKind, character_kind_alignment
from botc_solver.constraints.time import Time
from botc_solver.game_context import GameContext


class CharacterHeader(abc.ABC):
    @abstractmethod
    def character(self) -> Character: ...

    @abstractmethod
    def kind(self) -> CharacterKind: ...

    @abstractmethod
    def descriptor(self, game_ctx: GameContext) -> CharacterDescriptor: ...


class CharacterDescriptor(abc.ABC):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx

    @abstractmethod
    def header(self) -> CharacterHeader: ...

    def character(self) -> Character:
        return self.header().character()

    def kind(self):
        return self.header().kind()

    def effects_for[T](self, effect_type: type[T]) -> list[T]:
        if isinstance(self, effect_type):
            return [self]

        return []

    def eligible_believed_characters(self) -> list[Character]:
        return [self.character()]

    def can_register_as(self, time: Time, player: ExprRef, character: ExprRef) -> ExprRef:
        from botc_solver.constraints.characters import CharacterContext

        return character == self._game_ctx[CharacterContext].character_symbol_for(self.character())

    def can_alignment_register_as(self, time: Time, player: ExprRef, alignment: ExprRef) -> ExprRef:
        from botc_solver.constraints.alignment import AlignmentContext

        return alignment == self._game_ctx[AlignmentContext].symbol_for(character_kind_alignment(self.kind()))

    def ability_survives_death(self) -> bool:
        return False

    def constraints(self) -> list[ExprRef]:
        return []
