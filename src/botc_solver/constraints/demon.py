from z3 import *

from botc_solver.constraints.life import LifeEffect
from botc_solver.game_context import GameContext, GameElement


class DemonEffect:
    def attempted_demon_kill_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return BoolVal(False)

    def player_safe_from_demon_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return BoolVal(False)


class DemonContext(GameElement, LifeEffect):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx

    def attempted_demon_kill_at(self, time: ExprRef, player: ExprRef):
        return Or(
            effect.attempted_demon_kill_at(time, player) for effect in self._game_ctx.all_effects_for(DemonEffect)
        )

    def player_safe_from_demon_at(self, time: ExprRef, player: ExprRef):
        return Or(
            effect.player_safe_from_demon_at(time, player) for effect in self._game_ctx.all_effects_for(DemonEffect)
        )

    def player_killed_at(self, time: ExprRef, player: ExprRef):
        return And(self.attempted_demon_kill_at(time, player), Not(self.player_safe_from_demon_at(time, player)))

    def constraints(self) -> ExprRef:
        return BoolVal(True)
