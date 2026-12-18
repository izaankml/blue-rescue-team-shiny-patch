"""Checks auto-pilot: how it explores, fights, and takes the stairs, and everything that turns it off."""

from collections.abc import Callable

from check_item_colors import TILE_OBJECT_OFFSET, place_item
from checks import check, finish
from dungeon import TILE_MONSTER_OFFSET, remove_enemies, tile_address, wild_pokemon
from game import (
    DEFAULT_SETTINGS,
    DUNGEON_POINTER,
    MANUAL_CONTROL_OFFSET,
    PATCHED_ROM,
    PROJECT,
    TERRAIN_STAIRS,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_auto_pilot.dst"
SHOTS = PROJECT / "build" / "shots"
SYMBOLS = patch_symbols()
MANUAL_SETTINGS = (*DEFAULT_SETTINGS[:MANUAL_CONTROL_OFFSET], 1, *DEFAULT_SETTINGS[MANUAL_CONTROL_OFFSET + 1:])

DUNGEON_ID_OFFSET = 0x63C
FLOOR_OFFSET = 0x63D
SET_ACTION = 0x0214A7CC

MT_THUNDER_PEAK, METEOR_CAVE = 6, 21

INFO_OFFSET = 0x70
SHOPKEEPER_OFFSET = 8
BEHAVIOR_OFFSET = 0x98
HP_OFFSET = 0xE
SLEEP_OFFSET = 0x99
BURN_STATUS_OFFSET = 0x9B
BELLY_OFFSET = 0x10E
ACTION_DIRECTION_OFFSET = 0x44
WALKABLE_OFFSET = 6
ROOM_OFFSET = 5

SHOPKEEPER, RESCUE_TARGET = 1, 1
ASLEEP, PARALYZED = 1, 4
ACTION_TAKE_STAIRS, ACTION_ATTACK = 38, 50
ORAN_BERRY = 55

STEPS = ((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1))


def is_on(game: Game) -> bool:
    return bool(game.read_u8(SYMBOLS["sIsOn"]))


def turn_on(game: Game) -> None:
    game.press("R", "A", hold=3, settle=0)


def start(game: Game, manual: bool = False) -> dict:
    """Returns to the first floor without enemies. Gives the leader."""
    game.emulator.savestate.load_file(str(STATE))
    game.run(2)
    remove_enemies(game)
    game.write_settings(MANUAL_SETTINGS if manual else DEFAULT_SETTINGS)
    return leader_of(game)


def leader_of(game: Game) -> dict:
    return next(member for member in game.team() if member["leads"])


def partner_of(game: Game) -> dict:
    return next(member for member in game.team() if not member["leads"])


def floor_of(game: Game) -> int:
    return game.read_u8(game.read_u32(DUNGEON_POINTER) + FLOOR_OFFSET)


def run_until(game: Game, condition: Callable[[], bool], limit: int = 600) -> bool:
    for _ in range(limit):
        if condition():
            return True
        game.run(1)
    return False


def step_to(position: tuple[int, int], direction: int) -> tuple[int, int]:
    return (position[0] + STEPS[direction][0], position[1] + STEPS[direction][1])


def direction_to(position: tuple[int, int], other: tuple[int, int]) -> int:
    return STEPS.index((other[0] - position[0], other[1] - position[1]))


def walkable_directions(game: Game, position: tuple[int, int]) -> list[int]:
    flags = game.read_u8(tile_address(game, position) + WALKABLE_OFFSET)
    return [direction for direction in range(8) if flags & 1 << direction]


def put_enemy_beside(game: Game, leader: dict) -> tuple[int, int]:
    """Moves a wild Pokémon next to the leader. Gives its entity and its direction."""
    game.emulator.savestate.load_file(str(STATE))
    game.run(2)
    enemy = wild_pokemon(game)[0]
    remove_enemies(game, keep=enemy)
    old_position = (game.read_u16(enemy + 4), game.read_u16(enemy + 6))
    game.write_u32(tile_address(game, old_position) + TILE_MONSTER_OFFSET, 0)
    direction = next(
        direction
        for direction in walkable_directions(game, leader["position"])
        if not game.tile_monster(*step_to(leader["position"], direction))
    )
    position = step_to(leader["position"], direction)
    game.write_u16(enemy + 4, position[0])
    game.write_u16(enemy + 6, position[1])
    game.write_u32(enemy + 0xC, (position[0] * 24 + 12) * 256)
    game.write_u32(enemy + 0x10, (position[1] * 24 + 16) * 256)
    game.write_u32(tile_address(game, position) + TILE_MONSTER_OFFSET, enemy)
    return enemy, direction


def record_actions(game: Game, wanted: int) -> list[int]:
    """Notes the frame of each action of one kind that auto-pilot chooses for the leader."""
    frames: list[int] = []
    registers = game.emulator.memory.register_arm9
    action = leader_of(game)["info"] + 0x42

    def note(_address: int, _size: int) -> None:
        if registers.r0 == action and registers.r1 == wanted and is_on(game):
            frames.append(game.frame)

    game.emulator.memory.register_exec(SET_ACTION, note)
    return frames


def dialogue_is_open(game: Game) -> bool:
    return bool(game.read_u8(SYMBOLS["sDialogueFrames"]))


def check_floor(game: Game) -> None:
    leader = start(game)
    old_position = leader["position"]
    turn_on(game)
    check("R+A turns auto-pilot on", is_on(game))
    game.run(3)
    game.screenshot(SHOTS / "check_auto_pilot_on.png")
    check("the leader walks by itself", run_until(game, lambda: leader_of(game)["position"] != old_position))
    rooms = set()
    for _ in range(3000):
        remove_enemies(game)
        if not game.team() or floor_of(game) != 1:
            break
        rooms.add(game.read_u8(tile_address(game, leader_of(game)["position"]) + ROOM_OFFSET))
        game.run(1)
    check("it takes the stairs to the next floor without asking", run_until(game, lambda: bool(game.team()) and floor_of(game) == 2, 900))
    check("it is still on there", is_on(game))


def check_whole_dungeon(game: Game) -> None:
    """Plays the first dungeon to its end. Only dialogue gets any button."""
    start(game)
    turn_on(game)
    frames_without_team = 0
    floors = set()
    for _ in range(4000):
        game.run(4)
        team = game.team()
        if not team:
            frames_without_team += 4
            if frames_without_team > 900:
                break
            continue
        frames_without_team = 0
        floors.add(floor_of(game))
        for member in team:
            game.write_u16(member["info"] + HP_OFFSET, 30)
        if dialogue_is_open(game):
            game.press("A", hold=4, settle=10)
        elif not is_on(game):
            break
    check(f"auto-pilot clears the whole dungeon ({sorted(floors)})", floors == {1, 2, 3} and not game.team())
    check("it is off once the team has left the dungeon", not is_on(game))


def check_stops(game: Game) -> None:
    def stop_with(label: str, press: Callable[[], None]) -> None:
        start(game)
        turn_on(game)
        game.run(6)
        press()
        stopped = run_until(game, lambda: not is_on(game), 120)
        game.run(60)
        position = leader_of(game)["position"]
        game.run(60)
        check(f"{label} turns it off, and nothing else happens", stopped and game.awaiting_move() and leader_of(game)["position"] == position)

    stop_with("B", lambda: game.press("B", hold=3, settle=0))
    game.screenshot(SHOTS / "check_auto_pilot_off.png")
    stop_with("a longer press of B", lambda: game.press("B", hold=9, settle=0))
    stop_with("A", lambda: game.press("A", hold=8, settle=0))
    stop_with("the D-pad", lambda: game.press("LEFT", hold=2, settle=0))
    stop_with("L", lambda: game.press("L", hold=8, settle=0))
    stop_with("X", lambda: game.press("X", hold=8, settle=0))
    stop_with("a touch", lambda: game.tap(40, 100, hold=10, settle=0))
    stop_with("START", lambda: game.press("START", hold=8, settle=0))
    check("START does not switch team control at the same time", game.settings()[MANUAL_CONTROL_OFFSET] == 0)
    start(game)
    turn_on(game)
    game.run(6)
    game.press("B", hold=4, settle=30)
    position = leader_of(game)["position"]
    closed_before = game.awaiting_move()
    game.press("B", hold=4, settle=60)
    opened = closed_before and not game.awaiting_move()
    check("B opens the menu as usual afterwards", opened and leader_of(game)["position"] == position)


def check_fights(game: Game) -> None:
    leader = start(game)
    enemy, direction = put_enemy_beside(game, leader)
    info = game.read_u32(enemy + INFO_OFFSET)
    old_hp = game.read_u16(info + HP_OFFSET)
    attacks = record_actions(game, ACTION_ATTACK)
    turn_on(game)
    attacked = run_until(game, lambda: bool(attacks), 60)
    check("it attacks an enemy beside the leader", attacked and leader_of(game)["position"] == leader["position"])
    check("it faces the enemy", game.read_u8(leader["info"] + ACTION_DIRECTION_OFFSET) == direction)
    check("the attack is carried out", run_until(game, lambda: game.read_u16(info + HP_OFFSET) < old_hp or len(attacks) > 1, 900))

    for label, offset, value in (
        ("a shopkeeper", SHOPKEEPER_OFFSET, SHOPKEEPER),
        ("a Pokémon that waits for a rescue", BEHAVIOR_OFFSET, RESCUE_TARGET),
    ):
        enemy, _ = put_enemy_beside(game, leader)
        game.write_u8(game.read_u32(enemy + INFO_OFFSET) + offset, value)
        attacks = record_actions(game, ACTION_ATTACK)
        turn_on(game)
        moved = run_until(game, lambda: leader_of(game)["position"] != leader["position"], 120)
        check(f"it leaves {label} alone and walks on", moved and not attacks)


def check_statuses(game: Game) -> None:
    leader = start(game)
    game.write_u8(leader["info"] + BURN_STATUS_OFFSET, PARALYZED)
    game.write_u8(leader["info"] + BURN_STATUS_OFFSET + 1, 3)
    turn_on(game)
    game.run(1)
    check("a paralyzed leader waits", leader_of(game)["position"] == leader["position"] and is_on(game))
    check("and walks on once the paralysis is over", run_until(game, lambda: leader_of(game)["position"] != leader["position"], 600))

    leader = start(game)
    game.write_u16(leader["info"] + BELLY_OFFSET, 1)
    game.write_u16(leader["info"] + BELLY_OFFSET + 2, 0)
    turn_on(game)
    check("a hungry leader turns it off", run_until(game, lambda: not is_on(game), 60))
    game.run(20)
    game.screenshot(SHOTS / "check_auto_pilot_hungry.png")
    check("before taking a step", leader_of(game)["position"] == leader["position"])


def check_items(game: Game) -> None:
    leader = start(game)
    spots = []
    for direction in walkable_directions(game, leader["position"]):
        position = step_to(leader["position"], direction)
        if not game.tile_monster(*position) and not game.tile_terrain(*position) & TERRAIN_STAIRS and place_item(game, position, ORAN_BERRY):
            spots.append(position)
    turn_on(game)
    walked_on = run_until(game, lambda: leader_of(game)["position"] in spots, 120)
    # The other members still pick up the items they step on, so only the leader's tile counts.
    position = leader_of(game)["position"]
    run_until(game, lambda: leader_of(game)["position"] != position, 120)
    still_there = bool(game.read_u32(tile_address(game, position) + TILE_OBJECT_OFFSET))
    check(f"the leader leaves the item it steps on ({len(spots)} around it)", walked_on and still_there)


def check_blocked(game: Game) -> None:
    leader = start(game)
    game.write_u8(tile_address(game, leader["position"]) + WALKABLE_OFFSET, 0)
    turn_on(game)
    check("it turns off when there is no way to go on", run_until(game, lambda: not is_on(game), 60))
    game.run(20)
    game.screenshot(SHOTS / "check_auto_pilot_blocked.png")

    # The only way leads through a partner that sleeps, which cannot swap places.
    leader = start(game)
    partner = partner_of(game)
    direction = direction_to(leader["position"], partner["position"])
    game.write_u8(tile_address(game, leader["position"]) + WALKABLE_OFFSET, 1 << direction)
    turn_on(game)
    swapped = run_until(game, lambda: leader_of(game)["position"] == partner["position"], 120)
    check("it swaps places with a partner in the way", swapped)

    leader = start(game)
    partner = partner_of(game)
    game.write_u8(tile_address(game, leader["position"]) + WALKABLE_OFFSET, 1 << direction)
    game.write_u8(partner["info"] + SLEEP_OFFSET, ASLEEP)
    game.write_u8(partner["info"] + SLEEP_OFFSET + 1, 20)
    turn_on(game)
    stopped = run_until(game, lambda: not is_on(game), 120)
    check("it turns off when a sleeping partner is in the only way", stopped and leader_of(game)["position"] == leader["position"])


def check_closed_stairs(game: Game) -> None:
    start(game)
    game.write_u8(game.read_u32(DUNGEON_POINTER) + DUNGEON_ID_OFFSET, METEOR_CAVE)
    attempts = record_actions(game, ACTION_TAKE_STAIRS)
    turn_on(game)
    for _ in range(3000):
        remove_enemies(game)
        if not is_on(game):
            break
        game.run(1)
    game.run(60)
    game.screenshot(SHOTS / "check_auto_pilot_closed_stairs.png")
    on_stairs = bool(game.tile_terrain(*leader_of(game)["position"]) & TERRAIN_STAIRS)
    check("it turns off at stairs that are closed", not is_on(game) and on_stairs and floor_of(game) == 1)
    check(f"after trying them once ({len(attempts)})", len(attempts) == 1)


def check_boss_scene(game: Game) -> None:
    start(game)
    dungeon = game.read_u32(DUNGEON_POINTER)
    game.write_u8(dungeon + DUNGEON_ID_OFFSET, MT_THUNDER_PEAK)
    game.write_u8(dungeon + FLOOR_OFFSET, 2)
    turn_on(game)
    answered = 0
    stayed_on = True
    for _ in range(3000):
        if game.team() and floor_of(game) == 2:
            remove_enemies(game)
        if dialogue_is_open(game):
            stayed_on = stayed_on and is_on(game)
            answered += 1
            game.press("A", hold=4, settle=10)
        elif not is_on(game):
            break
        else:
            game.run(2)
    game.run(60)
    game.screenshot(SHOTS / "check_auto_pilot_boss.png")
    check(f"answering a scene's dialogue does not stop it ({answered} presses)", answered > 5 and stayed_on)
    check("it turns off before the fight with a boss", not is_on(game) and floor_of(game) == 3 and game.awaiting_move())


def check_manual(game: Game) -> None:
    leader = start(game, manual=True)
    partner = partner_of(game)
    turn_on(game)
    moved = run_until(game, lambda: partner_of(game)["position"] != partner["position"], 120)
    check("in Manual, the partner follows by itself while it is on", moved and is_on(game))
    for _ in range(60):
        remove_enemies(game)
        game.run(1)
    check("and the same Pokémon keeps leading", leader_of(game)["entity"] == leader["entity"] and is_on(game))
    game.press("B", hold=3, settle=60)
    game.press("A", "B", hold=2, settle=60)
    check("afterwards the player controls the partner again", leader_of(game)["entity"] == partner["entity"])
    turn_on(game)
    check("R+A does not turn it on during the partner's turn", not is_on(game))


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))
    for check_part in (
        check_floor,
        check_stops,
        check_fights,
        check_statuses,
        check_items,
        check_blocked,
        check_closed_stairs,
        check_boss_scene,
        check_manual,
        check_whole_dungeon,
    ):
        check_part(game)
    finish()


if __name__ == "__main__":
    main()
