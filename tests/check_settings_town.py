"""Checks the settings in town: the Others menu, Wigglytuff's shop, persistent party, and saving.

Writes the savestate that check_soft_reset.py loads.
"""

from checks import check, finish
from game import DEFAULT_SETTINGS as DEFAULTS
from game import PATCHED_ROM, PROJECT, Game, patch_symbols

TOWN_MENU_POINTER = 0x020EADC8
RECRUITS_POINTER = 0x020EAF94
RECRUIT_SIZE = 64
RECRUIT_COUNT = 413
RECRUIT_EXISTS_ON_TEAM = 3
RECRUIT_ON_TEAM = 2

# The town's Others menu and Wigglytuff's shop are run through the same three functions each.
OTHERS_START, OTHERS_UPDATE, OTHERS_CLOSE = 0x0202B3D4, 0x0202B358, 0x0202B324
SHOP_START, SHOP_UPDATE, SHOP_CLOSE = 0x020323A0, 0x020322C4, 0x02032280
UNUSED_CODE_MEMORY = 0x023B1100

CHANGED = (3, 2, 0, 0, 1, 0, 1, 100, 8192, 1)
STATE = PROJECT / "build" / "check_settings_town.dst"


def branch(source: int, target: int) -> int:
    return 0xEA000000 | (((target - source - 8) >> 2) & 0xFFFFFF)


def close_town_menu(game: Game) -> None:
    """Presses B until the main menu is gone. One more press would open it again."""
    for _ in range(30):
        if game.read_u32(TOWN_MENU_POINTER) == 0:
            return
        game.press("B", hold=4, settle=60)
    raise RuntimeError("the town menu did not close")


def check_town_menu(game: Game) -> None:
    for key in ("X", "UP", "A", "UP", "A", "DOWN", "RIGHT"):
        game.press(key, hold=4, settle=40)
    check("town menu: the settings open from Others", game.settings()[2] == 0)
    close_town_menu(game)
    game.write_settings(DEFAULTS)


def check_shop(game: Game) -> None:
    """Points the Others menu's functions at the shop's, so the shop opens without reaching it in the story."""
    redirects = {
        OTHERS_START: 0xE3A00000,  # mov r0, #0
        OTHERS_START + 4: branch(OTHERS_START + 4, SHOP_START),
        OTHERS_UPDATE: branch(OTHERS_UPDATE, SHOP_UPDATE),
        OTHERS_CLOSE: branch(OTHERS_CLOSE, SHOP_CLOSE),
    }
    originals = {address: game.read_u32(address) for address in redirects}
    for address, word in redirects.items():
        game.write_u32(address, word)
    for key in ("X", "UP", "A"):
        game.press(key, hold=4, settle=60)
    game.run(200)
    for key in ("DOWN", "DOWN", "A", "DOWN", "RIGHT"):
        game.press(key, hold=4, settle=40)
    check("Wigglytuff's shop: the settings open below Buy and Check", game.settings()[2] == 0)
    close_town_menu(game)
    for address, word in originals.items():
        game.write_u32(address, word)
    game.write_settings(DEFAULTS)


def check_persistent_party(game: Game) -> None:
    """Adds two recruits to the team and runs the game's end-of-day code through the Others menu."""
    symbols = patch_symbols()
    recruits = game.read_u32(RECRUITS_POINTER)
    added = (RECRUIT_COUNT - 2, RECRUIT_COUNT - 1)
    stub, result = UNUSED_CODE_MEMORY, UNUSED_CODE_MEMORY + 0x40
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
            f"{function}: the first two allies stay and a third goes home",
            end_day(function, 1, added) == ([*starters, added[0]], True),
        )
        check(
            f"{function}: nobody is reported as leaving when everyone stays",
            end_day(function, 1, added[:1]) == ([*starters, added[0]], False),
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
    finish()


if __name__ == "__main__":
    main()
