from z3 import *

from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.script import ScriptContext
from botc_solver.constraints.time import TimeContext
from botc_solver.game_context import GameContext, GameElement


class RegistrationContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._script_ctx = game_ctx[ScriptContext]
        self._time_ctx = game_ctx[TimeContext]
        self._player_ctx = game_ctx[PlayerContext]
        self._character_ctx = game_ctx[CharacterContext]

        self._character_registers_as = Function(
            "character_registers_as",
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self._character_ctx.CharacterSort,
        )

    def player_registered_character_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self._character_registers_as(time, player)

    def constraints(self) -> ExprRef:
        t = Const("t", self._time_ctx.TimeSort)
        p = Const("p", self._player_ctx.PlayerSort)

        return ForAll(
            [t, p],
            And(
                # TODO fix simplifying assumption: a character cannot cause a different player to misregister
                Implies(
                    self._character_ctx.character_of(t, p) == self._character_ctx.symbol_for(descriptor.character()),
                    descriptor.can_register_as(
                        time=t,
                        character=self.player_registered_character_at(t, p),
                    ),
                )
                for descriptor in self._script_ctx.character_descriptors()
            ),
        )
