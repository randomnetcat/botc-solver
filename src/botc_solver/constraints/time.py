# ty: ignore[unsupported-operator]
import abc
import dataclasses
from collections.abc import Iterable
from functools import cached_property
from typing import NewType

from z3 import *

from botc_solver.character import Character
from botc_solver.constraints.player import PlayerContext
from botc_solver.game_context import GameContext, GameElement


class NightEffect(abc.ABC):
    # This is a bit of a hack, but we only expect this to be used for characters anyway.
    @abc.abstractmethod
    def character(self) -> Character: ...

    def night_steps(self) -> int:
        """How many separate (sequential) steps occur in the night."""
        return 1

    @abc.abstractmethod
    def night_priority(self, *, first_night: bool) -> int:
        """Lower priority roles act first."""
        ...


@dataclasses.dataclass(frozen=True)
class NightStep:
    character: Character
    index: int


SetupBlock = sentinel("SetupBlock")


@dataclasses.dataclass(frozen=True)
class NightBlock:
    night_number: int


@dataclasses.dataclass(frozen=True)
class DayBlock:
    day_number: int


type TimeBlock = SetupBlock | NightBlock | DayBlock


@dataclasses.dataclass(frozen=True)
class _LateState:
    first_night_steps: list[NightStep]
    later_night_steps: list[NightStep]

    first_night_length: int
    later_night_length: int
    day_length: int


Time = NewType("Time", int)


def _as_time(value: int) -> Time:
    if not isinstance(value, int):
        raise TypeError(f"Expected int, but got: {value!r}")

    return Time(value)


class TimeContext(GameElement):
    def __init__(self, game_ctx: GameContext, current_day: int):
        self._game_ctx = game_ctx
        self._player_ctx = self._game_ctx[PlayerContext]

        self.TimeSort = IntSort()

        self._setup_time = _as_time(-1)
        self._n1_start_time = _as_time(0)

        self._current_day = current_day

    @cached_property
    def _late_state(self):
        # We can only compute this once we have access to all Characters, which means it needs to be done after the
        # context is finalized.
        all_effects = self._game_ctx.all_effects_for(NightEffect)

        # We sort by priority, then by character, so that two characters with the same priority will be give na
        # consistent order (regardless of the order they appear in the script).

        first_night_steps = [
            NightStep(effect.character(), i)
            for effect in sorted(
                all_effects, key=lambda effect: (effect.night_priority(first_night=True), effect.character().name)
            )
            for i in range(effect.night_steps())
        ]

        later_night_steps = [
            NightStep(effect.character(), i)
            for effect in sorted(
                all_effects, key=lambda effect: (effect.night_priority(first_night=False), effect.character().name)
            )
            for i in range(effect.night_steps())
        ]

        return _LateState(
            first_night_steps=first_night_steps,
            later_night_steps=later_night_steps,
            # We always include one extra step to allow end-of-night effects to have a clean place to end.
            first_night_length=len(first_night_steps) + 1,
            later_night_length=len(later_night_steps) + 1,
            # TODO eh this is probably enough for now.
            day_length=self._player_ctx.num_players * 2 + 1,
        )

    def setup_time(self) -> Time:
        return self._setup_time

    def night_start(self, night: int) -> Time:
        if night < 1:
            return self.setup_time()

        if night == 1:
            return self._n1_start_time

        return _as_time(
            self._n1_start_time
            + self._late_state.first_night_length
            + (night - 1) * self._late_state.day_length
            + (night - 2) * self._late_state.later_night_length
        )

    def day_start(self, day: int) -> Time:
        if day < 1:
            return self.setup_time()

        if day == 1:
            return _as_time(self.night_start(night=day) + self._late_state.first_night_length)

        return _as_time(self.night_start(night=day) + self._late_state.later_night_length)

    def day_action_time(self, day: int, step: int):
        if step <= 0:
            raise ValueError(f"Expected positive step: {step}")

        if step >= self._late_state.day_length:
            raise ValueError(f"Step {step} is not within day of length {self._late_state.day_length}")

        return _as_time(self.day_start(day) + step)

    def time_block_for(self, time: Time) -> TimeBlock:
        if time < self.night_start(1):
            return SetupBlock

        if time < self.day_start(1):
            return NightBlock(1)

        if time < self.night_start(2):
            return DayBlock(1)

        full_later_day_length = self._late_state.later_night_length + self._late_state.day_length
        offset_from_n2 = time - self.night_start(2)

        return (
            NightBlock(2 + offset_from_n2 // full_later_day_length)
            if offset_from_n2 % full_later_day_length < self._late_state.later_night_length
            else DayBlock(2 + offset_from_n2 // full_later_day_length)
        )

    def next_day_start_after(self, time: Time) -> Time:
        block = self.time_block_for(time)

        if isinstance(block, NightBlock):
            return self.day_start(block.night_number)

        if isinstance(block, DayBlock):
            return self.day_start(block.day_number + 1)

        return self.day_start(1)

    def is_first_night(self, time: Time) -> bool:
        return (time >= self.night_start(1)) and (time < self.day_start(1))

    def is_time_for_night_step(self, time: Time, step: NightStep):
        if time >= self.current_time():
            return False

        first_night_index = self._late_state.first_night_steps.index(step)
        later_night_index = self._late_state.later_night_steps.index(step)

        time_block = self.time_block_for(time)

        if time == _as_time(self.night_start(1) + first_night_index):
            return True

        return (
            (time >= self.night_start(2))
            and (isinstance(time_block, NightBlock))
            and (time == _as_time(self.night_start(time_block.night_number) + later_night_index))
        )

    def night_step_time(self, night: int, step: NightStep) -> Time:
        first_night_index = self._late_state.first_night_steps.index(step)
        later_night_index = self._late_state.later_night_steps.index(step)

        if night == 1:
            return _as_time(self.night_start(1) + first_night_index)

        return _as_time(self.night_start(night) + later_night_index)

    def current_time(self) -> Time:
        return _as_time(self.day_start(self._current_day) + (self._late_state.day_length - 1))

    def normal_times(self) -> Iterable[Time]:
        return [_as_time(t) for t in range(self.current_time())]

    def valid_times(self) -> Iterable[Time]:
        return [self.setup_time(), *self.normal_times()]

    def is_normal_time(self, time: Time) -> bool:
        return (time > self.setup_time()) and (time < self.current_time())

    def clamp_time(self, time: Time) -> Time:
        if time <= self.setup_time():
            return self.setup_time()

        if time >= self.current_time():
            return _as_time(self.current_time() - 1)

        return time

    def step_before(self, time: Time) -> Time:
        if time <= self.setup_time():
            raise ValueError(f"No time exists before: {time}")

        return _as_time(time - 1)
