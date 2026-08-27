import abc

from z3 import *

from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import TimeContext
from botc_solver.game_context import GameElement, GameContext


class LifeAlteringElement(abc.ABC):
    @abc.abstractmethod
    def player_killed_at(self, time: ExprRef, player: ExprRef): ...


class LifeContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._player_ctx = game_ctx[PlayerContext]
        self._time_ctx = game_ctx[TimeContext]

        self._is_alive = Function("player_is_alive", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, BoolSort())
        self._is_killed_at = Function(
            "player_is_alive", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, BoolSort()
        )

    def is_alive_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self._is_alive(time, player)

    def is_killed_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self._is_killed_at(time, player)

    def _life_constraint(self):
        t = Const("t", self._time_ctx.TimeSort)
        p = Const("p", self._player_ctx.PlayerSort)

        setup_time = self._time_ctx.setup_time()

        return And(
            ForAll([p], self.is_alive_at(setup_time, p)),
            ForAll(
                [t, p],
                Implies(
                    t > setup_time,
                    self.is_alive_at(t, p) == If(self._is_killed_at(t, p), False, self.is_alive_at(t - 1, p)),
                ),
            ),
        )

    def _death_constraint(self):
        t = Const("t", self._time_ctx.TimeSort)
        p = Const("p", self._player_ctx.PlayerSort)

        return ForAll(
            [t, p],
            self._is_killed_at(t, p)
            == Or(element.player_killed_at(t, p) for element in self._game_ctx.all_elements_for(LifeAlteringElement)),
        )

    def constraints(self) -> ExprRef:
        return And(
            self._life_constraint(),
            self._death_constraint(),
        )
