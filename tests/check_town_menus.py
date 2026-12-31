"""Checks Change Base in the mailbox, Rename in the friend list, and the questions before a farewell and a dungeon."""

from checks import check, finish
from game import FLAG_EXISTS, PATCHED_ROM, POKEMON_SIZE, PROJECT, ROSTER_POINTER, SPECIES_OFFSET, Game, patch_symbols
from town import TOWN_MENU_POINTER, continue_on_map, in_place_of_others

STATE = PROJECT / "build" / "check_town_menus.dst"
SHOTS = PROJECT / "build" / "shots"

# Script variables
GROUND_PLACE = 0x0210FAF6
BASE_KIND = 0x0210FB27
BASE_LEVEL = 0x0210FB28
FIRST_SIDE_STORY = 0x0210FB36
DUNGEON_SELECT = 0x0210FAF8
OPEN_DUNGEONS, OPEN_DUNGEONS_SIZE = 0x0210FB62, 6  # One bit for each dungeon in the list

TEAM_BASE_MAP = 9
TEAM_BASE_PLACE = 10
BASE_FINISHED = 2
BASE_FINISHED_CHAPTER = 31
REQUEST_MAP = 0x0206C1A4

MAILBOX_POINTER = 0x020EAE8C
MAILBOX_ITEMS_OFFSET = 0xB8
MAILBOX_FUNCTIONS = (0x02043E54, 0x02043DA0, 0x02043D6C)
PIKACHU_BASE, MEOWTH_BASE, SKITTY_BASE, TORCHIC_BASE = 0, 1, 3, 9

FRIEND_LIST_POINTER = 0x020EAE38
FRIEND_LIST_ITEMS_OFFSET = 0xB0
FRIEND_LIST_FUNCTIONS = (0x020374F8, 0x0203741C, 0x020373D4)
FRIEND_LIST_TEAM, FRIEND_LIST_VISIT = 0, 2
ACTION_NAME = 8
NAME_OFFSET = 54
NAME_SIZE = 10
PIDGEY = 16
RECRUIT_SLOT = 20
LEADER_OFFSET = 2
JOINED_AT_OFFSET = 4
FLAG_ON_TEAM = 2

# The menu of a Pokémon in a Friend Area, which starts with the Pokémon, and the town menu's Team entry
AREA_MENU_POINTER, AREA_MENU_ITEMS_OFFSET = 0x020EAE3C, 0x14C
AREA_MENU_FUNCTIONS = (0x02038E30, 0x02038D24, 0x02038CDC)
TEAM_MENU_POINTER, TEAM_MENU_ITEMS_OFFSET = 0x020EAE40, 0x100
TEAM_MENU_FUNCTIONS = (0x0203A418, 0x0203A32C, 0x0203A2F8)
OPEN_MENU_DIALOGUE = 0x0201D700
LATIAS, LATIOS = 408, 409
THUNDERWAVE_CAVE, POKEMON_SQUARE = 1, 69
NEVER_AGAIN = "You will never be able to get another one"
TWIN_AS_WELL = "unless its twin is also released."

DUNGEON_LIST_POINTER = 0x020EAE9C
LIST_ENTRY_OFFSET, LIST_PAGE_OFFSET = 0xBC + 0x18, 0xBC + 0x1E
NORTHERN_RANGE, NORTHERN_RANGE_PLACE = 33, (2, 3)  # The fourth entry of the third page


def read_text(game: Game, address: int, longest: int = 40) -> str:
    text = bytearray()
    while len(text) < longest and (byte := game.read_u8(address + len(text))) != 0:
        text.append(byte)
    return text.decode("latin-1")


def menu_items(game: Game, address: int) -> dict[str, int]:
    """The texts and actions of a menu's list, up to its end."""
    items = {}
    for index in range(8):
        text = game.read_u32(address + index * 8)
        if text == 0:
            break
        items[read_text(game, text)] = game.read_u32(address + index * 8 + 4)
    return items


def mailbox_items(game: Game) -> dict[str, int]:
    mailbox = game.read_u32(MAILBOX_POINTER)
    return menu_items(game, mailbox + MAILBOX_ITEMS_OFFSET) if mailbox else {}


def finish_base(game: Game) -> None:
    """The team base as the first side story leaves it, with Pikachu's shape."""
    game.write_u8(FIRST_SIDE_STORY, BASE_FINISHED_CHAPTER)
    game.write_u8(FIRST_SIDE_STORY + 1, 0)
    game.write_u8(BASE_LEVEL, BASE_FINISHED)
    game.write_u8(BASE_KIND, PIKACHU_BASE)


def open_mailbox(game: Game) -> None:
    """Walks from the gate to the mailbox and reads it."""
    for key, hold in (("UP", 6), ("LEFT", 30), ("UP", 4)):
        game.press(key, hold=hold, settle=20)
    game.press("A", hold=4, settle=60)


