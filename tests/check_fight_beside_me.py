"""Checks the tactic "Fight beside me": whom an ally goes after, whom it leaves alone, and how it walks around foes
that are asleep."""

from check_shinies import MOVE_POKEMON
from check_team_control import HELD_ITEM_OFFSET, ITEM_EXISTS, SLEEP_OFFSET
from checks import check, finish
from dungeon import call_in_dungeon, remove_enemies, tile_address, wild_pokemon
from game import DEFAULT_SETTINGS, DUNGEON_POINTER, HP_OFFSET, PATCHED_ROM, PROJECT, Game, patch_symbols

STATE = PROJECT / "build" / "check_fight_beside_me.dst"
SHOTS = PROJECT / "build" / "shots"

GO_TOGETHER, GO_AFTER_FOES, FIGHT_BESIDE_ME = 0, 2, 4
TACTIC_OFFSET, BEHAVIOR_OFFSET, FROZEN_OFFSET, SHOP_ROLE_OFFSET = 0x8A, 0x98, 0xA0, 8
LEVEL_OFFSET, MAX_HP_OFFSET, ORDERED_ITEM_OFFSET, IQ_OFFSET = 9, 0x10, 0xD9, 0xC
TARGET_OBJECTIVE, TARGET_IS_ENEMY, TARGET_SPAWN_ID, TARGET_ENTITY = 0x70, 0x72, 0x74, 0x78
SPAWN_ID_OFFSET, INFO_OFFSET = 0x26, 0x70
DECOY_OFFSET = 0x335C

ASLEEP, UNTIL_WOKEN, FROZEN, PETRIFIED = 1, 0x7F, 1, 6
SHOP_OWNER, MISSION_CLIENT, BOSS = 1, 1, 5
SNEAK_SCARF, IRON_THORN = 24, 3
THROW_ITEM_ACTIONS = 0x021C2778
FOE_HP = 200
CHASE = 1

# A room of its own in a corner of the map, whatever the floor looks like
ROOM_LEFT, ROOM_TOP, ROOM_WIDTH, ROOM_HEIGHT = 42, 18, 13, 11
OTHER_ROOM_LEFT, OTHER_ROOM_SIZE = 32, 5
ROOM, OTHER_ROOM = 20, 21  # Room numbers that no floor of this dungeon reaches
ROOM_BORDERS_OFFSET, ROOM_BORDERS_SIZE = 0xE264, 0x1C
FLOOR_TILE, ALL_AROUND = 1, ((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1))
TILE_ROOM_OFFSET, TILE_OPEN_DIRECTIONS_OFFSET, TILE_OBJECT_OFFSET = 5, 6, 0x10
TERRAIN_KINDS = 4

Place = tuple[int, int]


def carve_room(game: Game, left: int, top: int, width: int, height: int, room: int) -> None:
    borders = game.read_u32(DUNGEON_POINTER) + ROOM_BORDERS_OFFSET + room * ROOM_BORDERS_SIZE
    for index, value in enumerate((left, top, left + width - 1, top + height - 1)):
        game.write_u16(borders + 2 + index * 2, value)
    for y in range(top, top + height):
        for x in range(left, left + width):
            address = tile_address(game, (x, y))
            open_directions = sum(
                1 << direction
                for direction, (step_x, step_y) in enumerate(ALL_AROUND)
                if left <= x + step_x < left + width and top <= y + step_y < top + height
            )
            game.write_u16(address, FLOOR_TILE)
            game.write_u8(address + TILE_ROOM_OFFSET, room)
            for terrain in range(TERRAIN_KINDS):
                game.write_u8(address + TILE_OPEN_DIRECTIONS_OFFSET + terrain, open_directions)
            game.write_u32(address + TILE_OBJECT_OFFSET, 0)


def move(game: Game, entity: int, place: Place) -> None:
    call_in_dungeon(game, MOVE_POKEMON, entity, ROOM_LEFT + place[0], ROOM_TOP + place[1])


def place_of(game: Game, entity: int) -> Place:
    return game.read_u16(entity + 4) - ROOM_LEFT, game.read_u16(entity + 6) - ROOM_TOP


def distance(first: Place, second: Place) -> int:
    return max(abs(first[0] - second[0]), abs(first[1] - second[1]))


