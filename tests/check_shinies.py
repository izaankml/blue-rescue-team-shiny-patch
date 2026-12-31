"""Checks shiny Pokémon: the odds, who may be shiny, who joins, and that colors stay through species changes,
evolving, and the story. Also holds the helpers that the suites on shinies share."""

from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies, wild_pokemon
from game import (
    DEFAULT_SETTINGS,
    DIRECTIONS,
    DUNGEON_POINTER,
    FLAG_EXISTS,
    FLAG_SHINY,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    ROSTER_SIZE,
    SPECIES_OFFSET,
    TERRAIN_FLOOR,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_shinies.dst"
SHOTS = PROJECT / "build" / "shots"

SHINY_RATE, RECRUIT_NON_SHINY, CUSTOM_RATES = 0, 2, 8
PURIST, BALANCED, PARENT, CUSTOM = range(4)
PIDGEY, EKANS, DIGLETT, MAGNEMITE, ZAPDOS, MEWTWO, SKARMORY = 16, 23, 50, 81, 145, 150, 252
CELEBI, LATIOS, KYOGRE, JIRACHI, DEOXYS, DEOXYS_ATTACK = 276, 409, 410, 413, 414, 417
TEAM_MEANIES = (333, 94, EKANS)
# Mankey, the birds, the beasts, Ho-Oh, Groudon, and Rayquaza
STORY_BOSSES = (SKARMORY, *TEAM_MEANIES, 56, 144, ZAPDOS, 146, 268, 269, 270, 275, 411, 412)
# Lugia and the Regis among them
OTHER_BOSSES = (MEWTWO, 274, 405, 406, 407, KYOGRE, JIRACHI, DEOXYS)
# Diglett, Alakazam, and Groudon in scenes
BYSTANDERS = (4, 10, 11, 12)
EXPECTED_ODDS = {
    PURIST: (2048, 2048, 2048),
    BALANCED: (1024, 128, 32),
    PARENT: (512, 64, 16),
    CUSTOM: (8192, 300, 7),
}

CREATE_HERO_CALL = 0x0200CE48
DUNGEON_RAND_INT = 0x021A327C
RAND_INT = 0x02000DE4
CREATE_STORY_POKEMON = 0x0205BDD8
TRY_RECRUIT = 0x02187140
MOVE_POKEMON = 0x0217F124
CHANGE_SPECIES = 0x02181208
EVOLVE = 0x0205D234
GET_FRIEND_AREA = 0x0205AEFC
TOWN_SPRITE_READY = 0x02158324
NICKNAME_QUESTION = 0x02186E54
NICKNAME_ANSWERED = 0x02186E58

FRIEND_AREAS_POINTER = 0x020EAFA0
FRIEND_AREA_COUNT = 58
FLYAWAY_FOREST = 19
VISUAL_FLAG_SHINY = 0x8000

DUNGEON_ID_OFFSET = 0x63C
FLOOR_OFFSET = 0x63D
CAN_RECRUIT_OFFSET = 0x649
CAN_RECRUIT_FINAL_BOSSES_OFFSET = 0x64A
CAN_CHANGE_LEADER_OFFSET = 0x64D
RECRUITING_CLOSED_OFFSET = 0x64E
FIXED_ROOM_OFFSET = 0x34B4
BOSS_ROOM = 1
LATE_BOSS_ROOMS = (44, 48)
FINAL_BOSS_ROOM = 49
MT_STEEL, SINISTER_WOODS, MT_THUNDER_PEAK, WESTERN_CAVE = 2, 3, 6, 23
WESTERN_CAVE_FLAG = 19
CRYPTIC_CAVE = 34
ADVENTURE_LOG_POINTER = 0x020EB98C
EVER_JOINED_OFFSET = 0x18
STORY_FLAGS_POINTER = 0x020EB990
BOSS_FLAGS_OFFSET = 0x3C
THUNDERWAVE_CAVE = 1
DOJO_MAZES = (52, 55, 75, 91)
BESIDE_THE_DOJO_MAZES = (51, 56, 74, 92)
BEHAVIOR_OFFSET = 0x98
RESCUE_TARGET = 1
HP_OFFSET = 0xE
MAX_HP_OFFSET = 0x10
ATTACK_OFFSET = 0x14
SKIP_NEXT_TURN = 0x4000
DIRECTION_OFFSET = 0x44
FACING = {"DOWN": 0, "RIGHT": 2, "UP": 4, "LEFT": 6}


def with_settings(shiny_rate: int, odds: tuple[int, int, int] = (1, 1, 1), recruit_non_shiny: int = 1) -> tuple[int, ...]:
    values = list(DEFAULT_SETTINGS)
    values[SHINY_RATE] = shiny_rate
    values[RECRUIT_NON_SHINY] = recruit_non_shiny
    values[CUSTOM_RATES:] = odds
    return tuple(values)


ALWAYS_SHINY = with_settings(CUSTOM)


def set_roster_shiny(game: Game, species: int, shiny: bool) -> int:
    """Changes the first recruit of a species and returns its address."""
    start = game.read_u32(ROSTER_POINTER)
    for slot in range(ROSTER_SIZE):
        pokemon = start + slot * POKEMON_SIZE
        flags = game.read_u16(pokemon)
        if flags & FLAG_EXISTS and game.read_u16(pokemon + SPECIES_OFFSET) == species:
            game.write_u16(pokemon, flags | FLAG_SHINY if shiny else flags & ~FLAG_SHINY)
            return pokemon
    raise RuntimeError("no such recruit")


def info_of(game: Game, entity: int) -> int:
    return game.read_u32(entity + 0x70)


def is_shiny(game: Game, entity: int) -> bool:
    return bool(game.read_u16(info_of(game, entity) + 0x120) & VISUAL_FLAG_SHINY)


def set_shiny(game: Game, entity: int, shiny: bool) -> None:
    game.write_u16(info_of(game, entity) + 0x120, VISUAL_FLAG_SHINY if shiny else 0)


def set_species(game: Game, entity: int, species: int) -> None:
    game.write_u16(info_of(game, entity) + 2, species)


def set_dungeon(game: Game, dungeon_id: int) -> None:
    game.write_u8(game.read_u32(DUNGEON_POINTER) + DUNGEON_ID_OFFSET, dungeon_id)


def set_fixed_room(game: Game, room: int) -> None:
    game.write_u16(game.read_u32(DUNGEON_POINTER) + FIXED_ROOM_OFFSET, room)


def start(game: Game, settings: tuple[int, ...] = ALWAYS_SHINY) -> int:
    """Returns to the first floor with the leader facing one wild Pokémon, and gives that Pokémon."""
    game.emulator.savestate.load_file(str(STATE))
    game.run(2)
    game.write_settings(settings)
    wild = wild_pokemon(game)[0]
    remove_enemies(game, keep=wild)
    place_beside_leader(game, wild)
    return wild


def place_beside_leader(game: Game, wild: int) -> None:
    leader = next(member for member in game.team() if member["leads"])
    x, y = leader["position"]
    for key, (delta_x, delta_y) in DIRECTIONS.items():
        position = (x + delta_x, y + delta_y)
        if game.tile_terrain(*position) & 3 == TERRAIN_FLOOR and not game.tile_monster(*position):
            call_in_dungeon(game, MOVE_POKEMON, wild, *position)
            game.write_u8(leader["info"] + DIRECTION_OFFSET, FACING[key])
            return
    raise RuntimeError("no room beside the leader")


def watch_nickname_question(game: Game) -> dict[str, bool]:
    """Notes while the game asks whether to name a Pokémon that joined after a battle, and once it is answered."""
    question = {"open": False, "answered": False}
    memory = game.emulator.memory
    memory.register_exec(NICKNAME_QUESTION, lambda _address, _size: question.update(open=True))
    memory.register_exec(NICKNAME_ANSWERED, lambda _address, _size: question.update(open=False, answered=True))
    return question


def decline_nickname(game: Game) -> None:
    """Declines a nickname, since the presses that advance a story can type one that is too long.
    B completes the text, so that the answers are on the screen before one is chosen."""
    game.press("B", hold=4, settle=70)
    game.press("DOWN", hold=4, settle=12)
    game.press("A", hold=4, settle=16)


def roll(game: Game, wild: int, behavior: int = 0) -> list[int]:
    """Decides again whether a wild Pokémon is shiny. Gives the odds that the patch asked for."""
    asked: list[int] = []
    memory = game.emulator.memory
    set_shiny(game, wild, False)
    game.write_u32(STUB_DATA, game.read_u16(info_of(game, wild) + 2))
    game.write_u8(STUB_DATA + 2, behavior)
    memory.register_exec(DUNGEON_RAND_INT, lambda _address, _size: asked.append(memory.register_arm9.r0))
    call_in_dungeon(game, patch_symbols()["RollWildShiny"], wild, STUB_DATA)
    memory.register_exec(DUNGEON_RAND_INT, None)
    return asked


def would_join(game: Game, wild: int) -> bool:
    leader = next(member for member in game.team() if member["leads"])
    return bool(call_in_dungeon(game, TRY_RECRUIT, leader["entity"], wild) & 0xFF)


def start_recruiting(game: Game, area_open: bool = True) -> int:
    """A normal Pidgey beside the leader in a dungeon and at a point in the story that allow recruiting."""
    wild = start(game)
    set_dungeon(game, THUNDERWAVE_CAVE)
    game.write_u8(game.read_u32(DUNGEON_POINTER) + CAN_RECRUIT_OFFSET, 1)
    game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + FLYAWAY_FOREST, area_open)
    set_species(game, wild, PIDGEY)
    set_shiny(game, wild, False)
    return wild


