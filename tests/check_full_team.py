"""Checks joining a team of four: the player chooses who goes home, the newcomer or an ally, and both
stay recruited."""

import check_shinies
from check_recruiting import (
    DUNGEON_MON_NAME_OFFSET,
    DUNGEON_MON_SIZE,
    DUNGEON_MON_SPECIES_OFFSET,
    DUNGEON_TEAM_OFFSET,
    GET_FRIEND_AREA_CAPACITY,
    JOINED_AT_OFFSET,
    LAPRAS,
    PERMANENT_RECRUITS,
    POKEMON_NAME_OFFSET,
    ROSTER_INDEX_OFFSET,
    THUNDERWAVE_CAVE,
    defeat,
    fill_flyaway_forest,
    finish_join,
    give_up,
    new_member,
    roster_entries,
    settings_with_permanent,
    share_tiles,
    sprite_tiles,
)
from check_shinies import (
    CAN_CHANGE_LEADER_OFFSET,
    FLYAWAY_FOREST,
    FRIEND_AREAS_POINTER,
    PIDGEY,
    info_of,
    quicksave,
    reach_next_floor,
    set_shiny,
    set_species,
    start,
    with_settings,
    would_join,
)
from check_spare_sprites import set_team_of_four
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies
from game import (
    DUNGEON_POINTER,
    FLAG_EXISTS,
    FLAG_SHINY,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    SPECIES_OFFSET,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_full_team.dst"
LARGE_TEAM_STATE = PROJECT / "build" / "check_full_team_large.dst"
SHOTS = PROJECT / "build" / "shots"

RATTATA, MAREEP = 19, 179
ALLIES = {2: (RATTATA, b"RATTATA"), 3: (MAREEP, b"MAREEP")}
FLAG_ON_TEAM = 2
JOINED_AT_PARTNER = 65
NO_ROSTER_PLACE = 0xFFFF
NAME_LENGTH = 10

TOOLBOX_POINTER = 0x020EAF98
TOOLBOX_SIZE = 20
ITEM_SIZE = 3
ITEM_EXISTS = 1
ORAN_BERRY, PECHA_BERRY = 55, 56
INFO_ITEM_OFFSET = 0x5A
INFO_EXP_OFFSET = 0x18
INFO_EXP_IN_TURN_OFFSET = 0x1C8
DUNGEON_MON_ITEM_OFFSET = 0x36
POKEMON_EXP_OFFSET = 0x14
POKEMON_ITEM_OFFSET = 0x1C
SPAWN_DROPPED_ITEM = 0x0214CA78
ALLY_EXP = 7


def roster_entry(game: Game, index: int) -> int:
    return game.read_u32(ROSTER_POINTER) + index * POKEMON_SIZE


def team_entry(game: Game, slot: int) -> int:
    return game.read_u32(ROSTER_POINTER) + DUNGEON_TEAM_OFFSET + slot * DUNGEON_MON_SIZE


def team_species(game: Game) -> list[int]:
    return [member["species"] for member in game.team()]


def member_of(game: Game, species: int) -> dict:
    return next(member for member in game.team() if member["species"] == species)


def add_allies(game: Game) -> None:
    """Gives the team two recruited allies of different Friend Areas, from the next floor on."""
    get_friend_area = patch_symbols()["GetFriendArea"]
    # The hero and the partner may come in either order.
    partner_entry = next(
        entry for entry in (team_entry(game, 0), team_entry(game, 1)) if game.read_u8(entry + JOINED_AT_OFFSET) == JOINED_AT_PARTNER
    )
    partner_at_home = roster_entry(game, game.read_u16(partner_entry + ROSTER_INDEX_OFFSET))
    for slot, (species, name) in ALLIES.items():
        area = call_in_dungeon(game, get_friend_area, species) & 0xFF
        game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + area, 1)
        call_in_dungeon(game, GET_FRIEND_AREA_CAPACITY, area, STUB_DATA, 0)
        place = game.read_u32(STUB_DATA + 8)
        for target, source, size, species_offset, name_offset in (
            (roster_entry(game, place), partner_at_home, POKEMON_SIZE, SPECIES_OFFSET, POKEMON_NAME_OFFSET),
            (team_entry(game, slot), partner_entry, DUNGEON_MON_SIZE, DUNGEON_MON_SPECIES_OFFSET, DUNGEON_MON_NAME_OFFSET),
        ):
            for byte in range(size):
                game.write_u8(target + byte, game.read_u8(source + byte))
            game.write_u16(target, FLAG_EXISTS | FLAG_ON_TEAM)
            game.write_u8(target + JOINED_AT_OFFSET, THUNDERWAVE_CAVE)
            game.write_u16(target + species_offset, species)
            for index, letter in enumerate(name.ljust(NAME_LENGTH, b"\0")):
                game.write_u8(target + name_offset + index, letter)
        game.write_u16(team_entry(game, slot) + ROSTER_INDEX_OFFSET, place)
        game.write_u16(team_entry(game, slot) + 10, slot)


