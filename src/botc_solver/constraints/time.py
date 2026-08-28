# ty: ignore[unsupported-operator, unresolved-attribute]
import abc
import dataclasses

from z3 import *

from botc_solver.character import Character
from botc_solver.constraints.player import PlayerContext
from botc_solver.game_context import GameContext, GameElement


class NightEffect(abc.ABC):
    # This is a bit of a hack, but we only expect this to be used for characters anyway.
    @abc.abstractmethod
    def character(self) -> Character: ...

    @abc.abstractmethod
    def night_steps(self) -> int:
        """How many separate (sequential) steps occur in the night."""
        ...

    @abc.abstractmethod
    def night_priority(self, *, first_night: bool) -> int:
        """Lower priority roles act first."""
        ...


@dataclasses.dataclass(frozen=True)
class NightStep:
    character: Character
    index: int


def _make_block_sort() -> DatatypeSortRef:
    result = Datatype("TimeBlock")
    result.declare("setup")
    result.declare("night", ("night_number", IntSort()))
    result.declare("day", ("day_number", IntSort()))

    return result.create()


class TimeContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self.TimeSort = IntSort()

        all_effects = game_ctx.all_effects_for(NightEffect)

        # We sort by priority, then by character, so that two characters with the same priority will be give na
        # consistent order (regardless of the order they appear in the script).

        self._first_night_steps = [
            NightStep(effect.character(), i)
            for effect in sorted(
                all_effects, key=lambda effect: (effect.night_priority(first_night=True), effect.character())
            )
            for i in range(effect.night_steps())
        ]

        self._later_night_steps = [
            NightStep(effect.character(), i)
            for effect in sorted(
                all_effects, key=lambda effect: (effect.night_priority(first_night=False), effect.character())
            )
            for i in range(effect.night_steps())
        ]

        # We always include one extra step to allow end-of-night effects to have a clean place to end.
        self._first_night_length = len(self._first_night_steps) + 1
        self._later_night_length = len(self._later_night_steps) + 1

        # TODO eh this is probably enough for now.
        self.day_length = game_ctx[PlayerContext].num_players * 2 + 1

        self._setup_time = IntVal(-1)
        self._n1_start_time = IntVal(0)

        self._night_start_time = RecFunction("night_start_time", IntSort(), self.TimeSort)
        self._day_start_time = RecFunction("day_start_time", IntSort(), self.TimeSort)

        self.TimeBlockSort: Any = _make_block_sort()

        n = Int("n")

        RecAddDefinition(
            self._night_start_time,
            [n],
            If(
                n < 1,
                self._setup_time,
                If(
                    n == 1,
                    self._n1_start_time,
                    self._day_start_time(n - 1) + IntVal(self.day_length),
                ),
            ),
        )

        RecAddDefinition(
            self._day_start_time,
            [n],
            If(
                n < 1,
                self._setup_time,
                If(
                    n == 1,
                    self._night_start_time(1) + self._first_night_length,
                    self._night_start_time(n) + self._later_night_length,
                ),
            ),
        )

    def setup_time(self) -> ExprRef:
        return self._setup_time

    def night_start(self, night: int | ExprRef) -> ExprRef:
        return If(
            night < 1,
            self.setup_time(),
            If(
                night == 1,
                self._n1_start_time,
                self._n1_start_time
                + self._first_night_length
                + (night - 1) * self.day_length
                + (night - 2) * self._later_night_length,
            ),
        )

    def day_start(self, day: int | ExprRef):
        return If(
            day < 1,
            self.setup_time(),
            If(
                day == 1,
                self.night_start(night=day) + self._first_night_length,
                self.night_start(night=day) + self._later_night_length,
            ),
        )

    def time_block_for(self, time: ExprRef) -> ExprRef:
        full_later_day_length = self._later_night_length + self.day_length
        offset_from_n2 = time - self.night_start(2)

        return If(
            time < self._n1_start_time,
            self.TimeBlockSort.setup,
            If(
                time < self.day_start(1),
                self.TimeBlockSort.night(1),
                If(
                    time < self.night_start(2),
                    self.TimeBlockSort.day(1),
                    If(
                        offset_from_n2 % full_later_day_length < self._later_night_length,
                        self.TimeBlockSort.night(2 + offset_from_n2 / full_later_day_length),
                        self.TimeBlockSort.day(2 + offset_from_n2 / full_later_day_length),
                    ),
                ),
            ),
        )

    def next_day_start_after(self, time: ExprRef) -> ExprRef:
        block = self.time_block_for(time)

        return If(
            self.TimeBlockSort.is_night(block),
            self.day_start(self.TimeBlockSort.night_number(block)),
            If(
                self.TimeBlockSort.is_day(block),
                self.day_start(self.TimeBlockSort.day_number(block) + 1),
                self.day_start(1),
            ),
        )

    def is_first_night(self, time: ExprRef):
        return And(time >= self.night_start(1), time < self.day_start(1))

    def is_time_for_night_step(self, time: ExprRef, step: NightStep):
        first_night_index = self._first_night_steps.index(step)
        later_night_index = self._later_night_steps.index(step)

        n = Int("n")

        return Or(
            time == self.night_start(1) + IntVal(first_night_index),
            Exists([n], And(n > 1, time == self.night_start(n) + IntVal(later_night_index))),
        )

    def constraints(self) -> ExprRef:
        return BoolVal(True)
