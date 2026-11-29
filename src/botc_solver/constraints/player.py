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

        self._counterclockwise_neighbor_of = Function(
            "is_counterclockwise_neighbor_of",
            self.PlayerSort,
            self.PlayerSort,
        )

    def clockwise_neighbor_of(self, player: ExprRef) -> ExprRef:
        return self._clockwise_neighbor_of(player)

    def counterclockwise_neighbor_of(self, player: ExprRef) -> ExprRef:
        return self._counterclockwise_neighbor_of(player)

    def are_neighbors(self, a, b) -> ExprRef:
        return Or(
            self.clockwise_neighbor_of(a) == b,
            self.clockwise_neighbor_of(b) == a,
        )

    def constraints(self) -> list[ExprRef]:
        base_players = [*self.player_symbols]
        rotated_players = [*base_players[1:], base_players[0]]

        return [
            *(self._clockwise_neighbor_of(a) == b, self._counterclockwise_neighbor_of(b) == a)
            for a, b in zip(base_players, rotated_players)
        ]
