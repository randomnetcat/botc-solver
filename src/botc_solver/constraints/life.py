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

        self._is_alive = Function("player_is_alive", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, BoolSort())

        self._defined = False

    def _define_fns(self):
        if self._defined:
            return

        self._clockwise_living_neighbor = self._make_living_neighbor_fn(
            "clockwise_living_neighbor", self._player_ctx.clockwise_neighbor_of
        )

        self._counterclockwise_living_neighbor = self._make_living_neighbor_fn(
            "counterclockwise_living_neighbor", self._player_ctx.counterclockwise_neighbor_of
        )

        self._defined = True

    def _make_living_neighbor_fn(self, name: str, step):
        fn = RecFunction(
            name,
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self._player_ctx.PlayerSort,
            self._player_ctx.PlayerSort,
        )

        time = Const("time", self._time_ctx.TimeSort)
        base = Const("base", self._player_ctx.PlayerSort)
        to_check = Const("to_check", self._player_ctx.PlayerSort)

        RecAddDefinition(
            fn,
            [time, base, to_check],
            If(
                base == to_check,
                base,
                If(
                    self._is_alive(time, to_check),
                    to_check,
                    fn(time, base, step(to_check)),
                ),
            ),
        )

        return fn

    def is_alive_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        self._define_fns()
        return self._is_alive(time, player)

    def is_killed_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return Or(effect.player_killed_at(time, player) for effect in self._game_ctx.all_effects_for(LifeEffect))

    def clockwise_living_neighbor_of(self, time: ExprRef, player: ExprRef):
        self._define_fns()
        return self._player_ctx.clockwise_neighbor_of(player)

    def counterclockwise_living_neighbor_of(self, time: ExprRef, player: ExprRef):
        self._define_fns()
        return self._player_ctx.counterclockwise_neighbor_of(player)

    def _life_constraint(self):
        t = Const("t", self._time_ctx.TimeSort)
        p = Const("p", self._player_ctx.PlayerSort)

        return And(
            ForAll(
                [t, p],
                self._is_alive(t, p)
                == If(
                    t <= self._time_ctx.setup_time(),
                    True,
                    If(
                        t >= self._time_ctx.current_time(),
                        False,
                        If(
                            self.is_killed_at(t, p),
                            False,
                            self._is_alive(t - 1, p),
                        ),
                    ),
                ),
                patterns=[self._is_alive(t, p)],
                # TODO lol
                weight=0,
            )
        )

    def constraints(self) -> list[ExprRef]:
        self._define_fns()
        return [self._life_constraint()]
