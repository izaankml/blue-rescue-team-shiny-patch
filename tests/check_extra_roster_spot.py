"""Checks Munchlax's own spot: a 414th roster entry that Frigid Cavern holds as its eighth place."""

import check_shinies
from check_recruiting import (
    JOINED_AT_OFFSET,
    ROSTER_INDEX_OFFSET,
    THUNDERWAVE_CAVE,
    defeat,
    finish_join,
    new_member,
    roster_entries,
    walk_out,
)
from check_shinies import ALWAYS_SHINY, FRIEND_AREAS_POINTER, PIDGEY, set_shiny, set_species, start
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon
from game import (
    FLAG_EXISTS,
    FLAG_SHINY,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    SCENARIO_MAIN,
    SPECIES_OFFSET,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_extra_roster_spot.dst"
SHOTS = PROJECT / "build" / "shots"
SYMBOLS = patch_symbols()

MUNCHLAX = 420
DECOY = 421
FRIGID_CAVERN = 48
FRIGID_CAVERN_MAP = 152
FRIEND_AREA_COUNT = 58
EXTRA_INDEX = 413
FLAG_ON_TEAM = 2
PERMANENT_RECRUITS = 3
PACKED_POKEMON_SIZE = 41

FRIEND_AREA_SETTINGS = 0x020C372C
FRIEND_AREA_OF_INDEX = 0x02061A60
GET_FRIEND_AREA = 0x0205AEFC
GET_FRIEND_AREA_CAPACITY = 0x0206173C
GET_FRIEND_AREA_CAPACITY_SHOWN = 0x02061628
GROUND_ENTER_READ = 0x0206C52C  # The map the town starts on is in r0 here.
LOAD_POKEMON_SPRITE = 0x021804BC
AFTER_THE_STORY = 28
FRIGID_CAVERN_PLACES = 0x02166A44
FRIGID_CAVERN_WALK_AREAS = 0x0216690C
FRIGID_CAVERN_PLACE_COUNT = 0x02166674
PLACE_SIZE = 24
WALK_AREA_SIZE = 8


def roster_entry(game: Game, index: int) -> int:
    return game.read_u32(ROSTER_POINTER) + index * POKEMON_SIZE


def bank(game: Game, index: int) -> int:
    return game.read_u32(SYMBOLS["sBankedExp"] + index * 4)


def expected_area(game: Game, index: int) -> int:
    total = 0
    for area in range(FRIEND_AREA_COUNT):
        capacity = game.read_u16(FRIEND_AREA_SETTINGS + area * 8)
        total += capacity - 0x10000 if capacity & 0x8000 else capacity
        if total > index:
            return area
    return 0


def fill_frigid_cavern(game: Game) -> list[int]:
    """Opens Frigid Cavern and fills its seven original places. Gives their roster places."""
    game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + FRIGID_CAVERN, 1)
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, FRIGID_CAVERN, STUB_DATA, 0)
    first = game.read_u32(STUB_DATA + 8)
    roster = game.read_u32(ROSTER_POINTER)
    template = [game.read_u8(roster + index) for index in range(POKEMON_SIZE)]
    places = list(range(first, first + 7))
    for slot in places:
        entry = roster + slot * POKEMON_SIZE
        for index, value in enumerate(template):
            game.write_u8(entry + index, value)
        game.write_u16(entry, FLAG_EXISTS)
        game.write_u8(entry + 2, 0)
        game.write_u8(entry + JOINED_AT_OFFSET, THUNDERWAVE_CAVE)
        game.write_u16(entry + SPECIES_OFFSET, PIDGEY)
    return places


def check_areas(game: Game) -> None:
    start(game)
    samples = (0, 1, 200, 383, 384, 390, 391, 412)
    matches = [call_in_dungeon(game, FRIEND_AREA_OF_INDEX, index) & 0xFF == expected_area(game, index) for index in samples]
    check("every original roster spot keeps its Friend Area", all(matches))
    check("the extra spot is in Frigid Cavern", call_in_dungeon(game, FRIEND_AREA_OF_INDEX, EXTRA_INDEX) & 0xFF == FRIGID_CAVERN)
    check("Munchlax lives in Frigid Cavern", call_in_dungeon(game, GET_FRIEND_AREA, MUNCHLAX) & 0xFF == FRIGID_CAVERN)
    check("Decoy has no Friend Area, as it is not a Pokémon", call_in_dungeon(game, GET_FRIEND_AREA, DECOY) & 0xFF == 0)
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, FRIGID_CAVERN, STUB_DATA, 0)
    check("Frigid Cavern adds no place while it is not open", game.read_u16(STUB_DATA) == 0)

    places = fill_frigid_cavern(game)
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, FRIGID_CAVERN, STUB_DATA, 0)
    spots, filled = game.read_u16(STUB_DATA), game.read_u16(STUB_DATA + 2)
    check(f"Frigid Cavern has 8 places ({spots}), 7 of them filled ({filled})", spots == 8 and filled == 7)
    game.write_u16(roster_entry(game, EXTRA_INDEX), FLAG_EXISTS)
    game.write_u16(roster_entry(game, EXTRA_INDEX) + SPECIES_OFFSET, MUNCHLAX)
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, FRIGID_CAVERN, STUB_DATA, 0)
    check("the extra spot counts as its eighth Pokémon", game.read_u16(STUB_DATA + 2) == 8)
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY_SHOWN, FRIGID_CAVERN, STUB_DATA, 1)
    check("menus count it as well", (game.read_u16(STUB_DATA), game.read_u16(STUB_DATA + 2)) == (8, 8))
    call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, FRIGID_CAVERN + 1, STUB_DATA, 0)
    check("the next area's spots do not move", game.read_u32(STUB_DATA + 8) == places[0] + len(places))