def check_change_base(game: Game) -> None:
    open_mailbox(game)
    items = mailbox_items(game)
    check("the mailbox lists Change Base below its own entries", list(items) == ["Check Mail", "Job List", "PKMN News", "Change Base"])
    game.press("A", hold=4, settle=40)
    check("it is selected while there is nothing to read", game.read_u8(patch_symbols()["sBaseMenu"]) == 1)
    game.screenshot(SHOTS / "check_town_menus_bases.png")
    game.press("B", hold=4, settle=40)
    check("B goes back to the mailbox", list(mailbox_items(game)) == list(items))
    game.press("A", hold=4, settle=40)
    game.press("A", hold=4, settle=40)
    check("the base in use changes nothing", list(mailbox_items(game)) == list(items) and game.read_u8(BASE_KIND) == PIKACHU_BASE)

    requests: list[int] = []
    registers = game.emulator.memory.register_arm9
    game.emulator.memory.register_exec(REQUEST_MAP, lambda _address, _size: requests.append(registers.r0))
    game.press("A", hold=4, settle=40)
    for _ in range(SKITTY_BASE):
        game.press("DOWN", hold=4, settle=20)
    game.press("A", hold=4, settle=400)
    check("choosing Skitty's base closes the mailbox", game.read_u32(MAILBOX_POINTER) == 0)
    check("the base is now Skitty's", game.read_u8(BASE_KIND) == SKITTY_BASE)
    check("the team base's map loads again", requests == [TEAM_BASE_MAP] and game.read_u16(GROUND_PLACE) == TEAM_BASE_PLACE)
    position_before = game.emulator.screenshot().tobytes()
    game.press("RIGHT", hold=30, settle=20)
    check("the player can walk on afterwards", game.emulator.screenshot().tobytes() != position_before)
    game.screenshot(SHOTS / "check_town_menus_new_base.png")


def check_base_pages(game: Game) -> None:
    open_mailbox(game)
    game.press("A", hold=4, settle=40)
    for key in ("RIGHT", "DOWN", "A"):
        game.press(key, hold=4, settle=30)
    check("the second page holds the other half of the bases", game.read_u8(BASE_KIND) == TORCHIC_BASE)


def check_base_by_touch(game: Game) -> None:
    open_mailbox(game)
    game.press("A", hold=4, settle=40)
    # Meowth's row. The first tap selects it, and the second one accepts it.
    for _ in range(2):
        game.tap(60, 65, hold=8, settle=40)
    check("a base can be chosen by touch", game.read_u8(BASE_KIND) == MEOWTH_BASE)


def check_base_unfinished(game: Game) -> None:
    game.write_u8(FIRST_SIDE_STORY, BASE_FINISHED_CHAPTER - 1)
    open_mailbox(game)
    check("Change Base is not listed before the base is finished", list(mailbox_items(game)) == ["Check Mail", "Job List", "PKMN News"])


def check_mailbox_elsewhere(game: Game) -> None:
    game.write_u16(GROUND_PLACE, 2)
    with in_place_of_others(game, MAILBOX_FUNCTIONS):
        check("Change Base is listed only at the team base", list(mailbox_items(game)) == ["Check Mail", "Job List", "PKMN News"])


def add_recruit(game: Game, slot: int, species: int) -> int:
    """Copies the hero to a free roster spot, as another species that stays at home."""
    start = game.read_u32(ROSTER_POINTER)
    hero = next(index for index in range(413) if game.read_u16(start + index * POKEMON_SIZE) & FLAG_EXISTS)
    recruit = start + slot * POKEMON_SIZE
    for offset in range(0, POKEMON_SIZE, 2):
        game.write_u16(recruit + offset, game.read_u16(start + hero * POKEMON_SIZE + offset))
    game.write_u16(recruit, FLAG_EXISTS)
    game.write_u8(recruit + LEADER_OFFSET, 0)
    game.write_u16(recruit + SPECIES_OFFSET, species)
    return recruit


def friend_list_items(game: Game) -> dict[str, int]:
    return menu_items(game, game.read_u32(FRIEND_LIST_POINTER) + FRIEND_LIST_ITEMS_OFFSET)


def pokemon_name(game: Game, pokemon: int) -> str:
    return bytes(game.read_u8(pokemon + NAME_OFFSET + index) for index in range(NAME_SIZE)).split(b"\0")[0].decode("latin-1")


