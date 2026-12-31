"""Checks the settings in town: the Others menu, Wigglytuff's shop, persistent party, and saving.
Checks that a kept team stays behind when the hero and the partner flee.

Writes the savestate that check_soft_reset.py loads.
"""

from checks import check, finish
from game import DEFAULT_SETTINGS as DEFAULTS
from game import (
    DUNGEON_POINTER,
    PATCHED_ROM,
    PROJECT,
    SCENARIO_MAIN,
    SPECIES_OFFSET,
    Game,
    free_memory,
    patch_symbols,
)
from town import OTHERS_START, branch, close_town_menu, in_place_of_others, start_scene

RECRUITS_POINTER = 0x020EAF94
RECRUIT_SIZE = 64
RECRUIT_COUNT = 413
RECRUIT_EXISTS_ON_TEAM = 3
RECRUIT_ON_TEAM = 2
IS_LEADER_OFFSET, JOINED_AT_OFFSET = 2, 4
THUNDERWAVE_CAVE = 1

# The scene that leads into Lapis Cave, and the story's chapter and scene before the escape and during it
LAPIS_CAVE_ENTRY, SETTING_OFF = 193, 1
BEFORE_THE_ESCAPE, ESCAPE = (10, 3), (11, 4)
RECRUITING_CLOSED_OFFSET = 0x64E
FOLLOWERS = (16, 19)  # Pidgey and Rattata

SHOP_FUNCTIONS = (0x020323A0, 0x020322C4, 0x02032280)

CHANGED = (3, 2, 0, 0, 1, 0, 1, 2, 100, 8192, 1)
STATE = PROJECT / "build" / "check_settings_town.dst"


def check_town_menu(game: Game) -> None:
    for key in ("X", "UP", "A", "UP", "A", "DOWN", "RIGHT"):
        game.press(key, hold=4, settle=40)
    check("town menu: the settings open from Others", game.settings()[2] == 0)
    close_town_menu(game)
    game.write_settings(DEFAULTS)


def check_shop(game: Game) -> None:
    with in_place_of_others(game, SHOP_FUNCTIONS):
        game.run(200)
        for key in ("DOWN", "DOWN", "A", "DOWN", "RIGHT"):
            game.press(key, hold=4, settle=40)
        check("Wigglytuff's shop: the settings open below Buy and Check", game.settings()[2] == 0)
    game.write_settings(DEFAULTS)


def check_persistent_party(game: Game) -> None:
    """Adds two recruits to the team and runs the game's end-of-day code through the Others menu."""
    symbols = patch_symbols()
    recruits = game.read_u32(RECRUITS_POINTER)
    added = (RECRUIT_COUNT - 2, RECRUIT_COUNT - 1)
    stub = free_memory()[0]
    result = stub + 0x40
    original = game.read_u32(OTHERS_START)

    def members_on_team() -> list[int]:
        return [index for index in range(RECRUIT_COUNT) if game.read_u16(recruits + index * RECRUIT_SIZE) & RECRUIT_ON_TEAM]

    def end_day(function: str, persistent: int, extra: tuple[int, ...]) -> tuple[list[int], bool]:
        for index in added:
            game.write_u32(recruits + index * RECRUIT_SIZE, RECRUIT_EXISTS_ON_TEAM if index in extra else 0)
        game.write_settings((*DEFAULTS[:5], persistent, *DEFAULTS[6:]))
        words = (
            0xE92D500F,  # push {r0-r3, r12, lr}
            0xE59FC014,  # ldr r12, function
            0xE12FFF3C,  # blx r12
            0xE59F1010,  # ldr r1, result
            0xE5810000,  # str r0, [r1]
            0xE8BD500F,  # pop {r0-r3, r12, lr}
            original,
            branch(stub + 28, OTHERS_START + 4),
            symbols[function],
            result,
        )
        for index, word in enumerate(words):
            game.write_u32(stub + index * 4, word)
        game.write_u32(result, 0xFF)
        game.write_u32(OTHERS_START, branch(OTHERS_START, stub))
        for key in ("X", "UP", "A"):
            game.press(key, hold=4, settle=40)
        game.write_u32(OTHERS_START, original)
        close_town_menu(game)
        return members_on_team(), bool(game.read_u32(result) & 0xFF)

    starters = [index for index in members_on_team() if index not in added]
    check("the team base starts with the hero and the partner", len(starters) == 2)
    for function in ("EndDayWithFirstLeader", "EndDayWithAnyLeader"):
        check(
            f"{function}: a full team stays, and nobody is reported as leaving",
            end_day(function, 1, added) == ([*starters, *added], False),
        )
    check("with persistent party off, recruits go home", end_day("EndDayWithFirstLeader", 0, added) == (starters, True))

    # The last game function sends the partner home as well, so it runs last and the partner is put back.
    team, left = end_day("EndDayWithAnyLeader", 0, added)
    check("with persistent party off and a free choice of leader, all allies go home", len(team) == 1 and left)
    for index in starters:
        game.write_u16(recruits + index * RECRUIT_SIZE, RECRUIT_EXISTS_ON_TEAM)
    for index in added:
        game.write_u32(recruits + index * RECRUIT_SIZE, 0)
    for offset in range(0, 0x44, 4):
        game.write_u32(stub + offset, 0)
    game.write_settings(DEFAULTS)


