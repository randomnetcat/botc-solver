import abc
import enum
from abc import abstractmethod

from z3 import ExprRef, BoolVal

from botc_solver.context import GameConfig
from botc_solver.game_context import GameContext


class CharacterKind(enum.Enum):
    TOWNSFOLK = "townsfolk"
    OUTSIDER = "outsider"
    MINION = "minion"
    DEMON = "demon"


class Character(enum.Enum):
    WASHERWOMAN = "Washerwoman"
    LIBRARIAN = "Librarian"
    INVESTIGATOR = "Investigator"
    CHEF = "Chef"
    EMPATH = "Empath"
    FORTUNE_TELLER = "Fortune Teller"
    UNDERTAKER = "Undertaker"
    MONK = "Monk"
    RAVENKEEPER = "Ravenkeeper"
    VIRGIN = "Virgin"
    SLAYER = "Slayer"
    SOLDIER = "Soldier"
    MAYOR = "Mayor"

    BUTLER = "Butler"
    SAINT = "Saint"
    RECLUSE = "Recluse"
    DRUNK = "Drunk"

    POISONER = "Poisoner"
    SPY = "Spy"
    BARON = "Baron"
    SCARLET_WOMAN = "Scarlet Woman"

    IMP = "Imp"

    def __init__(self, readable_name):
        super().__init__()
        self.readable_name = readable_name


class CharacterDescriptor(abc.ABC):
    @abstractmethod
    def character(self) -> Character: ...

    @abstractmethod
    def kind(self) -> CharacterKind: ...

    def eligible_believed_characters(self, game: "GameConfig") -> list[Character]:
        return [self.character()]

    def can_register_as(self, time: ExprRef, character: ExprRef, game_ctx: GameContext) -> ExprRef:
        from botc_solver.constraints.characters import CharacterContext

        return character == game_ctx[CharacterContext].symbol_for(self.character())

    def adds_droison_to(self, time: ExprRef, player: ExprRef, game_ctx: GameContext) -> ExprRef:
        return BoolVal(False)

    def ability_survives_death(self) -> bool:
        return False

    def attempted_demon_kill_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return BoolVal(False)

    def player_safe_from_demon_at(self, time: ExprRef, player: ExprRef) -> ExprRef:
        return BoolVal(False)


_base_counts = {
    5: (3, 0, 1, 1),
    6: (3, 1, 1, 1),
    7: (5, 0, 1, 1),
    8: (5, 1, 1, 1),
    9: (5, 2, 1, 1),
    10: (7, 0, 2, 1),
    11: (7, 1, 2, 1),
    12: (7, 2, 2, 1),
    13: (9, 0, 3, 1),
    14: (9, 1, 3, 1),
    15: (9, 2, 3, 1),
}


def base_character_kind_counts_for(player_count: int) -> dict[CharacterKind, int]:
    kind_counts = _base_counts[player_count]
    assert sum(kind_counts) == player_count

    return {
        CharacterKind.TOWNSFOLK: kind_counts[0],
        CharacterKind.OUTSIDER: kind_counts[1],
        CharacterKind.MINION: kind_counts[2],
        CharacterKind.DEMON: kind_counts[3],
    }
