"""Checks recruiting: species that never join in the original game, permanent recruits, and a
shiny that joins a full Friend Area."""

import check_shinies
from check_shinies import (
    ALWAYS_SHINY,
    DIRECTION_OFFSET,
    FLYAWAY_FOREST,
    FRIEND_AREAS_POINTER,
    HP_OFFSET,
    PIDGEY,
    info_of,
    quicksave,
    reach_next_floor,
    set_shiny,
    set_species,
    start,
    with_settings,
)
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies, wild_pokemon
from game import (
    FLAG_EXISTS,
    FLAG_SHINY,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    ROSTER_SIZE,
    SPECIES_OFFSET,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_recruiting.dst"
SHOTS = PROJECT / "build" / "shots"

PERMANENT_RECRUITS = 3
VENUSAUR, GYARADOS, LAPRAS = 3, 130, 131
SPRITE_TILE_OFFSET = 0x68
SPRITE_SLOT_COUNT_OFFSET = 0x136
FIRST_SPARE_TILE = 0x400
RECRUIT_RATE_NEVER = -999
GET_RECRUIT_RATE = 0x0205ADD0
GET_FRIEND_AREA_CAPACITY = 0x0206173C
RELEASE_MENU = 0x0217CC24
DUNGEON_TEAM_OFFSET = 0x6780
DUNGEON_MON_SIZE = 84
ROSTER_INDEX_OFFSET = 8
DUNGEON_MON_SPECIES_OFFSET = 12
DUNGEON_MON_NAME_OFFSET = 74
POKEMON_NAME_OFFSET = 0x36
JOINED_AT_OFFSET = 4
THUNDERWAVE_CAVE = 1

# The random numbers that decide what happens in a dungeon, and a start for them that lets an attack hit
DUNGEON_RANDOM_STATE = 0x021C278C
SEED_THAT_HITS = 1899


def signed(value: int) -> int:
    return value - (1 << 32) if value & (1 << 31) else value


def settings_with_permanent(permanent: bool) -> tuple[int, ...]:
    values = list(ALWAYS_SHINY)
    values[PERMANENT_RECRUITS] = int(permanent)
    return tuple(values)


def walk_out(game: Game) -> None:
    """Clears the dungeon with no Pokémon left that would join, so no nickname prompt opens."""
    values = list(with_settings(0, recruit_non_shiny=0))
    values[PERMANENT_RECRUITS] = 1
    game.write_settings(tuple(values))
    remove_enemies(game)
    game.clear_dungeon()


def roster_entries(game: Game, species: int) -> list[int]:
    start_address = game.read_u32(ROSTER_POINTER)
    entries = []
    for slot in range(ROSTER_SIZE):
        pokemon = start_address + slot * POKEMON_SIZE
        if game.read_u16(pokemon) & FLAG_EXISTS and game.read_u16(pokemon + SPECIES_OFFSET) == species:
            entries.append(slot)
    return entries


def new_member(game: Game, species: int) -> int:
    """The team entry of the member of a species, or 0."""
    team = game.read_u32(ROSTER_POINTER) + DUNGEON_TEAM_OFFSET
    for slot in range(4):
        member = team + slot * DUNGEON_MON_SIZE
        if game.read_u16(member) & FLAG_EXISTS and game.read_u16(member + DUNGEON_MON_SPECIES_OFFSET) == species:
            return member
    return 0


def defeat(game: Game, wild: int) -> None:
    """Attacks the Pokémon beside the leader until it is beaten. The leader has to beat it itself, since a
    Pokémon beaten by an ally never joins."""
    leader = next(member for member in game.team() if member["leads"])
    facing = game.read_u8(leader["info"] + DIRECTION_OFFSET)
    for _ in range(12):
        game.write_u16(info_of(game, wild) + HP_OFFSET, 1)
        game.write_u16(leader["info"] + HP_OFFSET, 30)
        game.write_u8(leader["info"] + DIRECTION_OFFSET, facing)
        game.write_u32(DUNGEON_RANDOM_STATE, SEED_THAT_HITS)
        game.press("A", hold=4, settle=110)
        if game.read_u16(info_of(game, wild) + HP_OFFSET) == 0 or not game.awaiting_move():
            return


def finish_join(game: Game, team_size: int) -> bool:
    for step in range(60):
        if len(game.team()) == team_size and game.awaiting_move():
            return True
        game.advance_story(step)
    return False


def recruit_shiny_pidgey(game: Game, settings: tuple[int, ...], area_open: bool) -> int:
    """Lets a shiny Pidgey join after a fight. Gives its team entry."""
    wild = start(game, settings)
    set_species(game, wild, PIDGEY)
    set_shiny(game, wild, True)
    game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + FLYAWAY_FOREST, int(area_open))
    defeat(game, wild)
    if not finish_join(game, 3):
        raise RuntimeError("the shiny never joined")
    return new_member(game, PIDGEY)


