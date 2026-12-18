"""Checks shiny story bosses on their own floors, and Mewtwo, which can be shiny and join in its first fight.

Shares its opening, with every Pokémon shiny, with check_shinies.py and check_shiny_journey.py, so the
three can run side by side.
"""

import check_shinies
from check_shinies import (
    ALWAYS_SHINY,
    ATTACK_OFFSET,
    BOSS_FLAGS_OFFSET,
    CAN_CHANGE_LEADER_OFFSET,
    CAN_RECRUIT_OFFSET,
    CRYPTIC_CAVE,
    DIGLETT,
    DIRECTION_OFFSET,
    FLOOR_OFFSET,
    FRIEND_AREAS_POINTER,
    HP_OFFSET,
    MAX_HP_OFFSET,
    MEWTWO,
    MT_STEEL,
    MT_THUNDER_PEAK,
    PURIST,
    SHOTS,
    SINISTER_WOODS,
    SKARMORY,
    SKIP_NEXT_TURN,
    STORY_FLAGS_POINTER,
    TEAM_MEANIES,
    WESTERN_CAVE,
    WESTERN_CAVE_FLAG,
    ZAPDOS,
    decline_nickname,
    info_of,
    is_shiny,
    place_beside_leader,
    reach_next_floor,
    set_dungeon,
    set_story_bosses_beaten,
    start,
    start_always_shiny,
    watch_nickname_question,
    with_settings,
    would_join,
)
from checks import check, finish
from dungeon import wild_pokemon
from game import DUNGEON_POINTER, PATCHED_ROM, PROJECT, Game

STATE = PROJECT / "build" / "check_shiny_bosses.dst"


def check_boss_floors(game: Game) -> None:
    """Climbs to real boss floors, where every Pokémon that can be shiny is."""
    for name, beaten, dungeon_id, last_floor, expected in (
        ("Skarmory and Diglett have normal colors in the first fight", False, MT_STEEL, 9, {SKARMORY: False, DIGLETT: False}),
        ("Team Meanies have normal colors in the first fight", False, SINISTER_WOODS, 13, dict.fromkeys(TEAM_MEANIES, False)),
        ("Zapdos has normal colors in the first fight", False, MT_THUNDER_PEAK, 3, {ZAPDOS: False}),
        ("Zapdos can be shiny in the second fight", True, MT_THUNDER_PEAK, 3, {ZAPDOS: True}),
    ):
        start(game, with_settings(PURIST))
        dungeon = game.read_u32(DUNGEON_POINTER)
        # A normal floor comes first, so that the game counts this dungeon's floors.
        for floor in (1, last_floor - 1):
            set_dungeon(game, dungeon_id)
            game.write_u8(dungeon + FLOOR_OFFSET, floor)
            if floor > 1:
                set_story_bosses_beaten(game, beaten)
                # Zapdos returns only after the main story.
                game.write_u8(dungeon + CAN_CHANGE_LEADER_OFFSET, beaten)
                game.write_settings(ALWAYS_SHINY)
            reach_next_floor(game)
        colors = {game.read_u16(info_of(game, entity) + 2): is_shiny(game, entity) for entity in wild_pokemon(game)}
        check(name, colors == expected)
        if beaten:
            game.screenshot(SHOTS / "check_shinies_boss.png")
            boss = wild_pokemon(game)[0]
            place_beside_leader(game, boss)
            check("a shiny boss joins in the second fight", would_join(game, boss))


def climb_to_mewtwo(game: Game, settings: tuple[int, ...], area_open: bool) -> int:
    """Reaches Mewtwo for the first time, with its opening scene over. Gives Mewtwo, beside the leader."""
    start(game, with_settings(PURIST))
    dungeon = game.read_u32(DUNGEON_POINTER)
    for floor in (1, 98):
        set_dungeon(game, WESTERN_CAVE)
        game.write_u8(dungeon + FLOOR_OFFSET, floor)
        if floor > 1:
            set_story_bosses_beaten(game, False)
            game.write_u8(dungeon + CAN_CHANGE_LEADER_OFFSET, 1)
            # The game keeps recruiting off on the very first trip.
            game.write_u8(dungeon + CAN_RECRUIT_OFFSET, 1)
            game.write_u8(game.read_u32(FRIEND_AREAS_POINTER) + CRYPTIC_CAVE, area_open)
            game.write_settings(settings)
        reach_next_floor(game)
    for _ in range(300):
        if game.team() and game.awaiting_move():
            break
        game.press("A", hold=4, settle=16)
    mewtwo = wild_pokemon(game)[0]
    place_beside_leader(game, mewtwo)
    return mewtwo


def check_mewtwo(game: Game) -> None:
    """Mewtwo is the one story boss that can be shiny and can join in its first fight."""
    mewtwo = climb_to_mewtwo(game, with_settings(PURIST), area_open=False)
    check("a normal Mewtwo does not join before its Friend Area is open", not any(would_join(game, mewtwo) for _ in range(40)))

    for settings, area_open, shiny in ((with_settings(PURIST), True, False), (ALWAYS_SHINY, False, True)):
        mewtwo = climb_to_mewtwo(game, settings, area_open)
        was_shiny = is_shiny(game, mewtwo)
        leader = next(member for member in game.team() if member["leads"])
        facing = game.read_u8(leader["info"] + DIRECTION_OFFSET)
        question = watch_nickname_question(game)
        for step in range(160):
            # With permanent recruits, Mewtwo is in the roster as soon as it joins. Wait for the
            # dungeon to end as well, when the game marks it completed.
            joined = MEWTWO in game.roster()
            if joined and not game.team():
                game.run(120)
                break
            if question["open"]:
                decline_nickname(game)
                continue
            if joined:
                # The nickname question follows the join after a pause. A press then would choose Yes.
                if question["answered"]:
                    game.advance_story(step)
                else:
                    game.run(10)
                continue
            if not game.team() or not game.awaiting_move():
                # A alone answers whether Mewtwo may join, since the presses that skip a story
                # would move the cursor to No.
                game.press("A", hold=4, settle=12)
                continue
            for member in game.team():
                game.write_u16(member["info"] + HP_OFFSET, 900)
                game.write_u16(member["info"] + MAX_HP_OFFSET, 900)
                game.write_u32(member["info"] + ATTACK_OFFSET, 0xFFFFFFFF)
                # Only the leader's hit lets a Pokémon join.
                if not member["leads"]:
                    game.write_u16(member["info"], game.read_u16(member["info"]) | SKIP_NEXT_TURN)
            game.write_u32(info_of(game, mewtwo) + ATTACK_OFFSET, 0x01010101)
            game.write_u16(info_of(game, mewtwo) + HP_OFFSET, 1)
            game.write_u8(leader["info"] + DIRECTION_OFFSET, facing)
            game.press("A", hold=4, settle=16)
        name = "shiny" if shiny else "normal"
        check(f"a {name} Mewtwo joins in its first fight", was_shiny == shiny and game.roster().get(MEWTWO) == shiny)
        flags = game.read_u32(game.read_u32(STORY_FLAGS_POINTER) + BOSS_FLAGS_OFFSET)
        check(f"Western Cave counts as completed when a {name} Mewtwo joins", bool(flags >> WESTERN_CAVE_FLAG & 1))
        check("Cryptic Cave is open", bool(game.read_u8(game.read_u32(FRIEND_AREAS_POINTER) + CRYPTIC_CAVE)))


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    start_always_shiny(game)
    check_boss_floors(game)
    check_mewtwo(game)
    finish()


if __name__ == "__main__":
    main()
