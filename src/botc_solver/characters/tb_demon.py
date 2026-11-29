from z3 import *

from botc_solver.character import Character
from botc_solver.character_descriptor import CharacterHeader
from botc_solver.characters import priorities
from botc_solver.characters.util import CommonDescriptor, NightCharacterDescriptorMixin
from botc_solver.constraints.abilities import AbilityContext
from botc_solver.constraints.characters import SetupEffect, CharacterContext
from botc_solver.constraints.demon import DemonEffect
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import NightEffect, TimeContext, Time
from botc_solver.game_context import GameContext


class ImpDescriptor(CommonDescriptor, NightCharacterDescriptorMixin, DemonEffect):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header=header, game_ctx=game_ctx)

        self._time_ctx = self._game_ctx[TimeContext]
        self._character_ctx = self._game_ctx[CharacterContext]
        self._player_ctx = self._game_ctx[PlayerContext]
        self._ability_ctx = self._game_ctx[AbilityContext]

        self._kill_at = Function(
            "imp_kill_at", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, self._player_ctx.PlayerSort
        )

    def night_priority(self, *, first_night: bool) -> int:
        return priorities.TB_DEMON_PRIORITY

    def attempted_demon_kill_at(self, time: Time, target: ExprRef) -> ExprRef:
        return And(
            Not(self._time_ctx.is_first_night(time)),
            self._is_time_for_step(time, 0),
            Or(
                And(
                    self._ability_ctx.has_real_ability(time, source, Character.IMP),
                    self._kill_at(time, source) == target,
                )
                for source in self._player_ctx.player_symbols
            ),
        )