def check_odds(game: Game) -> None:
    for rate, expected in EXPECTED_ODDS.items():
        wild = start(game, with_settings(rate, EXPECTED_ODDS[CUSTOM]))
        # A boss room keeps the notice off the screen.
        set_fixed_room(game, BOSS_ROOM)
        odds = []
        for species in (PIDGEY, KYOGRE, CELEBI, JIRACHI):
            set_species(game, wild, species)
            odds.append(roll(game, wild))
        name = ("Purist", "Balanced", "Parent", "Custom")[rate]
        check(f"{name} asks for 1 in {'/'.join(map(str, expected))}", odds == [[value] for value in (*expected, expected[2])])

    wild = start(game, with_settings(CUSTOM, (4, 1, 1)))
    set_fixed_room(game, BOSS_ROOM)
    set_species(game, wild, PIDGEY)
    shinies = 0
    for _ in range(200):
        roll(game, wild)
        shinies += is_shiny(game, wild)
    check(f"1 in 4 gives about 50 shinies out of 200 ({shinies})", 25 <= shinies <= 75)


def check_never_shiny(game: Game) -> None:
    wild = start(game)
    set_fixed_room(game, BOSS_ROOM)
    roll(game, wild, RESCUE_TARGET)
    check("a Pokémon waiting for rescue is never shiny", not is_shiny(game, wild))
    in_mazes, beside_mazes = [], []
    for dungeons, results in ((DOJO_MAZES, in_mazes), (BESIDE_THE_DOJO_MAZES, beside_mazes)):
        for dungeon_id in dungeons:
            set_dungeon(game, dungeon_id)
            roll(game, wild)
            results.append(is_shiny(game, wild))
    check("a Pokémon in the Dojo is never shiny", not any(in_mazes))
    check("the dungeons listed next to the Dojo have shinies", all(beside_mazes))
    check_late_bosses(game, wild)


