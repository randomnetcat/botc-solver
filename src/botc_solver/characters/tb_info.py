from z3 import *

from botc_solver.character import CharacterHeader
from botc_solver.characters import priorities
from botc_solver.characters.util import FirstNightInfoCharacterDescriptor
from botc_solver.constraints.registration import RegistrationContext
from botc_solver.game_context import GameContext


class ChefDescriptor(FirstNightInfoCharacterDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header=header, game_ctx=game_ctx, raw_read_sort=IntSort())
        self._registration_ctx = self._game_ctx[RegistrationContext]

    def _is_well_formed_read(self, read: ExprRef) -> ExprRef:
        return read >= IntVal(0)

    def _is_correct_read(self, time: ExprRef, reader: ExprRef, read: ExprRef) -> ExprRef:
        return read == Sum(
            If(
                And(
                    self._registration_ctx.player_registers_evil_at(time, p),
                    self._registration_ctx.player_registers_evil_at(time, self._player_ctx.clockwise_neighbor_of(p)),
                ),
                1,
                0,
            )
            for p in self._player_ctx.player_symbols
        )

    def _transform_read(self, read: ExprRef) -> ExprRef:
        return self._action_ctx.ReadSort.int_read(read)

    def night_priority(self, *, first_night: bool) -> int:
        return priorities.TB_INFO_PRIORITY
