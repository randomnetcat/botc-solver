import abc
import typing

from z3 import *

from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.life import LifeContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import TimeContext
from botc_solver.game_context import GameContext, GameElement
from botc_solver.setup import Character


class DroisonEffect(abc.ABC):
    @abc.abstractmethod
    def adds_droison_to(self, time: ExprRef, player: ExprRef, game_ctx: GameContext) -> ExprRef:
        ...


class AbilityContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._time_ctx = game_ctx[TimeContext]
        self._player_ctx = game_ctx[PlayerContext]
        self._character_ctx = game_ctx[CharacterContext]
        self._life_ctx = game_ctx[LifeContext]

        TimeSort = self._time_ctx.TimeSort
        PlayerSort = self._player_ctx.PlayerSort
        CharacterSort = self._character_ctx.CharacterSort

        self._character_registers_as = Function("character_registers_as", TimeSort, PlayerSort, CharacterSort)
        self._player_droisoned = Function("player_droisoned", TimeSort, PlayerSort, BoolSort())

        self._abilities_surviving_death = self._character_ctx.symbols_for(
            c.character() for c in self._game_ctx.game_config.character_descriptors if c.ability_survives_death()
        )

    def player_registered_character_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self._character_registers_as(time, player)

    def player_is_droisoned(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return self._player_droisoned(time, player)

    def _ability_survives_death(self, character: Character) -> bool:
        return self._game_ctx.game_config.character_descriptor_for(character).ability_survives_death()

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

    def _registration_constraints(self):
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
                        game_ctx=self._game_ctx,
                    ),
                )
                for descriptor in self._game_ctx.game_config.character_descriptors
            ),
        )

    def _droison_constraint(self):
        t = Const("t", self._time_ctx.TimeSort)
        p = Const("p", self._player_ctx.PlayerSort)

        # We don't want to have to re-add these conditions to the graph every time, so we use a Z3 function as an alias.
        return ForAll(
            [t, p],
            self.player_is_droisoned(time=t, player=p)
            == Or(
                effect.adds_droison_to(time=t, player=p, game_ctx=self._game_ctx)
                for effect in self._game_ctx.all_effects_for(DroisonEffect)
            ),
        )

    def constraints(self) -> ExprRef:
        return And(
            self._registration_constraints(),
            self._droison_constraint(),
        )
