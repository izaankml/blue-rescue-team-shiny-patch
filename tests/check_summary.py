"""Checks going from one Pokémon to the next in the summary, in a dungeon and in town, and the window
with its name."""

from contextlib import contextmanager
from collections.abc import Iterator

from check_full_team import add_allies, team_species
from check_gummies import team as town_team
from check_recruiting import JOINED_AT_OFFSET as ROSTER_JOINED_AT_OFFSET
from check_recruiting import THUNDERWAVE_CAVE
from check_shinies import reach_next_floor
from check_shops import TOOLBOX_POINTER, press_all
from check_town_menus import TEAM_BASE_MAP, finish_base
from checks import check, finish
from dungeon import remove_enemies
from game import (
    FLAG_EXISTS,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    ROSTER_SIZE,
    SPECIES_OFFSET,
    Game,
    patch_symbols,
)
from town import continue_on_map, in_place_of_others

DUNGEON_STATE = PROJECT / "build" / "check_summary.dst"
TOWN_STATE = PROJECT / "build" / "check_summary_town.dst"
SHOTS = PROJECT / "build" / "shots"

TAB_STATUS, TAB_STATS, TAB_FEATURES, TAB_INFO = 1, 2, 3, 5
# The fields of status problems in the order of the summary's list
STATUS_OFFSETS = (0x99, 0x9B, 0xA0, 0xAC, 0xAE, 0xB1, 0xB3, 0xB8, 0xC4)
FROZEN_ENTRY = 2
SHOWN_STATUSES = 8
JOINED_AT_OFFSET = 0x40
JOINED_AT_GUEST = 74
MENU_INDEX_OFFSET, MENU_PAGE_OFFSET = 0x18, 0x1E
FIRST_STATUS_OFFSET = 0x46

TEAM_MENU = (0x0203A418, 0x0203A32C, 0x0203A2F8)
FRIEND_LIST = (0x020374F8, 0x0203741C, 0x020373D4)
LINK_SHOP = (0x02030124, 0x0202FFBC, 0x0202FF78)
ALL_FRIENDS = 1
MONEY_OFFSET = 0x234

FLAG_ON_TEAM = 2
# More friends than a page of the list holds. The first of them is on the team.
FRIEND_SPECIES = (1, 4, 7, 115, 128, 241, 234, 203, 206, 77)


class Summary:
    """Follows what the summary shows."""

    def __init__(self, game: Game) -> None:
        self.game = game
        self.shown: list[tuple[int, int]] = []  # Species and tab
        self.first_status = 0
        self.names: list[int] = []
        self.described: list[int] = []
        symbols = patch_symbols()
        memory = game.emulator.memory
        registers = memory.register_arm9
        memory.register_exec(symbols["ShowPokemonSummaryWindow"], self.on_summary)
        memory.register_exec(symbols["PrintSummaryName"], lambda _address, _size: self.names.append(game.read_u16(registers.r0)))
        memory.register_exec(symbols["ShowStatusDescription"], lambda _address, _size: self.described.append(registers.r0))

    def on_summary(self, _address: int, _size: int) -> None:
        registers = self.game.emulator.memory.register_arm9
        self.shown.append((self.game.read_u16(registers.r2), registers.r0))
        self.first_status = self.game.read_u16(registers.r2 + FIRST_STATUS_OFFSET)

    def species(self) -> int:
        return self.shown[-1][0]

    def tab(self) -> int:
        return self.shown[-1][1]

    def species_after(self, keys: str) -> list[int]:
        """The Pokémon shown after each key."""
        found = []
        for key in keys.split():
            press_all(self.game, key)
            found.append(self.species())
        return found


def dungeon_menu_entry(game: Game) -> int:
    return game.read_u16(patch_symbols()["gDungeonMenu"] + MENU_INDEX_OFFSET)


def start_in_dungeon(game: Game) -> list[dict]:
    game.emulator.savestate.load_file(str(DUNGEON_STATE))
    game.run(4)
    remove_enemies(game)
    return game.team()


def open_first_summary(game: Game) -> None:
    """The team menu itself starts on the member that the leader faces."""
    press_all(game, "X DOWN DOWN A")
    game.write_u16(patch_symbols()["gDungeonMenu"] + MENU_INDEX_OFFSET, 0)
    press_all(game, "A A")


def set_statuses(game: Game, member: dict, count: int) -> None:
    """Gives a member this many status problems. The summary shows them, and they are taken away before a turn."""
    for index, offset in enumerate(STATUS_OFFSETS):
        game.write_u8(member["info"] + offset, index < count)


