"""Checks Change Base in the mailbox and Rename in the friend list."""

from checks import check, finish
from game import FLAG_EXISTS, PATCHED_ROM, POKEMON_SIZE, PROJECT, ROSTER_POINTER, SPECIES_OFFSET, Game, patch_symbols
from town import continue_on_map, in_place_of_others

STATE = PROJECT / "build" / "check_town_menus.dst"
SHOTS = PROJECT / "build" / "shots"

# Script variables
GROUND_PLACE = 0x0210FAF6
BASE_KIND = 0x0210FB27
BASE_LEVEL = 0x0210FB28
FIRST_SIDE_STORY = 0x0210FB36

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


def read_text(game: Game, address: int) -> str:
    text = bytearray()
    while len(text) < 40 and (byte := game.read_u8(address + len(text))) != 0:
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
    ):
        game.emulator.savestate.load_file(str(STATE))
        game.run(10)
        check_part(game)
    finish()


if __name__ == "__main__":
    main()
