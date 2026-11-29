import abc
import typing

from z3 import *

from botc_solver.character import Character, CharacterKind
from botc_solver.character_descriptor import CharacterHeader
from botc_solver.character_descriptor import CharacterDescriptor
from botc_solver.constraints.abilities import AbilityContext
from botc_solver.constraints.actions import ActionContext, ActionEffect
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import NightEffect, NightStep, TimeContext, Time
from botc_solver.game_context import GameContext


class DescriptorFactory(typing.Protocol):
    def __call__(self, *, header: CharacterHeader, game_ctx: GameContext) -> CharacterDescriptor: ...


class CommonHeader(CharacterHeader):
    def __init__(self, character: Character, kind: CharacterKind, descriptor_fn: DescriptorFactory):
        super().__init__()
        self._character = character
        self._kind = kind
        self._descriptor_fn = descriptor_fn

    def character(self) -> Character:
        return self._character

    def kind(self) -> CharacterKind:
        return self._kind

    def descriptor(self, game_ctx: GameContext) -> CharacterDescriptor:
        return self._descriptor_fn(header=self, game_ctx=game_ctx)


class CommonDescriptor(CharacterDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext):
        super().__init__(game_ctx=game_ctx)
        self._header = header

    def header(self) -> CharacterHeader:
        return self._header


class NightCharacterDescriptorMixin(CharacterDescriptor, NightEffect):
    def _is_time_for_step(self, time: Time, step: int):
        return self._game_ctx[TimeContext].is_time_for_night_step(
            time, NightStep(character=self.character(), index=step)
        )


class CommonInfoCharacterDescriptor(NightCharacterDescriptorMixin, CommonDescriptor, ActionEffect, abc.ABC):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext, raw_read_sort: SortRef):
        super().__init__(header=header, game_ctx=game_ctx)
        self._RawReadSort: Any = raw_read_sort

        self._time_ctx = game_ctx[TimeContext]
        self._player_ctx = game_ctx[PlayerContext]
        self._ability_ctx = game_ctx[AbilityContext]
        self._action_ctx = game_ctx[ActionContext]

        self._fake_read = Function(
            f"night_info_fake_read_{header.character().name}",
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self._RawReadSort,
        )

        self._real_read = Function(
            f"night_info_real_read_{header.character().name}",
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self._RawReadSort,
        )

    @abc.abstractmethod
    def _transform_read(self, read: ExprRef) -> ExprRef:
        """
        Transform a raw read expression (of type _raw_read_sort()) into an actual read (of type
        ActionContext.ReadSort).
        """
        ...

    @abc.abstractmethod
    def _is_well_formed_read(self, read: ExprRef) -> ExprRef:
        """
        Get a boolean expression indicating whether a read is well-formed.

        For instance, Empath might constrain its read to be between 0 and 2.
        """

    @abc.abstractmethod
    def _is_correct_read(self, time: Time, reader: ExprRef, read: ExprRef) -> ExprRef:
        """Get a boolean expression indicating whether a read is correct at a given time and for a given player."""
        ...

    def _possible_read_constraints(self, read_fn):
        p = Const("p", self._player_ctx.PlayerSort)

        return [
            ForAll([p], self._is_well_formed_read(read_fn(t, p)), patterns=[read_fn(t, p)])
            for t in self._time_ctx.normal_times()
        ]

    def _correct_read_constraints(self):
        reader = Const("reader", self._player_ctx.PlayerSort)

        return [
            ForAll(
                [reader],
                self._is_correct_read(t, reader, self._real_read(t, reader)),
                patterns=[self._real_read(t, reader)],
            )
            for t in self._time_ctx.normal_times()
        ]

    @abc.abstractmethod
    def _is_read_time(self, time: Time) -> ExprRef:
        """Returns a boolean expression for whether this ability reads at the specified time."""
        ...

    def caused_read(self, time: Time, player: ExprRef) -> ExprRef | None:
        return If(
            And(self._is_read_time(time), self._ability_ctx.has_believed_ability(time, player, self.character())),
            If(
                self._ability_ctx.has_real_ability(time, player, self.character()),
                self._transform_read(self._real_read(time, player)),
                self._transform_read(self._fake_read(time, player)),
            ),
            self._action_ctx.ReadSort.no_read,
        )

    def constraints(self) -> list[ExprRef]:
        return [
            *self._possible_read_constraints(self._fake_read),
            *self._possible_read_constraints(self._real_read),
            *self._correct_read_constraints(),
        ]


class FirstNightInfoCharacterDescriptor(CommonInfoCharacterDescriptor, abc.ABC):
    def _is_read_time(self, time: Time) -> ExprRef:
        # TODO simplifying assumption: cannot be created mid-game
        return And(
            self._is_time_for_step(time, 0),
            self._time_ctx.is_first_night(time),
        )


class OngoingNightInfoCharacterDescriptor(CommonInfoCharacterDescriptor, abc.ABC):
    def _is_read_time(self, time: Time) -> ExprRef:
        return self._is_time_for_step(time, 0)
