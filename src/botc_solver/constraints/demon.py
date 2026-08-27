from z3 import *

from botc_solver.constraints.life import LifeAlteringElement
from botc_solver.game_context import GameElement, GameContext

class DemonContext(GameElement, LifeAlteringElement):
    def __init__(self, game_ctx: GameContext):
        self._game_config = game_ctx.game_config

    def attempted_demon_kill_at(self, time: ExprRef, player: ExprRef):
        return Or(
            descriptor.attempted_demon_kill_at(time, player)
            for descriptor in self._game_config.character_descriptors
        )

    def player_safe_from_demon_at(self, time: ExprRef, player: ExprRef):
        return Or(
            descriptor.player_safe_from_demon_at(time, player)
            for descriptor in self._game_config.character_descriptors
        )

    def player_killed_at(self, time: ExprRef, player: ExprRef):
        return And(self.attempted_demon_kill_at(time, player), Not(self.player_safe_from_demon_at(time, player)))

    def constraints(self) -> ExprRef:
        return BoolVal(True)
