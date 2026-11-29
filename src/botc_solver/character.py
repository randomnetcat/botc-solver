import enum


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


class CharacterKind(enum.Enum):
    TOWNSFOLK = "townsfolk"
    OUTSIDER = "outsider"
    MINION = "minion"
    DEMON = "demon"


class Alignment(enum.Enum):
    GOOD = "good"
    EVIL = "evil"


_alignment_by_kind = {
    CharacterKind.TOWNSFOLK: Alignment.GOOD,
    CharacterKind.OUTSIDER: Alignment.GOOD,
    CharacterKind.MINION: Alignment.EVIL,
    CharacterKind.DEMON: Alignment.EVIL,
}


def character_kind_alignment(kind: CharacterKind):
    return _alignment_by_kind[kind]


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
