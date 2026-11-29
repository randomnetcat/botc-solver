import abc

from z3 import *

from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import Time, TimeContext
from botc_solver.game_context import GameContext, GameElement


class LifeEffect(abc.ABC):
    @abc.abstractmethod
    def player_killed_at(self, time: Time, player: ExprRef): ...


class LifeContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._player_ctx = game_ctx[PlayerContext]
        self._time_ctx = game_ctx[TimeContext]

        self._is_alive = Function("player_is_alive", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, BoolSort())

        self._defined = False

    def _living_neighbor_of(self, time, base, backwards_step):
        to_check = backwards_step(base)
        expr = base

        for i in range(self._player_ctx.num_players):
            expr = If(self.is_alive_at(time, to_check), to_check, expr)
            to_check = backwards_step(base)

        return expr

    def is_alive_at(self, time: Time, player: ExprRef) -> ExprRef:
        return self._is_alive(self._time_ctx.clamp_time(time), player)

    def is_killed_at(self, time: Time, player: ExprRef) -> ExprRef:
        return And(
            self._time_ctx.is_normal_time(time),
            Or(effect.player_killed_at(time, player) for effect in self._game_ctx.all_effects_for(LifeEffect)),
        )

    def clockwise_living_neighbor_of(self, time: Time, player: ExprRef):
        return self._living_neighbor_of(
            self._time_ctx.clamp_time(time), player, backwards_step=self._player_ctx.counterclockwise_neighbor_of
        )

    def counterclockwise_living_neighbor_of(self, time: Time, player: ExprRef):
        return self._living_neighbor_of(
            self._time_ctx.clamp_time(time), player, backwards_step=self._player_ctx.clockwise_neighbor_of
        )

    def living_player_count_at(self, time: Time) -> ExprRef:
        return Sum(If(self.is_alive_at(time, p), 1, 0) for p in self._player_ctx.player_symbols)

    def _life_at_setup_constraints(self):
        return [self._is_alive(self._time_ctx.setup_time(), p) for p in self._player_ctx.player_symbols]

    def _life_change_constraints(self):
        return [
            self._is_alive(t, p) == If(self.is_killed_at(t, p), False, self._is_alive(t - 1, p))
            for p in self._player_ctx.player_symbols
            for t in self._time_ctx.normal_times()
        ]

    def constraints(self) -> list[ExprRef]:
        return [
            *self._life_at_setup_constraints(),
            *self._life_change_constraints(),
        ]