class Join:
    """A Pokémon beaten by the leader of a team of four, up to the choice of who goes home."""

    def __init__(self, game: Game, wild: int) -> None:
        self.game = game
        self.asked: list[int] = []
        self.listed: list[int] = []
        self.dropped: list[int] = []
        memory = game.emulator.memory
        registers = memory.register_arm9
        symbols = patch_symbols()
        memory.register_exec(symbols["MakeRoomOnTeam"], lambda _address, _size: self.asked.append(game.frame))
        memory.register_exec(symbols["CreateMenuOnWindow"], self.on_menu)
        memory.register_exec(SPAWN_DROPPED_ITEM, lambda _address, _size: self.dropped.append(game.read_u8(registers.r2 + 2)))
        defeat(game, wild)
        for _ in range(60):
            if self.listed or (self.asked and game.awaiting_move()):
                break
            game.press("A", hold=4, settle=30)
        game.run(40)

    def on_menu(self, _address: int, _size: int) -> None:
        if self.asked:
            self.listed.append(self.game.emulator.memory.register_arm9.r1)

    def choose(self, row: int, photo: str = "") -> None:
        """Picks a row of the menu and confirms it."""
        for _ in range(row):
            self.game.press("DOWN", hold=4, settle=12)
        if photo:
            self.game.screenshot(SHOTS / f"check_full_team_{photo}.png")
        self.game.press("A", hold=4, settle=90)
        if photo:
            self.game.screenshot(SHOTS / f"check_full_team_{photo}_confirm.png")
        if row > 0:
            # The question about an ally starts on No.
            self.game.press("UP", hold=4, settle=12)
        self.game.press("A", hold=4, settle=40)

    def finish(self) -> bool:
        joined = finish_join(self.game, 4)
        for address in (patch_symbols()["MakeRoomOnTeam"], patch_symbols()["CreateMenuOnWindow"], SPAWN_DROPPED_ITEM):
            self.game.emulator.memory.register_exec(address, None)
        return joined


def meet(game: Game, permanent: bool = True, shiny: bool = True) -> int:
    """A Pidgey beside the leader of the team of four, with room in Flyaway Forest."""
    wild = start(game, settings_with_permanent(permanent))
    set_species(game, wild, PIDGEY)
    set_shiny(game, wild, shiny)
    game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + FLYAWAY_FOREST, 1)
    return wild


def give_item(game: Game, species: int, item: int) -> None:
    member = member_of(game, species)
    slot = next(slot for slot in range(4) if game.read_u16(team_entry(game, slot) + DUNGEON_MON_SPECIES_OFFSET) == species)
    for address in (member["info"] + INFO_ITEM_OFFSET, team_entry(game, slot) + DUNGEON_MON_ITEM_OFFSET):
        for offset, value in enumerate((ITEM_EXISTS, 1, item)):
            game.write_u8(address + offset, value)


def toolbox(game: Game) -> list[int]:
    start_address = game.read_u32(TOOLBOX_POINTER)
    slots = [start_address + slot * ITEM_SIZE for slot in range(TOOLBOX_SIZE)]
    return [game.read_u8(slot + 2) for slot in slots if game.read_u8(slot) & ITEM_EXISTS]


def fill_toolbox(game: Game) -> None:
    start_address = game.read_u32(TOOLBOX_POINTER)
    for slot in range(TOOLBOX_SIZE):
        for offset, value in enumerate((ITEM_EXISTS, 1, PECHA_BERRY)):
            game.write_u8(start_address + slot * ITEM_SIZE + offset, value)


def clear_run(game: Game, permanent: bool) -> None:
    """Clears the dungeon with no other Pokémon that would join."""
    values = list(with_settings(0, recruit_non_shiny=0))
    values[PERMANENT_RECRUITS] = int(permanent)
    game.write_settings(tuple(values))
    remove_enemies(game)
    game.clear_dungeon()