def check_rename(game: Game) -> None:
    recruit = add_recruit(game, RECRUIT_SLOT, PIDGEY)
    old_name = pokemon_name(game, recruit)
    with in_place_of_others(game, FRIEND_LIST_FUNCTIONS, FRIEND_LIST_VISIT):
        game.run(60)
        # Past the question whom to visit, and to the Pokémon's menu.
        for key in ("A", "DOWN", "A"):
            game.press(key, hold=4, settle=80)
        items = friend_list_items(game)
        check("the friend list offers Rename for a Pokémon at home", items.get("Rename") == ACTION_NAME)
        check("the game's own entries stay", [text for text in items if text != "Rename"] == ["Visit", "Summary", "Moves", "Check IQ"])
        game.screenshot(SHOTS / "check_town_menus_rename.png")
        for key in ("DOWN", "A"):
            game.press(key, hold=4, settle=60)
        # Deletes the last letter, adds an a, and confirms.
        for key in ("B", "A", "START", "A", "UP", "A"):
            game.press(key, hold=4, settle=40)
        names = [pokemon_name(game, game.read_u32(ROSTER_POINTER) + slot * POKEMON_SIZE) for slot in range(413)]
        check(f"the new name is kept ({old_name!r})", old_name[:-1] + "a" in names)


def check_rename_on_team(game: Game) -> None:
    with in_place_of_others(game, FRIEND_LIST_FUNCTIONS, FRIEND_LIST_TEAM):
        for _ in range(2):
            game.press("A", hold=4, settle=60)
        items = friend_list_items(game)
        check("the team's own list has no Rename, as in the original game", "Summary" in items and "Rename" not in items)


def choose(game: Game, items_address: int, text: str) -> None:
    """Moves from the first entry of the open menu to another one and accepts it."""
    for _ in range(list(menu_items(game, items_address)).index(text)):
        game.press("DOWN", hold=4, settle=20)
    game.press("A", hold=4, settle=100)


def say_farewell(game: Game, items_address: int, picture: str | None = None) -> list[str]:
    """Says farewell in the open menu, answers Yes to every question, and returns the questions."""
    questions: list[str] = []
    memory = game.emulator.memory

    def note_question(_address: int, _size: int) -> None:
        text = read_text(game, memory.register_arm9.r0, 200)
        # The same function shows the message that the Pokémon left.
        if text.endswith("?"):
            questions.append(text)

    memory.register_exec(OPEN_MENU_DIALOGUE, note_question)
    choose(game, items_address, "Say Farewell")
    answered = 0
    while answered < len(questions):
        # Past the first page. The answer starts on No.
        game.press("A", hold=4, settle=200)
        if picture is not None and answered == 1:
            game.screenshot(SHOTS / picture)
        game.press("UP", hold=4, settle=20)
        game.press("A", hold=4, settle=100)
        answered += 1
    memory.register_exec(OPEN_MENU_DIALOGUE, None)
    return questions


def farewell_in_area(game: Game, species: int, joined_at: int, picture: str | None = None) -> tuple[list[str], bool]:
    """Adds a Pokémon and says farewell to it in its Friend Area. Returns the questions and whether it left."""
    recruit = add_recruit(game, RECRUIT_SLOT, species)
    game.write_u8(recruit + JOINED_AT_OFFSET, joined_at)
    with in_place_of_others(game, AREA_MENU_FUNCTIONS, recruit):
        questions = say_farewell(game, game.read_u32(AREA_MENU_POINTER) + AREA_MENU_ITEMS_OFFSET, picture)
        # The Pokémon leaves after one more message.
        for _ in range(5):
            if not game.read_u16(recruit) & FLAG_EXISTS:
                break
            game.press("A", hold=4, settle=100)
    return questions, not game.read_u16(recruit) & FLAG_EXISTS


def check_farewell(game: Game) -> None:
    for name, species in (("Latias", LATIAS), ("Latios", LATIOS)):
        questions, has_left = farewell_in_area(game, species, POKEMON_SQUARE, f"check_town_menus_{name.lower()}.png")
        check(
            f"a farewell to {name} says that its twin has to leave too",
            len(questions) == 2 and TWIN_AS_WELL in questions[1] and NEVER_AGAIN not in questions[1] and has_left,
        )
    questions, has_left = farewell_in_area(game, LATIOS, THUNDERWAVE_CAVE)
    check("so does one to a twin from the rematch", len(questions) == 2 and TWIN_AS_WELL in questions[1] and has_left)
    questions, has_left = farewell_in_area(game, PIDGEY, POKEMON_SQUARE)
    check(
        "others that join only through the story keep the original question",
        len(questions) == 2 and NEVER_AGAIN in questions[1] and has_left,
    )
    questions, has_left = farewell_in_area(game, PIDGEY, THUNDERWAVE_CAVE)
    check("a Pokémon from a dungeon leaves after one question", len(questions) == 1 and has_left)


