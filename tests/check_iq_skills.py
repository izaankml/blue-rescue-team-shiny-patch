"""Checks the lists of IQ skills in a dungeon and in town: skills that switch each other off are listed
together, with dividers between the groups and Left and Right to turn the page."""

from itertools import groupby

from check_gummies import team as town_team
from check_shops import press_all
from check_summary import MENU_INDEX_OFFSET, MENU_PAGE_OFFSET, TEAM_MENU
from check_town_menus import TEAM_BASE_MAP, finish_base
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies
from game import PATCHED_ROM, PROJECT, Game, patch_symbols
from town import continue_on_map, in_place_of_others

DUNGEON_STATE = PROJECT / "build" / "check_iq_skills.dst"
TOWN_STATE = PROJECT / "build" / "check_iq_skills_town.dst"
SHOTS = PROJECT / "build" / "shots"

SKILL_SLOTS, SKILLS_PER_PAGE = 24, 8
IQ_LEVELS = (1, 2, 40, 100, 160, 250, 500, 800, 990, 999)
HIGHEST_IQ = 999
INFO_IQ_OFFSET = 0xC
MENU_FLAGS_OFFSET, ACTIVE_FLAGS_OFFSET = 0x84, 0x87
POKEMON_IQ_OFFSET = 10
TOWN_LIST_MENU_OFFSET = 0x24

OPEN_FROM_TOWN = "A DOWN DOWN DOWN DOWN A"
CLOSE_MENUS = "B B"
# Where a skill at the bottom of a page with six groups or more is on the touch screen
TOUCHED_X, FIRST_ROW_Y, ROW_HEIGHT, DIVIDER_HEIGHT = 90, 53, 12, 3


class IQList:
    """Follows the pages that are drawn, and the skills that are switched or described."""

    def __init__(self, game: Game) -> None:
        self.game = game
        self.pages: list[list[int]] = []
        self.dividers: list[int] = []  # For each page
        self.switched: list[tuple[int, int]] = []  # The address of the flags, and the skill
        self.described: list[int] = []
        symbols = patch_symbols()
        memory = game.emulator.memory
        registers = memory.register_arm9
        memory.register_exec(symbols["SpaceOutIQPage"], self.on_page)
        memory.register_exec(symbols["AddDoubleUnderScoreHighlight"], self.on_divider)
        memory.register_exec(symbols["ToggleIQSkill"], lambda _address, _size: self.switched.append((registers.r0, registers.r1)))
        memory.register_exec(symbols["ShowIQDescription"], lambda _address, _size: self.described.append(registers.r0))

    def on_page(self, _address: int, _size: int) -> None:
        self.pages.append(skills_at(self.game, self.game.emulator.memory.register_arm9.r1, SKILLS_PER_PAGE))
        self.dividers.append(0)

    def on_divider(self, _address: int, _size: int) -> None:
        if self.dividers:
            self.dividers[-1] += 1

    def turn_pages(self, key: str, count: int) -> list[list[int]]:
        found = []
        for _ in range(count):
            press_all(self.game, key)
            found.append(self.pages[-1])
        return found


def skills_at(game: Game, address: int, count: int) -> list[int]:
    return [skill for index in range(count) if (skill := game.read_u8(address + index)) != 0]


def group_of(game: Game, skill: int) -> int:
    return game.read_u32(patch_symbols()["gIQSkillGroups"] + skill * 4)


def groups_on(game: Game, page: list[int]) -> list[int]:
    return [group for group, _ in groupby(page, lambda skill: group_of(game, skill))]


def flags_at(game: Game, address: int) -> int:
    return sum(game.read_u8(address + index) << (index * 8) for index in range(3))


def grouped_list(game: Game, iq: int) -> list[list[int]]:
    """The pages for a Pokémon of this IQ."""
    slots = call_in_dungeon(game, patch_symbols()["ListGroupedIQSkills"], STUB_DATA, iq)
    if slots > SKILL_SLOTS:
        raise RuntimeError(f"{slots} slots are listed at IQ {iq}")
    pages = [skills_at(game, STUB_DATA + first, SKILLS_PER_PAGE) for first in range(0, SKILL_SLOTS, SKILLS_PER_PAGE)]
    return [page for page in pages if page]


