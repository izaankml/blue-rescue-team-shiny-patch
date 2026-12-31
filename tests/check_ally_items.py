"""Checks feeding an ally from the toolbox and putting down an item that a team member holds."""

from check_team_control import (
    APPLE,
    HELD_ITEM_OFFSET,
    INVENTORY_POINTER,
    ITEM_EXISTS,
    ORAN_BERRY,
    SLEEP_OFFSET,
    TILE_OBJECT_OFFSET,
    current,
    hp,
    leads,
    open_steps,
    pass_turn,
    put_in_bag,
    start,
    take_step,
)
from checks import check, finish
from dungeon import tile_address
from game import DUNGEON_POINTER, HP_OFFSET, PATCHED_ROM, PROJECT, TERRAIN_STAIRS, Game

STATE = PROJECT / "build" / "check_ally_items.dst"
SHOTS = PROJECT / "build" / "shots"

ITEM_STICKY = 8
GINSENG, BLAST_SEED, SKY_GUMMI = 73, 76, 95
LOW_HP = 5
TEAM_OFFSET = 0x11314
MUZZLED_OFFSET, CAN_BE_CHOSEN_OFFSET = 0xCB, 0x129
ENTITY_INFO_OFFSET = 0x70

SHOW_MEMBER_MENU = 0x02172F0C
CHOICE_COUNT, CHOICES = 0x021C2924, 0x021C2928
ACTION_PLACE, ACTION_USE = 8, 56

OPEN_BAG = ("X", "DOWN", "A")
OPEN_PARTNER_ITEM = (*OPEN_BAG, "RIGHT")


def press_all(game: Game, *keys: str) -> None:
    for key in keys:
        game.press(key, hold=4, settle=40)


def bag_item(game: Game) -> int:
    return game.read_u8(game.read_u32(INVENTORY_POINTER) + 2)


def held_item(game: Game, member: dict) -> int:
    return game.read_u8(member["info"] + HELD_ITEM_OFFSET + 2)


def give(game: Game, member: dict, item: int, flags: int = ITEM_EXISTS) -> None:
    for offset, value in enumerate((flags, 0, item)):
        game.write_u8(member["info"] + HELD_ITEM_OFFSET + offset, value)


def hurt(game: Game, member: dict) -> None:
    game.write_u16(member["info"] + HP_OFFSET, LOW_HP)


def item_on_floor(game: Game, position: tuple[int, int]) -> int:
    entity = game.read_u32(tile_address(game, position) + TILE_OBJECT_OFFSET)
    return game.read_u8(game.read_u32(entity + ENTITY_INFO_OFFSET) + 2) if entity else 0


def choices(game: Game) -> dict[int, bool]:
    """The actions in the open item menu, and whether each can be chosen."""
    entries = [CHOICES + index * 4 for index in range(game.read_u32(CHOICE_COUNT))]
    return {game.read_u16(entry): bool(game.read_u8(entry + 3)) for entry in entries}


def check_feeding(game: Game) -> None:
    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, partner, APPLE)
    hurt(game, leader)
    hurt(game, partner)
    press_all(game, *OPEN_BAG, "A", "A")
    game.screenshot(SHOTS / "check_ally_items_who.png")
    press_all(game, "DOWN", "A")
    game.screenshot(SHOTS / "check_ally_items_eaten.png")
    game.wait_for_move()
    check(f"an ally can eat an item from the toolbox ({hp(game, partner)} HP)", hp(game, partner) > LOW_HP + 20)
    check("the leader does not eat it", hp(game, leader) < LOW_HP + 5)
    check("the ally keeps the item it holds", held_item(game, partner) == APPLE)
    check("the item is used up", bag_item(game) == 0)

    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    hurt(game, leader)
    hurt(game, partner)
    press_all(game, *OPEN_BAG, "A", "A", "B")
    check("B at the question uses nothing", bag_item(game) == ORAN_BERRY and hp(game, leader) == LOW_HP)
    press_all(game, "A", "A", "A")
    game.wait_for_move()
    check(f"the question starts at the leader ({hp(game, leader)} HP)", hp(game, leader) > LOW_HP + 20 and hp(game, partner) < LOW_HP + 5)
    check("which uses the item up too", bag_item(game) == 0)


def check_who_can_eat(game: Game) -> None:
    for description, item, offset, value, can_eat in (
        ("an ally can eat a Gummi", SKY_GUMMI, None, 0, True),
        ("a sleeping ally cannot be chosen", ORAN_BERRY, SLEEP_OFFSET, 1, False),
        ("a muzzled ally cannot be chosen", ORAN_BERRY, MUZZLED_OFFSET, 1, False),
        ("an ally cannot be chosen for Ginseng", GINSENG, None, 0, False),
    ):
        leader, partner = start(game, manual=False, state=STATE)
        put_in_bag(game, item)
        if offset is not None:
            game.write_u8(partner["info"] + offset, value)
            game.write_u8(partner["info"] + offset + 1, 100)
        press_all(game, *OPEN_BAG, "A", "A")
        found = [bool(game.read_u8(member["info"] + CAN_BE_CHOSEN_OFFSET)) for member in (leader, partner)]
        check(f"{description} ({found})", found == [True, can_eat])
        press_all(game, "DOWN", "A")
        if can_eat:
            game.wait_for_move()
        check("and the item is " + ("used up" if can_eat else "still there"), bag_item(game) == (0 if can_eat else item))


