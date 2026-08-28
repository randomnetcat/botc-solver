import abc

from z3 import *

from botc_solver.character import Character
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.life import LifeContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.script import ScriptContext
from botc_solver.constraints.time import TimeContext
from botc_solver.game_context import GameContext, GameElement


class DroisonEffect(abc.ABC):
    @abc.abstractmethod
    def adds_droison_to(self, time: ExprRef, player: ExprRef) -> ExprRef: ...


class AbilityContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._script_ctx = game_ctx[ScriptContext]
        self._time_ctx = game_ctx[TimeContext]
        self._player_ctx = game_ctx[PlayerContext]
        self._character_ctx = game_ctx[CharacterContext]
        self._life_ctx = game_ctx[LifeContext]

        self._player_droisoned = Function(
            "player_droisoned", self._time_ctx.TimeSort, self._player_ctx.PlayerSort, BoolSort()
        )

    def player_is_droisoned(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return Or(
            effect.adds_droison_to(time=time, player=player) for effect in self._game_ctx.all_effects_for(DroisonEffect)
        )

    def _ability_survives_death(self, character: Character) -> bool:
        return self._script_ctx.character_descriptor_for(character).ability_survives_death()

    def has_believed_ability(self, time: ExprRef, player: ExprRef, character: Character):
        return And(
            self._character_ctx.believed_character_of(time, player) == self._character_ctx.symbol_for(character),
            Or(self._life_ctx.is_alive_at(time, player), self._ability_survives_death(character)),
        )

    def has_real_ability(self, time: ExprRef, player: ExprRef, character: Character):
        return And(
            self._character_ctx.character_of(time, player) == self._character_ctx.symbol_for(character),
            Not(self.player_is_droisoned(time, player)),
            Or(self._life_ctx.is_alive_at(time, player), self._ability_survives_death(character)),
        )

    def constraints(self) -> ExprRef:
        return BoolVal(True)