def pair_of_group(game: Game, pages: list[list[int]]) -> tuple[int, int]:
    """The page and the entry of two skills in a row that switch each other off."""
    for page_index, page in enumerate(pages):
        for entry, (skill, next_skill) in enumerate(zip(page, page[1:])):
            if page_index != 0 and group_of(game, skill) == group_of(game, next_skill):
                return page_index, entry
    raise RuntimeError("no two skills of one group follow each other")


def start_in_dungeon(game: Game, iq: int) -> dict:
    game.emulator.savestate.load_file(str(DUNGEON_STATE))
    game.run(4)
    remove_enemies(game)
    leader = next(member for member in game.team() if member["leads"])
    game.write_u16(leader["info"] + INFO_IQ_OFFSET, iq)
    return leader


def open_in_dungeon(game: Game) -> None:
    press_all(game, "X DOWN DOWN A")
    game.write_u16(patch_symbols()["gDungeonMenu"] + MENU_INDEX_OFFSET, 0)
    press_all(game, "A DOWN DOWN A")


def check_groups(game: Game) -> None:
    start_in_dungeon(game, HIGHEST_IQ)
    problems = []
    for iq in IQ_LEVELS:
        pages = grouped_list(game, iq)
        count = call_in_dungeon(game, patch_symbols()["GetNumAvailableIQSkills"], STUB_DATA, iq)
        available = skills_at(game, STUB_DATA, count)
        groups = [group for page in pages for group in groups_on(game, page)]
        if sorted(skill for page in pages for skill in page) != sorted(available):
            problems.append(f"IQ {iq} does not list its skills once each")
        if len(groups) != len(set(groups)):
            problems.append(f"IQ {iq} splits a group")
    check(f"at any IQ, every skill is listed once and beside its group {problems}", not problems)


def check_dungeon_pages(game: Game, iq_list: IQList) -> list[list[int]]:
    start_in_dungeon(game, HIGHEST_IQ)
    pages = grouped_list(game, HIGHEST_IQ)
    open_in_dungeon(game)
    game.screenshot(SHOTS / "check_iq_skills_dungeon.png")
    check(f"dungeon: the first of {len(pages)} pages is shown", iq_list.pages[-1] == pages[0] and len(pages) > 1)
    expected = len(groups_on(game, pages[0])) - 1
    check(f"dungeon: with a divider between groups ({iq_list.dividers[-1]})", iq_list.dividers[-1] == expected > 0)
    check("dungeon: Right turns the pages", iq_list.turn_pages("RIGHT", len(pages)) == [*pages[1:], pages[0]])
    check("dungeon: Left turns them back", iq_list.turn_pages("LEFT", len(pages)) == pages[::-1])

    last_entry = len(pages[0]) - 1
    groups_above = len(groups_on(game, pages[0])) - 1
    # The first tap moves the cursor, and the second chooses the skill.
    for _ in range(2):
        game.tap(TOUCHED_X, FIRST_ROW_Y + last_entry * ROW_HEIGHT + groups_above * DIVIDER_HEIGHT, hold=4, settle=60)
    press_all(game, "DOWN A")
    check(f"dungeon: a touched skill below the dividers is the one described ({iq_list.described[-1:]})", iq_list.described[-1:] == pages[0][-1:])
    press_all(game, "B UP START")
    check("dungeon: START describes the skill at the cursor", iq_list.described[-1:] == pages[0][-2:-1])
    game.screenshot(SHOTS / "check_iq_skills_description.png")
    press_all(game, "B")
    check("dungeon: and the list comes back", iq_list.pages[-1] == pages[0])
    press_all(game, "B")
    check("dungeon: other menus are not spaced out", game.read_u32(patch_symbols()["sSpacedMenu"]) == 0)
    game.wait_for_move()
    check("dungeon: the game goes on", game.awaiting_move())
    return pages