def check_save(game: Game) -> None:
    game.emulator.savestate.save_file(str(STATE))
    for values, name in ((CHANGED, "changed"), (DEFAULTS, "default")):
        game.emulator.savestate.load_file(str(STATE))
        game.run(10)
        game.write_settings(values)
        saved = game.save_at_bed()
        game.emulator.reset()
        game.run(30)
        loaded = game.load_save()
        check(f"all {name} settings survive save and restart", saved and loaded and game.settings() == values)

    game.emulator.savestate.load_file(str(STATE))
    game.run(10)
    game.write_settings(CHANGED)
    game.save_at_bed()
    # The game reads the save soon after it starts, so the settings hold their defaults only briefly.
    game.press("A", "B", "START", "SELECT", hold=8, settle=30)
    check("A+B+START+SELECT restarts the game", game.settings() == DEFAULTS)
    check("the save loads after a soft reset", game.load_save() and game.settings() == CHANGED)


def enter_lapis_cave(game: Game, story: tuple[int, int]) -> tuple[list[int], bool]:
    """Sets off for Lapis Cave with two recruits on the team, at a point of the story.
    Gives the species that enter, and whether the dungeon has recruiting closed."""
    game.emulator.savestate.load_file(str(STATE))
    game.run(10)
    recruits = game.read_u32(RECRUITS_POINTER)
    on_team = [index for index in range(RECRUIT_COUNT) if game.read_u16(recruits + index * RECRUIT_SIZE) & RECRUIT_ON_TEAM]
    partner = next(index for index in on_team if not game.read_u8(recruits + index * RECRUIT_SIZE + IS_LEADER_OFFSET))
    for index, species in zip((RECRUIT_COUNT - 2, RECRUIT_COUNT - 1), FOLLOWERS):
        recruit = recruits + index * RECRUIT_SIZE
        for offset in range(RECRUIT_SIZE):
            game.write_u8(recruit + offset, game.read_u8(recruits + partner * RECRUIT_SIZE + offset))
        game.write_u8(recruit + JOINED_AT_OFFSET, THUNDERWAVE_CAVE)
        game.write_u16(recruit + SPECIES_OFFSET, species)
    for offset, value in enumerate(story):
        game.write_u8(SCENARIO_MAIN + offset, value)
    start_scene(game, LAPIS_CAVE_ENTRY, SETTING_OFF)
    for _ in range(400):
        if game.team():
            break
        game.press("A", hold=4, settle=16)
    game.wait_for_move()
    closed = bool(game.read_u8(game.read_u32(DUNGEON_POINTER) + RECRUITING_CLOSED_OFFSET))
    return [member["species"] for member in game.team()], closed


def check_fugitives(game: Game) -> None:
    team, closed = enter_lapis_cave(game, BEFORE_THE_ESCAPE)
    check(f"a team of four enters a dungeon together ({team})", len(team) == 4 and set(FOLLOWERS) <= set(team) and not closed)
    starters = [species for species in team if species not in FOLLOWERS]
    team, closed = enter_lapis_cave(game, ESCAPE)
    game.screenshot(PROJECT / "build" / "shots" / "check_settings_town_fugitives.png")
    check(f"the hero and the partner flee alone ({team})", team == starters and closed)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.write_settings(DEFAULTS)
    game.clear_dungeon()
    game.walk_to_team_base()
    game.screenshot(PROJECT / "build" / "shots" / "check_settings_town.png")
    check_town_menu(game)
    check_shop(game)
    check_persistent_party(game)
    check_save(game)
    check_fugitives(game)
    finish()


if __name__ == "__main__":
    main()
