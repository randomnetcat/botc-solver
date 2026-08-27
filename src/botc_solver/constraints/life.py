import abc

from z3 import *

from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import TimeContext
from botc_solver.game_context import GameContext, GameElement


class LifeEffect(abc.ABC):
    @abc.abstractmethod
    def player_killed_at(self, time: ExprRef, player: ExprRef): ...


class LifeContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._player_ctx = game_ctx[PlayerContext]
        self._time_ctx = game_ctx[TimeContext]

        self._is_killed_at = Function(
            "player_killed_at", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, BoolSort()
        )

        self._is_alive = RecFunction(
            "player_is_alive", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, BoolSort()
        )

        t = Const("t", self._time_ctx.TimeSort)
        p = Const("p", self._player_ctx.PlayerSort)

        # TODO simplifying assumption: no revival
        RecAddDefinition(
            self._is_alive,
            [t, p],
            If(t <= self._time_ctx.setup_time(), True, If(self._is_killed_at(t, p), False, self._is_alive(t - 1, p))),
        )

    def is_alive_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self._is_alive(time, player)

    def is_killed_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self._is_killed_at(time, player)

    def _death_constraint(self):
        t = Const("t", self._time_ctx.TimeSort)
        p = Const("p", self._player_ctx.PlayerSort)

        return ForAll(
            [t, p],
            self._is_killed_at(t, p)
            == Or(effect.player_killed_at(t, p) for effect in self._game_ctx.all_effects_for(LifeEffect)),
        )

    def constraints(self) -> ExprRef:
        return self._death_constraint()
