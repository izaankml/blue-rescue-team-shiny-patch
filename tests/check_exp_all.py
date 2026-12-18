"""Checks Exp All: counting the leader's exp, banking a share for the Pokémon at home,
receiving it on the next floor, and keeping banks through roster changes, quicksaves,
and saves."""

import check_shinies
from check_shinies import (
    EVOLVE,
    FRIEND_AREA_COUNT,
    FRIEND_AREAS_POINTER,
    PIDGEY,
    PURIST,
    quicksave,
    reach_next_floor,
    start,
    with_settings,
)
from check_recruiting import defeat
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies
from game import (
    FLAG_EXISTS,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    SPECIES_OFFSET,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_exp_all.dst"
SHOTS = PROJECT / "build" / "shots"

EXP_ALL = 1
OFF, HALF, FULL = range(3)
LEVEL_OFFSET = 9
EXP_OFFSET = 0x18
ROSTER_LEVEL_OFFSET = 3
DUNGEON_TEAM_OFFSET = 0x6780
DUNGEON_MON_SIZE = 84
ROSTER_INDEX_OFFSET = 8
DISPLAY_DUNGEON_MESSAGE = 0x0215CD54
GET_FRIEND_AREA_CAPACITY = 0x0206173C
GET_FRIEND_AREA = 0x0205AEFC
PIDGEOTTO = 17
POKEMON_COPY = STUB_DATA + 0x100

SYMBOLS = patch_symbols()
BANKS = SYMBOLS["sBankedExp"]
RUN_EXP = SYMBOLS["sRunExp"]


def settings_with(exp_all: int) -> tuple[int, ...]:
    """Exp All set as given, with no Pokémon that would join when beaten."""
    values = list(with_settings(PURIST, recruit_non_shiny=0))
    values[EXP_ALL] = exp_all
    return tuple(values)


def bank(game: Game, index: int) -> int:
    return game.read_u32(BANKS + index * 4)


def set_bank(game: Game, index: int, amount: int) -> None:
    game.write_u32(BANKS + index * 4, amount)


def leader(game: Game) -> dict:
    return next(member for member in game.team() if member["leads"])


def leader_exp(game: Game) -> int:
    return game.read_u32(leader(game)["info"] + EXP_OFFSET)


def leader_roster_index(game: Game) -> int:
    team = game.read_u32(ROSTER_POINTER) + DUNGEON_TEAM_OFFSET
    for slot in range(4):
        member = team + slot * DUNGEON_MON_SIZE
        if game.read_u16(member) & FLAG_EXISTS and game.read_u8(member + 2):
            return game.read_u16(member + ROSTER_INDEX_OFFSET)
    raise RuntimeError("no leader in the dungeon team")


def defeat_and_settle(game: Game, wild: int) -> None:
    defeat(game, wild)
    game.wait_for_move()


def check_counting(game: Game) -> None:
    wild = start(game, settings_with(HALF))
    exp_before, counted_before = leader_exp(game), game.read_u32(RUN_EXP)
    defeat_and_settle(game, wild)
    earned, counted = leader_exp(game) - exp_before, game.read_u32(RUN_EXP) - counted_before
    check(f"the leader's exp from a defeat is counted ({counted} of {earned})", counted > 0 and counted == earned)

    wild = start(game, settings_with(HALF))
    game.write_u8(leader(game)["info"] + LEVEL_OFFSET, 100)
    exp_before, counted_before = leader_exp(game), game.read_u32(RUN_EXP)
    defeat_and_settle(game, wild)
    counted = game.read_u32(RUN_EXP) - counted_before
    check(f"a leader at level 100 still earns for the bench ({counted})", counted > 0 and leader_exp(game) == exp_before)


def check_grant(game: Game) -> None:
    start(game, settings_with(HALF))
    remove_enemies(game)
    index = leader_roster_index(game)
    set_bank(game, index, 300)
    exp_before = leader_exp(game)
    reach_next_floor(game)
    game.run(120)
    game.wait_for_move()
    check(f"a member receives its bank on the next floor ({leader_exp(game) - exp_before})", leader_exp(game) - exp_before == 300)
    check("its bank is then empty", bank(game, index) == 0)
    game.screenshot(SHOTS / "check_exp_all_grant.png")

    start(game, settings_with(OFF))
    remove_enemies(game)
    set_bank(game, index, 300)
    exp_before = leader_exp(game)
    reach_next_floor(game)
    game.run(120)
    game.wait_for_move()
    check("with Exp All off, the bank waits", leader_exp(game) == exp_before and bank(game, index) == 300)


def open_all_friend_areas(game: Game) -> None:
    areas = game.read_u32(FRIEND_AREAS_POINTER)
    for area in range(1, FRIEND_AREA_COUNT):
        game.write_u8(areas + area, 1)


def check_roster_changes(game: Game) -> None:
    start(game, settings_with(HALF))
    open_all_friend_areas(game)
    roster = game.read_u32(ROSTER_POINTER)
    area = call_in_dungeon(game, GET_FRIEND_AREA, PIDGEY) & 0xFF
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, area, STUB_DATA, 0)
    spots, first = game.read_u16(STUB_DATA), game.read_u32(STUB_DATA + 8)
    for index in range(first, first + spots):
        set_bank(game, index, 777)

    for offset in range(POKEMON_SIZE):
        game.write_u8(POKEMON_COPY + offset, game.read_u8(roster + offset))
    game.write_u16(POKEMON_COPY, FLAG_EXISTS)
    game.write_u8(POKEMON_COPY + 2, 0)
    game.write_u16(POKEMON_COPY + SPECIES_OFFSET, PIDGEY)
    # The area's first place is taken now and free again before evolving, so the
    # evolved Pokémon moves to another place.
    game.write_u16(roster + first * POKEMON_SIZE, FLAG_EXISTS)
    added = call_in_dungeon(game, SYMBOLS["AddToRoster"], POKEMON_COPY)
    game.write_u16(roster + first * POKEMON_SIZE, 0)
    index = (added - roster) // POKEMON_SIZE
    others = [bank(game, other) for other in range(first, first + spots) if other != index]
    check(
        f"a Pokémon added to the roster starts with an empty bank (place {index})",
        bank(game, index) == 0 and others == [777] * len(others),
    )

    set_bank(game, index, 1234)
    evolved = call_in_dungeon(game, EVOLVE, roster + index * POKEMON_SIZE, PIDGEOTTO)
    new_index = (evolved - roster) // POKEMON_SIZE
    check(
        f"an evolved Pokémon keeps its bank (place {index} to {new_index})",
        game.read_u16(evolved + SPECIES_OFFSET) == PIDGEOTTO and new_index != index
        and bank(game, new_index) == 1234 and bank(game, index) == 0,
    )


