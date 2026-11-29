import dataclasses

from z3 import *

from botc_solver.character import Character, CharacterKind
from botc_solver.character_descriptor import CharacterHeader
from botc_solver.characters import priorities
from botc_solver.characters.util import FirstNightInfoCharacterDescriptor, OngoingNightInfoCharacterDescriptor, \
    CommonDescriptor
from botc_solver.constraints.abilities import AbilityContext
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.day_action import DayAction, DayActionContext
from botc_solver.constraints.life import LifeContext, LifeEffect
from botc_solver.constraints.registration import RegistrationContext
from botc_solver.constraints.time import Time
from botc_solver.game_context import GameContext


class ChefDescriptor(FirstNightInfoCharacterDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header=header, game_ctx=game_ctx, raw_read_sort=IntSort())
        self._registration_ctx = self._game_ctx[RegistrationContext]

    def _is_well_formed_read(self, read: ExprRef) -> ExprRef:
        return read >= IntVal(0)

    def _is_correct_read(self, time: Time, reader: ExprRef, read: ExprRef) -> ExprRef:
        return read == Sum(
            If(
                And(
                    self._registration_ctx.player_registers_evil_at(time, p),
                    self._registration_ctx.player_registers_evil_at(time, self._player_ctx.clockwise_neighbor_of(p)),
                ),
                1,
                0,
            )
            for p in self._player_ctx.player_symbols
        )

    def _transform_read(self, read: ExprRef) -> ExprRef:
        return self._action_ctx.ReadSort.int_read(read)

    def night_priority(self, *, first_night: bool) -> int:
        return priorities.TB_INFO_PRIORITY


class EmpathDescriptor(OngoingNightInfoCharacterDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header=header, game_ctx=game_ctx, raw_read_sort=IntSort())
        self._registration_ctx = self._game_ctx[RegistrationContext]
        self._life_ctx = self._game_ctx[LifeContext]

    def _is_well_formed_read(self, read: ExprRef) -> ExprRef:
        return And(read >= IntVal(0), read <= IntVal(2))

    def _is_correct_read(self, time: Time, reader: ExprRef, read: ExprRef) -> ExprRef:
        # return BoolVal(True)
        first_neighbor = self._life_ctx.clockwise_living_neighbor_of(time, reader)
        second_neighbor = self._life_ctx.counterclockwise_living_neighbor_of(time, reader)

        return read == Sum(
            If(
                self._registration_ctx.player_registers_evil_at(time, first_neighbor),
                1,
                0,
            ),
            If(
                And(
                    second_neighbor != first_neighbor,
                    self._registration_ctx.player_registers_evil_at(time, second_neighbor),
                ),
                1,
                0,
            ),
        )

    def _transform_read(self, read: ExprRef) -> ExprRef:
        return self._action_ctx.ReadSort.int_read(read)

    def night_priority(self, *, first_night: bool) -> int:
        return priorities.TB_INFO_PRIORITY


@dataclasses.dataclass(frozen=True)
class SlayerShot(DayAction):
    shooter: ExprRef
    target: ExprRef
    time: Time
    killed: bool


class SlayerDescriptor(CommonDescriptor, LifeEffect):
    _shots: list[SlayerShot]

    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(header=header, game_ctx=game_ctx)

        self._ability_ctx = game_ctx[AbilityContext]
        self._character_ctx = game_ctx[CharacterContext]
        self._registration_ctx = game_ctx[RegistrationContext]
        self._day_action_ctx = game_ctx[DayActionContext]

    def _shots(self):
        return self._day_action_ctx.day_actions_for(SlayerShot)

    def player_killed_at(self, time: Time, player: ExprRef):
        return Or(
            And(shot.killed, shot.time == time, shot.target == player)
            for shot in self._shots()
        )

    def _would_have_killed(self, time: Time, shooter: ExprRef, target: ExprRef):
        return And(
            self._ability_ctx.has_real_ability(time, shooter, Character.SLAYER),
            self._character_ctx.character_kind(
                self._registration_ctx.player_registered_character_at(time, target)
            ) == self._character_ctx.symbol_for(CharacterKind.DEMON)
        )

    def constraints(self) -> list[ExprRef]:
        return [
            self._would_have_killed(time=shot.time, shooter=shot.shooter, target=shot.target) == BoolVal(shot.killed)
            for shot in self._shots()
        ]
