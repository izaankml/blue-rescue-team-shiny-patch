"""Checks manual team control and the move shortcuts in the first dungeon of a new game."""

from collections.abc import Callable
from pathlib import Path

from desmume.controls import Keys, keymask

from checks import check, finish
from dungeon import (
    STUB_DATA,
    TILE_MONSTER_OFFSET,
    WILD_POKEMON_OFFSET,
    call_in_dungeon,
    remove_enemies,
    tile_address,
)
from game import (
    DEFAULT_SETTINGS,
    DIRECTIONS,
    DUNGEON_POINTER,
    MANUAL_CONTROL_OFFSET,
    PATCHED_ROM,
    PROJECT,
    TERRAIN_FLOOR,
    TERRAIN_STAIRS,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_team_control.dst"
MANUAL_SETTINGS = (*DEFAULT_SETTINGS[:MANUAL_CONTROL_OFFSET], 1, *DEFAULT_SETTINGS[MANUAL_CONTROL_OFFSET + 1:])

GAME_OPTIONS_POINTER = 0x020EAFA4
CONTROLS_DS_OFFSET = 6
INVENTORY_POINTER = 0x020EAF98
ITEM_EXISTS, ITEM_SET = 1, 16
ITEM_SIZE = 3
STICK = 1
ORAN_BERRY = 55
QUICK_SEED = 65
APPLE = 82
BLOWBACK_ORB = 183

# The menu that lists the moves while L is held, and the last name written into it
LIST_ROW_COUNT = 0x0213CD94 + 0x22
LIST_LAST_NAME = 0x02134450
MOVE_ROWS = 4

SPAWN_TRAP = 0x0214AF80
FACING_HOOK = 0x0218EA3C
FACING_ORIGINAL_WORD = 0xE5D60007
ORB_HOOK = 0x021981C0
ORB_ORIGINAL_WORD = 0xE5D50007

HAS_BAG_OFFSET = 0x64C
FLOOR_OFFSET = 0x63D
# Rounds repeat in fours: fastest Pokémon only, double speed and up, triple speed and up, everyone.
ROUND_OFFSET = 0x650
NORMAL_ROUND = 3
TILE_OBJECT_OFFSET = 0x10
ENTITY_VISIBLE_OFFSET = 0x20

HP_OFFSET = 0xE
JOINED_AT_OFFSET = 0x40
ACTION_DIRECTION_OFFSET = 0x44
HELD_ITEM_OFFSET = 0x5A
SLEEP_OFFSET = 0x99
POISON_OFFSET = 0x9B
SPEED_UP_OFFSET = 0xE4
MOVES_OFFSET = 0xF4
MOVE_SIZE = 6
BELLY_OFFSET = 0x10E
STATUS_POISONED = 2
SLOW_TRAP = 8

# Where the member under control stands on the touch screen
DUNGEON_CENTER_X, DUNGEON_CENTER_Y = 128, 96
TILE_PIXELS = 24

DIRECTION_IDS = {"DOWN": 0, "RIGHT": 2, "UP": 4, "LEFT": 6}
BACK = {"DOWN": "UP", "UP": "DOWN", "LEFT": "RIGHT", "RIGHT": "LEFT"}


def start(game: Game, manual: bool = True, state: Path = STATE) -> tuple[dict, dict]:
    """Returns to the first floor without enemies. Gives the first member and its partner."""
    game.emulator.savestate.load_file(str(state))
    game.run(2)
    remove_enemies(game)
    game.write_settings(MANUAL_SETTINGS if manual else DEFAULT_SETTINGS)
    leader, partner = game.team()
    return leader, partner


def current(game: Game, member: dict) -> dict:
    return next(other for other in game.team() if other["entity"] == member["entity"])


def leads(game: Game, member: dict) -> bool:
    return any(other["entity"] == member["entity"] and other["leads"] for other in game.team())


def direction(game: Game, member: dict) -> int:
    return game.read_u8(member["info"] + ACTION_DIRECTION_OFFSET)


def hp(game: Game, member: dict) -> int:
    return game.read_u16(member["info"] + HP_OFFSET)


def open_steps(game: Game, member: dict) -> list[str]:
    """Directions with a free floor tile beside the member."""
    x, y = current(game, member)["position"]
    steps = []
    for key, (delta_x, delta_y) in DIRECTIONS.items():
        terrain = game.tile_terrain(x + delta_x, y + delta_y)
        if terrain & 3 == TERRAIN_FLOOR and not terrain & TERRAIN_STAIRS and not game.tile_monster(x + delta_x, y + delta_y):
            steps.append(key)
    return steps


def take_step(game: Game, key: str) -> None:
    remove_enemies(game)
    game.press(key, hold=4, settle=30)
    game.wait_for_move()


def pass_turn(game: Game) -> None:
    remove_enemies(game)
    game.press("A", "B", hold=2, settle=40)
    game.wait_for_move()


def put_in_bag(game: Game, item: int, slot: int = 0, flags: int = ITEM_EXISTS, quantity: int = 0) -> None:
    # The first trip of the story has no bag.
    game.write_u8(game.read_u32(DUNGEON_POINTER) + HAS_BAG_OFFSET, 1)
    for offset, value in enumerate((flags, quantity, item)):
        game.write_u8(game.read_u32(INVENTORY_POINTER) + slot * ITEM_SIZE + offset, value)


def move_pp(game: Game, member: dict) -> list[int]:
    return [game.read_u8(member["info"] + MOVES_OFFSET + slot * MOVE_SIZE + 4) for slot in range(4)]


def check_turns(game: Game) -> None:
    leader, partner = start(game)
    order = []
    for _ in range(6):
        order.append("leader" if leads(game, leader) else "partner")
        pass_turn(game)
    check("the player controls each member in turn", order == ["leader", "partner"] * 3)

    game.press("START", hold=4, settle=40)
    check("START turns Manual off", game.settings()[MANUAL_CONTROL_OFFSET] == 0)
    game.wait_for_move()
    pass_turn(game)
    check("in Auto the first member always leads", leads(game, leader))

    leader, partner = start(game, manual=False)
    game.write_u8(game.read_u32(GAME_OPTIONS_POINTER) + CONTROLS_DS_OFFSET, 0)
    game.press("START", hold=4, settle=30)
    check("with the GBA buttons START alone does not toggle", game.settings()[MANUAL_CONTROL_OFFSET] == 0)
    # START on its own turned on the mode for turning in place.
    game.press("START", hold=4, settle=30)
    game.press("L", "START", hold=4, settle=30)
    check("with the GBA buttons L+START toggles", game.settings()[MANUAL_CONTROL_OFFSET] == 1)


def check_facing(game: Game) -> None:
    def walk_and_wait(with_fix: bool) -> list[tuple[int, int]]:
        leader, partner = start(game)
        if not with_fix:
            game.write_u32(FACING_HOOK, FACING_ORIGINAL_WORD)
        seen = []
        shared = [key for key in open_steps(game, leader) if key in open_steps(game, partner)]
        for key in (shared[0], BACK[shared[0]], shared[0]):
            take_step(game, key)
            take_step(game, key)
            game.run(90)
            seen.append((direction(game, leader) - DIRECTION_IDS[key], direction(game, partner) - DIRECTION_IDS[key]))
        return seen

    check("members moving the same way keep facing that way", walk_and_wait(True) == [(0, 0)] * 3)
    check("the original code turns a waiting member around", walk_and_wait(False) != [(0, 0)] * 3)


def check_shortcuts(game: Game) -> None:
    leader, partner = start(game)
    before = move_pp(game, leader)
    game.press("L", hold=20, settle=20)
    check("holding L uses no turn", leads(game, leader) and move_pp(game, leader) == before)
    game.press("L", "LEFT", hold=10, settle=30)
    check("the d-pad does nothing while L is held", leads(game, leader))
    game.press("L", "Y", hold=4, settle=40)
    check("an empty slot does nothing", leads(game, leader) and game.awaiting_move())

    game.press("L", "B", hold=4, settle=60)
    game.wait_for_move()
    after = move_pp(game, leader)
    check("L+B uses the second move", after[0] == before[0] and after[1] == before[1] - 1)

    partner_before = move_pp(game, partner)
    check("the partner has the next turn", leads(game, partner))
    remove_enemies(game)
    game.press("L", "A", hold=4, settle=60)
    game.wait_for_move()
    check("L+A uses the partner's own first move", move_pp(game, partner)[0] == partner_before[0] - 1)
    check("the partner's move costs the leader nothing", move_pp(game, leader) == after)

    start(game)
    game.write_u8(leader["info"] + MOVES_OFFSET + 4, 0)
    game.press("L", "A", hold=4, settle=40)
    check("a move without PP is refused", leads(game, leader) and game.awaiting_move())
    game.write_u8(leader["info"] + MOVES_OFFSET + MOVE_SIZE, 7)
    game.press("L", "B", hold=4, settle=40)
    check("a linked move cannot start on its own", leads(game, leader) and game.awaiting_move())
    game.press("L", "A", hold=4, settle=60)
    game.wait_for_move()
    check("a link is used while one of its moves has PP", leads(game, partner))


def check_set_item(game: Game) -> None:
    def hold_l(picture: str | None = None) -> tuple[int, str]:
        """The number of rows in the list, and the last name in it."""
        mask = keymask(Keys.KEY_L)
        game.emulator.input.keypad_add_key(mask)
        game.run(20)
        if picture is not None:
            game.screenshot(PROJECT / "build" / "shots" / picture)
        name = bytes(game.read_u8(LIST_LAST_NAME + index) for index in range(40)).split(b"\0")[0].decode("latin-1")
        rows = game.read_u16(LIST_ROW_COUNT)
        game.emulator.input.keypad_rm_key(mask)
        game.run(20)
        return rows, name

    leader, partner = start(game)
    put_in_bag(game, ORAN_BERRY)
    put_in_bag(game, STICK, slot=1, quantity=9)
    check("with no item set, holding L lists only the moves", hold_l()[0] == MOVE_ROWS)
    put_in_bag(game, STICK, slot=1, flags=ITEM_EXISTS | ITEM_SET, quantity=9)
    rows, name = hold_l("move_list_set_item.png")
    check(f"the set item is listed below them ({name!r})", rows == MOVE_ROWS + 1 and "Stick 9" in name)
    check("that uses no turn", leads(game, leader))

    game.press("L", "R", hold=4, settle=60)
    game.wait_for_move()
    left = game.read_u8(game.read_u32(INVENTORY_POINTER) + ITEM_SIZE + 1)
    check("L+R throws the listed item", left == 8 and leads(game, partner))
    rows, name = hold_l()
    check("the ally's list shows how many are left", rows == MOVE_ROWS + 1 and "Stick 8" in name)


def check_traps(game: Game) -> None:
    def step_on_trap(manual: bool) -> tuple[bool, bool]:
        """Whether the partner set off a hidden trap, and whether it was still hidden before."""
        leader, partner = start(game, manual)
        pass_turn(game)
        key = open_steps(game, partner)[0]
        delta_x, delta_y = DIRECTIONS[key]
        x, y = current(game, partner)["position"]
        position = (x + delta_x, y + delta_y)
        game.write_u16(STUB_DATA, position[0])
        game.write_u16(STUB_DATA + 2, position[1])
        trap = call_in_dungeon(game, SPAWN_TRAP, SLOW_TRAP, STUB_DATA, 0)
        game.write_u8(trap + ENTITY_VISIBLE_OFFSET, 0)
        game.write_u32(tile_address(game, position) + TILE_OBJECT_OFFSET, trap)
        game.run(10)
        hidden = not game.read_u8(trap + ENTITY_VISIBLE_OFFSET)
        take_step(game, key)
        return bool(game.read_u8(trap + ENTITY_VISIBLE_OFFSET)), hidden

    check("a hidden trap catches an ally the player moves", step_on_trap(True) == (True, True))


def check_start_of_turn(game: Game) -> None:
    leader, partner = start(game)
    # Early in the story the run ends when the partner faints, unlike any other member.
    game.write_u8(partner["info"] + JOINED_AT_OFFSET, 1)
    game.write_u16(partner["info"] + HP_OFFSET, 1)
    for offset, value in ((0, STATUS_POISONED), (1, 99), (2, 1), (3, 1)):
        game.write_u8(partner["info"] + POISON_OFFSET + offset, value)
    for _ in range(4):
        if len(game.team()) == 1:
            break
        pass_turn(game)
    check("an ally can faint from poison as its turn starts", len(game.team()) == 1)
    game.wait_for_move()
    check("the first member leads afterwards", leads(game, leader))
    x, y = current(game, leader)["position"]
    take_step(game, open_steps(game, leader)[0])
    check("the run goes on", leads(game, leader) and current(game, leader)["position"] != (x, y))


def check_speed_and_belly(game: Game) -> None:
    leader, partner = start(game)
    game.write_u8(leader["info"] + SPEED_UP_OFFSET, 60)
    order = []
    for _ in range(8):
        member = leader if leads(game, leader) else partner
        order.append("L" if member is leader else "p")
        take_step(game, open_steps(game, member)[0])
    check("a faster member gets two turns for each of the others", "".join(order) == "LpLLpLLp")

    def order_when_partner_is_fast(act: Callable[[dict], None]) -> str:
        leader, partner = start(game)
        game.write_u8(partner["info"] + SPEED_UP_OFFSET, 60)
        order = ""
        for _ in range(8):
            member = leader if leads(game, leader) else partner
            order += "L" if member is leader else "p"
            act(member)
        return order

    def use_first_move(_: dict) -> None:
        remove_enemies(game)
        game.press("L", "A", hold=4, settle=60)
        game.wait_for_move()

    with_steps = order_when_partner_is_fast(lambda member: take_step(game, open_steps(game, member)[0]))
    check("so does a faster ally", with_steps == "LppLppLp")
    with_moves = order_when_partner_is_fast(use_first_move)
    check("an action other than a step takes away the extra turns", with_moves == "LpLpLpLp")

    def eat_quick_seed(manual: bool) -> tuple[dict, dict, int]:
        leader, partner = start(game, manual)
        put_in_bag(game, QUICK_SEED)
        for key in ("X", "DOWN", "A", "A", "A", "A"):
            game.press(key, hold=4, settle=40)
        game.wait_for_move()
        return leader, partner, game.read_u16(game.read_u32(DUNGEON_POINTER) + ROUND_OFFSET)

    leader, partner, current_round = eat_quick_seed(manual=True)
    order = ""
    for _ in range(4):
        member = leader if leads(game, leader) else partner
        order += "L" if member is leader else "p"
        take_step(game, open_steps(game, member)[0])
    check("a speed boost repeats one turn in Manual", order == "LpLL" and current_round % 4 == NORMAL_ROUND)
    leader, partner, current_round = eat_quick_seed(manual=False)
    check("in Auto it starts the rounds again, as in the original", leads(game, leader) and current_round == 0)

    leader, partner = start(game)
    belly = game.read_u32(partner["info"] + BELLY_OFFSET)
    leader_belly = game.read_u32(leader["info"] + BELLY_OFFSET)
    for _ in range(24):
        pass_turn(game)
    check("only the first member gets hungry", (
        game.read_u32(partner["info"] + BELLY_OFFSET) == belly
        and game.read_u32(leader["info"] + BELLY_OFFSET) != leader_belly
    ))


def check_swap(game: Game) -> None:
    leader, partner = start(game)
    places = leader["position"], partner["position"]
    key = next(
        key for key, (delta_x, delta_y) in DIRECTIONS.items()
        if (places[0][0] + delta_x, places[0][1] + delta_y) == places[1]
    )
    take_step(game, key)
    check("walking into an ally swaps places", (
        (current(game, leader)["position"], current(game, partner)["position"]) == (places[1], places[0])
    ))
    check("the ally that was swapped with loses its turn", leads(game, leader))

    leader, partner = start(game)
    pass_turn(game)
    take_step(game, BACK[key])
    check("an ally can swap places with the first member", (
        (current(game, leader)["position"], current(game, partner)["position"]) == (places[1], places[0])
    ))
    check("the first member then loses its turn", leads(game, partner))


def check_items(game: Game) -> None:
    def held_item(member: dict) -> int:
        return game.read_u8(member["info"] + HELD_ITEM_OFFSET + 2)

    def give_berry(*target_keys: str) -> None:
        for key in ("X", "DOWN", "A", "A", "DOWN", "A", *target_keys, "A"):
            game.press(key, hold=4, settle=40)
        game.wait_for_move()

    leader, partner = start(game)
    put_in_bag(game, ORAN_BERRY)
    give_berry("DOWN")
    check("an item can be given to an ally", held_item(partner) == ORAN_BERRY)
    check("the ally loses one turn for it", leads(game, leader))
    take_step(game, open_steps(game, leader)[0])
    check("and only one", leads(game, partner))

    leader, partner = start(game)
    pass_turn(game)
    put_in_bag(game, ORAN_BERRY)
    give_berry()
    check("an ally can give an item to the first member", held_item(leader) == ORAN_BERRY)
    check("the first member loses one turn for it", leads(game, partner))

    leader, partner = start(game)
    pass_turn(game)
    put_in_bag(game, ORAN_BERRY)
    give_berry("DOWN")
    take_step(game, open_steps(game, leader)[0])
    check("an ally that takes an item itself keeps its next turn", held_item(partner) == ORAN_BERRY and leads(game, partner))

    def give_apple_to_partner(partner: dict) -> None:
        for offset, value in enumerate((ITEM_EXISTS, 0, APPLE)):
            game.write_u8(partner["info"] + HELD_ITEM_OFFSET + offset, value)

    leader, partner = start(game)
    put_in_bag(game, ORAN_BERRY)
    give_apple_to_partner(partner)
    give_berry("DOWN")
    bag_item = game.read_u8(game.read_u32(INVENTORY_POINTER) + 2)
    check("an ally's item can be swapped", held_item(partner) == ORAN_BERRY and bag_item == APPLE)
    check("the ally loses one turn for the swap", leads(game, leader))

    leader, partner = start(game)
    put_in_bag(game, ORAN_BERRY)
    give_apple_to_partner(partner)
    for key in ("X", "DOWN", "A", "RIGHT", "A", "A"):
        game.press(key, hold=4, settle=40)
    game.wait_for_move()
    check("an item can be taken from an ally", held_item(partner) == 0)
    check("the ally loses one turn for that", leads(game, leader))


def check_orb(game: Game) -> None:
    def direction_after_orb(with_fix: bool) -> tuple[int, int]:
        """The direction the player chose for the partner, and the one it has after using an orb."""
        leader, partner = start(game)
        pass_turn(game)
        if not with_fix:
            game.write_u32(ORB_HOOK, ORB_ORIGINAL_WORD)
        x, y = current(game, partner)["position"]
        enemy_side, chosen_side = open_steps(game, partner)[:2]
        position = (x + DIRECTIONS[enemy_side][0], y + DIRECTIONS[enemy_side][1])
        enemy = game.read_u32(game.read_u32(DUNGEON_POINTER) + WILD_POKEMON_OFFSET)
        game.write_u32(enemy, 1)
        game.write_u16(enemy + 4, position[0])
        game.write_u16(enemy + 6, position[1])
        game.write_u8(game.read_u32(enemy + 0x70) + SLEEP_OFFSET, 1)
        game.write_u8(game.read_u32(enemy + 0x70) + SLEEP_OFFSET + 1, 100)
        game.write_u32(tile_address(game, position) + TILE_MONSTER_OFFSET, enemy)
        game.write_u8(partner["info"] + ACTION_DIRECTION_OFFSET, DIRECTION_IDS[chosen_side])
        put_in_bag(game, BLOWBACK_ORB)
        for key in ("X", "DOWN", "A", "A", "A"):
            game.press(key, hold=4, settle=40)
        game.wait_for_move()
        return DIRECTION_IDS[chosen_side], direction(game, partner)

    chosen, after = direction_after_orb(with_fix=True)
    check("an ally uses an orb the way it faces", after == chosen)
    chosen, after = direction_after_orb(with_fix=False)
    check("the original code turns it to a foe", after != chosen)


def check_stairs(game: Game) -> None:
    def step_onto_stairs(member: dict) -> None:
        key = open_steps(game, member)[0]
        x, y = current(game, member)["position"]
        address = tile_address(game, (x + DIRECTIONS[key][0], y + DIRECTIONS[key][1]))
        game.write_u16(address, game.read_u16(address) | TERRAIN_STAIRS)
        remove_enemies(game)
        game.press(key, hold=4, settle=60)

    def floor_number() -> int:
        return game.read_u8(game.read_u32(DUNGEON_POINTER) + FLOOR_OFFSET)

    def reach_next_floor() -> bool:
        for _ in range(60):
            if game.team() and floor_number() == 2:
                game.run(120)
                game.wait_for_move()
                return True
            game.run(16)
        return False

    leader, partner = start(game)
    step_onto_stairs(leader)
    check("the stairs prompt opens when the first member reaches the stairs", not game.awaiting_move())
    game.press("A", hold=4, settle=40)
    check("it leads to the next floor", reach_next_floor())
    check("the first member starts the next floor", leads(game, leader))

    leader, partner = start(game)
    pass_turn(game)
    step_onto_stairs(partner)
    game.wait_for_move()
    take_step(game, open_steps(game, leader)[0])
    for key in ("X", "UP", "A", "A"):
        game.press(key, hold=4, settle=40)
    check("an ally on the stairs can use them from the menu", reach_next_floor())


def check_dash(game: Game) -> None:
    def dash(key: str, frames: int) -> None:
        mask = keymask(Keys.KEY_B) | keymask(getattr(Keys, f"KEY_{key}"))
        remove_enemies(game)
        game.emulator.input.keypad_add_key(mask)
        game.run(frames)
        game.emulator.input.keypad_rm_key(mask)
        game.run(60)

    leader, partner = start(game)
    key = open_steps(game, leader)[0]
    opened_menu = []
    for frames in range(2, 14):
        start(game)
        dash(key, frames)
        if not (game.awaiting_move() and leads(game, partner)):
            opened_menu.append(frames)
    check(f"a quick dash does not open the menu on the ally's turn {opened_menu or ''}", not opened_menu)

    start(game)
    shared = [key for key in open_steps(game, leader) if key in open_steps(game, partner)]
    take_step(game, shared[0])
    take_step(game, shared[0])
    take_step(game, BACK[shared[0]])
    take_step(game, BACK[shared[0]])
    places = [member["position"] for member in game.team()]
    dash(shared[0], 40)
    game.wait_for_move()
    moved = [member["position"] != place for member, place in zip(game.team(), places)]
    check("a dash stops when the ally faces another way", moved == [True, False] and leads(game, partner))


def check_tap(game: Game) -> None:
    leader, partner = start(game)
    pass_turn(game)
    before = current(game, partner)["position"]
    remove_enemies(game)
    # The member may stand beside a wall, so the tap goes two tiles along an open side.
    delta_x, delta_y = next(
        (delta_x, delta_y) for delta_x, delta_y in (DIRECTIONS[key] for key in open_steps(game, partner))
        if game.tile_terrain(before[0] + 2 * delta_x, before[1] + 2 * delta_y) & 3 == TERRAIN_FLOOR
    )
    game.tap(DUNGEON_CENTER_X + 2 * TILE_PIXELS * delta_x, DUNGEON_CENTER_Y + 2 * TILE_PIXELS * delta_y, settle=60)
    game.wait_for_move()
    after = current(game, partner)["position"]
    check("tapping the floor moves the member under control", after == (before[0] + delta_x, before[1] + delta_y))
    check("one step at a time, the first member comes next", leads(game, leader))
    position = current(game, leader)["position"]
    game.run(60)
    check("the first member does not follow the ally's tap", current(game, leader)["position"] == position)


def check_menus(game: Game) -> None:
    leader, partner = start(game)
    pass_turn(game)
    check("the partner has the turn", leads(game, partner))
    called: set[str] = set()
    symbols = patch_symbols()
    for name in ("AskToQuickSaveOnFirstTurn", "AskToQuickSave"):
        game.emulator.memory.register_exec(symbols[name], lambda _address, _size, name=name: called.add(name))
    for key in ("X", "UP", "UP", "A", "DOWN", "A", "A"):
        game.press(key, hold=4, settle=40)
    game.screenshot(PROJECT / "build" / "shots" / "quicksave_refused.png")
    check("quicksaving is refused on the ally's turn", called == {"AskToQuickSaveOnFirstTurn"})
    # B closes each menu, but opens the main menu again once they are all closed.
    game.wait_for_move(limit=10)
    check("the quicksave menu returns to the ally's turn", leads(game, partner))


def check_dungeon(game: Game) -> None:
    game.emulator.savestate.load_file(str(STATE))
    game.run(2)
    game.write_settings(MANUAL_SETTINGS)
    game.clear_dungeon()
    check("the first dungeon can be finished in Manual", not game.team())


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))
    checks: tuple[Callable[[Game], None], ...] = (
        check_turns,
        check_facing,
        check_shortcuts,
        check_set_item,
        check_traps,
        check_start_of_turn,
        check_speed_and_belly,
        check_swap,
        check_items,
        check_orb,
        check_stairs,
        check_dash,
        check_tap,
        check_menus,
        check_dungeon,
    )
    for run_check in checks:
        run_check(game)
    finish()


if __name__ == "__main__":
    main()
