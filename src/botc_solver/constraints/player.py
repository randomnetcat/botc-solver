from z3 import *

from botc_solver.context import GameContext


class PlayerData:
    def __init__(self, setup: GameContext):
        self.players = tuple(range(setup.num_players))
        self.PlayerSort = EnumSort("Player", self.players)

        self._clockwise_neighbor_of = Function(
            "is_clockwise_neighbor_of",
            self.PlayerSort,
            self.PlayerSort,
        )

    def are_neighbors(self, a, b) -> ExprRef:
        return Or(
            self._clockwise_neighbor_of(a) == b,
            self._clockwise_neighbor_of(b) == a,
        )

    def constraints(self) -> ExprRef:
        return And(
            *[self._clockwise_neighbor_of(a) == b for a, b in zip(self.players, self.players[1:])],
            self._clockwise_neighbor_of(self.players[-1]) == self.players[0],
        )
