from z3 import *

from botc_solver.character import Character, CharacterKind
from botc_solver.character_descriptor import CharacterHeader
from botc_solver.characters import priorities
from botc_solver.characters.util import CommonHeader, FirstNightInfoCharacterDescriptor
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.registration import RegistrationContext
from botc_solver.constraints.time import Time
from botc_solver.game_context import GameContext


def _make_local_read_sort(character: Character, *, PlayerSort, CharacterSort):
    builder: Any = Datatype(f"OneOfTwoRead_{character.name}")

    builder.declare(
        f"{character.name}_one_of_two",
        (f"{character.name}_first", PlayerSort),
        (f"{character.name}_second", PlayerSort),
        (f"{character.name}_character", CharacterSort),
    )

    builder.declare(f"{character.name}_nonexistent")

    result = builder.create()

    result.one_of_two = getattr(result, f"{character.name}_one_of_two")
    result.is_one_of_two = getattr(result, f"is_{character.name}_one_of_two")

    result.nonexistent = getattr(result, f"{character.name}_nonexistent")
    result.is_nonexistent = getattr(result, f"is_{character.name}_nonexistent")

    result.first = getattr(result, f"{character.name}_first")
    result.second = getattr(result, f"{character.name}_second")
    result.character = getattr(result, f"{character.name}_character")

    return result


class _OneOfTwoDescriptor(FirstNightInfoCharacterDescriptor):
    def __init__(self, header: CharacterHeader, game_ctx: GameContext, target_kind: CharacterKind):
        super().__init__(
            header=header,
            game_ctx=game_ctx,
            raw_read_sort=_make_local_read_sort(
                header.character(),
                CharacterSort=game_ctx[CharacterContext].CharacterSort,
                PlayerSort=game_ctx[PlayerContext].PlayerSort,
            ),
        )

        self._target_kind = target_kind

        self._character_ctx = self._game_ctx[CharacterContext]
        self._registration_ctx = self._game_ctx[RegistrationContext]

    def night_priority(self, *, first_night: bool) -> int:
        return priorities.TB_INFO_PRIORITY

    def _is_well_formed_read(self, read: ExprRef) -> ExprRef:
        return Implies(
            self._RawReadSort.is_one_of_two(read),
            And(
                Distinct(self._RawReadSort.first(read), self._RawReadSort.second(read)),
                self._character_ctx.character_kind(self._RawReadSort.character(read))
                == self._character_ctx.kind_symbol_for(self._target_kind),
            ),
        )

    def _is_correct_read(self, time: Time, reader: ExprRef, read: ExprRef):
        return And(
            Implies(
                self._RawReadSort.is_one_of_two(read),
                Or(
                    self._registration_ctx.player_registered_character_at(time, self._RawReadSort.first(read))
                    == self._RawReadSort.character(read),
                    self._registration_ctx.player_registered_character_at(time, self._RawReadSort.second(read))
                    == self._RawReadSort.character(read),
                ),
            ),
            Implies(
                self._RawReadSort.is_nonexistent(read),
                And(
                    self._character_ctx.character_kind(
                        self._registration_ctx.player_registered_character_at(time, subject)
                    )
                    != self._character_ctx.kind_symbol_for(self._target_kind)
                    for subject in self._player_ctx.player_symbols
                ),
            ),
        )

    def _transform_read(self, read: ExprRef) -> ExprRef:
        return If(
            self._RawReadSort.is_one_of_two(read),
            self._action_ctx.ReadSort.two_players_and_character_read(
                self._RawReadSort.first(read),
                self._RawReadSort.second(read),
                self._RawReadSort.character(read),
            ),
            self._action_ctx.ReadSort.bool_read(False),
        )


class OneOfTwoCharacterHeader(CommonHeader):
    def __init__(self, character: Character, target_kind: CharacterKind):
        super().__init__(
            character=character,
            kind=CharacterKind.TOWNSFOLK,
            descriptor_fn=lambda **kwargs: _OneOfTwoDescriptor(target_kind=target_kind, **kwargs),
        )
