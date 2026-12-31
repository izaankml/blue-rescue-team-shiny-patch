"""Checks the choice of any Pokémon as the hero and the partner, and the personality quiz beside it."""

from check_shinies import ALWAYS_SHINY
from checks import check, finish
from game import (
    PATCHED_ROM,
    PROJECT,
    QUIZ_HERO_ASKED,
    QUIZ_HERO_LISTED,
    SETUP_AWAITING_STARTER_ANSWER,
    SETUP_CHOOSING_HERO,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_starters.dst"
QUIZ_STATE = PROJECT / "build" / "check_starters_quiz.dst"
SHOTS = PROJECT / "build" / "shots"

SETUP_AWAITING_SETTINGS_ANSWER = 1
SETUP_DONE = 5
QUIZ_TRACKER = 0x020EAF88
STARTER_OFFSET, PARTNER_OFFSET, QUIZ_STATE_OFFSET = 8, 10, 52
QUIZ_STATE_AWAIT_ANSWER = 2
QUIZ_STATE_REVEALED = 6
QUIZ_STATE_PARTNER_PROMPT = 7
QUIZ_STATE_PARTNER_MENU = 10
QUIZ_STATE_PARTNER_NICKNAME = 11
SHOW_STARTER_PORTRAIT = 0x02058530

# MenuInput, at the start of the starter menu, then the hero being chosen for
MENU_INDEX, CURRENT_PAGE, PAGE_COUNT, ENTRY_COUNT = 0x18, 0x1E, 0x20, 0x22
MENU_HERO = 0x90
LIST_ENTRIES = 388
LIST_PAGES = 49

TOP_TILEMAP = 0x021050F4
TOUCH_TILEMAP = 0x021090F4
TILEMAP_ROW_SIZE = 128
PORTRAIT_X, PORTRAIT_Y, PORTRAIT_SIZE = 5, 4, 5
PORTRAIT_PALETTE = 14

PIDGEY, SQUIRTLE, MUNCHLAX, DECOY = 16, 7, 420, 421


def quiz_state(game: Game) -> int:
    return game.read_u32(game.read_u32(QUIZ_TRACKER) + QUIZ_STATE_OFFSET)


def tracker_species(game: Game, offset: int) -> int:
    return game.read_u16(game.read_u32(QUIZ_TRACKER) + offset)


def cell_palettes(game: Game, tilemap: int) -> set[int]:
    """The palettes of the tilemap cells where the top screen's portrait is."""
    palettes = set()
    for row in range(PORTRAIT_Y, PORTRAIT_Y + PORTRAIT_SIZE):
        for column in range(PORTRAIT_X, PORTRAIT_X + PORTRAIT_SIZE):
            palettes.add(game.read_u16(tilemap + row * TILEMAP_ROW_SIZE + column * 2) >> 12)
    return palettes


def reach_starter_question(game: Game, step: int) -> None:
    game.erase_save()
    game.run(2400)
    for press in range(400):
        if game.read_u8(step) == SETUP_AWAITING_SETTINGS_ANSWER:
            break
        game.advance_story(press)
    game.run(200)
    # B shows the answers without choosing one. The second answer keeps the default settings.
    game.press("B", hold=4, settle=70)
    game.press("DOWN", hold=4, settle=12)
    game.press("A", hold=4, settle=120)


def check_quiz(game: Game, step: int) -> None:
    reach_starter_question(game, step)
    check("the default settings lead to the choice of the starters", game.read_u8(step) == SETUP_AWAITING_STARTER_ANSWER)
    game.press("B", hold=4, settle=70)
    check("B does not answer the question", game.read_u8(step) == SETUP_AWAITING_STARTER_ANSWER)
    game.press("DOWN", hold=4, settle=12)
    game.press("A", hold=4, settle=12)
    for _ in range(60):
        if quiz_state(game) == QUIZ_STATE_AWAIT_ANSWER:
            break
        game.run(10)
    check(
        f"Personality quiz. starts the quiz (quiz state {quiz_state(game)})",
        game.read_u8(step) == SETUP_DONE and quiz_state(game) == QUIZ_STATE_AWAIT_ANSWER,
    )


def check_quiz_result(game: Game, menu: int) -> None:
    """The quiz has started. Answers its questions, then keeps the result, looks at the list, and picks another."""
    step = patch_symbols()["sQuizHeroStep"]
    for _ in range(200):
        if quiz_state(game) == QUIZ_STATE_REVEALED:
            break
        game.press("A", hold=4, settle=20)
    result = tracker_species(game, STARTER_OFFSET)
    game.press("A", hold=4, settle=90)
    game.screenshot(SHOTS / "check_starters_quiz_question.png")
    check(f"after the quiz's result ({result}), it asks whether you want to be that Pokémon", game.read_u8(step) == QUIZ_HERO_ASKED)
    game.emulator.savestate.save_file(str(QUIZ_STATE))

    game.press("A", hold=4, settle=90)
    check(
        "Yes, the first answer, goes on to the partner",
        quiz_state(game) in (QUIZ_STATE_PARTNER_PROMPT, QUIZ_STATE_PARTNER_PROMPT + 1) and tracker_species(game, STARTER_OFFSET) == result,
    )
    for _ in range(20):
        if quiz_state(game) == QUIZ_STATE_PARTNER_MENU:
            break
        game.press("A", hold=4, settle=40)
    check("with the game's own list of partners", quiz_state(game) == QUIZ_STATE_PARTNER_MENU and game.read_u16(menu + ENTRY_COUNT) != LIST_ENTRIES)

    game.emulator.savestate.load_file(str(QUIZ_STATE))
    game.press("DOWN", hold=4, settle=20)
    game.press("A", hold=4, settle=90)
    check(
        "No opens the list of every Pokémon",
        game.read_u8(step) == QUIZ_HERO_LISTED and game.read_u16(menu + ENTRY_COUNT) == LIST_ENTRIES,
    )
    game.press("B", hold=4, settle=90)
    check("B goes back to the question", game.read_u8(step) == QUIZ_HERO_ASKED and tracker_species(game, STARTER_OFFSET) == result)
    game.press("DOWN", hold=4, settle=20)
    game.press("A", hold=4, settle=90)
    for _ in range(7):
        game.press("DOWN", hold=4, settle=20)
    game.press("A", hold=4, settle=90)
    check(f"another Pokémon can be chosen ({tracker_species(game, STARTER_OFFSET)})", tracker_species(game, STARTER_OFFSET) == SQUIRTLE)
    for _ in range(20):
        if quiz_state(game) == QUIZ_STATE_PARTNER_MENU:
            break
        game.press("A", hold=4, settle=40)
    check(
        "it is revealed without the question, and every Pokémon can be its partner",
        quiz_state(game) == QUIZ_STATE_PARTNER_MENU
        and game.read_u16(menu + MENU_HERO) == SQUIRTLE
        and game.read_u16(menu + ENTRY_COUNT) == LIST_ENTRIES,
    )


def check_hero_list(game: Game, step: int, menu: int) -> None:
    reach_starter_question(game, step)
    game.press("A", hold=4, settle=90)
    check(
        f"Pick my player. lists every Pokémon and Random ({game.read_u16(menu + ENTRY_COUNT)} entries)",
        game.read_u8(step) == SETUP_CHOOSING_HERO
        and game.read_u16(menu + ENTRY_COUNT) == LIST_ENTRIES
        and game.read_u16(menu + PAGE_COUNT) == LIST_PAGES,
    )
    choices = patch_symbols()["sStarterChoices"]
    species = [game.read_u16(choices + index * 2) for index in range(LIST_ENTRIES - 1)]
    check("Decoy is not on the list, as it is not a Pokémon, and Munchlax is last", DECOY not in species and species[-1] == MUNCHLAX)

    pages = []
    for key in ("R", "L", "L", "RIGHT", "LEFT", "RIGHT"):
        game.press(key, hold=4, settle=30)
        pages.append(game.read_u16(menu + CURRENT_PAGE))
    check(f"L, R, Left, and Right turn the pages, which wrap around ({pages})", pages == [1, 0, 48, 0, 48, 0])

    game.press("B", hold=4, settle=60)
    check("B goes back to the question", game.read_u8(step) == SETUP_AWAITING_STARTER_ANSWER)
    game.press("B", hold=4, settle=70)
    game.press("A", hold=4, settle=90)

    touch_before = cell_palettes(game, TOUCH_TILEMAP)
    for _ in range(4):
        game.press("DOWN", hold=4, settle=20)
    game.screenshot(SHOTS / "check_starters_charmander.png")
    top = cell_palettes(game, TOP_TILEMAP)
    touch = cell_palettes(game, TOUCH_TILEMAP)
    check(f"Charmander's portrait is drawn on the top screen in its palette ({top})", top == {PORTRAIT_PALETTE})
    check(f"and the touch screen is left as it was ({touch_before} then {touch})", touch == touch_before)

    # Pidgey has no portrait in the original game. It is the first entry of the third page.
    game.press("R", hold=4, settle=30)
    game.press("R", hold=4, settle=30)
    for _ in range(4):
        game.press("UP", hold=4, settle=20)
    game.screenshot(SHOTS / "check_starters_pidgey.png")

    reveals = []
    game.emulator.memory.register_exec(SHOW_STARTER_PORTRAIT, lambda _address, _size: reveals.append(1))
    game.press("A", hold=4, settle=60)
    check(
        f"A makes Pidgey the hero ({tracker_species(game, STARTER_OFFSET)})",
        tracker_species(game, STARTER_OFFSET) == PIDGEY and game.read_u8(step) == SETUP_DONE,
    )
    is_pictured = False
    for press in range(40):
        if quiz_state(game) == QUIZ_STATE_PARTNER_MENU:
            break
        if reveals and not is_pictured:
            game.screenshot(SHOTS / "check_starters_reveal.png")
            is_pictured = True
        game.press("A", hold=4, settle=40)
    game.run(60)
    game.emulator.memory.register_exec(SHOW_STARTER_PORTRAIT, None)
    check("the hero is revealed with a portrait, which the original game lacks for Pidgey", len(reveals) == 1)


def check_partner_list(game: Game, menu: int) -> None:
    check(
        "the partner list has every Pokémon and Random",
        quiz_state(game) == QUIZ_STATE_PARTNER_MENU
        and game.read_u16(menu + MENU_HERO) == PIDGEY
        and game.read_u16(menu + ENTRY_COUNT) == LIST_ENTRIES,
    )
    game.screenshot(SHOTS / "check_starters_partner.png")
    game.press("B", hold=4, settle=40)
    check("B does not leave the partner list", quiz_state(game) == QUIZ_STATE_PARTNER_MENU)
    game.emulator.savestate.save_file(str(STATE))

    # Random picks the same entry after the same reload. With that entry made the hero, it must pick another.
    game.press("A", hold=4, settle=40)
    random_partner = tracker_species(game, PARTNER_OFFSET)
    check(f"Random picks a partner ({random_partner})", quiz_state(game) == QUIZ_STATE_PARTNER_NICKNAME)
    game.emulator.savestate.load_file(str(STATE))
    game.write_u16(menu + MENU_HERO, random_partner)
    game.press("A", hold=4, settle=40)
    other = tracker_species(game, PARTNER_OFFSET)
    check(f"Random never picks the hero's species ({other} in place of {random_partner})", other == MUNCHLAX)

    game.emulator.savestate.load_file(str(STATE))
    for _ in range(7):
        game.press("DOWN", hold=4, settle=20)
    game.press("A", hold=4, settle=40)
    check(
        f"A makes Squirtle the partner ({tracker_species(game, PARTNER_OFFSET)})",
        tracker_species(game, PARTNER_OFFSET) == SQUIRTLE and quiz_state(game) == QUIZ_STATE_PARTNER_NICKNAME,
    )


def check_team(game: Game) -> None:
    # The hero and the partner are created after the quiz, at the chosen rate.
    game.write_settings(ALWAYS_SHINY)
    game.play_story_to_first_dungeon()
    team = [member["species"] for member in game.team()]
    check(f"Pidgey leads Squirtle in the first dungeon ({team})", team == [PIDGEY, SQUIRTLE])
    roster = game.roster()
    check(
        f"both can be shiny ({roster.get(PIDGEY)}, {roster.get(SQUIRTLE)})",
        roster.get(PIDGEY) is True and roster.get(SQUIRTLE) is True,
    )
    game.screenshot(SHOTS / "check_starters_dungeon.png")


def main() -> None:
    symbols = patch_symbols()
    step = symbols["sStep"]
    menu = symbols["sStarterMenu"]
    game = Game(PATCHED_ROM)
    game.takes_quiz = False

    check_quiz(game, step)
    check_quiz_result(game, menu)
    check_hero_list(game, step, menu)
    check_partner_list(game, menu)
    check_team(game)
    finish()


if __name__ == "__main__":
    main()
