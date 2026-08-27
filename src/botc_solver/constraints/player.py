from z3 import *

from botc_solver.game_context import GameContext, GameElement


class PlayerContext(GameElement):
    def __init__(self, game_ctx: GameContext, num_players: int):
        self.num_players = num_players
        self.players = tuple(f"Player{i}" for i in range(self.num_players))
        self.PlayerSort, self.player_symbols = EnumSort("Player", self.players)
        self._symbol_by_player = {p: s for p, s in zip(self.players, self.player_symbols)}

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
            *[self._clockwise_neighbor_of(a) == b for a, b in zip(self.player_symbols, self.player_symbols[1:])],
            self._clockwise_neighbor_of(self.player_symbols[-1]) == self.player_symbols[0],
        )