def check_members(game: Game, summary: Summary) -> None:
    species = [member["species"] for member in start_in_dungeon(game)]
    open_first_summary(game)
    game.screenshot(SHOTS / "check_summary_dungeon.png")
    check("the summary opens on the stats of the chosen member", summary.shown[-1] == (species[0], TAB_STATS))
    check("a window shows its name", summary.names[-1:] == [species[0]])

    found = summary.species_after("DOWN DOWN DOWN DOWN")
    check(f"Down goes through the team and back to the first ({found})", found == [*species[1:], species[0]])
    found = summary.species_after("UP UP UP UP")
    check(f"Up goes the other way ({found})", found == [*species[:0:-1], species[0]])
    check("the name always goes along", summary.names[-8:] == [shown for shown, _ in summary.shown[-8:]])

    press_all(game, "RIGHT RIGHT DOWN")
    check("the next member is shown on the same tab", summary.shown[-1] == (species[1], TAB_FEATURES))
    press_all(game, "RIGHT DOWN")
    game.screenshot(SHOTS / "check_summary_dungeon_info.png")
    check("on any tab", summary.shown[-1] == (species[2], TAB_INFO))
    press_all(game, "RIGHT")
    check("the tabs still go round", summary.tab() == TAB_STATS)

    press_all(game, "B")
    cursor = game.read_u32(patch_symbols()["gMemberMenuCursor"])
    check(f"the team menu is left on the member shown last ({cursor})", cursor == 2)
    press_all(game, "A A")
    check("whose summary opens again from there", summary.shown[-1] == (species[2], TAB_STATS))
    game.wait_for_move()
    check("and the game goes on", game.awaiting_move())


def check_missing_members(game: Game, summary: Summary) -> None:
    members = start_in_dungeon(game)
    open_first_summary(game)
    game.write_u32(members[1]["entity"], 0)
    check("a member that is gone is passed over", summary.species_after("DOWN") == [members[2]["species"]])
    press_all(game, "UP")
    for member in members[2:]:
        game.write_u32(member["entity"], 0)
    drawn = len(summary.shown)
    press_all(game, "DOWN UP")
    check("alone, Up and Down do nothing", len(summary.shown) == drawn and summary.species() == members[0]["species"])


def check_statuses(game: Game, summary: Summary) -> None:
    members = start_in_dungeon(game)
    species = [member["species"] for member in members]
    open_first_summary(game)
    set_statuses(game, members[1], 3)
    press_all(game, "RIGHT DOWN")
    check("status problems are shown on their tab", summary.shown[-1] == (species[1], TAB_STATUS))
    entries = []
    for key in ("DOWN", "DOWN", "UP", "DOWN"):
        press_all(game, key)
        entries.append(dungeon_menu_entry(game))
    check(f"Up and Down first go through the list ({entries})", entries == [1, 2, 1, 2] and summary.species() == species[1])
    check("and to the next member at its end", summary.species_after("DOWN") == [species[2]])
    check("Up comes back to the list", summary.species_after("UP") == [species[1]] and dungeon_menu_entry(game) == 0)
    check("and passes on at its start", summary.species_after("UP") == [species[0]])

    press_all(game, "DOWN DOWN DOWN A")
    game.screenshot(SHOTS / "check_summary_status_info.png")
    described = len(summary.described)
    press_all(game, "A")
    game.screenshot(SHOTS / "check_summary_status_description.png")
    check(f"a status problem can still be read about ({summary.described[described:]})", len(summary.described) == described + 1)
    press_all(game, "B")
    check("and the list keeps its place", summary.species() == species[1] and dungeon_menu_entry(game) == FROZEN_ENTRY)
    set_statuses(game, members[1], 0)


def check_long_status_list(game: Game, summary: Summary) -> None:
    members = start_in_dungeon(game)
    species = [member["species"] for member in members]
    open_first_summary(game)
    set_statuses(game, members[1], len(STATUS_OFFSETS))
    press_all(game, "RIGHT DOWN" + " DOWN" * (SHOWN_STATUSES - 1))
    check("a long list is shown from its start", summary.first_status == 0 and dungeon_menu_entry(game) == SHOWN_STATUSES - 1)
    press_all(game, "DOWN")
    game.screenshot(SHOTS / "check_summary_status_scrolled.png")
    check("it scrolls before the next member is shown", summary.first_status == 1 and summary.species() == species[1])
    check("which comes after its last entry", summary.species_after("DOWN") == [species[2]])
    set_statuses(game, members[1], 0)


def check_guest(game: Game, summary: Summary) -> None:
    members = start_in_dungeon(game)
    species = [member["species"] for member in members]
    open_first_summary(game)
    press_all(game, "RIGHT RIGHT")
    game.write_u8(members[1]["info"] + JOINED_AT_OFFSET, JOINED_AT_GUEST)
    press_all(game, "DOWN")
    check("a Pokémon along for a job only shows its status problems", summary.shown[-1] == (species[1], TAB_STATUS))
    drawn = len(summary.shown)
    press_all(game, "RIGHT LEFT")
    check("and has no other tabs", len(summary.shown) == drawn)
    press_all(game, "DOWN")
    check("the member after it is shown on the tab chosen before", summary.shown[-1] == (species[2], TAB_FEATURES))