def check_join(game: Game) -> None:
    values = list(ALWAYS_SHINY)
    values[PERMANENT_RECRUITS] = 1
    wild = start(game, tuple(values))
    call_in_dungeon(game, LOAD_POKEMON_SPRITE, MUNCHLAX, 0)  # The game loads it when Munchlax spawns
    set_species(game, wild, MUNCHLAX)
    set_shiny(game, wild, True)
    places = fill_frigid_cavern(game)
    defeat(game, wild)
    joined = finish_join(game, 3)
    member = new_member(game, MUNCHLAX)
    check("a shiny Munchlax joins with Frigid Cavern's seven places full", joined and bool(member))
    check("it takes the extra spot", roster_entries(game, MUNCHLAX) == [EXTRA_INDEX])
    check("its team entry points at the extra spot", bool(member) and game.read_u16(member + ROSTER_INDEX_OFFSET) == EXTRA_INDEX)
    check("it is shiny in the roster", bool(game.read_u16(roster_entry(game, EXTRA_INDEX)) & FLAG_SHINY))
    filled = [slot for slot in places if game.read_u16(roster_entry(game, slot)) & FLAG_EXISTS]
    check("the other seven stay", filled == places)

    walk_out(game)
    check("it is still in the extra spot after the dungeon", roster_entries(game, MUNCHLAX) == [EXTRA_INDEX])
    check("it stays on the team", bool(game.read_u16(roster_entry(game, EXTRA_INDEX)) & FLAG_ON_TEAM))


def check_save(game: Game) -> None:
    game.walk_to_team_base()
    game.write_u32(SYMBOLS["sBankedExp"] + EXTRA_INDEX * 4, 12345)
    saved = game.save_at_bed()
    packed = game.read_u32(SYMBOLS["gExtraSpotPackedSize"])
    check(f"the packed Pokémon fits its place in the save ({packed} bytes)", saved and 0 < packed <= PACKED_POKEMON_SIZE)
    game.emulator.reset()
    game.run(30)
    check("the save loads", game.load_save())
    entry = roster_entry(game, EXTRA_INDEX)
    flags = game.read_u16(entry)
    check("the extra spot is kept in the save", game.read_u16(entry + SPECIES_OFFSET) == MUNCHLAX and bool(flags & FLAG_EXISTS))
    check("so are its shiny colors and its place on the team", bool(flags & FLAG_SHINY) and bool(flags & FLAG_ON_TEAM))
    check(f"and its Exp All bank ({bank(game, EXTRA_INDEX)})", bank(game, EXTRA_INDEX) == 12345)


def check_map(game: Game) -> None:
    """Continues the same save on Frigid Cavern's map, with Munchlax off the team."""
    places: list[tuple[int, int]] = []
    memory = game.emulator.memory
    registers = memory.register_arm9

    def enter_frigid_cavern(_address: int, _size: int) -> None:
        # Past the story, a continued game starts on the map that GROUND_ENTER names.
        registers.r0 = FRIGID_CAVERN_MAP
        game.write_u8(SCENARIO_MAIN, AFTER_THE_STORY)
        entry = roster_entry(game, EXTRA_INDEX)
        game.write_u16(entry, game.read_u16(entry) & ~FLAG_ON_TEAM)
        memory.register_exec(GROUND_ENTER_READ, None)

    game.emulator.reset()
    game.run(1000)
    for _ in range(20):
        if game.in_main_menu():
            break
        game.press("A", hold=4, settle=60)
    # The title screen starts maps of its own, so the map is changed only once Continue is chosen.
    memory.register_exec(GROUND_ENTER_READ, enter_frigid_cavern)
    memory.register_exec(SYMBOLS["FriendAreaPlaceRosterIndex"], lambda _address, _size: places.append((registers.r1, registers.r4)))
    # The question whether to resume starts on No.
    for key in ("A", "UP", "A"):
        game.press(key, hold=4, settle=60)
    game.run(300)
    memory.register_exec(SYMBOLS["FriendAreaPlaceRosterIndex"], None)
    game.screenshot(SHOTS / "check_extra_roster_spot_map.png")
    check("the save continues in Frigid Cavern", game.read_u32(FRIGID_CAVERN_PLACE_COUNT) == 8)
    original = [game.read_u8(FRIGID_CAVERN_PLACES + index) for index in range(7 * PLACE_SIZE)]
    patched = [game.read_u8(SYMBOLS["gFrigidCavernPlaces"] + index) for index in range(7 * PLACE_SIZE)]
    check("the map's first seven places are the original ones", original == patched)
    original = [game.read_u8(FRIGID_CAVERN_WALK_AREAS + index) for index in range(7 * WALK_AREA_SIZE)]
    patched = [game.read_u8(SYMBOLS["gFrigidCavernWalkAreas"] + index) for index in range(7 * WALK_AREA_SIZE)]
    check("so are their walk areas", original == patched)
    first = places[0][0] if places else -1
    check(f"the map looks up its eighth place ({sorted(set(places))})", (first, 7) in places)


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))

    check_areas(game)
    check_join(game)
    check_save(game)
    check_map(game)
    finish()


if __name__ == "__main__":
    main()
