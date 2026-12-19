"""Ways to reach the town's maps and menus for a check, without playing the story up to them."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager

from dungeon import STUB, branch_with_link
from game import SCENARIO_MAIN, Game

TOWN_MENU_POINTER = 0x020EADC8
# A call that the town makes on every frame
TOWN_LOOP_CALL, TOWN_LOOP_FUNCTION = 0x0206C938, 0x0215717C
PLAY_SCENE = 0x02155D44  # GroundMap_ExecuteStation
GROUND_ENTER_READ = 0x0206C52C  # The map the town starts on is in r0 here.
AFTER_THE_STORY = 28

# The town's menus are each run through three functions: start, update, and close.
OTHERS_START, OTHERS_UPDATE, OTHERS_CLOSE = 0x0202B3D4, 0x0202B358, 0x0202B324


def branch(source: int, target: int) -> int:
    return 0xEA000000 | (((target - source - 8) >> 2) & 0xFFFFFF)


def close_town_menu(game: Game) -> None:
    """Presses B until the main menu is gone. One more press would open it again."""
    for _ in range(30):
        if game.read_u32(TOWN_MENU_POINTER) == 0:
            return
        game.press("B", hold=4, settle=60)
    raise RuntimeError("the town menu did not close")


@contextmanager
def in_place_of_others(game: Game, functions: tuple[int, int, int], argument: int = 0) -> Iterator[None]:
    """Points the Others menu's functions at another menu's, so that menu opens wherever the player is.
    The argument is the one its start function takes."""
    start, update, close = functions
    redirects = {
        OTHERS_START: 0xE59F0000,  # ldr r0, argument
        OTHERS_START + 4: branch(OTHERS_START + 4, start),
        OTHERS_START + 8: argument,
        OTHERS_UPDATE: branch(OTHERS_UPDATE, update),
        OTHERS_CLOSE: branch(OTHERS_CLOSE, close),
    }
    originals = {address: game.read_u32(address) for address in redirects}
    for address, word in redirects.items():
        game.write_u32(address, word)
    for key in ("X", "UP", "A"):
        game.press(key, hold=4, settle=60)
    yield
    close_town_menu(game)
    for address, word in originals.items():
        game.write_u32(address, word)


def start_scene(game: Game, map_id: int, scene: int) -> None:
    """Starts a scene of the story from anywhere in town, with the game's own script for it."""
    words = (
        0xE92D500F,  # push {r0-r3, r12, lr}
        0xE59F0024,  # ldr r0, map
        0xE59F1024,  # ldr r1, scene
        0xE3A02000,  # mov r2, #0
        0xE3A03000,  # mov r3, #0
        0xE59FC01C,  # ldr r12, PLAY_SCENE
        0xE12FFF3C,  # blx r12
        0xE59F0018,  # ldr r0, original call
        0xE59F1018,  # ldr r1, its address
        0xE5810000,  # str r0, [r1]
        0xE8BD500F,  # pop {r0-r3, r12, lr}
        0xE59FF010,  # ldr pc, TOWN_LOOP_FUNCTION
        map_id,
        scene,
        PLAY_SCENE,
        branch_with_link(TOWN_LOOP_CALL, TOWN_LOOP_FUNCTION),
        TOWN_LOOP_CALL,
        TOWN_LOOP_FUNCTION,
    )
    for index, word in enumerate(words):
        game.write_u32(STUB + index * 4, word)
    game.write_u32(TOWN_LOOP_CALL, branch_with_link(TOWN_LOOP_CALL, STUB))


def continue_on_map(game: Game, map_id: int, prepare: Callable[[], None] | None = None) -> None:
    """Restarts the game and continues its save after the story, on the given map.
    prepare runs once the save is loaded and before the map is."""
    memory = game.emulator.memory

    def choose_map(_address: int, _size: int) -> None:
        # Past the story, a continued game starts on the map that GROUND_ENTER names.
        memory.register_arm9.r0 = map_id
        game.write_u8(SCENARIO_MAIN, AFTER_THE_STORY)
        if prepare is not None:
            prepare()
        memory.register_exec(GROUND_ENTER_READ, None)

    game.emulator.reset()
    game.run(1000)
    for _ in range(20):
        if game.in_main_menu():
            break
        game.press("A", hold=4, settle=60)
    # The title screen starts maps of its own, so the map is changed only once Continue is chosen.
    memory.register_exec(GROUND_ENTER_READ, choose_map)
    # The question whether to resume starts on No.
    for key in ("A", "UP", "A"):
        game.press(key, hold=4, settle=60)
    game.run(300)