def info_of(game: Game, entity: int) -> int:
    return game.read_u32(entity + INFO_OFFSET)


class Scene:
    """The leader, an ally and up to two foes in a room without anything else in it. Places count from its corner."""

    def __init__(self, game: Game, tactic: int, leader: Place, ally: Place, *foes: Place) -> None:
        self.game = game
        game.emulator.savestate.load_file(str(STATE))
        game.run(4)
        game.write_settings(DEFAULT_SETTINGS)
        members = game.team()
        self.leader = members[0]["entity"]
        self.ally = members[1]["entity"]
        self.ally_info = members[1]["info"]
        wild = wild_pokemon(game)
        if len(wild) < len(foes):
            raise RuntimeError(f"only {len(wild)} wild Pokémon on this floor")
        self.foes = wild[: len(foes)]
        carve_room(game, ROOM_LEFT, ROOM_TOP, ROOM_WIDTH, ROOM_HEIGHT, ROOM)
        for entity in wild[len(foes):]:
            game.write_u32(tile_address(game, (game.read_u16(entity + 4), game.read_u16(entity + 6))) + 0xC, 0)
            game.write_u32(entity, 0)
        for foe, place in zip(self.foes, foes):
            move(game, foe, place)
            self.set_foe(foe, sleep=(0, 0))
            for offset in (HP_OFFSET, MAX_HP_OFFSET):
                game.write_u16(info_of(game, foe) + offset, FOE_HP)
        move(game, self.leader, leader)
        move(game, self.ally, ally)
        game.write_u8(self.ally_info + TACTIC_OFFSET, tactic)

    def set_foe(self, foe: int, sleep: tuple[int, int] | None = None, hurt: bool = False, **fields: int) -> None:
        info = info_of(self.game, foe)
        if sleep is not None:
            for offset, value in enumerate(sleep):
                self.game.write_u8(info + SLEEP_OFFSET + offset, value)
        if hurt:
            self.game.write_u16(info + HP_OFFSET, FOE_HP - 1)
        for name, value in fields.items():
            offset = {"frozen": FROZEN_OFFSET, "behavior": BEHAVIOR_OFFSET, "shop_role": SHOP_ROLE_OFFSET}[name]
            self.game.write_u8(info + offset, value)

    def target(self) -> int:
        """Has the ally choose whom to go to, and gives that Pokémon."""
        call_in_dungeon(self.game, patch_symbols()["ChooseTargetNearLeader"], self.ally)
        return self.game.read_u32(self.ally_info + TARGET_ENTITY)

    def pass_turns(self, count: int) -> list[Place]:
        """Lets turns go by and gives the ally's place after each."""
        places = []
        for _ in range(count):
            self.game.press("A", "B", hold=2, settle=40)
            self.game.wait_for_move()
            places.append(place_of(self.game, self.ally))
        return places

    def damage(self, foe: int) -> int:
        return FOE_HP - self.game.read_u16(info_of(self.game, foe) + HP_OFFSET)

    def is_asleep(self, foe: int) -> bool:
        return self.game.read_u8(info_of(self.game, foe) + SLEEP_OFFSET) == ASLEEP


def check_menu(game: Game) -> None:
    game.emulator.savestate.load_file(str(STATE))
    game.run(4)
    remove_enemies(game)
    ally = game.team()[1]
    level = game.read_u8(ally["info"] + LEVEL_OFFSET)
    for key in ("X", "DOWN", "DOWN", "A", "DOWN", "A", "UP", "A", "DOWN", "DOWN", "DOWN", "DOWN"):
        game.press(key, hold=4, settle=40)
        if key == "UP":
            check("a new ally starts with the game's normal tactic", game.read_u8(ally["info"] + TACTIC_OFFSET) == GO_TOGETHER)
    game.screenshot(SHOTS / "check_fight_beside_me_list.png")
    for key in ("A", "DOWN", "A"):
        game.press(key, hold=4, settle=40)
    game.screenshot(SHOTS / "check_fight_beside_me_info.png")
    for key in ("B", "A", "A"):
        game.press(key, hold=4, settle=40)
    game.run(60)
    game.screenshot(SHOTS / "check_fight_beside_me_chosen.png")
    tactic = game.read_u8(ally["info"] + TACTIC_OFFSET)
    check(f"an ally at level {level} can be given the tactic ({tactic})", tactic == FIGHT_BESIDE_ME)