def check_late_bosses(game: Game, wild: int) -> None:
    """The rescue teams in the last mazes are shiny only once they can join."""
    dungeon = game.read_u32(DUNGEON_POINTER)
    ever_joined = game.read_u32(ADVENTURE_LOG_POINTER) + EVER_JOINED_OFFSET + DEOXYS // 32 * 4

    def rolls_shiny(room: int) -> bool:
        set_fixed_room(game, room)
        roll(game, wild)
        return is_shiny(game, wild)

    set_dungeon(game, BESIDE_THE_DOJO_MAZES[-1])
    for after_story in (0, 1):
        game.write_u8(dungeon + CAN_CHANGE_LEADER_OFFSET, after_story)
        results = [rolls_shiny(room) for room in LATE_BOSS_ROOMS]
        when = "after" if after_story else "before"
        check(f"rescue teams in the Dojo {when} the story: shiny {bool(after_story)}", results == [bool(after_story)] * 2)

    results = []
    for can_recruit, deoxys_joined in ((0, 0), (0, 1), (1, 0), (1, 1)):
        game.write_u8(dungeon + CAN_RECRUIT_FINAL_BOSSES_OFFSET, can_recruit)
        game.write_u32(ever_joined, deoxys_joined << DEOXYS % 32)
        results.append(rolls_shiny(FINAL_BOSS_ROOM))
    check("the last Dojo bosses are shiny only once they can join", results == [False, False, False, True])