def give_up(game: Game) -> None:
    """Gives up the run from the quicksave menu and waits for the town."""
    for key in ("X", "UP", "UP", "A", "DOWN", "A", "DOWN", "A"):
        game.press(key, hold=4, settle=40)
    # The question starts on No, once its text is complete.
    game.run(120)
    for key in ("UP", "A"):
        game.press(key, hold=4, settle=40)
    frames_in_town = 0
    for _ in range(150):
        game.press("A", hold=4, settle=30)
        frames_in_town = 0 if game.team() else frames_in_town + 34
        if frames_in_town >= 900:
            return
    raise RuntimeError("the run did not end")


def check_rates(game: Game) -> None:
    game.emulator.savestate.load_file(str(STATE))
    game.run(2)
    rate_for_all = patch_symbols()["GetRecruitRateForAll"]
    original = signed(call_in_dungeon(game, GET_RECRUIT_RATE, VENUSAUR))
    check("the original game never lets Venusaur join", original == RECRUIT_RATE_NEVER)
    check("Venusaur joins at Red's rate of -33.9%", signed(call_in_dungeon(game, rate_for_all, VENUSAUR)) == -339)
    pidgey = signed(call_in_dungeon(game, GET_RECRUIT_RATE, PIDGEY))
    check("other rates stay the same", signed(call_in_dungeon(game, rate_for_all, PIDGEY)) == pidgey)


def check_permanent(game: Game) -> None:
    member = recruit_shiny_pidgey(game, settings_with_permanent(True), area_open=False)
    roster_index = game.read_u16(member + ROSTER_INDEX_OFFSET)
    check("a recruit is in the roster as soon as it joins", roster_entries(game, PIDGEY) == [roster_index])
    roster_entry = game.read_u32(ROSTER_POINTER) + roster_index * POKEMON_SIZE
    check("its roster entry is shiny", bool(game.read_u16(roster_entry) & FLAG_SHINY))
    names_match = all(
        game.read_u8(roster_entry + POKEMON_NAME_OFFSET + index) == game.read_u8(member + DUNGEON_MON_NAME_OFFSET + index)
        for index in range(10)
    )
    check("its roster entry has the name from joining", names_match)
    give_up(game)
    check("it stays in the roster when the run is given up", roster_entries(game, PIDGEY) == [roster_index])

    member = recruit_shiny_pidgey(game, settings_with_permanent(True), area_open=False)
    walk_out(game)
    check("it is in the roster once after a cleared dungeon", len(roster_entries(game, PIDGEY)) == 1)

    member = recruit_shiny_pidgey(game, settings_with_permanent(False), area_open=False)
    check("with permanent recruits off, it is not in the roster during the run", not roster_entries(game, PIDGEY))
    check("its team entry has no roster place", game.read_u16(member + ROSTER_INDEX_OFFSET) == 0xFFFF)
    give_up(game)
    check("with permanent recruits off, it is lost when the run is given up", not roster_entries(game, PIDGEY))


def fill_flyaway_forest(game: Game) -> list[int]:
    """Opens Flyaway Forest and fills it with Pokémon that stay at home. Gives their roster places."""
    game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + FLYAWAY_FOREST, 1)
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, FLYAWAY_FOREST, STUB_DATA, 0)
    spots = game.read_u16(STUB_DATA)
    first = game.read_u32(STUB_DATA + 8)
    roster = game.read_u32(ROSTER_POINTER)
    template = [game.read_u8(roster + index) for index in range(POKEMON_SIZE)]
    for slot in range(first, first + spots):
        entry = roster + slot * POKEMON_SIZE
        for index, value in enumerate(template):
            game.write_u8(entry + index, value)
        game.write_u16(entry, FLAG_EXISTS)
        game.write_u8(entry + 2, 0)
        game.write_u8(entry + JOINED_AT_OFFSET, THUNDERWAVE_CAVE)
        game.write_u16(entry + SPECIES_OFFSET, PIDGEY)
    return list(range(first, first + spots))


def join_full_area(game: Game, release_newcomer: bool) -> tuple[list[int], int]:
    """A shiny Pidgey joins with Flyaway Forest full. Gives the area's places and how many
    Pokémon the release menu listed."""
    wild = start(game, settings_with_permanent(True))
    set_species(game, wild, PIDGEY)
    set_shiny(game, wild, True)
    places = fill_flyaway_forest(game)
    menus: list[int] = []
    registers = game.emulator.memory.register_arm9
    game.emulator.memory.register_exec(RELEASE_MENU, lambda _address, _size: menus.append(registers.r2))
    defeat(game, wild)
    for _ in range(80):
        if menus:
            break
        game.press("A", hold=4, settle=30)
    game.emulator.memory.register_exec(RELEASE_MENU, None)
    if not menus:
        game.screenshot(SHOTS / "check_recruiting_no_menu.png")
        return places, 0
    game.run(60)
    if release_newcomer:
        for _ in range(menus[0] - 1):
            game.press("DOWN", hold=4, settle=12)
    game.screenshot(SHOTS / "check_recruiting_menu.png")
    for key in ("A", "A", "B", "A"):
        game.press(key, hold=4, settle=40)
    game.screenshot(SHOTS / "check_recruiting_after_menu.png")
    return places, menus[0]