def add_friends(game: Game) -> None:
    """Adds copies of the partner of other species to the roster, one of them on the team."""
    roster = game.read_u32(ROSTER_POINTER)
    partner = town_team(game)[1]
    contents = [game.read_u8(partner + byte) for byte in range(POKEMON_SIZE)]
    records = (roster + index * POKEMON_SIZE for index in range(ROSTER_SIZE))
    free_records = [record for record in records if not game.read_u16(record) & FLAG_EXISTS]
    for record, species in zip(free_records, FRIEND_SPECIES):
        for byte, value in enumerate(contents):
            game.write_u8(record + byte, value)
        game.write_u16(record, FLAG_EXISTS | (FLAG_ON_TEAM if species == FRIEND_SPECIES[0] else 0))
        game.write_u16(record + SPECIES_OFFSET, species)
        game.write_u8(record + ROSTER_JOINED_AT_OFFSET, THUNDERWAVE_CAVE)


@contextmanager
def town_menu(game: Game, functions: tuple[int, int, int], argument: int) -> Iterator[None]:
    game.emulator.savestate.load_file(str(TOWN_STATE))
    game.run(10)
    with in_place_of_others(game, functions, argument):
        yield


def listed_species(game: Game) -> list[int]:
    """The species in the open list of Pokémon, in its order."""
    friend_list = game.read_u32(patch_symbols()["gFriendList"])
    roster = game.read_u32(ROSTER_POINTER)
    indices = [game.read_u16(friend_list + 0x1A + entry * 2) for entry in range(game.read_u32(friend_list + 8))]
    return [game.read_u16(roster + index * POKEMON_SIZE + SPECIES_OFFSET) for index in indices]


def list_place(game: Game) -> int:
    menu = game.read_u32(patch_symbols()["gFriendList"]) + 0x358
    return game.read_u16(menu + MENU_PAGE_OFFSET) * game.read_u16(menu + 0x1C) + game.read_u16(menu + MENU_INDEX_OFFSET)


def check_town_list(game: Game, summary: Summary, label: str) -> None:
    """Goes through the whole list, from the summary of its first Pokémon."""
    species = listed_species(game)
    check(f"{label}: the summary shows the chosen Pokémon and its name", summary.species() == species[0] == summary.names[-1])
    found = summary.species_after(" DOWN" * len(species))
    check(f"{label}: Down goes through all {len(species)} and back to the first", found == [*species[1:], species[0]])
    found = summary.species_after("UP UP UP")
    check(f"{label}: Up goes the other way ({found})", found == [species[-step % len(species)] for step in (1, 2, 3)])
    press_all(game, "RIGHT")
    tab = summary.tab()
    press_all(game, "UP")
    check(f"{label}: the tab is kept", tab == TAB_FEATURES == summary.tab())
    game.screenshot(SHOTS / f"check_summary_{label.replace(' ', '_')}.png")
    press_all(game, "B")
    place = list_place(game)
    check(f"{label}: the list is left on the Pokémon shown last ({place})", place == -4 % len(species))


def check_town(game: Game, summary: Summary) -> None:
    with town_menu(game, TEAM_MENU, 0):
        check("the team menu lists every friend", len(listed_species(game)) == len(FRIEND_SPECIES) + 2)
        press_all(game, "A DOWN DOWN A")
        check_town_list(game, summary, "team menu")
        game.screenshot(SHOTS / "check_summary_team_menu_closed.png")
        press_all(game, "B B")
    with town_menu(game, FRIEND_LIST, ALL_FRIENDS):
        press_all(game, "A DOWN DOWN A")
        check_town_list(game, summary, "friend list")
        press_all(game, "B B")
    with town_menu(game, LINK_SHOP, 0):
        press_all(game, "A A A DOWN A")
        check_town_list(game, summary, "move shop")
        press_all(game, "B DOWN A")


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    add_allies(game)
    reach_next_floor(game)
    game.emulator.savestate.save_file(str(DUNGEON_STATE))
    check(f"the team has four members ({team_species(game)})", len(game.team()) == 4)
    summary = Summary(game)
    for run_check in (check_members, check_missing_members, check_statuses, check_long_status_list, check_guest):
        run_check(game, summary)

    game.start_first_dungeon()
    game.clear_dungeon()
    game.walk_to_team_base()
    check("the game was saved", game.save_at_bed())
    continue_on_map(game, TEAM_BASE_MAP, lambda: finish_base(game))
    add_friends(game)
    game.write_u32(game.read_u32(TOOLBOX_POINTER) + MONEY_OFFSET, 1000)
    game.emulator.savestate.save_file(str(TOWN_STATE))
    check_town(game, summary)
    finish()


if __name__ == "__main__":
    main()
