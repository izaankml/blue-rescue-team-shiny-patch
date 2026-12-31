"""Checks Store All, taking several of an item, selling marked items, and the shops' gray choices."""

from check_town_menus import TEAM_BASE_MAP, finish_base
from checks import check, finish
from game import PATCHED_ROM, PROJECT, Game
from town import continue_on_map, in_place_of_others

STATE = PROJECT / "build" / "check_shops.dst"
SHOTS = PROJECT / "build" / "shots"

TOOLBOX_POINTER = 0x020EAF98
TOOLBOX_SIZE, ITEM_SIZE = 20, 3
STORAGE_OFFSET, ITEM_KINDS, STORAGE_LIMIT = 0x3C, 240, 999
MONEY_OFFSET, SAVINGS_OFFSET = 0x234, 0x238
MOST_MONEY = 99999
STICK, SLEEP_SEED, PLAIN_SEED, IRON, ZINC, USED_TM, POKE = 1, 69, 70, 80, 81, 124, 105

# Start, update, and close, with the pointer to each menu's data
STORAGE = (0x020222F0, 0x020221E0, 0x0202219C)
ROCK_STORAGE = (0x02023658, 0x02023598, 0x02023564)
KECLEON = (0x020252B0, 0x020251A4, 0x02025160)
BANK = (0x020208D0, 0x02020840, 0x020207FC)
LINK_SHOP = (0x02030124, 0x0202FFBC, 0x0202FF78)
STORAGE_POINTER, ROCK_STORAGE_POINTER, KECLEON_POINTER, LIST_POINTER = 0x020EAD74, 0x020EAD78, 0x020EAD7C, 0x020EAD98
STORAGE_COUNT_OFFSET, ROCK_COUNT_OFFSET, INPUT_MAX_OFFSET = 0xA4, 0xBC, 0xC
SELL_PRICE_OFFSET = 0x10
AWAKE, ASLEEP = 0, 1

OPEN_MENU_DIALOGUE = 0x0201D700


def toolbox(game: Game) -> int:
    return game.read_u32(TOOLBOX_POINTER)


def fill_bag(game: Game, *items: tuple[int, int]) -> None:
    """Puts these items in the bag, each with its quantity, and nothing else."""
    for slot in range(TOOLBOX_SIZE):
        item_id, quantity = items[slot] if slot < len(items) else (0, 0)
        for offset, value in enumerate((bool(item_id), quantity, item_id)):
            game.write_u8(toolbox(game) + slot * ITEM_SIZE + offset, int(value))


def bag(game: Game) -> list[tuple[int, int]]:
    slots = [toolbox(game) + slot * ITEM_SIZE for slot in range(TOOLBOX_SIZE)]
    return [(game.read_u8(slot + 2), game.read_u8(slot + 1)) for slot in slots if game.read_u8(slot) & 1]


def fill_storage(game: Game, stored: dict[int, int]) -> None:
    for item_id in range(ITEM_KINDS):
        game.write_u16(toolbox(game) + STORAGE_OFFSET + item_id * 2, stored.get(item_id, 0))


def storage(game: Game) -> dict[int, int]:
    counts = {item_id: game.read_u16(toolbox(game) + STORAGE_OFFSET + item_id * 2) for item_id in range(ITEM_KINDS)}
    return {item_id: count for item_id, count in counts.items() if count}


def press_all(game: Game, keys: str) -> None:
    """Presses keys named in a text, with time for each menu to open."""
    for key in keys.split():
        game.press(key, hold=4, settle=90 if key in ("A", "B") else 20)


def watch_menus(game: Game) -> list[dict[str, bool]]:
    """Notes the choices of every dialogue with a menu, and which of them are gray."""
    menus: list[dict[str, bool]] = []
    registers = game.emulator.memory.register_arm9

    def on_open(_address: int, _size: int) -> None:
        if registers.r3 == 0:
            return  # Only a message
        gray = game.read_u32(registers.sp)
        choices = {}
        for index in range(8):
            text = game.read_u32(registers.r3 + index * 8)
            if text == 0:
                break
            name = bytearray()
            while byte := game.read_u8(text + len(name)):
                name.append(byte)
            choices[name.decode("latin-1").strip()] = bool(gray and game.read_u16(gray + index * 2))
        menus.append(choices)

    game.emulator.memory.register_exec(OPEN_MENU_DIALOGUE, on_open)
    return menus