def check_dungeon_switching(game: Game, iq_list: IQList, pages: list[list[int]]) -> None:
    leader = start_in_dungeon(game, HIGHEST_IQ)
    page_index, entry = pair_of_group(game, pages)
    first, second = pages[page_index][entry:entry + 2]
    for offset in range(3):
        game.write_u8(leader["info"] + MENU_FLAGS_OFFSET + offset, 0)
    open_in_dungeon(game)
    press_all(game, " ".join(["RIGHT"] * page_index + ["DOWN"] * entry + ["A A"]))
    flags = flags_at(game, leader["info"] + MENU_FLAGS_OFFSET)
    check(f"dungeon: a skill can be switched on ({flags:#x})", flags == 1 << first)
    check("dungeon: which stays on its page", iq_list.pages[-1] == pages[page_index])
    press_all(game, "DOWN A A")
    flags = flags_at(game, leader["info"] + MENU_FLAGS_OFFSET)
    check(f"dungeon: another of its group takes its place ({flags:#x})", flags == 1 << second)
    game.screenshot(SHOTS / "check_iq_skills_switched.png")
    press_all(game, "B")
    active = flags_at(game, leader["info"] + ACTIVE_FLAGS_OFFSET)
    check(f"dungeon: and is in effect afterwards ({active:#x})", active == flags)


def check_low_iq(game: Game, iq_list: IQList) -> None:
    start_in_dungeon(game, 1)
    pages = grouped_list(game, 1)
    open_in_dungeon(game)
    check(f"dungeon: a low IQ has a single page ({pages})", len(pages) == 1 and iq_list.pages[-1] == pages[0])
    drawn = len(iq_list.pages)
    press_all(game, "RIGHT LEFT")
    check("dungeon: with nothing to turn to", len(iq_list.pages) == drawn)
    found = []
    for _ in range(len(pages[0]) + 1):
        found.append(game.read_u16(patch_symbols()["gDungeonMenu"] + MENU_INDEX_OFFSET))
        press_all(game, "DOWN")
    check(f"dungeon: the cursor only goes over its skills ({found})", found == [*range(len(pages[0])), 0])


def check_town(game: Game, iq_list: IQList, pages: list[list[int]]) -> None:
    for record in town_team(game):
        game.write_u16(record + POKEMON_IQ_OFFSET, HIGHEST_IQ)
    page_index, entry = pair_of_group(game, pages)
    first, second = pages[page_index][entry:entry + 2]
    with in_place_of_others(game, TEAM_MENU):
        press_all(game, OPEN_FROM_TOWN)
        game.screenshot(SHOTS / "check_iq_skills_town.png")
        menu = game.read_u32(patch_symbols()["gTownIQList"]) + TOWN_LIST_MENU_OFFSET
        check("town: the same first page is shown", iq_list.pages[-1] == pages[0])
        expected = len(groups_on(game, pages[0])) - 1
        check(f"town: with a divider between groups ({iq_list.dividers[-1]})", iq_list.dividers[-1] == expected)
        found = iq_list.turn_pages("RIGHT", len(pages))
        check("town: Right turns the pages", found == [*pages[1:], pages[0]])
        press_all(game, " ".join(["RIGHT"] * page_index + ["DOWN"] * entry))
        at_cursor = game.read_u16(menu + MENU_PAGE_OFFSET), game.read_u16(menu + MENU_INDEX_OFFSET)
        check(f"town: the cursor goes over the skills of a page ({at_cursor})", at_cursor == (page_index, entry))

        for skill in (first, second):
            switched = len(iq_list.switched)
            press_all(game, "A A")
            if len(iq_list.switched) != switched + 1:
                break
            flags_address = iq_list.switched[-1][0]
            if not flags_at(game, flags_address) >> skill & 1:
                press_all(game, "A A")
            is_first_on = bool(flags_at(game, flags_address) >> first & 1)
            is_second_on = bool(flags_at(game, flags_address) >> second & 1)
            check(f"town: skill {skill} is switched on alone in its group", (is_first_on, is_second_on) == (skill == first, skill == second))
            press_all(game, "DOWN")
        check("town: the skill at the cursor is the one switched", [skill for _, skill in iq_list.switched[-1:]] == [second])

        press_all(game, CLOSE_MENUS)
        check("town: other menus are not spaced out", game.read_u32(patch_symbols()["sSpacedMenu"]) == 0)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(DUNGEON_STATE))
    iq_list = IQList(game)
    check_groups(game)
    pages = check_dungeon_pages(game, iq_list)
    check_dungeon_switching(game, iq_list, pages)
    check_low_iq(game, iq_list)

    game.start_first_dungeon()
    game.clear_dungeon()
    game.walk_to_team_base()
    check("the game was saved", game.save_at_bed())
    continue_on_map(game, TEAM_BASE_MAP, lambda: finish_base(game))
    game.emulator.savestate.save_file(str(TOWN_STATE))
    check_town(game, iq_list, pages)
    finish()


if __name__ == "__main__":
    main()
