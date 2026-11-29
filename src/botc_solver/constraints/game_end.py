from z3 import *

from botc_solver.character import CharacterKind
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.life import LifeContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import TimeContext, Time
from botc_solver.game_context import GameElement, GameContext


class GameEndContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._player_ctx = game_ctx[PlayerContext]
        self._character_ctx = game_ctx[CharacterContext]
        self._life_ctx = game_ctx[LifeContext]
        self._time_ctx = game_ctx[TimeContext]

    def _good_not_won(self, time: Time):
        return Or(
            And(
                self._life_ctx.is_alive_at(time, p),
                self._character_ctx.character_kind_of(time, p) == self._character_ctx.symbol_for(CharacterKind.DEMON),
            )
            for p in self._player_ctx.player_symbols
        )

    def _evil_not_won(self, time: Time):
        return PbGe(
            [
                (self._life_ctx.is_alive_at(time, p), 1)
                for p in self._player_ctx.player_symbols
            ],
            3,
        )

    def constraints(self) -> list[ExprRef]:
        return [
            *[self._good_not_won(t) for t in self._time_ctx.normal_times()],
            *[self._evil_not_won(t) for t in self._time_ctx.normal_times()],
        ]