def check_targets(game: Game) -> None:
    def goes_after(description: str, expected: bool, tactic: int = FIGHT_BESIDE_ME, foe: Place = (8, 5), **state: object) -> None:
        scene = Scene(game, tactic, (5, 5), (4, 5), foe)
        scene.set_foe(scene.foes[0], **state)
        target = scene.target()
        check(
            f"{description}: the ally {'goes after it' if expected else 'stays with the leader'}",
            target == (scene.foes[0] if expected else scene.leader),
        )
        if expected:
            check(
                "  and treats it as a foe to chase",
                game.read_u8(scene.ally_info + TARGET_OBJECTIVE) == CHASE
                and game.read_u8(scene.ally_info + TARGET_IS_ENEMY) == 1
                and game.read_u16(scene.ally_info + TARGET_SPAWN_ID) == game.read_u16(target + SPAWN_ID_OFFSET),
            )

    goes_after("a foe 3 tiles from the leader", True)
    goes_after("a foe 4 tiles from the leader", False, foe=(9, 5))
    goes_after("the same foe with Let's go together", False, tactic=GO_TOGETHER)
    goes_after("a foe 4 tiles away with Go after foes", True, tactic=GO_AFTER_FOES, foe=(9, 5))
    goes_after("a foe that is asleep", False, sleep=(ASLEEP, 100))
    goes_after("a hurt foe that is asleep", True, sleep=(ASLEEP, 100), hurt=True)
    goes_after("a frozen foe", False, frozen=FROZEN)
    goes_after("a petrified foe, even a hurt one", False, frozen=PETRIFIED, hurt=True)
    goes_after("a shop's owner", False, shop_role=SHOP_OWNER)
    goes_after("a boss", True, behavior=BOSS)
    goes_after("a mission's client", False, behavior=MISSION_CLIENT)

    scene = Scene(game, FIGHT_BESIDE_ME, (5, 5), (3, 5), (2, 5), (6, 5))
    check("of two foes, the one closer to the leader comes first", scene.target() == scene.foes[1])
    scene = Scene(game, FIGHT_BESIDE_ME, (5, 5), (4, 5), (7, 7), (3, 5))
    check("of two that are equally close to the leader, the one closer to the ally does", scene.target() == scene.foes[1])

    # The leader stands out of sight, in a room without a way between the two.
    scene = Scene(game, FIGHT_BESIDE_ME, (5, 5), (4, 5), (7, 5))
    scene.target()
    carve_room(game, OTHER_ROOM_LEFT, ROOM_TOP, OTHER_ROOM_SIZE, OTHER_ROOM_SIZE, OTHER_ROOM)
    move(game, scene.leader, (OTHER_ROOM_LEFT - ROOM_LEFT + 2, 2))
    check("without the leader in sight, the ally looks for the leader and not for the foe", scene.target() != scene.foes[0])


def check_attacks(game: Game) -> None:
    def attacks(tactic: int, turns: int = 8, foe: Place = (5, 5), **state: object) -> tuple[int, Scene]:
        scene = Scene(game, tactic, (3, 5), (4, 5), foe)
        scene.set_foe(scene.foes[0], **state)
        scene.pass_turns(turns)
        return scene.damage(scene.foes[0]) - (1 if state.get("hurt") else 0), scene

    dealt, _ = attacks(GO_TOGETHER, sleep=(ASLEEP, 100))
    check(f"with Let's go together, the ally attacks a sleeping foe beside it ({dealt} damage)", dealt > 0)
    dealt, scene = attacks(FIGHT_BESIDE_ME, sleep=(ASLEEP, 100))
    check(f"with Fight beside me, it leaves the foe alone ({dealt} damage)", dealt == 0 and scene.is_asleep(scene.foes[0]))
    dealt, _ = attacks(FIGHT_BESIDE_ME, sleep=(ASLEEP, 100), hurt=True)
    check(f"a foe that is already hurt is attacked ({dealt} damage)", dealt > 0)
    dealt, _ = attacks(FIGHT_BESIDE_ME, sleep=(ASLEEP, 100), hurt=True, foe=(6, 5))
    check(f"the ally walks up to a foe near the leader and attacks it ({dealt} damage)", dealt > 0)
    dealt, scene = attacks(FIGHT_BESIDE_ME, sleep=(ASLEEP, 100), hurt=True, foe=(9, 5))
    away = distance(place_of(game, scene.ally), place_of(game, scene.leader))
    check(f"a foe 6 tiles from the leader is not attacked, and the ally stays {away} tile away", dealt == 0 and away == 1)


