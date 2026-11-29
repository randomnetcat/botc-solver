from functools import cached_property

from z3 import *

from botc_solver.character import Character, CharacterKind
from botc_solver.character_descriptor import CharacterHeader
from botc_solver.characters.one_of_two import OneOfTwoCharacterHeader
from botc_solver.characters.tb_demon import ImpDescriptor
from botc_solver.characters.tb_info import ChefDescriptor, EmpathDescriptor, SlayerDescriptor, SlayerShot
from botc_solver.characters.tb_minions import BaronDescriptor, ScarletWomanDescriptor, SpyDescriptor
from botc_solver.characters.tb_outsiders import DrunkDescriptor, RecluseDescriptor
from botc_solver.characters.util import CommonDescriptor, CommonHeader
from botc_solver.constraints.abilities import AbilityContext
from botc_solver.constraints.actions import ActionContext
from botc_solver.constraints.alignment import AlignmentContext
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.day_action import DayActionContext, DayAction, DayActionEffect
from botc_solver.constraints.demon import DemonContext, DemonEffect
from botc_solver.constraints.game_end import GameEndContext
from botc_solver.constraints.life import LifeContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.registration import RegistrationContext
from botc_solver.constraints.script import ScriptContext
from botc_solver.constraints.time import NightEffect, NightStep, TimeContext
from botc_solver.game_context import GameContext, GameElement


def dummy_header_for(character: Character, kind: CharacterKind) -> CharacterHeader:
    return CommonHeader(
        character=character,
        kind=kind,
        descriptor_fn=CommonDescriptor,
    )


def headers_for(characters: Iterable[tuple[Character, CharacterKind]]) -> list[CharacterHeader]:
    return [dummy_header_for(c, k) for c, k in characters]


class _PuzzleContext(GameElement, DayActionEffect):
    def __init__(self, game_ctx: GameContext):
        self._game_ctx = game_ctx

    @cached_property
    def _result(self):
        return _make_puzzle_state(self._game_ctx)

    def constraints(self) -> list[ExprRef]:
        return self._result[0]

    def day_actions(self) -> list[DayAction]:
        return self._result[1]


def weekly_puzzle_3b():
    context = GameContext()

    context.make_element(
        ScriptContext,
        headers=(
                headers_for(
                    [
                        (Character.SAINT, CharacterKind.OUTSIDER),
                        (Character.BUTLER, CharacterKind.OUTSIDER),
                    ]
                )
                + [
                    OneOfTwoCharacterHeader(Character.WASHERWOMAN, CharacterKind.TOWNSFOLK),
                    OneOfTwoCharacterHeader(Character.LIBRARIAN, CharacterKind.OUTSIDER),
                    OneOfTwoCharacterHeader(Character.INVESTIGATOR, CharacterKind.MINION),
                    CommonHeader(Character.CHEF, CharacterKind.TOWNSFOLK, ChefDescriptor),
                    CommonHeader(Character.EMPATH, CharacterKind.TOWNSFOLK, EmpathDescriptor),
                    CommonHeader(Character.SLAYER, CharacterKind.TOWNSFOLK, SlayerDescriptor),
                    CommonHeader(Character.RECLUSE, CharacterKind.OUTSIDER, RecluseDescriptor),
                    CommonHeader(Character.DRUNK, CharacterKind.OUTSIDER, DrunkDescriptor),
                    CommonHeader(Character.SPY, CharacterKind.MINION, SpyDescriptor),
                    CommonHeader(Character.BARON, CharacterKind.MINION, BaronDescriptor),
                    CommonHeader(Character.SCARLET_WOMAN, CharacterKind.MINION, ScarletWomanDescriptor),
                    CommonHeader(Character.IMP, CharacterKind.DEMON, ImpDescriptor),
                ]
        ),
    )

    context.make_element(PlayerContext, num_players=8)
    context.make_element(TimeContext, current_day=1)
    context.make_element(CharacterContext)
    context.make_element(AlignmentContext)
    context.make_element(DemonContext)
    context.make_element(LifeContext)
    context.make_element(RegistrationContext)
    context.make_element(AbilityContext)
    context.make_element(ActionContext)
    context.make_element(DayActionContext)
    context.make_element(GameEndContext)
    context.make_element(_PuzzleContext)

    context.seal()

    solver = Solver()

    for constraint in context.constraints():
        solver.add(constraint)

    print("running...")
    check_result = solver.check()
    print(check_result)

    if check_result == sat:
        model = solver.model()

        for player in context[PlayerContext].player_symbols:
            print(
                f"{player}: {model.eval(context[CharacterContext].character_of(context[TimeContext].setup_time(), player))}"
            )
    elif check_result == unknown:
        print(solver.reason_unknown())


def _make_puzzle_state(game_ctx: GameContext) -> tuple[list[ExprRef], list[DayAction]]:
    time_ctx = game_ctx[TimeContext]
    player_ctx = game_ctx[PlayerContext]
    character_ctx = game_ctx[CharacterContext]
    action_ctx = game_ctx[ActionContext]
    alignment_ctx = game_ctx[AlignmentContext]
    registration_ctx = game_ctx[RegistrationContext]
    life_ctx = game_ctx[LifeContext]

    ReadSort = action_ctx.ReadSort

    Me = player_ctx.player_symbols[0]
    Tim = player_ctx.player_symbols[1]
    Sarah = player_ctx.player_symbols[2]
    Hannah = player_ctx.player_symbols[3]
    Dan = player_ctx.player_symbols[4]
    Anna = player_ctx.player_symbols[5]
    Matt = player_ctx.player_symbols[6]
    Fraser = player_ctx.player_symbols[7]

    shot = SlayerShot(shooter=Me, target=Anna, time=time_ctx.day_action_time(1, 1), killed=True)

    def claims_character(player: ExprRef, character: Character, read: ExprRef | None = None):
        return Implies(
            alignment_ctx.is_good(time_ctx.setup_time(), player),
            And(
                character_ctx.believed_character_of(time_ctx.setup_time(), player)
                == character_ctx.symbol_for(character),
                (
                    action_ctx.player_read(time_ctx.night_step_time(1, NightStep(character, 0)), player) == read
                    if read is not None
                    else True
                ),
            ),
        )

    puzzle_constraints = [
        claims_character(
            Me,
            Character.SLAYER,
        ),
        claims_character(
            Tim,
            Character.LIBRARIAN,
            ReadSort.two_players_and_character_read(Me, Hannah, character_ctx.symbol_for(Character.DRUNK)),
        ),
        claims_character(
            Sarah,
            Character.INVESTIGATOR,
            ReadSort.two_players_and_character_read(Tim, Fraser, character_ctx.symbol_for(Character.SCARLET_WOMAN)),
        ),
        claims_character(
            Hannah,
            Character.SAINT,
        ),
        claims_character(
            Dan,
            Character.CHEF,
            ReadSort.int_read(0),
        ),
        claims_character(
            Anna,
            Character.RECLUSE,
        ),
        claims_character(
            Matt,
            Character.WASHERWOMAN,
            ReadSort.two_players_and_character_read(Tim, Dan, character_ctx.symbol_for(Character.LIBRARIAN)),
        ),
        claims_character(
            Fraser,
            Character.EMPATH,
            ReadSort.int_read(0),
        ),
        alignment_ctx.is_good(time_ctx.setup_time(), Me),
        And(
            life_ctx.is_alive_at(t, p) == If(p == Anna, t < shot.time, True)
            for t in time_ctx.normal_times()
            for p in player_ctx.player_symbols
        ),
    ]

    return puzzle_constraints, [shot]


if __name__ == "__main__":
    weekly_puzzle_3b()