def set_story_bosses_beaten(game: Game, beaten: bool) -> None:
    flags = game.read_u32(STORY_FLAGS_POINTER) + BOSS_FLAGS_OFFSET
    for word in range(2):
        game.write_u32(flags + word * 4, 0xFFFFFFFF if beaten else 0)


def check_story_bosses(game: Game) -> None:
    """A story boss is shiny only once it has been beaten. Wild Pokémon of its species are not held back."""
    wild = start(game)
    set_fixed_room(game, BOSS_ROOM)

    def shiny_species(candidates: tuple[int, ...]) -> tuple[int, ...]:
        found = []
        for species in candidates:
            set_species(game, wild, species)
            roll(game, wild)
            if is_shiny(game, wild):
                found.append(species)
        return tuple(found)

    set_story_bosses_beaten(game, False)
    check("no story boss is shiny in its first fight", shiny_species(STORY_BOSSES) == ())
    check("other bosses can be shiny in their first fight", shiny_species(OTHER_BOSSES) == OTHER_BOSSES)
    set_story_bosses_beaten(game, True)
    check("every story boss can be shiny after its first fight", shiny_species(STORY_BOSSES) == STORY_BOSSES)
    check("a Pokémon that never joins is never shiny", shiny_species((LATIOS, DEOXYS_ATTACK)) == ())

    set_species(game, wild, PIDGEY)
    bystanders = []
    for behavior in BYSTANDERS:
        roll(game, wild, behavior)
        bystanders.append(is_shiny(game, wild))
    check("characters that only watch a fight are never shiny", not any(bystanders))

    wild = start(game, with_settings(PURIST))
    set_story_bosses_beaten(game, False)
    set_species(game, wild, EKANS)
    check("a wild Ekans can be shiny before Team Meanies are beaten", roll(game, wild) == [EXPECTED_ODDS[PURIST][0]])


def check_notice(game: Game, shown: list[int]) -> None:
    wild = start(game)
    set_fixed_room(game, BOSS_ROOM)
    shown.clear()
    roll(game, wild)
    check("a shiny boss has no notice", is_shiny(game, wild) and not shown)


def check_who_joins(game: Game) -> None:
    wild = start(game)
    set_species(game, wild, PIDGEY)
    set_shiny(game, wild, True)
    check("a shiny joins where the game has no recruiting", would_join(game, wild))
    set_shiny(game, wild, False)
    check("others do not", not any(would_join(game, wild) for _ in range(40)))

    set_shiny(game, wild, True)
    game.write_u8(game.read_u32(DUNGEON_POINTER) + RECRUITING_CLOSED_OFFSET, 1)
    check("no Pokémon joins in the fugitive chapters, shiny or not", not would_join(game, wild))
    check("none is shiny there", not roll(game, wild) and not is_shiny(game, wild))

    wild = start_recruiting(game, area_open=False)
    check("others do not join before their Friend Area is open", not any(would_join(game, wild) for _ in range(100)))
    set_shiny(game, wild, True)
    check("a shiny joins before its Friend Area is open", would_join(game, wild))

    wild = start_recruiting(game)
    joined = sum(would_join(game, wild) for _ in range(200))
    check(f"others join at times once it is open ({joined} of 200)", 0 < joined < 100)

    wild = start_recruiting(game)
    game.write_settings(with_settings(CUSTOM, recruit_non_shiny=0))
    check("Non-shiny recruits: No keeps them from joining", not any(would_join(game, wild) for _ in range(200)))
    set_shiny(game, wild, True)
    check("Non-shiny recruits: No leaves shinies alone", would_join(game, wild))

    for name, species, joins in (("Celebi", CELEBI, True), ("Latios", LATIOS, False), ("Deoxys in Attack Forme", DEOXYS_ATTACK, False)):
        set_species(game, wild, species)
        check(f"a shiny {name} {'joins' if joins else 'does not join'}", would_join(game, wild) == joins)