def check_farewell_on_team(game: Game) -> None:
    recruit = add_recruit(game, RECRUIT_SLOT, LATIOS)
    game.write_u16(recruit, FLAG_EXISTS | FLAG_ON_TEAM)
    game.write_u8(recruit + JOINED_AT_OFFSET, POKEMON_SQUARE)
    with in_place_of_others(game, TEAM_MENU_FUNCTIONS):
        # Past the hero and the partner
        for key in ("DOWN", "DOWN", "A"):
            game.press(key, hold=4, settle=60)
        items_address = game.read_u32(TEAM_MENU_POINTER) + TEAM_MENU_ITEMS_OFFSET
        choose(game, items_address, "Stand By")
        for _ in range(5):
            if "Say Farewell" in menu_items(game, items_address):
                break
            game.press("A", hold=4, settle=60)
        questions = say_farewell(game, items_address, "check_town_menus_team_farewell.png")
    check(
        "the Team menu says so too, once the twin stands by",
        len(questions) == 2 and TWIN_AS_WELL in questions[1] and not game.read_u16(recruit) & FLAG_EXISTS,
    )


def dungeon_list_place(game: Game) -> tuple[int, int] | None:
    """The page and the row that the dungeon list has selected, or None while it is closed."""
    dungeon_list = game.read_u32(DUNGEON_LIST_POINTER)
    if dungeon_list == 0:
        return None
    return game.read_u16(dungeon_list + LIST_PAGE_OFFSET), game.read_u16(dungeon_list + LIST_ENTRY_OFFSET)


def walk_to_dungeon_list(game: Game) -> None:
    """Walks down the road from the gate until the list of dungeons opens."""
    for _ in range(12):
        game.press("DOWN", hold=20, settle=2)
        if dungeon_list_place(game) is not None:
            break
    game.run(40)


def check_dungeon_question(game: Game) -> None:
    questions: list[str] = []
    memory = game.emulator.memory
    for offset in range(OPEN_DUNGEONS_SIZE):
        game.write_u8(OPEN_DUNGEONS + offset, 0xFF)
    walk_to_dungeon_list(game)
    check("the road south of the team base opens the dungeon list", dungeon_list_place(game) == (0, 0))
    for key in ("RIGHT", "RIGHT", "DOWN", "DOWN", "DOWN"):
        game.press(key, hold=4, settle=20)

    memory.register_exec(
        OPEN_MENU_DIALOGUE, lambda _address, _size: questions.append(read_text(game, memory.register_arm9.r0)),
    )
    before = game.read_u16(DUNGEON_SELECT)
    game.press("A", hold=4, settle=60)
    game.screenshot(SHOTS / "check_town_menus_dungeon.png")
    check(f"choosing a dungeon asks first {questions}", questions == ["Go to Northern Range?"] and dungeon_list_place(game) is None)
    game.press("B", hold=4, settle=60)
    check("B returns to that dungeon in the list", dungeon_list_place(game) == NORTHERN_RANGE_PLACE)
    for key in ("A", "DOWN", "A"):
        game.press(key, hold=4, settle=60)
    check("so does No", dungeon_list_place(game) == NORTHERN_RANGE_PLACE and len(questions) == 2)
    check("and nothing is chosen yet", game.read_u16(DUNGEON_SELECT) == before)

    for _ in range(2):
        game.press("A", hold=4, settle=60)
    check("Yes chooses the dungeon", game.read_u16(DUNGEON_SELECT) == NORTHERN_RANGE)
    for _ in range(60):
        if game.team():
            break
        game.run(20)
    check("and the team sets off", len(game.team()) == 2)
    memory.register_exec(OPEN_MENU_DIALOGUE, None)


def check_leaving_dungeon_list(game: Game) -> None:
    walk_to_dungeon_list(game)
    for key in ("A", "B", "B"):
        game.press(key, hold=4, settle=60)
    check("B in the list still stays in town", dungeon_list_place(game) is None and not game.team())
    game.press("X", hold=4, settle=60)
    check("the town goes on after it", game.read_u32(TOWN_MENU_POINTER) != 0)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.clear_dungeon()
    game.walk_to_team_base()
    check("the game saves at the bed", game.save_at_bed())
    continue_on_map(game, TEAM_BASE_MAP, lambda: finish_base(game))
    check("the save continues outside the team base", game.read_u16(GROUND_PLACE) == TEAM_BASE_PLACE)
    game.emulator.savestate.save_file(str(STATE))

    for check_part in (
        check_change_base,
        check_base_pages,
        check_base_by_touch,
        check_base_unfinished,
        check_mailbox_elsewhere,
        check_rename,
        check_rename_on_team,
        check_farewell,
        check_farewell_on_team,
        check_dungeon_question,
        check_leaving_dungeon_list,
    ):
        game.emulator.savestate.load_file(str(STATE))
        game.run(10)
        check_part(game)
    finish()


if __name__ == "__main__":
    main()