def check_throws(game: Game) -> None:
    def throws(tactic: int, ordered: bool = False, turns: int = 6) -> bool:
        scene = Scene(game, tactic, (3, 5), (4, 5), (8, 5))
        scene.set_foe(scene.foes[0], sleep=(ASLEEP, 100))
        for offset, value in enumerate((ITEM_EXISTS, 9, IRON_THORN)):
            game.write_u8(scene.ally_info + HELD_ITEM_OFFSET + offset, value)
        for _ in range(turns):
            if ordered:
                game.write_u8(scene.ally_info + ORDERED_ITEM_OFFSET, 1)
            scene.pass_turns(1)
            if game.read_u8(scene.ally_info + HELD_ITEM_OFFSET + 1) < 9:
                return True
        return False

    check("with Let's go together, the ally throws its item at a sleeping foe", throws(GO_TOGETHER))
    check("with Fight beside me, it keeps the item", not throws(FIGHT_BESIDE_ME))
    check("a throw that you order still goes ahead", throws(FIGHT_BESIDE_ME, ordered=True))


def check_walking(game: Game) -> None:
    def walk(tactic: int, turns: int = 12, sleeper: Place = (6, 5), scarf: bool = False) -> tuple[list[Place], Scene]:
        scene = Scene(game, tactic, (11, 5), (1, 5), sleeper)
        scene.set_foe(scene.foes[0], sleep=(ASLEEP, UNTIL_WOKEN))
        if scarf:
            for offset, value in enumerate((ITEM_EXISTS, 0, SNEAK_SCARF)):
                game.write_u8(scene.ally_info + HELD_ITEM_OFFSET + offset, value)
        return scene.pass_turns(turns), scene

    places, scene = walk(GO_TOGETHER, turns=5)
    check("with Let's go together, the ally walks past a sleeping foe and wakes it", not scene.is_asleep(scene.foes[0]))
    places, scene = walk(FIGHT_BESIDE_ME)
    nearest = min(distance(place, (6, 5)) for place in places)
    check(f"with Fight beside me, it keeps {nearest} tiles away and the foe sleeps on", nearest == 2 and scene.is_asleep(scene.foes[0]))
    check(f"and still reaches the leader ({places[-1]})", distance(places[-1], (11, 5)) == 1)
    columns = [column for column, _ in places]
    arrival = columns.index(10)
    check(f"and comes closer all the way ({columns})", columns[: arrival + 1] == sorted(set(columns[: arrival + 1])))
    places, scene = walk(FIGHT_BESIDE_ME, scarf=True)
    nearest = min(distance(place, (6, 5)) for place in places)
    check(f"with a Sneak Scarf it walks right past ({nearest} tile away)", nearest == 1 and scene.is_asleep(scene.foes[0]))

    # A sleeper in the way of a corridor leaves no quiet way.
    scene = Scene(game, FIGHT_BESIDE_ME, (11, 5), (1, 5), (6, 5))
    for y in range(ROOM_HEIGHT):
        for x in range(ROOM_WIDTH):
            if not 4 <= y <= 6:
                game.write_u16(tile_address(game, (ROOM_LEFT + x, ROOM_TOP + y)), 0)
    carve_room(game, ROOM_LEFT, ROOM_TOP + 4, ROOM_WIDTH, 3, ROOM)
    move(game, scene.ally, (1, 5))
    scene.set_foe(scene.foes[0], sleep=(ASLEEP, UNTIL_WOKEN))
    places = scene.pass_turns(5)
    check(f"without a quiet way, it walks on as usual ({places[-1]})", places[-1][0] >= 5)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    while len(wild_pokemon(game)) < 2:
        game.press("A", "B", hold=2, settle=40)
        game.wait_for_move()
    game.emulator.savestate.save_file(str(STATE))
    check_menu(game)
    check_targets(game)
    check_attacks(game)
    check_throws(game)
    check_walking(game)
    finish()


if __name__ == "__main__":
    main()
