"""Checks eating a Gummi from the item list of the town's main menu."""

from check_shops import LIST_POINTER, TOOLBOX_SIZE, bag, fill_bag, press_all
from check_town_menus import TEAM_BASE_MAP, finish_base
from checks import check, finish
from game import PATCHED_ROM, POKEMON_SIZE, PROJECT, ROSTER_POINTER, ROSTER_SIZE, Game
from town import continue_on_map, in_place_of_others

STATE = PROJECT / "build" / "check_gummies.dst"
SHOTS = PROJECT / "build" / "shots"

SLEEP_SEED, SKY_GUMMI, GOLD_GUMMI = 69, 95, 96

ITEM_LIST = (0x020331D0, 0x0203313C, 0x02033108)
ITEM_LIST_POINTER = 0x020EAE08
ACTIONS_OFFSET, ACTION_SIZE, LONGEST_LIST = 0xF0, 8, 8
STATE_LIST, STATE_CHOOSE_EATER = 1, 23

FLAG_ON_TEAM = 2
IQ_OFFSET = 10
FROM_MAIN_MENU = 0


def team(game: Game) -> list[int]:
    """The team's records, with the leader first."""
    roster = game.read_u32(ROSTER_POINTER)
    records = [roster + index * POKEMON_SIZE for index in range(ROSTER_SIZE)]
    members = [record for record in records if game.read_u16(record) & 1 and game.read_u16(record) & FLAG_ON_TEAM]
    return sorted(members, key=lambda record: not game.read_u8(record + 2))


def iq(game: Game, record: int) -> int:
    return game.read_u16(record + IQ_OFFSET)


def list_state(game: Game) -> int:
    return game.read_u32(game.read_u32(ITEM_LIST_POINTER))


def listed_actions(game: Game) -> list[str]:
    names = []
    for index in range(LONGEST_LIST):
        text = game.read_u32(game.read_u32(ITEM_LIST_POINTER) + ACTIONS_OFFSET + index * ACTION_SIZE)
        if text == 0:
            break
        name = bytearray()
        while byte := game.read_u8(text + len(name)):
            name.append(byte)
        names.append(name.decode("latin-1"))
    return names


def finish_meal(game: Game) -> None:
    """Goes past the messages of a meal, back to the list or out of it."""
    for _ in range(20):
        if game.read_u32(ITEM_LIST_POINTER) == 0 or list_state(game) == STATE_LIST:
            return
        press_all(game, "A")


def check_choices(game: Game) -> None:
    fill_bag(game, (SKY_GUMMI, 0), (SLEEP_SEED, 0))
    with in_place_of_others(game, ITEM_LIST, FROM_MAIN_MENU):
        press_all(game, "A")
        game.screenshot(SHOTS / "check_gummies_choices.png")
        found = listed_actions(game)
        check(f"a Gummi can be eaten from the item list ({found})", found[:1] == ["Eat"] and len(found) == 3)
        press_all(game, "B DOWN A")
        found = listed_actions(game)
        check(f"another item cannot ({found})", "Eat" not in found and len(found) == 2)


def check_meals(game: Game) -> None:
    leader, partner = team(game)
    fill_bag(game, (SKY_GUMMI, 0), (GOLD_GUMMI, 0), (SLEEP_SEED, 0))
    before = iq(game, leader), iq(game, partner)
    with in_place_of_others(game, ITEM_LIST, FROM_MAIN_MENU):
        press_all(game, "A A")
        game.screenshot(SHOTS / "check_gummies_question.png")
        check("it asks who will eat the Gummi", list_state(game) == STATE_CHOOSE_EATER)
        press_all(game, "B")
        check("B goes back to the list", list_state(game) == STATE_LIST)
        check("and nobody has eaten", bag(game)[0][0] == SKY_GUMMI and (iq(game, leader), iq(game, partner)) == before)

        press_all(game, "A A DOWN A")
        game.screenshot(SHOTS / "check_gummies_meal.png")
        finish_meal(game)
        found = iq(game, leader), iq(game, partner)
        check(f"the partner's IQ grows, and only the partner's ({before} to {found})", found[0] == before[0] and found[1] > before[1])
        check("the Gummi is used up", [item for item, _ in bag(game)] == [GOLD_GUMMI, SLEEP_SEED])
        check("the list opens again", list_state(game) == STATE_LIST)

        press_all(game, "A A A")
        finish_meal(game)
        check(f"the leader can eat one next ({iq(game, leader)})", iq(game, leader) > before[0] and iq(game, partner) == found[1])
        check("other items stay", [item for item, _ in bag(game)] == [SLEEP_SEED])

    fill_bag(game, (SKY_GUMMI, 0))
    with in_place_of_others(game, ITEM_LIST, FROM_MAIN_MENU):
        press_all(game, "A A A")
        finish_meal(game)
        check("the list closes after the last item", game.read_u32(ITEM_LIST_POINTER) == 0 and bag(game) == [])


def check_alone(game: Game) -> None:
    leader, partner = team(game)
    fill_bag(game, (SKY_GUMMI, 0), (SLEEP_SEED, 0))
    game.write_u16(partner, game.read_u16(partner) & ~FLAG_ON_TEAM)
    before = iq(game, leader)
    with in_place_of_others(game, ITEM_LIST, FROM_MAIN_MENU):
        press_all(game, "A A")
        check("a leader without allies is not asked", list_state(game) != STATE_CHOOSE_EATER)
        finish_meal(game)
        check("and eats the Gummi", iq(game, leader) > before and len(bag(game)) == 1)


def check_one_pokemon_menu(game: Game) -> None:
    """The game's own way, from the menu of one Pokémon, which starts the list with that Pokémon."""
    _, partner = team(game)
    fill_bag(game, (SKY_GUMMI, 0), (SLEEP_SEED, 0))
    before = iq(game, partner)
    with in_place_of_others(game, ITEM_LIST, partner):
        press_all(game, "A")
        found = listed_actions(game)
        check(f"the list for one Pokémon stays as it was ({found})", found == ["Give", "Info"])
        press_all(game, "A")
        check("which does not ask who eats", list_state(game) != STATE_CHOOSE_EATER)
        for _ in range(12):
            if iq(game, partner) != before:
                break
            press_all(game, "A")
        check("and feeds that Pokémon", iq(game, partner) > before and len(bag(game)) == 1)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.clear_dungeon()
    game.walk_to_team_base()
    check("the game was saved", game.save_at_bed())
    continue_on_map(game, TEAM_BASE_MAP, lambda: finish_base(game))
    game.emulator.savestate.save_file(str(STATE))
    for run_check in (check_choices, check_meals, check_alone, check_one_pokemon_menu):
        game.emulator.savestate.load_file(str(STATE))
        game.run(10)
        run_check(game)
    finish()


if __name__ == "__main__":
    main()
