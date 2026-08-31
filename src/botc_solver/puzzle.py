from z3 import *

from botc_solver.character import Character, CharacterHeader, CharacterKind
from botc_solver.characters.one_of_two import OneOfTwoCharacterHeader
from botc_solver.characters.tb_info import ChefDescriptor, EmpathDescriptor
from botc_solver.characters.tb_minions import BaronDescriptor, ScarletWomanDescriptor, SpyDescriptor
from botc_solver.characters.tb_outsiders import DrunkDescriptor, RecluseDescriptor
from botc_solver.characters.util import CommonDescriptor, CommonHeader
from botc_solver.constraints.abilities import AbilityContext
from botc_solver.constraints.actions import ActionContext
from botc_solver.constraints.alignment import AlignmentContext
from botc_solver.constraints.characters import CharacterContext
from botc_solver.constraints.demon import DemonContext, DemonEffect
from botc_solver.constraints.life import LifeContext
from botc_solver.constraints.player import PlayerContext
from botc_solver.constraints.registration import RegistrationContext
from botc_solver.constraints.script import ScriptContext
from botc_solver.constraints.time import NightEffect, NightStep, TimeContext
from botc_solver.game_context import GameContext


def dummy_header_for(character: Character, kind: CharacterKind) -> CharacterHeader:
    return CommonHeader(
        character=character,
        kind=kind,
        descriptor_fn=CommonDescriptor,
    )


def headers_for(characters: Iterable[tuple[Character, CharacterKind]]) -> list[CharacterHeader]:
    return [dummy_header_for(c, k) for c, k in characters]


def weekly_puzzle_3a():
    context = GameContext()

    context.make_element(
        ScriptContext,
        headers=(
            headers_for(
                [
                    # The Imp doesn't get a chance to kill, so we don't have to actually implement it.
                    (Character.IMP, CharacterKind.DEMON),
                    (Character.SLAYER, CharacterKind.TOWNSFOLK),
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
                CommonHeader(Character.RECLUSE, CharacterKind.OUTSIDER, RecluseDescriptor),
                CommonHeader(Character.DRUNK, CharacterKind.OUTSIDER, DrunkDescriptor),
                CommonHeader(Character.SPY, CharacterKind.MINION, SpyDescriptor),
                CommonHeader(Character.BARON, CharacterKind.MINION, BaronDescriptor),
                CommonHeader(Character.SCARLET_WOMAN, CharacterKind.MINION, ScarletWomanDescriptor),
            ]
        ),
    )

    context.make_element(PlayerContext, num_players=7)
    context.make_element(TimeContext, current_day=1)
    context.make_element(CharacterContext)
    context.make_element(AlignmentContext)
    context.make_element(DemonContext)
    context.make_element(LifeContext)
    context.make_element(RegistrationContext)
    context.make_element(AbilityContext)
    context.make_element(ActionContext)

    context.seal()

    solver = Solver()

    for constraint in context.constraints():
        solver.add(constraint)

    solver.push()

    time_ctx = context[TimeContext]
    player_ctx = context[PlayerContext]
    character_ctx = context[CharacterContext]
    action_ctx = context[ActionContext]
    alignment_ctx = context[AlignmentContext]
    registration_ctx = context[RegistrationContext]

    ReadSort = action_ctx.ReadSort

    Me = player_ctx.player_symbols[0]
    Aoife = player_ctx.player_symbols[1]
    Tom = player_ctx.player_symbols[2]
    Sula = player_ctx.player_symbols[3]
    Matthew = player_ctx.player_symbols[4]
    Oscar = player_ctx.player_symbols[5]
    Josh = player_ctx.player_symbols[6]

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
        claims_character(Me, Character.SLAYER),
        claims_character(Aoife, Character.CHEF, ReadSort.int_read(0)),
        claims_character(Tom, Character.RECLUSE),
        claims_character(
            Sula,
            Character.INVESTIGATOR,
            ReadSort.two_players_and_character_read(Me, Aoife, character_ctx.symbol_for(Character.BARON)),
        ),
        claims_character(
            Matthew,
            Character.WASHERWOMAN,
            ReadSort.two_players_and_character_read(Aoife, Oscar, character_ctx.symbol_for(Character.LIBRARIAN)),
        ),
        claims_character(
            Oscar,
            Character.LIBRARIAN,
            ReadSort.bool_read(False),
        ),
        claims_character(Josh, Character.EMPATH, ReadSort.int_read(0)),
        # Slayer shot
        alignment_ctx.is_good(time_ctx.setup_time(), Me),
        character_ctx.character_of(time_ctx.day_start(1), Me) == character_ctx.symbol_for(Character.SLAYER),
        (
            character_ctx.character_kind(registration_ctx.player_registered_character_at(time_ctx.day_start(1), Tom))
            == character_ctx.symbol_for(CharacterKind.DEMON)
        ),
        Implies(
            character_ctx.starting_character_of(Tom) == character_ctx.symbol_for(Character.IMP),
            character_ctx.is_in_setup(Character.SCARLET_WOMAN),
        ),
    ]

    for constraint in puzzle_constraints:
        solver.add(constraint)

    check_result = solver.check()
    print(check_result)

    if check_result == sat:
        model = solver.model()

        for player in player_ctx.player_symbols:
            print(f"{player}: {model.eval(character_ctx.character_of(time_ctx.setup_time(), player))}")
    elif check_result == unknown:
        print(solver.reason_unknown())
