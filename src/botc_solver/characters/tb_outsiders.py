from z3 import *

from botc_solver.character import Character, CharacterKind
from botc_solver.character_descriptor import CharacterHeader
from botc_solver.characters.util import CommonDescriptor
from botc_solver.constraints.abilities import AbilityContext
from botc_solver.constraints.alignment import AlignmentContext
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.script import ScriptContext
from botc_solver.constraints.time import Time
from botc_solver.game_context import GameContext


class RecluseDescriptor(CommonDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header, game_ctx)

        self._character_ctx = game_ctx[CharacterContext]
        self._ability_ctx = game_ctx[AbilityContext]
        self._alignment_ctx = game_ctx[AlignmentContext]

    def ability_survives_death(self) -> bool:
        return True

    def can_register_as(self, time: Time, player, character: ExprRef) -> ExprRef:
        target_kind = self._character_ctx.character_kind(character)

        return Or(
            character == self._character_ctx.character_symbol_for(self.character()),
            And(
                self._ability_ctx.has_real_ability(time, player, self.character()),
                Or(
                    target_kind == self._character_ctx.kind_symbol_for(CharacterKind.MINION),
                    target_kind == self._character_ctx.kind_symbol_for(CharacterKind.DEMON),
                ),
            ),
        )

    def can_alignment_register_as(self, time: Time, player, alignment: ExprRef) -> ExprRef:
        return Or(
            alignment == self._alignment_ctx.good_symbol,
            self._ability_ctx.has_real_ability(time, player, self.character()),
        )


class DrunkDescriptor(CommonDescriptor):
    def eligible_believed_characters(self) -> list[Character]:
        script_context = self._game_ctx[ScriptContext]

        return [c.character() for c in script_context.character_descriptors() if c.kind() == CharacterKind.TOWNSFOLK]