def check_newcomer_goes_home(game: Game) -> None:
    wild = meet(game)
    before = team_species(game)
    join = Join(game, wild)
    check(f"a full team lists the newcomer and the two allies that may leave ({join.listed})", join.listed[:1] == [3])
    join.choose(0, "newcomer")
    finished = join.finish()
    game.screenshot(SHOTS / "check_full_team_newcomer_done.png")
    check("the newcomer goes home and the team stays the same", finished and team_species(game) == before)
    places = roster_entries(game, PIDGEY)
    check("the newcomer is in the roster", len(places) == 1)
    flags = game.read_u16(roster_entry(game, places[0])) if places else 0
    check("it is shiny and not on the team", flags & (FLAG_SHINY | FLAG_ON_TEAM) == FLAG_SHINY)
    game.press("DOWN", hold=4, settle=60)
    check("the dungeon goes on", len(game.team()) == 4)
    clear_run(game, permanent=True)
    check("the newcomer is in the roster once after a cleared dungeon", len(roster_entries(game, PIDGEY)) == 1)


def check_ally_goes_home(game: Game) -> None:
    wild = meet(game)
    place = roster_entries(game, RATTATA)[0]
    partner = game.team()[1]
    partner_exp_before = game.read_u32(partner["info"] + INFO_EXP_OFFSET)
    exp_before = game.read_u32(member_of(game, RATTATA)["info"] + INFO_EXP_OFFSET)
    give_item(game, RATTATA, ORAN_BERRY)
    oran_before = toolbox(game).count(ORAN_BERRY)
    entry = roster_entry(game, place)
    game.write_u32(member_of(game, RATTATA)["info"] + INFO_EXP_IN_TURN_OFFSET, ALLY_EXP)
    join = Join(game, wild)
    join.choose(1, "ally")
    finished = join.finish()
    game.screenshot(SHOTS / "check_full_team_ally_done.png")
    species = team_species(game)
    check(f"the newcomer takes the ally's place ({species})", finished and PIDGEY in species and RATTATA not in species)
    check("the others stay", len(species) == 4 and MAREEP in species)
    member = new_member(game, PIDGEY)
    check("the newcomer is in the roster too", bool(member) and roster_entries(game, PIDGEY) == [game.read_u16(member + ROSTER_INDEX_OFFSET)])
    flags = game.read_u16(entry)
    check("the ally stays recruited, off the team", flags & (FLAG_EXISTS | FLAG_ON_TEAM) == FLAG_EXISTS)
    name = bytes(game.read_u8(entry + POKEMON_NAME_OFFSET + index) for index in range(7))
    check(f"it keeps its name ({name})", name == b"RATTATA")
    others_gained = game.read_u32(partner["info"] + INFO_EXP_OFFSET) - partner_exp_before
    gained = game.read_u32(entry + POKEMON_EXP_OFFSET) - exp_before
    check(f"the others get their exp once ({others_gained})", 0 < others_gained < 100)
    check(f"the ally keeps the exp of the turn ({gained})", gained == others_gained + ALLY_EXP)
    check("its item goes into the Toolbox", toolbox(game).count(ORAN_BERRY) == oran_before + 1)
    check("and not home with it", not game.read_u8(entry + POKEMON_ITEM_OFFSET))
    give_up(game)
    check("both stay recruited when the run is given up", len(roster_entries(game, PIDGEY)) == len(roster_entries(game, RATTATA)) == 1)


def check_full_toolbox(game: Game) -> None:
    wild = meet(game)
    give_item(game, RATTATA, ORAN_BERRY)
    fill_toolbox(game)
    join = Join(game, wild)
    join.choose(1)
    finished = join.finish()
    check(f"with a full Toolbox, the ally's item falls on the floor ({join.dropped})", finished and join.dropped == [ORAN_BERRY])


def check_who_is_listed(game: Game) -> None:
    wild = meet(game)
    game.write_u8(game.read_u32(DUNGEON_POINTER) + CAN_CHANGE_LEADER_OFFSET, 1)
    join = Join(game, wild)
    check(f"after the story, the partner is listed too ({join.listed})", join.listed[:1] == [4])
    join.choose(0)
    join.finish()

    wild = meet(game)
    join = Join(game, wild)
    game.press("DOWN", hold=4, settle=12)
    game.press("A", hold=4, settle=90)
    game.press("A", hold=4, settle=60)
    check(f"answering No goes back to the list ({join.listed})", len(join.listed) == 2)
    game.press("B", hold=4, settle=90)
    game.press("A", hold=4, settle=40)
    before = {RATTATA, MAREEP}
    check("B sends the newcomer home", join.finish() and before <= set(team_species(game)) and len(roster_entries(game, PIDGEY)) == 1)