def check_alone(game: Game) -> None:
    leader, _ = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    hurt(game, leader)
    asked = []
    game.emulator.memory.register_exec(SHOW_MEMBER_MENU, lambda _address, _size: asked.append(True))
    ally_slot = game.read_u32(DUNGEON_POINTER) + TEAM_OFFSET + 4
    ally = game.read_u32(ally_slot)
    press_all(game, *OPEN_BAG, "A")
    game.write_u32(ally_slot, 0)
    game.press("A", hold=4, settle=4)
    game.write_u32(ally_slot, ally)
    game.wait_for_move()
    game.emulator.memory.register_exec(SHOW_MEMBER_MENU, None)
    check("a leader without allies is not asked", not asked and hp(game, leader) > LOW_HP + 20)


def check_blast_seed(game: Game) -> None:
    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, BLAST_SEED)
    press_all(game, *OPEN_BAG, "A", "A", "DOWN", "A")
    game.wait_for_move()
    check("an ally can eat a Blast Seed", bag_item(game) == 0 and len(game.team()) == 2)


def check_feeding_in_manual(game: Game) -> None:
    leader, partner = start(game, state=STATE)
    pass_turn(game)
    put_in_bag(game, ORAN_BERRY)
    hurt(game, leader)
    hurt(game, partner)
    press_all(game, *OPEN_BAG, "A", "A", "A")
    game.wait_for_move()
    check("in Manual the question starts at the ally whose turn it is", hp(game, partner) > LOW_HP + 20 and hp(game, leader) < LOW_HP + 5)

    leader, partner = start(game, state=STATE)
    pass_turn(game)
    put_in_bag(game, ORAN_BERRY)
    hurt(game, leader)
    press_all(game, *OPEN_BAG, "A", "A", "UP", "A")
    game.wait_for_move()
    check("an ally can feed the first member", hp(game, leader) > LOW_HP + 20 and bag_item(game) == 0)
    check("whose turn comes next", leads(game, leader))


def check_putting_down(game: Game) -> None:
    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, partner, APPLE)
    place = partner["position"]
    press_all(game, *OPEN_PARTNER_ITEM, "A")
    game.screenshot(SHOTS / "check_ally_items_place.png")
    press_all(game, "DOWN", "A")
    game.wait_for_move()
    check("an ally's item can be put down", held_item(game, partner) == 0)
    check("it lands where the ally stands", item_on_floor(game, place) == APPLE and item_on_floor(game, leader["position"]) == 0)
    check("the ally stays there for that turn", current(game, partner)["position"] == place)
    check("the toolbox keeps its items", bag_item(game) == ORAN_BERRY)

    leader, partner = start(game, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, partner, APPLE)
    press_all(game, *OPEN_PARTNER_ITEM, "A", "DOWN", "A")
    game.wait_for_move()
    check("in Manual the ally loses one turn for it", held_item(game, partner) == 0 and leads(game, leader))
    take_step(game, open_steps(game, leader)[0])
    check("and only one", leads(game, partner))

    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, leader, APPLE)
    press_all(game, *OPEN_PARTNER_ITEM, "A")
    check(f"the leader's own item can be put down too ({choices(game)})", choices(game).get(ACTION_PLACE) is True)
    press_all(game, "DOWN", "A")
    game.wait_for_move()
    check("and lands under the leader", held_item(game, leader) == 0 and item_on_floor(game, leader["position"]) == APPLE)


def check_not_putting_down(game: Game) -> None:
    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, partner, APPLE, ITEM_EXISTS | ITEM_STICKY)
    press_all(game, *OPEN_PARTNER_ITEM, "A", "DOWN", "A")
    game.wait_for_move()
    check("a sticky item stays held", held_item(game, partner) == APPLE and item_on_floor(game, partner["position"]) == 0)

    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, partner, APPLE)
    tile = tile_address(game, partner["position"])
    game.write_u16(tile, game.read_u16(tile) | TERRAIN_STAIRS)
    press_all(game, *OPEN_PARTNER_ITEM, "A", "DOWN", "A")
    game.wait_for_move()
    check("an item is not put down on the stairs", held_item(game, partner) == APPLE and item_on_floor(game, partner["position"]) == 0)

    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, partner, APPLE)
    press_all(game, *OPEN_PARTNER_ITEM, "A", "DOWN", "A")
    game.wait_for_move()
    give(game, partner, GINSENG)
    game.write_u8(partner["info"] + SLEEP_OFFSET, 0)
    press_all(game, *OPEN_PARTNER_ITEM, "A")
    found = choices(game)
    check(f"on top of another item there is no Place ({found})", bool(found) and ACTION_PLACE not in found)
    check("Ginseng cannot be used by an ally that holds it", found.get(ACTION_USE) is False)

    leader, partner = start(game, manual=False, state=STATE)
    put_in_bag(game, ORAN_BERRY)
    give(game, partner, APPLE)
    game.write_u8(partner["info"] + SLEEP_OFFSET, 1)
    game.write_u8(partner["info"] + SLEEP_OFFSET + 1, 100)
    press_all(game, *OPEN_PARTNER_ITEM, "A")
    found = choices(game)
    check(f"a sleeping ally cannot put its item down ({found})", found.get(ACTION_PLACE) is False)
    check("an Apple can still be used by an ally that holds it", found.get(ACTION_USE) is True)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))
    for run_check in (
        check_feeding,
        check_who_can_eat,
        check_alone,
        check_blast_seed,
        check_feeding_in_manual,
        check_putting_down,
        check_not_putting_down,
    ):
        run_check(game)
    finish()


if __name__ == "__main__":
    main()
