"""Plays the patched ROM from a new game and checks the setup question, the settings menu in a dungeon
with its info page, and the wind wait. The settings in town and in the save are in check_settings_town.py."""

from checks import check, finish
from game import DEFAULT_SETTINGS as DEFAULTS
from game import (
    DUNGEON_POINTER,
    PATCHED_ROM,
    PROJECT,
    SETUP_AWAITING_STARTER_ANSWER,
    TEXT_SPEED_OFFSET,
    Game,
    patch_symbols,
)

SHOTS = PROJECT / "build" / "shots"

GAME_OPTIONS_POINTER = 0x020EAFA4

WIND_TURNS_OFFSET = 0x656
WIND_PHASE_OFFSET = 0x66A

SETUP_AWAITING_ANSWER = 1

# SettingsMenu in src/settings_menu.c
MENU_PAGE_OFFSET = 4
MENU_HELP_ROW_OFFSET = 5
PAGE_INFO = 3
INFO_ENTRY = 8
WINDOW_BLEND_REGISTER = 0x04000052


def check_new_game(game: Game) -> None:
    step = patch_symbols()["sStep"]
    game.run(2400)
    for press in range(400):
        if game.read_u8(step) == SETUP_AWAITING_ANSWER:
            break
        game.advance_story(press)
    game.run(200)
    check("a new game asks about the settings before the quiz", game.read_u8(step) == SETUP_AWAITING_ANSWER)
    check("a new game starts with the default settings", game.settings() == DEFAULTS)
    check("dungeon speed is Fast by default", game.read_u8(game.read_u32(GAME_OPTIONS_POINTER)) == 1)

    game.press("A", hold=4, settle=60)
    game.press("DOWN", hold=4, settle=12)
    game.press("RIGHT", hold=4, settle=20)
    check("the setup menu changes a setting", game.settings()[2] == 0)
    game.press("LEFT", hold=4, settle=20)
    game.press("B", hold=4, settle=60)
    check(
        "closing the setup menu goes on to the choice of the starters",
        game.read_u8(step) == SETUP_AWAITING_STARTER_ANSWER,
    )


def check_dungeon_menu(game: Game) -> None:
    game.press("X", hold=4, settle=30)
    for key in ("DOWN", "DOWN", "DOWN", "A", "UP", "A"):
        game.press(key, hold=4, settle=30)
    game.tap(173, 58 + 12 * 4 - 5)
    check("dungeon menu: tapping a choice changes it", game.settings()[4] == 1)
    for key in ("DOWN", "LEFT"):
        game.press(key, hold=4, settle=20)
    check("dungeon menu: Left and Right change the selected row", game.settings()[5] == 0)
    for _ in range(5):
        game.press("UP", hold=4, settle=20)
    game.press("LEFT", hold=4, settle=20)
    check("dungeon menu: choices wrap around", game.settings()[0] == 3)
    # Typing starts on the first digit of the current rate, 128.
    for key in ("A", "DOWN", "A", "UP", "A"):
        game.press(key, hold=4, settle=30)
    check("dungeon menu: a custom rate can be typed", game.settings()[8:] == (1024, 228, 32))
    game.press("B", hold=4, settle=40)
    game.tap(212, 58 + 12 * 7 - 5)
    game.screenshot(SHOTS / "check_settings_text_speed.png")
    check("dungeon menu: the last setting is the text speed", game.settings()[TEXT_SPEED_OFFSET] == 2)
    for _ in range(3):
        game.press("B", hold=4, settle=40)
    game.write_settings(DEFAULTS)
    game.wait_for_move()
    check("the dungeon goes on after the menu closes", game.awaiting_move())


def check_info_page(game: Game) -> None:
    menu = patch_symbols()["sMenu"]
    blend = game.read_u16(WINDOW_BLEND_REGISTER)

    def is_open() -> bool:
        return game.read_u8(menu + MENU_PAGE_OFFSET) == PAGE_INFO

    def entry_is_selected() -> bool:
        return game.read_u8(menu + MENU_HELP_ROW_OFFSET) == INFO_ENTRY

    game.press("X", hold=4, settle=30)
    for key in ("DOWN", "DOWN", "DOWN", "A", "UP", "A", "UP", "A"):
        game.press(key, hold=4, settle=30)
    check("the info page opens from the last entry", is_open())
    game.screenshot(SHOTS / "check_settings_info.png")
    # A window larger than the game has room for overwrites the setting that makes windows see-through.
    check("the info page leaves the game's window settings alone", game.read_u16(WINDOW_BLEND_REGISTER) == blend)
    game.press("B", hold=4, settle=30)
    check("B goes back from the info page to its entry", not is_open() and entry_is_selected())
    game.tap(40, 58 + 12 * INFO_ENTRY - 5, hold=20, settle=30)
    check("a tap opens the info page and letting go does not close it", is_open())
    game.tap(100, 100, hold=10, settle=30)
    check("another tap closes it", not is_open() and entry_is_selected())
    for _ in range(3):
        game.press("B", hold=4, settle=40)
    game.wait_for_move()
    check("the info page changes no settings", game.settings() == DEFAULTS)


def check_wind_wait(game: Game) -> None:
    dungeon = game.read_u32(DUNGEON_POINTER)

    def turns_passed_by_waiting(phase: int, no_wind_wait: int) -> int:
        game.write_settings((*DEFAULTS[:6], no_wind_wait, *DEFAULTS[7:]))
        game.emulator.memory.write_byte(dungeon + WIND_PHASE_OFFSET, phase)
        before = game.read_u16(dungeon + WIND_TURNS_OFFSET)
        game.press("A", "B", hold=40, settle=40)
        game.wait_for_move()
        return before - game.read_u16(dungeon + WIND_TURNS_OFFSET)

    check("A+B passes turns before the wind stirs", turns_passed_by_waiting(0, 1) > 0)
    check("no wind wait: A+B stops once the wind stirs", turns_passed_by_waiting(1, 1) == 0)
    check("with no wind wait off, A+B keeps passing turns", turns_passed_by_waiting(1, 0) > 0)
    game.emulator.memory.write_byte(dungeon + WIND_PHASE_OFFSET, 0)
    game.write_settings(DEFAULTS)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.erase_save()
    check_new_game(game)
    game.play_story_to_first_dungeon()
    check_dungeon_menu(game)
    check_info_page(game)
    check_wind_wait(game)
    finish()


if __name__ == "__main__":
    main()
