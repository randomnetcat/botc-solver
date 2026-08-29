from z3 import *

from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.time import TimeContext
from botc_solver.game_context import GameContext, GameElement


class ActionEffect:
    def caused_read(self, time: ExprRef, player: ExprRef) -> ExprRef | None:
        """
        Get an expression that evaluates to a ReadSort if this ability causes the given player to read something at the
        given time, or ReadSort.no_read (or None) otherwise.

        Care must be taken to ensure that no two effects return a different read (other than no_read) at the same time.
        """
        return None

    def caused_selection(self, time: ExprRef, player: ExprRef) -> ExprRef | None:
        """
        Get an expression that evaluates to a SelectionSort if this ability causes the given player to make a choice
        at the given time, or SelectionSort.no_selection (or None) otherwise.

        Care must be taken to ensure that no two effects return a different selection (other than no_selection) at the
        same time.
        """
        return None


def _single_value_from(candidates: Iterable[ExprRef], absent: ExprRef) -> ExprRef:
    value = absent

    for candidate in candidates:
        value = If(candidate != absent, candidate, value)

    return value


def _make_read_sort(*, PlayerSort, CharacterSort):
    result = Datatype("AbilityRead")

    result.declare("no_read")
    result.declare("bool_read", ("bool_value", BoolSort()))
    result.declare("int_read", ("int_value", IntSort()))
    result.declare("character_read", ("character_value", CharacterSort))

    result.declare(
        "two_players_and_character_read",
        ("tpc_first_player", PlayerSort),
        ("tpc_second_player", PlayerSort),
        ("tpc_character", CharacterSort),
    )

    return result.create()


def _make_selection_sort(*, PlayerSort):
    result = Datatype("AbilitySelection")

    result.declare("no_selection")
    result.declare("player_selection", ("value", PlayerSort))
    result.declare("two_players_selection", ("first", PlayerSort), ("second", PlayerSort))

    return result.create()


class ActionContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._time_ctx = self._game_ctx[TimeContext]
        self._player_ctx = self._game_ctx[PlayerContext]
        self._character_ctx = self._game_ctx[CharacterContext]

        TimeSort = self._time_ctx.TimeSort
        PlayerSort = self._player_ctx.PlayerSort
        CharacterSort = self._character_ctx.CharacterSort

        self.ReadSort: Any = _make_read_sort(PlayerSort=PlayerSort, CharacterSort=CharacterSort)
        self.SelectionSort = _make_selection_sort(PlayerSort=PlayerSort)

        self._player_selection = Function("player_selection", TimeSort, PlayerSort, self.SelectionSort)
        self._player_read = Function("player_read", TimeSort, PlayerSort, self.ReadSort)

    def player_selection(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return If(
            time < self._time_ctx.current_time(),
            _single_value_from(
                [
                    expr
                    for expr in (
                        effect.caused_read(time, player) for effect in self._game_ctx.all_effects_for(ActionEffect)
                    )
                    if expr is not None
                ],
                absent=self.ReadSort.no_read,
            ),
            self.ReadSort.no_read,
        )

    def player_read(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return If(
            time < self._time_ctx.current_time(),
            _single_value_from(
                [
                    expr
                    for expr in (
                        effect.caused_selection(time, player) for effect in self._game_ctx.all_effects_for(ActionEffect)
                    )
                    if expr is not None
                ],
                absent=self.SelectionSort.no_selection,
            ),
            self.SelectionSort.no_selection,
        )

    def constraints(self):
        return BoolVal(True)
