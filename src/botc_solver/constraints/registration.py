from z3 import *

from botc_solver.character import Alignment
from botc_solver.constraints.alignment import AlignmentContext
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.script import ScriptContext
from botc_solver.constraints.time import Time, TimeContext
from botc_solver.game_context import GameContext, GameElement


class RegistrationContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._script_ctx = game_ctx[ScriptContext]
        self._time_ctx = game_ctx[TimeContext]
        self._player_ctx = game_ctx[PlayerContext]
        self._character_ctx = game_ctx[CharacterContext]
        self._alignment_ctx = game_ctx[AlignmentContext]

        self._character_registers_as = Function(
            "character_registers_as",
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self._character_ctx.CharacterSort,
        )

        self._alignment_registers_as = Function(
            "alignment_registers_as",
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self._alignment_ctx.AlignmentSort,
        )

    def player_registered_character_at(self, time: Time, player: ExprRef) -> ExprRef:
        return self._character_registers_as(time, player)

    def player_registered_alignment_at(self, time: Time, player: ExprRef) -> ExprRef:
        return self._alignment_registers_as(time, player)

    def player_registers_evil_at(self, time: Time, player: ExprRef) -> ExprRef:
        return self.player_registered_alignment_at(time, player) == self._alignment_ctx.symbol_for(Alignment.EVIL)

    def constraints(self) -> list[ExprRef]:
        p = Const("p", self._player_ctx.PlayerSort)

        return [
            ForAll(
                [p],
                And(
                    # TODO fix simplifying assumption: a character cannot cause a different player to misregister
                    Implies(
                        self._character_ctx.character_of(t, p)
                        == self._character_ctx.character_symbol_for(descriptor.character()),
                        And(
                            descriptor.can_register_as(
                                time=t, player=p, character=self.player_registered_character_at(t, p)
                            ),
                            descriptor.can_alignment_register_as(
                                time=t, player=p, alignment=self.player_registered_alignment_at(t, p)
                            ),
                        ),
                    )
                    for descriptor in self._script_ctx.character_descriptors()
                ),
            )
            for t in self._time_ctx.valid_times()
        ]
