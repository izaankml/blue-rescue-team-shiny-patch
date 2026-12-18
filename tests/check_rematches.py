"""Checks the rematches after the story, where Skarmory and Team Meanies fight again and can join,
and Jirachi's wish for shiny starters."""

import check_shinies
from check_shinies import (
    ALWAYS_SHINY,
    ATTACK_OFFSET,
    CAN_CHANGE_LEADER_OFFSET,
    CAN_RECRUIT_OFFSET,
    DIRECTION_OFFSET,
    FLOOR_OFFSET,
    HP_OFFSET,
    JIRACHI,
    MAX_HP_OFFSET,
    MT_STEEL,
    PURIST,
    SINISTER_WOODS,
    SKARMORY,
    SKIP_NEXT_TURN,
    TEAM_MEANIES,
    decline_nickname,
    info_of,
    is_shiny,
    place_beside_leader,
    reach_next_floor,
    set_dungeon,
    set_shiny,
    set_story_bosses_beaten,
    start,
    watch_nickname_question,
    with_settings,
    would_join,
)
from checks import check, finish
from dungeon import wild_pokemon
from game import (
    DUNGEON_POINTER,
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

STATE = PROJECT / "build" / "check_rematches.dst"
SHOTS = PROJECT / "build" / "shots"

WISH_CAVE = 26
NORTHERN_RANGE = 29
NORTHERN_RANGE_AFTER_STORY = 45
LATIAS, LATIOS = 408, 409
LEVEL_OFFSET = 3
DIALOGUE_SIZE = 12
FORMAT_BUFFER_MONSTERS = 0x02134590
WISH_STONE = 54
CUTSCENE_OFFSET = 0x34AD
WEAK_BLAST_SEEDS_OFFSET = 0x665
DUNGEON_ENDING_OFFSET = 2
HAS_BAG_OFFSET = 0x64C
INVENTORY_POINTER = 0x020EAF98
ITEM_FLAG_EXISTS = 1
JOINED_AT_OFFSET = 4
JOINED_AT_HERO, JOINED_AT_PARTNER = 64, 65
DUNGEON_TEAM_OFFSET = 0x6780
DUNGEON_MON_SIZE = 84
ROSTER_INDEX_OFFSET = 8
TEAM_INDEX_OFFSET = 0xA
SKARMORY_BEHAVIOR = 3
LATER_ATTEMPT = {MT_STEEL: 2, SINISTER_WOODS: 5}

HANDLE_SKARMORY_BOSS_FAINT = 0x021A6BF8
WISH_MENU_CALL = 0x021AD0E4
WISH_CHOSEN = 0x021AD0EC
WISH_MENU_WORD = 0x021AD54C
SHINY_STARTERS_WISH = 6


def climb_to_boss(game: Game, dungeon_id: int, last_floor: int, settings: tuple[int, ...], recruit: int = 0) -> int:
    """Reaches a dungeon's last floor after the story, with any opening scene over, and with
    one more species on the roster if one is given. Gives the dungeon."""
    start(game, with_settings(PURIST))
    if recruit:
        add_to_roster(game, recruit)
    dungeon = game.read_u32(DUNGEON_POINTER)
    # A normal floor comes first, so that the game counts this dungeon's floors.
    for floor in (1, last_floor - 1):
        set_dungeon(game, dungeon_id)
        game.write_u8(dungeon + FLOOR_OFFSET, floor)
        if floor > 1:
            set_story_bosses_beaten(game, True)
            game.write_u8(dungeon + CAN_CHANGE_LEADER_OFFSET, 1)
            game.write_settings(settings)
        reach_next_floor(game)
    return dungeon


def species_on_floor(game: Game) -> dict[int, bool]:
    return {game.read_u16(info_of(game, entity) + 2): is_shiny(game, entity) for entity in wild_pokemon(game)}


def entity_of(game: Game, species: int) -> int:
    return next(entity for entity in wild_pokemon(game) if game.read_u16(info_of(game, entity) + 2) == species)


def make_team_strong(game: Game) -> None:
    """Lets only the leader act, with hits that always beat the boss."""
    for member in game.team():
        game.write_u16(member["info"] + HP_OFFSET, 900)
        game.write_u16(member["info"] + MAX_HP_OFFSET, 900)
        game.write_u32(member["info"] + ATTACK_OFFSET, 0xFFFFFFFF)
        if not member["leads"]:
            game.write_u16(member["info"], game.read_u16(member["info"]) | SKIP_NEXT_TURN)


def check_skarmory(game: Game) -> None:
    dungeon = climb_to_boss(game, MT_STEEL, 9, ALWAYS_SHINY)
    game.screenshot(SHOTS / "check_rematches_skarmory.png")
    check("Mt. Steel after the story plays no scene", game.read_u8(dungeon + CUTSCENE_OFFSET) == 0)
    check("Blast Seeds keep their full damage in the rematch", game.read_u8(dungeon + WEAK_BLAST_SEEDS_OFFSET) == 0)
    on_floor = species_on_floor(game)
    print("Mt. Steel after the story:", on_floor)
    check("Skarmory is back on the last floor of Mt. Steel", SKARMORY in on_floor)
    check("Skarmory can be shiny in the rematch", on_floor.get(SKARMORY) is True)
    skarmory = entity_of(game, SKARMORY)
    place_beside_leader(game, skarmory)
    check("a shiny Skarmory joins in the rematch", would_join(game, skarmory))

    dungeon = climb_to_boss(game, MT_STEEL, 9, with_settings(PURIST))
    game.write_u8(dungeon + CAN_RECRUIT_OFFSET, 0)
    skarmory = entity_of(game, SKARMORY)
    set_shiny(game, skarmory, False)
    place_beside_leader(game, skarmory)
    calls: list[tuple[int, int]] = []
    registers = game.emulator.memory.register_arm9
    game.emulator.memory.register_exec(HANDLE_SKARMORY_BOSS_FAINT, lambda _address, _size: calls.append((registers.r0, registers.r1)))
    leader = next(member for member in game.team() if member["leads"])
    facing = game.read_u8(leader["info"] + DIRECTION_OFFSET)
    ending = False
    for _ in range(12):
        if not game.team() or not game.awaiting_move():
            break
        make_team_strong(game)
        game.write_u16(info_of(game, skarmory) + HP_OFFSET, 1)
        game.write_u8(leader["info"] + DIRECTION_OFFSET, facing)
        game.press("A", hold=4, settle=110)
        ending = ending or game.read_u8(dungeon + DUNGEON_ENDING_OFFSET) != 0
    game.emulator.memory.register_exec(HANDLE_SKARMORY_BOSS_FAINT, None)
    check("beating Skarmory in the rematch counts as beating it again", calls == [(SKARMORY_BEHAVIOR, LATER_ATTEMPT[MT_STEEL])])
    check("beating Skarmory in the rematch ends the dungeon", ending)


def check_team_meanies(game: Game) -> None:
    dungeon = climb_to_boss(game, SINISTER_WOODS, 13, ALWAYS_SHINY)
    game.screenshot(SHOTS / "check_rematches_team_meanies.png")
    check("Sinister Woods after the story uses the scene of a later attempt",
          game.read_u8(dungeon + CUTSCENE_OFFSET) == LATER_ATTEMPT[SINISTER_WOODS])
    on_floor = species_on_floor(game)
    print("Sinister Woods after the story:", on_floor)
    check("Team Meanies are back on the last floor of Sinister Woods", all(species in on_floor for species in TEAM_MEANIES))
    check("Team Meanies can be shiny in the rematch", all(on_floor.get(species) is True for species in TEAM_MEANIES))
    joins = []
    for species in TEAM_MEANIES:
        member = entity_of(game, species)
        place_beside_leader(game, member)
        joins.append(would_join(game, member))
    check("each of Team Meanies can join in the rematch", all(joins))


def read_text(game: Game, address: int) -> str:
    text = bytearray()
    while len(text) < 64 and (byte := game.read_u8(address + len(text))):
        text.append(byte)
    return text.decode("latin-1")


def add_to_roster(game: Game, species: int) -> None:
    roster = game.read_u32(ROSTER_POINTER)
    for slot in range(ROSTER_SIZE):
        pokemon = roster + slot * POKEMON_SIZE
        if not game.read_u16(pokemon) & FLAG_EXISTS:
            game.write_u16(pokemon, FLAG_EXISTS)
            game.write_u16(pokemon + SPECIES_OFFSET, species)
            game.write_u8(pokemon + LEVEL_OFFSET, 30)
            return
    raise RuntimeError("the roster is full")


def climb_to_latios(game: Game, settings: tuple[int, ...], twin: int = 0) -> int:
    """Reaches Latios's room after the story, with a twin already on the roster if one is given."""
    return climb_to_boss(game, NORTHERN_RANGE, 25, settings, recruit=twin)


def beat_latios(game: Game, latios: int) -> None:
    """Beats Latios with the leader's hit and lets it join, declining a nickname."""
    leader = next(member for member in game.team() if member["leads"])
    facing = game.read_u8(leader["info"] + DIRECTION_OFFSET)
    question = watch_nickname_question(game)
    for step in range(160):
        joined = LATIOS in game.roster()
        if joined and not game.team():
            game.run(120)
            return
        if question["open"]:
            decline_nickname(game)
            continue
        if joined:
            # The nickname question follows the join after a pause. A press then would choose Yes.
            if question["answered"]:
                game.advance_story(step)
            else:
                game.run(10)
            continue
        if not game.team() or not game.awaiting_move():
            # A alone answers whether Latios may join, since the presses that skip a story
            # would move the cursor to No.
            game.press("A", hold=4, settle=12)
            continue
        make_team_strong(game)
        game.write_u32(info_of(game, latios) + ATTACK_OFFSET, 0x01010101)
        game.write_u16(info_of(game, latios) + HP_OFFSET, 1)
        game.write_u8(leader["info"] + DIRECTION_OFFSET, facing)
        game.press("A", hold=4, settle=16)


def check_latios(game: Game) -> None:
    for twin, name in ((LATIOS, "Latios"), (LATIAS, "Latias")):
        climb_to_latios(game, ALWAYS_SHINY, twin)
        check(f"Latios stays away after the story while {name} is on the roster", LATIOS not in species_on_floor(game))

    memory = game.emulator.memory
    registers = memory.register_arm9
    symbols = patch_symbols()
    dialogue: list[int] = []
    messages: list[str] = []
    memory.register_exec(symbols["DisplayDungeonDialogue"], lambda _address, _size: dialogue.append(registers.r0))
    memory.register_exec(symbols["LogMessageWithPopupCheckUser"], lambda _address, _size: messages.append(read_text(game, FORMAT_BUFFER_MONSTERS)))
    dungeon = climb_to_latios(game, ALWAYS_SHINY)
    rematch_lines = [symbols["sLatiosRematchDialogue"] + line * DIALOGUE_SIZE for line in range(3)]
    check("Latios says its lines for the rematch", [line for line in dialogue if line in rematch_lines] == rematch_lines)
    game.screenshot(SHOTS / "check_rematches_latios.png")
    check("Northern Range after the story uses its own scene", game.read_u8(dungeon + CUTSCENE_OFFSET) == NORTHERN_RANGE_AFTER_STORY)
    on_floor = species_on_floor(game)
    print("Northern Range after the story:", on_floor)
    check("Latios is back on the last floor of Northern Range", LATIOS in on_floor)
    check("Latios can be shiny in the rematch", on_floor.get(LATIOS) is True)
    latios = entity_of(game, LATIOS)
    place_beside_leader(game, latios)
    beat_latios(game, latios)
    for address in (symbols["DisplayDungeonDialogue"], symbols["LogMessageWithPopupCheckUser"]):
        memory.register_exec(address, None)
    roster = game.roster()
    check("a shiny Latios joins in the rematch and brings a shiny Latias", roster.get(LATIOS) is True and roster.get(LATIAS) is True)
    check("the log says that Latias joined", any("Latias" in name for name in messages))

    climb_to_latios(game, with_settings(PURIST))
    latios = entity_of(game, LATIOS)
    set_shiny(game, latios, False)
    place_beside_leader(game, latios)
    check("a normal Latios always joins in the rematch", all(would_join(game, latios) for _ in range(5)))
    beat_latios(game, latios)
    roster = game.roster()
    check("a normal Latios brings a normal Latias", roster.get(LATIOS) is False and roster.get(LATIAS) is False)


def roster_index(game: Game, joined_at: int) -> int:
    start_address = game.read_u32(ROSTER_POINTER)
    for slot in range(ROSTER_SIZE):
        pokemon = start_address + slot * POKEMON_SIZE
        if game.read_u16(pokemon) & FLAG_EXISTS and game.read_u8(pokemon + JOINED_AT_OFFSET) == joined_at:
            return slot
    raise RuntimeError("no such starter")


def starter_colors(game: Game) -> list[tuple[bool, bool, bool]]:
    """For the hero and the partner: whether the roster, the dungeon team, and the Pokémon on the floor are shiny."""
    roster = game.read_u32(ROSTER_POINTER)
    colors = []
    for joined_at in (JOINED_AT_HERO, JOINED_AT_PARTNER):
        index = roster_index(game, joined_at)
        in_roster = bool(game.read_u16(roster + index * POKEMON_SIZE) & FLAG_SHINY)
        in_team = on_floor = False
        for member in game.team():
            team_index = game.read_u8(member["info"] + TEAM_INDEX_OFFSET)
            team_entry = roster + DUNGEON_TEAM_OFFSET + team_index * DUNGEON_MON_SIZE
            if game.read_u16(team_entry + ROSTER_INDEX_OFFSET) == index:
                in_team = bool(game.read_u16(team_entry) & FLAG_SHINY)
                on_floor = is_shiny(game, member["entity"])
        colors.append((in_roster, in_team, on_floor))
    return colors


def make_starters_normal(game: Game) -> None:
    roster = game.read_u32(ROSTER_POINTER)
    for joined_at in (JOINED_AT_HERO, JOINED_AT_PARTNER):
        pokemon = roster + roster_index(game, joined_at) * POKEMON_SIZE
        game.write_u16(pokemon, game.read_u16(pokemon) & ~FLAG_SHINY)
    for member in game.team():
        team_entry = roster + DUNGEON_TEAM_OFFSET + game.read_u8(member["info"] + TEAM_INDEX_OFFSET) * DUNGEON_MON_SIZE
        game.write_u16(team_entry, game.read_u16(team_entry) & ~FLAG_SHINY)
        set_shiny(game, member["entity"], False)


def check_jirachi(game: Game) -> None:
    check("the wish list is the patch's", game.read_u32(WISH_MENU_WORD) == patch_symbols()["gJirachiWishes"])
    dungeon = climb_to_boss(game, WISH_CAVE, 99, with_settings(PURIST))
    on_floor = species_on_floor(game)
    print("Wish Cave's last floor:", on_floor)
    jirachi = entity_of(game, JIRACHI)
    set_shiny(game, jirachi, False)
    game.write_u8(dungeon + CAN_RECRUIT_OFFSET, 0)
    game.write_u8(dungeon + HAS_BAG_OFFSET, 1)
    bag = game.read_u32(INVENTORY_POINTER)
    for offset, value in enumerate((ITEM_FLAG_EXISTS, 0, WISH_STONE)):
        game.write_u8(bag + offset, value)
    make_starters_normal(game)
    check("the hero and the partner start with normal colors", starter_colors(game) == [(False, False, False)] * 2)
    place_beside_leader(game, jirachi)

    memory = game.emulator.memory
    registers = memory.register_arm9
    menu_opened: list[int] = []
    chosen: list[int] = []
    granted: list[list[tuple[bool, bool, bool]]] = []
    memory.register_exec(WISH_MENU_CALL, lambda _address, _size: menu_opened.append(game.frame))
    memory.register_exec(WISH_CHOSEN, lambda _address, _size: chosen.append(registers.r9))
    memory.register_exec(patch_symbols()["JirachiWishEndAfterHook"], lambda _address, _size: granted.append(starter_colors(game)))
    leader = next(member for member in game.team() if member["leads"])
    facing = game.read_u8(leader["info"] + DIRECTION_OFFSET)
    for _ in range(12):
        if menu_opened or not game.awaiting_move():
            break
        make_team_strong(game)
        game.write_u16(info_of(game, jirachi) + HP_OFFSET, 1)
        game.write_u8(leader["info"] + DIRECTION_OFFSET, facing)
        game.press("A", hold=4, settle=110)
    for _ in range(80):
        if menu_opened:
            break
        game.press("A", hold=4, settle=30)
    check("Jirachi offers its wishes", bool(menu_opened))
    game.run(60)
    game.screenshot(SHOTS / "check_rematches_wishes.png")
    for key in ("DOWN", "DOWN", "DOWN", "A"):
        game.press(key, hold=4, settle=20)
    for _ in range(120):
        if granted:
            break
        game.press("A", hold=4, settle=30)
    for address in (WISH_MENU_CALL, WISH_CHOSEN, patch_symbols()["JirachiWishEndAfterHook"]):
        memory.register_exec(address, None)
    check("the fourth wish is the wish for shiny starters", chosen == [SHINY_STARTERS_WISH])
    check("the hero and the partner turn shiny on the floor, in the team, and in the roster",
          granted == [[(True, True, True)] * 2])

    # Waits for the dungeon to end, when the team is copied back to the roster.
    for step in range(200):
        if not game.team():
            game.run(120)
            break
        game.advance_story(step)
    roster = game.read_u32(ROSTER_POINTER)
    kept = [bool(game.read_u16(roster + roster_index(game, joined_at) * POKEMON_SIZE) & FLAG_SHINY)
            for joined_at in (JOINED_AT_HERO, JOINED_AT_PARTNER)]
    check("the starters stay shiny after leaving Wish Cave", kept == [True, True])
    game.screenshot(SHOTS / "check_rematches_after_wish.png")


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))
    check_latios(game)
    check_skarmory(game)
    check_team_meanies(game)
    check_jirachi(game)
    finish()


if __name__ == "__main__":
    main()
