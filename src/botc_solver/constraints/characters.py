import abc

from z3 import *

from botc_solver.character import Character, CharacterKind, base_character_kind_counts_for
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.script import ScriptContext
from botc_solver.constraints.time import Time, TimeContext
from botc_solver.constraints.util import single_present_value_from
from botc_solver.game_context import GameContext, GameElement


class SetupEffect:
    def outsider_count_modification(self) -> ExprRef:
        """
        Get the alteration to the outsider count.

        Note that this will always be applied (even if, e.g., this is from a character that is not in play),
        so the returned expression needs to handle all required checks.
        """
        return IntVal(0)


class CharacterChangeEffect(abc.ABC):
    @abc.abstractmethod
    def change_at(self, time: Time, player: ExprRef) -> ExprRef: ...


class CharacterContext(GameElement):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx
        self._script_ctx = game_ctx[ScriptContext]
        self._time_ctx = game_ctx[TimeContext]
        self._player_ctx = game_ctx[PlayerContext]

        ordered_characters = list(self._script_ctx.characters())
        self.CharacterSort, self.character_symbols = EnumSort("Character", [c.name for c in ordered_characters])
        self._symbol_by_character = {c: s for c, s in zip(ordered_characters, self.character_symbols)}

        ordered_kinds = list(CharacterKind)
        self.CharacterKindSort, self.character_kind_symbols = EnumSort("CharacterKind", [k.name for k in ordered_kinds])
        self._symbol_by_character_kind = {k: s for k, s in zip(ordered_kinds, self.character_kind_symbols)}

        self.CharacterChangeKind: Any = Datatype("CharacterChange")
        self.CharacterChangeKind.declare("unchanged")
        self.CharacterChangeKind.declare("changed", ("new_character", self.CharacterSort))
        self.CharacterChangeKind = self.CharacterChangeKind.create()

        self._starting_character_of = Function(
            "starting_character_of",
            self._player_ctx.PlayerSort,
            self.CharacterSort,
        )

        self._character_of = Function(
            "character_of",
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self.CharacterSort,
        )

        self._believed_character_of = Function(
            "believed_character_of",
            self._time_ctx.TimeSort,
            self._player_ctx.PlayerSort,
            self.CharacterSort,
        )

        self._kind_of_character = Function("kind_of_character", self.CharacterSort, self.CharacterKindSort)

    def symbol_for(self, value: Character | CharacterKind) -> ExprRef:
        if isinstance(value, Character):
            return self._symbol_by_character[value]

        if isinstance(value, CharacterKind):
            return self._symbol_by_character_kind[value]

        raise TypeError(f"Unexpected value: {value!r}")

    def symbols_for(self, values: Iterable[Character] | Iterable[CharacterKind]) -> list[ExprRef]:
        return [self.symbol_for(x) for x in values]

    def starting_character_of(self, player: ExprRef) -> ExprRef:
        return self._starting_character_of(player)

    def is_in_setup(self, character: Character) -> ExprRef:
        return Or(self.starting_character_of(p) == self.symbol_for(character) for p in self._player_ctx.player_symbols)

    def character_of(self, time: Time, player: ExprRef) -> ExprRef:
        return self._character_of(self._time_ctx.clamp_time(time), player)

    def believed_character_of(self, time: Time, player: ExprRef) -> ExprRef:
        return self._believed_character_of(self._time_ctx.clamp_time(time), player)

    def character_kind_of(self, time: Time, player: ExprRef) -> ExprRef:
        return self._kind_of_character(self.character_of(time, player))

    # TODO fix names
    def character_kind(self, character: ExprRef) -> ExprRef:
        return self._kind_of_character(character)

    def character_in_setup(self, character: Character) -> ExprRef:
        setup_time = self._time_ctx.setup_time()
        symbol = self.symbol_for(character)

        return Or(self.character_of(setup_time, p) == symbol for p in self._player_ctx.player_symbols)

    def _believed_character_constraints(self):
        p = Const("p", self._player_ctx.PlayerSort)

        return [
            ForAll(
                [p],
                And(
                    # Each player must always believe themself to be something eligible for their character.
                    # For instance, a Drunk must always believe themself to be a Townsfolk, and an Imp must always
                    # believe themself to be an Imp.
                    And(
                        Implies(
                            self.character_of(t, p) == self.symbol_for(descriptor.character()),
                            Or(
                                self._believed_character_of(t, p) == candidate
                                for candidate in self.symbols_for(descriptor.eligible_believed_characters())
                            ),
                        )
                        for descriptor in self._script_ctx.character_descriptors()
                    ),
                ),
                patterns=[self._believed_character_of(t, p)],
            )
            for t in self._time_ctx.valid_times()
        ]

    def _initially_distinct_constraints(self):
        setup_time = self._time_ctx.setup_time()

        return [
            Distinct(self._starting_character_of(p) for p in self._player_ctx.player_symbols),
            Distinct(self.believed_character_of(setup_time, p) for p in self._player_ctx.player_symbols),
        ]

    def _initial_count_constraints(self) -> list[ExprRef]:
        base_counts = base_character_kind_counts_for(self._player_ctx.num_players)

        # TODO allow other kinds of setup modification
        modifications = {
            CharacterKind.OUTSIDER: Sum(
                effect.outsider_count_modification() for effect in self._game_ctx.all_effects_for(SetupEffect)
            )
        }

        # We let the number of Townsfolk be whatever is required to make all other constraints work.
        expected_counts: dict[CharacterKind, ExprRef] = {
            kind: base_counts[kind] + modifications.get(kind, 0)
            for kind in CharacterKind
            if kind != CharacterKind.TOWNSFOLK
        }

        actual_counts: dict[CharacterKind, ExprRef] = {
            kind: Sum(
                If(self.character_kind(self._starting_character_of(p)) == self.symbol_for(kind), 1, 0)
                for p in self._player_ctx.player_symbols
            )
            for kind in CharacterKind
        }

        return [
            actual_counts[kind] == If(expected_counts[kind] >= IntVal(0), expected_counts[kind], 0)
            for kind in CharacterKind
            if kind != CharacterKind.TOWNSFOLK
        ]

    def _kind_constraints(self) -> list[ExprRef]:
        return [
            self._kind_of_character(self.symbol_for(descriptor.character())) == self.symbol_for(descriptor.kind())
            for descriptor in self._script_ctx.character_descriptors()
        ]

    def _change_constraints(self) -> list[ExprRef]:
        p = Const("p", self._player_ctx.PlayerSort)

        change_by_time = {
            t: single_present_value_from(
                [effect.change_at(t, p) for effect in self._game_ctx.all_effects_for(CharacterChangeEffect)],
                absent=self.CharacterChangeKind.unchanged,
            )
            for t in self._time_ctx.normal_times()
        }

        return [
            ForAll(
                [p],
                self._character_of(self._time_ctx.setup_time(), p) == self._starting_character_of(p),
                patterns=[
                    self._character_of(self._time_ctx.setup_time(), p),
                ],
            ),
            *(
                ForAll(
                    [p],
                    self._character_of(t, p)
                    == If(
                        self.CharacterChangeKind.is_changed(change_by_time[t]),
                        self.CharacterChangeKind.new_character(change_by_time[t]),
                        self._character_of(t - 1, p),
                    ),
                    patterns=[self._character_of(t, p)],
                )
                for t in self._time_ctx.normal_times()
            ),
        ]

    def constraints(self) -> list[ExprRef]:
        return [
            *self._initially_distinct_constraints(),
            *self._initial_count_constraints(),
            *self._believed_character_constraints(),
            *self._kind_constraints(),
            *self._change_constraints(),
        ]