def check_store_all(game: Game) -> None:
    fill_bag(game, (SLEEP_SEED, 0), (SLEEP_SEED, 0), (STICK, 12), (POKE, 0), (USED_TM, 0), (IRON, 0), (ZINC, 0))
    fill_storage(game, {SLEEP_SEED: STORAGE_LIMIT - 1, STICK: 200, ZINC: STORAGE_LIMIT})
    before = bag(game)
    with in_place_of_others(game, STORAGE, AWAKE):
        game.screenshot(SHOTS / "check_shops_storage.png")
        press_all(game, "DOWN A")
        game.screenshot(SHOTS / "check_shops_store_all.png")
        press_all(game, "DOWN A")
        check("No to Store All stores nothing", bag(game) == before)
        press_all(game, "DOWN A A")
        # One more Sleep Seed fits. Money, a used TM, and what is over the limit stay.
        check(f"Store All leaves only what cannot be stored ({bag(game)})", [item for item, _ in bag(game)] == [SLEEP_SEED, POKE, USED_TM, ZINC])
        expected = {SLEEP_SEED: STORAGE_LIMIT, STICK: 212, IRON: 1, ZINC: STORAGE_LIMIT}
        check(f"and the rest is in storage ({storage(game)})", storage(game) == expected)
        press_all(game, "A DOWN A")
        check("with nothing left to store, it says so and changes nothing", storage(game) == expected and len(bag(game)) == 4)
        press_all(game, "A")

    fill_bag(game, (SLEEP_SEED, 0))
    fill_storage(game, {})
    with in_place_of_others(game, STORAGE, ASLEEP):
        press_all(game, "DOWN A")
        game.screenshot(SHOTS / "check_shops_store_all_asleep.png")
        press_all(game, "A")
        check("it works while Kangaskhan sleeps", bag(game) == [] and storage(game) == {SLEEP_SEED: 1})
        press_all(game, "A")


def check_storage_gray(game: Game) -> None:
    menus = watch_menus(game)
    for description, items, stored, gray in (
        ("with nothing in the bag", [], {SLEEP_SEED: 1}, {"Store", "Store All"}),
        ("with nothing in storage", [(SLEEP_SEED, 0)], {}, {"Take"}),
        ("with a full bag", [(SLEEP_SEED, 0)] * TOOLBOX_SIZE, {IRON: 1}, {"Take"}),
        ("with items in both", [(SLEEP_SEED, 0)], {IRON: 1}, set()),
    ):
        fill_bag(game, *items)
        fill_storage(game, stored)
        menus.clear()
        with in_place_of_others(game, STORAGE, AWAKE):
            choices = menus[0]
        found = {name for name, is_gray in choices.items() if is_gray}
        check(f"storage {description} grays {sorted(gray)} ({sorted(found)})", found == gray and len(choices) == 5)


def check_take_several(game: Game) -> None:
    fill_bag(game, *[(PLAIN_SEED, 0)] * 15)
    fill_storage(game, {SLEEP_SEED: 30, STICK: 200, IRON: 1})
    with in_place_of_others(game, STORAGE, AWAKE):
        # Take, past the question, to the list, where Stick comes first and then Sleep Seed
        press_all(game, "DOWN DOWN A A DOWN A A")
        count = game.read_u32(STORAGE_POINTER) + STORAGE_COUNT_OFFSET
        found = (game.read_u32(count), game.read_u32(count + INPUT_MAX_OFFSET))
        check(f"taking an item starts at one and ends at the free slots ({found})", found == (1, 5))
        press_all(game, "UP UP A")
        game.screenshot(SHOTS / "check_shops_take.png")
        press_all(game, "A")
        check(f"three are taken, each into its own slot ({len(bag(game))})", bag(game)[15:] == [(SLEEP_SEED, 0)] * 3)
        check("and three leave the storage", storage(game)[SLEEP_SEED] == 27)

        press_all(game, "A A UP A A")
        found = (game.read_u32(count), game.read_u32(count + INPUT_MAX_OFFSET))
        check(f"thrown items still start at the most that one slot holds ({found})", found == (99, 99))
        press_all(game, "A A")
        check("and share that slot", bag(game)[18:] == [(STICK, 99)] and storage(game)[STICK] == 101)
        press_all(game, "A")

    fill_bag(game, *[(PLAIN_SEED, 0)] * 19)
    with in_place_of_others(game, STORAGE, AWAKE):
        press_all(game, "DOWN DOWN A A DOWN A A A")
        check("with one free slot, no number is asked for", len(bag(game)) == 20 and storage(game)[SLEEP_SEED] == 26)
        press_all(game, "A")


def check_take_several_at_rock(game: Game) -> None:
    fill_bag(game, *[(PLAIN_SEED, 0)] * 15)
    fill_storage(game, {SLEEP_SEED: 30})
    with in_place_of_others(game, ROCK_STORAGE):
        press_all(game, "DOWN A A A")
        count = game.read_u32(ROCK_STORAGE_POINTER) + ROCK_COUNT_OFFSET
        found = (game.read_u32(count), game.read_u32(count + INPUT_MAX_OFFSET))
        check(f"Kangaskhan's rock asks for a number as well ({found})", found == (1, 5))
        press_all(game, "UP A")
        check("and gives as many", bag(game)[15:] == [(SLEEP_SEED, 0)] * 2 and storage(game) == {SLEEP_SEED: 28})


def marked(game: Game) -> list[int]:
    list_data = game.read_u32(LIST_POINTER)
    return [slot for slot in range(TOOLBOX_SIZE) if game.read_u32(list_data + 4 + slot * 4)]