def check_species_change(game: Game, loaded_species: int) -> None:
    """Only species whose sprites are loaded on the floor can be changed into."""
    for shiny in (True, False):
        wild = start(game)
        set_shiny(game, wild, shiny)
        call_in_dungeon(game, CHANGE_SPECIES, wild, loaded_species)
        species = game.read_u16(info_of(game, wild) + 2)
        check(
            f"changing species on a floor keeps {'shiny' if shiny else 'normal'} colors",
            species == loaded_species and is_shiny(game, wild) == shiny,
        )


def check_evolution(game: Game, hero: int) -> None:
    for shiny in (True, False):
        start(game)
        areas = game.read_u32(FRIEND_AREAS_POINTER)
        for area in range(1, FRIEND_AREA_COUNT):
            game.write_u8(areas + area, 1)
        evolved = call_in_dungeon(game, EVOLVE, set_roster_shiny(game, hero, shiny), hero + 1)
        check(
            f"evolving keeps {'shiny' if shiny else 'normal'} colors",
            game.read_u16(evolved + SPECIES_OFFSET) == hero + 1 and bool(game.read_u16(evolved) & FLAG_SHINY) == shiny,
        )


def check_story_pokemon(game: Game) -> None:
    """Pokémon that scenes in town add to the roster, such as Magnemite and Absol."""
    registers = game.emulator.memory.register_arm9
    story_pokemon, name, created = STUB_DATA, STUB_DATA + 0x40, STUB_DATA + 0x60
    for settings, expected in ((with_settings(CUSTOM, (64, 16, 8)), [64, 16]), (ALWAYS_SHINY, [1, 1])):
        start(game, settings)
        asked: list[int] = []
        colors = []
        for species in (MAGNEMITE, LATIOS):
            for offset in range(0, 0xA0, 4):
                game.write_u32(STUB_DATA + offset, 0)
            game.write_u32(story_pokemon, name)
            game.write_u16(story_pokemon + 4, species)
            game.emulator.memory.register_exec(RAND_INT, lambda _address, _size: asked.append(registers.r0))
            call_in_dungeon(game, CREATE_STORY_POKEMON, created, story_pokemon)
            game.emulator.memory.register_exec(RAND_INT, None)
            colors.append((game.read_u16(created + SPECIES_OFFSET), game.read_u16(created) & FLAG_EXISTS, game.read_u16(created) & FLAG_SHINY))
        check(f"Pokémon that join through the story ask for 1 in {'/'.join(map(str, expected))}", asked == expected)
    check(
        "Pokémon that join through the story can be shiny",
        colors == [(species, FLAG_EXISTS, FLAG_SHINY) for species in (MAGNEMITE, LATIOS)],
    )


