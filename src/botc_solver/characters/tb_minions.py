from z3 import *

from botc_solver.character import Character, CharacterKind
from botc_solver.character_descriptor import CharacterHeader
from botc_solver.characters.util import CommonDescriptor
from botc_solver.constraints.abilities import AbilityContext
from botc_solver.constraints.alignment import AlignmentContext
from botc_solver.constraints.characters import CharacterChangeEffect, CharacterContext, SetupEffect
from botc_solver.constraints.life import LifeContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.registration import RegistrationContext
from botc_solver.constraints.time import Time, TimeContext
from botc_solver.game_context import GameContext


class BaronDescriptor(CommonDescriptor, SetupEffect):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header, game_ctx)
        self._character_ctx = self._game_ctx[CharacterContext]

    def outsider_count_modification(self) -> ExprRef:
        return If(self._character_ctx.character_in_setup(self.character()), 2, 0)


class SpyDescriptor(CommonDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header=header, game_ctx=game_ctx)

        self._ability_ctx = self._game_ctx[AbilityContext]
        self._alignment_ctx = self._game_ctx[AlignmentContext]
        self._character_ctx = self._game_ctx[CharacterContext]

    def ability_survives_death(self) -> bool:
        return True

    def can_register_as(self, time: Time, player: ExprRef, character: ExprRef) -> ExprRef:
        target_kind = self._character_ctx.character_kind(character)

        return Or(
            character == self._character_ctx.character_symbol_for(self.character()),
            And(
                self._ability_ctx.has_real_ability(time, player, self.character()),
                Or(
                    target_kind == self._character_ctx.kind_symbol_for(CharacterKind.TOWNSFOLK),
                    target_kind == self._character_ctx.kind_symbol_for(CharacterKind.OUTSIDER),
                ),
            ),
        )

    def can_alignment_register_as(self, time: Time, player: ExprRef, alignment: ExprRef) -> ExprRef:
        return Or(
            alignment == self._alignment_ctx.evil_symbol,
            self._ability_ctx.has_real_ability(time, player, self.character()),
        )


class ScarletWomanDescriptor(CommonDescriptor, CharacterChangeEffect):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header=header, game_ctx=game_ctx)

        self._ability_ctx = self._game_ctx[AbilityContext]
        self._alignment_ctx = self._game_ctx[AlignmentContext]
        self._character_ctx = self._game_ctx[CharacterContext]
        self._life_ctx = self._game_ctx[LifeContext]
        self._registration_ctx = self._game_ctx[RegistrationContext]
        self._player_ctx = self._game_ctx[PlayerContext]
        self._time_ctx = self._game_ctx[TimeContext]

    def change_at(self, time: Time, player: ExprRef) -> ExprRef:
        check_time = self._time_ctx.step_before(time)

        return If(
            And(
                self._ability_ctx.has_real_ability(check_time, player, self.character()),
                self._life_ctx.living_player_count_at(check_time) >= IntVal(6),
                Or(
                    And(
                        self._life_ctx.is_killed_at(time, passer),
                        self._character_ctx.character_kind(
                            self._registration_ctx.player_registered_character_at(time, passer)
                        )
                        == self._character_ctx.kind_symbol_for(CharacterKind.DEMON),
                    )
                    for passer in self._player_ctx.player_symbols
                ),
            ),
            self._character_ctx.CharacterChangeKind.changed(self._character_ctx.character_symbol_for(Character.IMP)),
            self._character_ctx.CharacterChangeKind.unchanged,
        )