def check_full_area(game: Game) -> None:
    start(game, settings_with_permanent(True))
    fill_flyaway_forest(game)
    leader = next(member for member in game.team() if member["leads"])
    has_room = patch_symbols()["HasRoomToJoin"]
    check("a normal Pokémon is refused when its area is full", not call_in_dungeon(game, has_room, leader["entity"], PIDGEY, 0) & 0xFF)
    check("a shiny is not", bool(call_in_dungeon(game, has_room, leader["entity"], PIDGEY, 1) & 0xFF))

    places, listed = join_full_area(game, release_newcomer=False)
    check(f"a shiny opens the release menu with the area's {len(places)} Pokémon and itself", listed == len(places) + 1)
    joined = finish_join(game, 3)
    check("the shiny joins after one is released", joined)
    member = new_member(game, PIDGEY)
    roster_index = game.read_u16(member + ROSTER_INDEX_OFFSET) if member else -1
    check("it takes the released Pokémon's place in the roster", roster_index == places[0])
    remaining = [slot for slot in places if game.read_u16(game.read_u32(ROSTER_POINTER) + slot * POKEMON_SIZE) & FLAG_EXISTS]
    check("the others stay", remaining == places)

    places, listed = join_full_area(game, release_newcomer=True)
    stayed = finish_join(game, 2)
    check("letting the shiny go keeps the team as it was", stayed and not new_member(game, PIDGEY))
    remaining = [slot for slot in places if game.read_u16(game.read_u32(ROSTER_POINTER) + slot * POKEMON_SIZE) & FLAG_EXISTS]
    check("and keeps every Pokémon in the area", remaining == places)


def sprite_tiles(game: Game) -> list[tuple[int, int]]:
    """The sprite tiles of every Pokémon on the floor, as start and end."""
    entities = [member["entity"] for member in game.team()] + wild_pokemon(game)
    tiles = []
    for entity in entities:
        first = game.read_u16(entity + SPRITE_TILE_OFFSET)
        # A spare sprite has one number, whatever the body size.
        count = 1 if first >= FIRST_SPARE_TILE else 16 * game.read_u8(info_of(game, entity) + SPRITE_SLOT_COUNT_OFFSET)
        tiles.append((first, first + count))
    return tiles


def share_tiles(tiles: list[tuple[int, int]]) -> bool:
    return any(a[0] < b[1] and b[0] < a[1] for index, a in enumerate(tiles) for b in tiles[index + 1:])


def check_big_team(game: Game) -> None:
    """A hero and partner of 4 stars each need 8 slots, two more than the team has."""
    start(game, settings_with_permanent(True))
    team = game.read_u32(ROSTER_POINTER) + DUNGEON_TEAM_OFFSET
    for slot, (member, species) in enumerate(zip(game.team(), (GYARADOS, LAPRAS))):
        game.write_u16(member["info"] + 2, species)
        game.write_u16(member["info"] + 4, species)
        game.write_u16(team + slot * DUNGEON_MON_SIZE + DUNGEON_MON_SPECIES_OFFSET, species)
    reach_next_floor(game)
    team_tiles = sorted(game.read_u16(member["entity"] + SPRITE_TILE_OFFSET) for member in game.team())
    check(f"a team of 8 stars reaches the next floor ({len(game.team())} members)", len(game.team()) == 2)
    check(f"one member is drawn from spare memory (tiles {[hex(tile) for tile in team_tiles]})", team_tiles == [0x40, FIRST_SPARE_TILE])
    tiles = sprite_tiles(game)
    check(f"no two of the {len(tiles)} Pokémon share sprite tiles", not share_tiles(tiles))
    game.screenshot(SHOTS / "check_recruiting_big_team.png")

    quicksave(game)
    game.emulator.reset()
    game.run(30)
    if not game.resume_quicksave():
        raise RuntimeError("the quicksave did not lead back to the dungeon")
    tiles = sprite_tiles(game)
    check(f"after a quicksave, no two of the {len(tiles)} Pokémon share sprite tiles", not share_tiles(tiles))
    game.screenshot(SHOTS / "check_recruiting_big_team_quicksave.png")


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))

    check_rates(game)
    check_big_team(game)
    check_full_area(game)
    check_permanent(game)
    finish()


if __name__ == "__main__":
    main()