def check_sell_marked(game: Game) -> None:
    items = [(SLEEP_SEED, 0), (PLAIN_SEED, 0), (STICK, 12), (POKE, 0), (IRON, 0), (ZINC, 0)]
    fill_bag(game, *items)
    game.write_u32(toolbox(game) + MONEY_OFFSET, 500)
    with in_place_of_others(game, KECLEON, AWAKE):
        press_all(game, "DOWN A A R DOWN DOWN L DOWN R")
        game.screenshot(SHOTS / "check_shops_marked.png")
        check(f"L and R mark items to sell, but not money ({marked(game)})", marked(game) == [0, 2])
        press_all(game, "A")
        game.screenshot(SHOTS / "check_shops_sell_marked.png")
        price = game.read_u32(game.read_u32(KECLEON_POINTER) + SELL_PRICE_OFFSET)
        check(f"one question names the price of all ({price})", price == 35 + 12)
        press_all(game, "DOWN A")
        check("No goes back to the list with the marks", marked(game) == [0, 2] and len(bag(game)) == len(items))
        press_all(game, "A A")
        check(f"Yes sells only the marked items ({bag(game)})", bag(game) == [items[1], *items[3:]])
        money = game.read_u32(toolbox(game) + MONEY_OFFSET)
        check(f"for that price ({money})", money == 500 + price)
        press_all(game, "A A")
        check("and nothing is marked in the list after it", marked(game) == [])
        press_all(game, "A A A")
        check("without marks, one item is sold as before", len(bag(game)) == 3)
        press_all(game, "A A")


def check_sell_limit(game: Game) -> None:
    # Iron and Zinc sell for 5 each, Stick for its number.
    fill_bag(game, (IRON, 0), (ZINC, 0), (STICK, 12))
    game.write_u32(toolbox(game) + MONEY_OFFSET, MOST_MONEY - 17)
    with in_place_of_others(game, KECLEON, AWAKE):
        press_all(game, "DOWN A A R DOWN R DOWN R")
        game.screenshot(SHOTS / "check_shops_limit.png")
        check(f"items can be marked up to the most money a team can carry ({marked(game)})", marked(game) == [0, 1])
        press_all(game, "UP R DOWN R")
        check(f"and taking one mark away makes room for another ({marked(game)})", marked(game) == [0, 2])
        press_all(game, "A A")
        check("which fills the team's money exactly", game.read_u32(toolbox(game) + MONEY_OFFSET) == MOST_MONEY)
        press_all(game, "A")


def check_shop_gray(game: Game) -> None:
    menus = watch_menus(game)

    def gray_choices(functions: tuple[int, int, int], items: list[tuple[int, int]], money: int, savings: int = 0) -> set[str]:
        fill_bag(game, *items)
        game.write_u32(toolbox(game) + MONEY_OFFSET, money)
        game.write_u32(toolbox(game) + SAVINGS_OFFSET, savings)
        menus.clear()
        with in_place_of_others(game, functions, AWAKE):
            for _ in range(3):
                if menus:
                    break
                game.press("A", hold=4, settle=60)
            choices = menus[0]
        return {name for name, is_gray in choices.items() if is_gray}

    seed = (SLEEP_SEED, 0)
    for description, found, gray in (
        ("Kecleon, with an empty bag,", gray_choices(KECLEON, [], 500), {"Sell", "Sell All"}),
        ("Kecleon, with nothing but money to sell,", gray_choices(KECLEON, [(POKE, 0)], 500), {"Sell", "Sell All"}),
        ("Kecleon, with a full bag,", gray_choices(KECLEON, [seed] * TOOLBOX_SIZE, 500), {"Buy"}),
        ("Kecleon, with no room for the price of all,", gray_choices(KECLEON, [seed], MOST_MONEY - 1), {"Sell All"}),
        ("Kecleon, with something to sell,", gray_choices(KECLEON, [seed], 500), set()),
        ("Felicity's bank, with no money at all,", gray_choices(BANK, [], 0), {"Store", "Take"}),
        ("Felicity's bank, with savings only,", gray_choices(BANK, [], 0, 300), {"Store"}),
        ("Felicity's bank, with both,", gray_choices(BANK, [], 200, 300), set()),
        ("Gulpin, with less money than a link costs,", gray_choices(LINK_SHOP, [], 149), {"Proceed"}),
        ("Gulpin, with enough,", gray_choices(LINK_SHOP, [], 150), set()),
    ):
        check(f"{description} grays {sorted(gray)} ({sorted(found)})", found == gray)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.clear_dungeon()
    game.walk_to_team_base()
    check("the game saves at the bed", game.save_at_bed())
    continue_on_map(game, TEAM_BASE_MAP, lambda: finish_base(game))
    game.emulator.savestate.save_file(str(STATE))

    for check_part in (
        check_store_all,
        check_storage_gray,
        check_take_several,
        check_take_several_at_rock,
        check_sell_marked,
        check_sell_limit,
        check_shop_gray,
    ):
        game.emulator.savestate.load_file(str(STATE))
        game.run(10)
        check_part(game)
        game.emulator.memory.register_exec(OPEN_MENU_DIALOGUE, None)
    finish()


if __name__ == "__main__":
    main()