def recruit(game: Game) -> tuple[int, int]:
    """Defeats a shiny and lets it join. Gives its species and its Friend Area."""
    wild = start(game)
    species = game.read_u16(info_of(game, wild) + 2)
    friend_area = call_in_dungeon(game, GET_FRIEND_AREA, species) & 0xFF
    game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + friend_area, 0)
    leader = next(member for member in game.team() if member["leads"])
    facing = game.read_u8(leader["info"] + DIRECTION_OFFSET)
    for _ in range(12):
        game.write_u16(info_of(game, wild) + HP_OFFSET, 1)
        game.write_u16(leader["info"] + HP_OFFSET, 30)
        game.write_u8(leader["info"] + DIRECTION_OFFSET, facing)
        game.press("A", hold=4, settle=110)
        if game.read_u16(info_of(game, wild) + HP_OFFSET) == 0 or not game.awaiting_move():
            break
    for step in range(60):
        if len(game.team()) == 3 and game.awaiting_move():
            return species, friend_area
        game.advance_story(step)
    raise RuntimeError("the shiny never joined")


def reach_next_floor(game: Game) -> None:
    dungeon = game.read_u32(DUNGEON_POINTER)
    floor = game.read_u8(dungeon + FLOOR_OFFSET)
    for _ in range(150):
        remove_enemies(game)
        if game.leader_is_on_stairs():
            game.take_stairs_from_menu()
        else:
            key = game.step_toward_stairs()
            if key is None:
                raise RuntimeError("no route to the stairs")
            game.press(key, hold=4, settle=24)
        for _ in range(60):
            if game.team() and game.awaiting_move():
                break
            game.press("A", hold=4, settle=16)
        if game.read_u8(game.read_u32(DUNGEON_POINTER) + FLOOR_OFFSET) != floor:
            return
    raise RuntimeError("never reached the next floor")


def team_colors(game: Game) -> dict[int, bool]:
    return {member["species"]: is_shiny(game, member["entity"]) for member in game.team()}


def quicksave(game: Game) -> None:
    for key in ("X", "UP", "UP", "A", "DOWN", "A", "A"):
        game.press(key, hold=4, settle=40)
    # The question starts on No.
    game.run(120)
    for key in ("UP", "A"):
        game.press(key, hold=4, settle=40)
    game.run(600)


def watch_notices(game: Game) -> list[int]:
    """Notes the frames on which the game shows the notice that a shiny is on the floor."""
    shown: list[int] = []
    registers = game.emulator.memory.register_arm9
    notice = patch_symbols()["sShinyNotice"]

    def on_message(_address: int, _size: int) -> None:
        if registers.r1 == notice:
            shown.append(game.frame)

    game.emulator.memory.register_exec(patch_symbols()["DisplayDungeonMessage"], on_message)
    return shown


def prepare_always_shiny(game: Game) -> dict:
    """Makes every Pokémon shiny from the hero's creation on, and notes the notices the opening shows."""
    game.emulator.memory.register_exec(CREATE_HERO_CALL, lambda _address, _size: game.write_settings(ALWAYS_SHINY))
    return {"notices": watch_notices(game)}


def start_always_shiny(game: Game) -> tuple[int, int, dict]:
    """Starts the first dungeon with every Pokémon shiny, as the suites on shinies share it, and saves it
    as STATE for start(). Gives the hero's and the partner's species, and what prepare_always_shiny noted."""
    observed = game.start_first_dungeon("always shiny", prepare_always_shiny)
    game.emulator.savestate.save_file(str(STATE))
    hero, partner = (member["species"] for member in game.team())
    return hero, partner, observed


def main() -> None:
    """The story bosses' floors and Mewtwo are in check_shiny_bosses.py, and one shiny's journey from
    joining to a loaded save is in check_shiny_journey.py."""
    game = Game(PATCHED_ROM)
    hero, partner, observed = start_always_shiny(game)
    shown = watch_notices(game)
    check("the hero and the partner can be shiny", team_colors(game) == {hero: True, partner: True})
    check("the notice is shown on the first floor", len(observed["notices"]) > 0)
    wild = wild_pokemon(game)
    check(f"all {len(wild)} wild Pokémon are shiny at 1 in 1", all(is_shiny(game, entity) for entity in wild))

    check_odds(game)
    check_never_shiny(game)
    check_story_bosses(game)
    check_notice(game, shown)
    check_who_joins(game)
    check_species_change(game, partner)
    check_evolution(game, hero)
    check_story_pokemon(game)
    finish()


if __name__ == "__main__":
    main()
