import abc

import itertools

from botc_solver.game_context import GameElement, GameContext


class DayAction(abc.ABC):
    pass


class DayActionEffect(abc.ABC):
    @abc.abstractmethod
    def day_actions(self) -> list[DayAction]:
        ...


class DayActionContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx

    def _all_actions(self):
        return itertools.chain.from_iterable(
            e.day_actions() for e in self._game_ctx.all_effects_for(DayActionEffect)
        )

    def day_actions_for[T: DayAction](self, action_type: type[T]) -> list[T]:
        return [a for a in self._all_actions() if isinstance(a, action_type)]
