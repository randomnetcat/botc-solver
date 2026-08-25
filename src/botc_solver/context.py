import dataclasses


@dataclasses.dataclass(frozen=True)
class GameContext:
    num_players: int