def check_room(game: Game) -> None:
    wild = meet(game)
    check("a shiny may ask to join a full team", would_join(game, wild))
    fill_flyaway_forest(game)
    check("also with its Friend Area full, since another may leave", would_join(game, wild))
    leader = next(member for member in game.team() if member["leads"])
    may_join = patch_symbols()["MayJoinFullTeam"]
    set_shiny(game, wild, False)
    check("a normal Pokémon may not then", not call_in_dungeon(game, may_join, wild) & 0xFF)
    meet(game, permanent=False)
    fill_flyaway_forest(game)
    has_room = patch_symbols()["HasRoomToJoinFullTeam"]
    refused = not call_in_dungeon(game, has_room, leader["entity"], PIDGEY, 0) & 0xFF
    check("nor with permanent recruits off", refused)


def send_newcomer_home(game: Game) -> list[int]:
    join = Join(game, meet(game, permanent=False))
    join.choose(0)
    if not join.finish():
        raise RuntimeError("the newcomer never went home")
    return roster_entries(game, PIDGEY)


def check_without_permanent(game: Game) -> None:
    check("with permanent recruits off, the newcomer is at home during the run", len(send_newcomer_home(game)) == 1)
    give_up(game)
    check("it is lost when the run is given up", not roster_entries(game, PIDGEY))
    kept = roster_entries(game, RATTATA) + roster_entries(game, MAREEP)
    check("Pokémon from before the run are not", len(kept) == 2)

    send_newcomer_home(game)
    clear_run(game, permanent=False)
    check("it stays after a cleared dungeon", len(roster_entries(game, PIDGEY)) == 1)

    send_newcomer_home(game)
    quicksave(game)
    game.emulator.reset()
    game.run(30)
    if not game.resume_quicksave():
        raise RuntimeError("the quicksave did not lead back to the dungeon")
    check("it is at home after a quicksave", len(roster_entries(game, PIDGEY)) == 1)
    give_up(game)
    check("it is lost when the resumed run is given up", not roster_entries(game, PIDGEY))

    # An ally that joined on this run has no place in the roster yet.
    wild = meet(game, permanent=False)
    game.write_u16(roster_entry(game, roster_entries(game, RATTATA)[0]), 0)
    game.write_u16(team_entry(game, 2) + ROSTER_INDEX_OFFSET, NO_ROSTER_PLACE)
    join = Join(game, wild)
    join.choose(1)
    finished = join.finish()
    check("an ally that joined on this run goes home too", finished and len(roster_entries(game, RATTATA)) == 1)
    check("and the newcomer is on the team", PIDGEY in team_species(game) and not roster_entries(game, PIDGEY))
    give_up(game)
    check("both are lost when the run is given up", not roster_entries(game, RATTATA) and not roster_entries(game, PIDGEY))


def check_large_team(game: Game) -> None:
    """Four large members fill the memory for team sprites, so a newcomer needs the place of the one that leaves."""
    game.start_first_dungeon()
    game.write_settings(with_settings(0, recruit_non_shiny=0))
    set_team_of_four(game)
    reach_next_floor(game)
    check_shinies.STATE = LARGE_TEAM_STATE
    game.emulator.savestate.save_file(str(LARGE_TEAM_STATE))
    wild = meet(game)
    # The added members are copies of the partner, which may leave after the story.
    game.write_u8(game.read_u32(DUNGEON_POINTER) + CAN_CHANGE_LEADER_OFFSET, 1)
    set_species(game, wild, LAPRAS)
    join = Join(game, wild)
    join.choose(3)
    finished = join.finish()
    check(f"a large newcomer takes a large member's place ({team_species(game)})", finished and team_species(game)[3:] == [LAPRAS])
    check("no two Pokémon share sprite tiles", not share_tiles(sprite_tiles(game)))


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.write_settings(with_settings(0, recruit_non_shiny=0))
    add_allies(game)
    reach_next_floor(game)
    for member in game.team():
        game.write_u16(info_of(game, member["entity"]) + 0x10, 60)
        game.write_u16(info_of(game, member["entity"]) + 0xE, 60)
    game.emulator.savestate.save_file(str(STATE))
    check(f"the team has four members ({team_species(game)})", len(game.team()) == 4)

    check_room(game)
    check_who_is_listed(game)
    check_newcomer_goes_home(game)
    check_ally_goes_home(game)
    check_full_toolbox(game)
    check_without_permanent(game)
    check_large_team(game)
    finish()


if __name__ == "__main__":
    main()
