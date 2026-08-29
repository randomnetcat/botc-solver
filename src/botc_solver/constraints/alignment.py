from z3 import *

from botc_solver.character import Alignment, CharacterKind, character_kind_alignment
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.game_context import GameContext, GameElement


class AlignmentContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx

        self._player_ctx = self._game_ctx[PlayerContext]
        self._character_ctx = self._game_ctx[CharacterContext]

        self.AlignmentSort, (self.good_symbol, self.evil_symbol) = EnumSort("Alignment", ["good", "evil"])

        self._symbol_for = {Alignment.GOOD: self.good_symbol, Alignment.EVIL: self.evil_symbol}

    def symbol_for(self, alignment: Alignment) -> ExprRef:
        return self._symbol_for[alignment]

    def player_alignment(self, time: ExprRef, player: ExprRef) -> ExprRef:
        player_kind = self._character_ctx.character_kind_of(time, player)

        # This default should be unreachable, but we'll just assume that it's GOOD.
        # TODO simplifying assumption: Travelers don't exist
        value = self.good_symbol

        for kind in CharacterKind:
            value = If(
                player_kind == self._character_ctx.symbol_for(kind),
                self.symbol_for(character_kind_alignment(kind)),
                value,
            )

        return value

    def is_good(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self.player_alignment(time, player) == self.good_symbol

    def is_evil(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self.player_alignment(time, player) == self.evil_symbol

    def constraints(self) -> ExprRef:
        return BoolVal(True)