def check_quicksave(game: Game) -> None:
    wild = start(game, settings_with(HALF))
    defeat_and_settle(game, wild)
    counted = game.read_u32(RUN_EXP)
    set_bank(game, 200, 4321)
    quicksave(game)
    game.emulator.reset()
    game.run(30)
    if not game.resume_quicksave():
        raise RuntimeError("the quicksave did not lead back to the dungeon")
    check(f"the run's count survives a quicksave ({game.read_u32(RUN_EXP)} of {counted})", counted > 0 and game.read_u32(RUN_EXP) == counted)
    check("banks survive a quicksave", bank(game, 200) == 4321)


def add_home_pokemon(game: Game, level: int) -> int:
    """Adds a Pokémon that stays at home. Gives its place in the roster."""
    roster = game.read_u32(ROSTER_POINTER)
    index = next(place for place in range(250, 413) if not game.read_u16(roster + place * POKEMON_SIZE) & FLAG_EXISTS)
    entry = roster + index * POKEMON_SIZE
    for offset in range(POKEMON_SIZE):
        game.write_u8(entry + offset, game.read_u8(roster + offset))
    game.write_u16(entry, FLAG_EXISTS)
    game.write_u8(entry + 2, 0)
    game.write_u8(entry + ROSTER_LEVEL_OFFSET, level)
    set_bank(game, index, 0)
    return index


def check_banking(game: Game) -> None:
    settings = settings_with(HALF)
    start(game, settings)
    at_home = add_home_pokemon(game, 5)
    at_level_100 = add_home_pokemon(game, 100)
    team_member = leader_roster_index(game)
    game.write_u32(RUN_EXP, 1000)

    registers = game.emulator.memory.register_arm9
    gathered: list[int] = []
    messages: list[int] = []
    game.emulator.memory.register_exec(SYMBOLS["GatherTeamWithExpAll"], lambda _address, _size: gathered.append(game.read_u32(RUN_EXP)))
    game.emulator.memory.register_exec(DISPLAY_DUNGEON_MESSAGE, lambda _address, _size: messages.append(registers.r1))
    remove_enemies(game)
    game.clear_dungeon()
    game.emulator.memory.register_exec(SYMBOLS["GatherTeamWithExpAll"], None)
    game.emulator.memory.register_exec(DISPLAY_DUNGEON_MESSAGE, None)

    share = gathered[0] // 2 if gathered else -1
    check(f"a Pokémon at home banks half the run ({bank(game, at_home)} of {gathered})", share > 0 and bank(game, at_home) == share)
    check("one at level 100 banks nothing", bank(game, at_level_100) == 0)
    check("a team member banks nothing", bank(game, team_member) == 0)
    check("the run's count starts over", game.read_u32(RUN_EXP) == 0)
    check("the player is told that the friends at home gained exp", SYMBOLS["sFriendsGainedExpText"] in messages)

    game.walk_to_team_base()
    check("the game saves at the bed", game.save_at_bed())
    game.emulator.reset()
    game.run(30)
    check("the save loads", game.load_save())
    check(f"the bank is kept in the save ({bank(game, at_home)})", bank(game, at_home) == share)


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))

    check_counting(game)
    check_grant(game)
    check_roster_changes(game)
    check_quicksave(game)
    check_banking(game)
    finish()


if __name__ == "__main__":
    main()
