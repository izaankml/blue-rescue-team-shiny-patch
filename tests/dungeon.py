"""Ways to set up a dungeon floor for a check: call the game's functions and move Pokémon."""

from collections.abc import Callable

from game import DUNGEON_POINTER, MAP_WIDTH, TILE_SIZE, TILES_OFFSET, Game, free_memory, patch_symbols

INPUT_LOOP_HOOK = 0x0216F1CC
# Free memory for code and arguments
STUB = free_memory()[0]
STUB_RESULT = STUB + 0x60
STUB_DATA = STUB + 0x70

WILD_POKEMON_OFFSET = 0x11324
WILD_POKEMON_COUNT = 16
TILE_MONSTER_OFFSET = 0xC


def branch_with_link(source: int, target: int) -> int:
    return 0xEB000000 | (((target - source - 8) >> 2) & 0xFFFFFF)


def begin_call_in_dungeon(game: Game, function: int, *arguments: int) -> Callable[[], bool]:
    """Has the input loop run a game function once. Returns a function that tells whether it has ended."""
    original = game.read_u32(INPUT_LOOP_HOOK)
    words = (
        0xE92D500F,  # push {r0-r3, r12, lr}
        0xE59F002C,  # ldr r0, first argument
        0xE59F102C,  # ldr r1, second argument
        0xE59F202C,  # ldr r2, third argument
        0xE59F302C,  # ldr r3, fourth argument
        0xE59FC02C,  # ldr r12, function
        0xE12FFF3C,  # blx r12
        0xE59F1028,  # ldr r1, result address
        0xE5810000,  # str r0, [r1]
        0xE59F0024,  # ldr r0, original instruction
        0xE59F1024,  # ldr r1, its address
        0xE5810000,  # str r0, [r1]
        0xE8BD500F,  # pop {r0-r3, r12, lr}
        0xE59FF01C,  # ldr pc, MoveShortcutsHook
        *(*arguments, 0, 0, 0, 0)[:4],
        function,
        STUB_RESULT,
        original,
        INPUT_LOOP_HOOK,
        patch_symbols()["MoveShortcutsHook"],
    )
    for index, word in enumerate(words):
        game.write_u32(STUB + index * 4, word)
    game.write_u32(INPUT_LOOP_HOOK, branch_with_link(INPUT_LOOP_HOOK, STUB))
    return lambda: game.read_u32(INPUT_LOOP_HOOK) == original


def call_in_dungeon(game: Game, function: int, *arguments: int) -> int:
    """Runs a game function once from the input loop and returns its result."""
    has_ended = begin_call_in_dungeon(game, function, *arguments)
    for _ in range(30):
        game.run(4)
        if has_ended():
            return game.read_u32(STUB_RESULT)
    raise RuntimeError("the game was not reading input")


def tile_address(game: Game, position: tuple[int, int]) -> int:
    x, y = position
    return game.read_u32(DUNGEON_POINTER) + TILES_OFFSET + (y * MAP_WIDTH + x) * TILE_SIZE


def wild_pokemon(game: Game) -> list[int]:
    """The entities of the wild Pokémon on the floor."""
    slots = game.read_u32(DUNGEON_POINTER) + WILD_POKEMON_OFFSET
    entities = [game.read_u32(slots + slot * 4) for slot in range(WILD_POKEMON_COUNT)]
    return [entity for entity in entities if game.read_u32(entity) == 1]


def remove_enemies(game: Game, keep: int = 0) -> None:
    """Takes the wild Pokémon off the floor, apart from one that may be kept."""
    for entity in wild_pokemon(game):
        if entity != keep:
            position = (game.read_u16(entity + 4), game.read_u16(entity + 6))
            game.write_u32(tile_address(game, position) + TILE_MONSTER_OFFSET, 0)
            game.write_u32(entity, 0)
