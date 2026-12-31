"""Checks the warnings about unfinished missions in a dungeon and deleting a job from the mailbox."""

from check_shops import press_all
from check_team_control import current, open_steps
from check_town_menus import MAILBOX_FUNCTIONS, MAILBOX_POINTER, TEAM_BASE_MAP, finish_base, mailbox_items, read_text
from checks import check, finish
from dungeon import begin_call_in_dungeon, remove_enemies, tile_address, wild_pokemon
from game import DIRECTIONS, DUNGEON_POINTER, PATCHED_ROM, PROJECT, SPECIES_OFFSET, TERRAIN_STAIRS, Game
from town import continue_on_map, in_place_of_others

FIRST_FLOOR_STATE = PROJECT / "build" / "check_jobs_first_floor.dst"
CLIENT_STATE = PROJECT / "build" / "check_jobs_client.dst"
TOWN_STATE = PROJECT / "build" / "check_jobs_town.dst"
SHOTS = PROJECT / "build" / "shots"

MAIL_POINTER = 0x020EB988
MAILBOX_SIZE, JOBS_OFFSET, JOB_COUNT, MAIL_SIZE = 4, 0xF0, 8, 20
MAIL_IN_BOX, JOB_TAKEN, JOB_SUSPENDED, JOB_FINISHED = 2, 6, 5, 8
RESCUE, FIND_ITEM = 0, 3
PIDGEY, RATTATA = 16, 19
MAREEP = 179  # Never appears on its own in Tiny Woods

DUNGEON_ID_OFFSET, FLOOR_OFFSET, MISSION_KIND_OFFSET = 0x63C, 0x63D, 0x668
RESCUE_FLOOR_OFFSET, DUNGEON_ENDS_OFFSET = 0x641, 4
MISSION_FRIEND_RESCUE, MISSION_JOBS = 1, 2
TALK_TO_CLIENT = 0x021A3788

DISPLAY_YES_NO = 0x0215C838
ENTITY_INFO_OFFSET = 0x70
MAILBOX_LIST, MAILBOX_ACTIONS, MAILBOX_MAIN, MAILBOX_LIST_AGAIN, MAILBOX_CONFIRM = 4, 6, 1, 5, 12


def dungeon(game: Game) -> int:
    return game.read_u32(DUNGEON_POINTER)


def write_mail(game: Game, address: int, state: int, dungeon_id: int, floor: int, kind: int = RESCUE, client: int = MAREEP) -> None:
    for offset, value in ((0, state), (1, kind), (4, dungeon_id), (5, floor), (16, 1), (17, 1), (18, 55)):
        game.write_u8(address + offset, value)
    game.write_u32(address + 8, 1234)
    game.write_u16(address + 12, client)
    game.write_u16(address + 14, client)


def set_jobs(game: Game, *jobs: tuple[int, int, int, int]) -> None:
    """Accepts these jobs, each with its state, dungeon, floor and kind, and no others."""
    first = game.read_u32(MAIL_POINTER) + JOBS_OFFSET
    for index in range(JOB_COUNT):
        state, dungeon_id, floor, kind = jobs[index] if index < len(jobs) else (0, 99, 0, 0)
        write_mail(game, first + index * MAIL_SIZE, state, dungeon_id, floor, kind)


def job_states(game: Game) -> list[int]:
    first = game.read_u32(MAIL_POINTER) + JOBS_OFFSET
    return [game.read_u8(first + index * MAIL_SIZE) for index in range(JOB_COUNT)]


def watch_questions(game: Game) -> list[str]:
    """Notes every yes or no question in the dungeon."""
    questions: list[str] = []
    registers = game.emulator.memory.register_arm9
    game.emulator.memory.register_exec(
        DISPLAY_YES_NO,
        lambda _address, _size: questions.append(read_text(game, registers.r1, 200)),
    )
    return questions


def put_stairs_beside(game: Game, member: dict) -> str:
    """Puts stairs next to the member and gives the step that leads onto them."""
    key = open_steps(game, member)[0]
    x, y = current(game, member)["position"]
    address = tile_address(game, (x + DIRECTIONS[key][0], y + DIRECTIONS[key][1]))
    game.write_u16(address, game.read_u16(address) | TERRAIN_STAIRS)
    return key


def floor_number(game: Game) -> int:
    return game.read_u8(dungeon(game) + FLOOR_OFFSET) if game.team() else 0


def finish_floor_change(game: Game, floor: int) -> bool:
    for _ in range(90):
        if game.team() and floor_number(game) == floor:
            game.run(60)
            game.wait_for_move()
            return True
        game.run(16)
    return False


def load(game: Game, state: object) -> dict:
    game.emulator.savestate.load_file(str(state))
    game.run(4)
    return next(member for member in game.team() if member["leads"])


def check_stairs(game: Game) -> None:
    here = 0  # Replaced by the dungeon's own number once a floor is loaded
    for description, mission_kind, jobs, warns in (
        ("no job", MISSION_JOBS, [], False),
        ("a job on this floor", MISSION_JOBS, [(JOB_TAKEN, here, 1, RESCUE)], True),
        ("a job on the next floor", MISSION_JOBS, [(JOB_TAKEN, here, 2, RESCUE)], False),
        ("a finished job", MISSION_JOBS, [(JOB_FINISHED, here, 1, RESCUE)], False),
        ("a job that is not taken now", MISSION_JOBS, [(JOB_SUSPENDED, here, 1, RESCUE)], False),
        ("a job in another dungeon", MISSION_JOBS, [(JOB_TAKEN, here + 1, 1, RESCUE)], False),
        ("a search for an item", MISSION_JOBS, [(JOB_TAKEN, here, 1, FIND_ITEM)], False),
    ):
        leader = load(game, FIRST_FLOOR_STATE)
        remove_enemies(game)
        this_dungeon = game.read_u8(dungeon(game) + DUNGEON_ID_OFFSET)
        game.write_u8(dungeon(game) + MISSION_KIND_OFFSET, mission_kind)
        game.write_u8(dungeon(game) + RESCUE_FLOOR_OFFSET, 1)
        set_jobs(game, *[(state, this_dungeon + other, floor, kind) for state, other, floor, kind in jobs])
        questions = watch_questions(game)
        game.press(put_stairs_beside(game, leader), hold=4, settle=60)
        press_all(game, "A")
        if not warns:
            check(f"the stairs with {description} lead on at once ({questions})", not questions and finish_floor_change(game, 2))
            continue
        check(f"the stairs with {description} ask first ({questions})", len(questions) == 1 and "mission on this floor" in questions[0])
        game.screenshot(SHOTS / f"check_jobs_stairs_{mission_kind}.png")
        press_all(game, "A")
        game.wait_for_move()
        check("the question starts on No, which stays on the floor", floor_number(game) == 1)
        game.take_stairs_from_menu()
        check(f"the stairs from the menu ask too ({len(questions)})", len(questions) == 2)
        press_all(game, "UP A")
        check("Yes leads on", finish_floor_change(game, 2))

    # On a friend's floor the stairs are the Rescue Point, and using them completes the rescue.
    leader = load(game, FIRST_FLOOR_STATE)
    remove_enemies(game)
    game.write_u8(dungeon(game) + MISSION_KIND_OFFSET, MISSION_FRIEND_RESCUE)
    game.write_u8(dungeon(game) + RESCUE_FLOOR_OFFSET, 1)
    set_jobs(game, (JOB_TAKEN, game.read_u8(dungeon(game) + DUNGEON_ID_OFFSET), 1, RESCUE))
    questions = watch_questions(game)
    game.press(put_stairs_beside(game, leader), hold=4, settle=60)
    game.screenshot(SHOTS / "check_jobs_rescue_point.png")
    press_all(game, "A")
    check(f"the Rescue Point on a friend's floor asks nothing ({questions})", not questions)


def reach_client(game: Game) -> int:
    """Takes a job for the second floor and goes there. Gives the client that the game put on that floor."""
    leader = load(game, FIRST_FLOOR_STATE)
    remove_enemies(game)
    this_dungeon = game.read_u8(dungeon(game) + DUNGEON_ID_OFFSET)
    game.write_u8(dungeon(game) + MISSION_KIND_OFFSET, MISSION_JOBS)
    set_jobs(game, (JOB_TAKEN, this_dungeon, 2, RESCUE))
    game.press(put_stairs_beside(game, leader), hold=4, settle=60)
    press_all(game, "A")
    if not finish_floor_change(game, 2):
        raise RuntimeError("never reached the client's floor")
    clients = [
        entity
        for entity in wild_pokemon(game)
        if game.read_u16(game.read_u32(entity + ENTITY_INFO_OFFSET) + 2) == MAREEP
    ]
    check(f"the client waits on its floor ({len(clients)})", len(clients) == 1)
    return clients[0]


def check_leaving(game: Game) -> None:
    client = reach_client(game)
    game.emulator.savestate.save_file(str(CLIENT_STATE))
    for description, later_floors, expected in (
        ("no other job", [], "no more missions ahead"),
        ("one more job", [3], "1 more mission ahead"),
        ("two more jobs, one on this floor", [2, 3], "$d0 more missions ahead"),
    ):
        load(game, CLIENT_STATE)
        this_dungeon = game.read_u8(dungeon(game) + DUNGEON_ID_OFFSET)
        others = [(JOB_TAKEN, this_dungeon, floor, RESCUE) for floor in later_floors]
        set_jobs(game, (JOB_TAKEN, this_dungeon, 2, RESCUE), *others)
        first = game.read_u32(MAIL_POINTER) + JOBS_OFFSET
        for index in range(len(others)):
            game.write_u16(first + (index + 1) * MAIL_SIZE + 14, RATTATA)
        questions = watch_questions(game)
        has_ended = begin_call_in_dungeon(game, TALK_TO_CLIENT, client)
        game.run(60)
        for _ in range(40):
            if len(questions) == 2:
                break
            press_all(game, "A")
        game.run(120)
        game.screenshot(SHOTS / f"check_jobs_leave_{len(others)}.png")
        check(f"after a rescue with {description}, it says so ({questions[-1]!r})", expected in questions[-1])
        check("the finished job is not counted", job_states(game)[: 1 + len(others)] == [JOB_FINISHED] + [JOB_TAKEN] * len(others))
        press_all(game, "DOWN A")
        for _ in range(6):
            if has_ended():
                break
            press_all(game, "UP A")
        check("No goes on with the adventure", has_ended() and game.read_u8(dungeon(game) + DUNGEON_ENDS_OFFSET) == 0)


def mailbox_state(game: Game) -> int:
    mailbox = game.read_u32(MAILBOX_POINTER)
    return game.read_u32(mailbox) if mailbox else 0


def fill_mailbox(game: Game, *clients: int) -> None:
    first = game.read_u32(MAIL_POINTER)
    for index in range(MAILBOX_SIZE):
        has_mail = index < len(clients)
        client = clients[index] if has_mail else 0
        write_mail(game, first + index * MAIL_SIZE, MAIL_IN_BOX if has_mail else 0, index + 1, 2, RESCUE, client)


def mailbox(game: Game) -> list[int]:
    first = game.read_u32(MAIL_POINTER)
    mails = [first + index * MAIL_SIZE for index in range(MAILBOX_SIZE)]
    return [game.read_u16(mail + 12) for mail in mails if game.read_u8(mail)]


def check_mailbox(game: Game) -> None:
    game.emulator.savestate.load_file(str(TOWN_STATE))
    game.run(10)
    fill_mailbox(game, PIDGEY, RATTATA)
    with in_place_of_others(game, MAILBOX_FUNCTIONS):
        press_all(game, "A A")
        game.screenshot(SHOTS / "check_jobs_mail_actions.png")
        found = [text for text in mailbox_items(game)]
        check(f"a job in the mailbox can be deleted ({found})", found == ["Accept", "Delete", "Info"])
        press_all(game, "UP A")
        game.screenshot(SHOTS / "check_jobs_mail_question.png")
        check("it asks first", mailbox_state(game) == MAILBOX_CONFIRM)
        press_all(game, "A")
        check("the question starts on No, which keeps the job", mailbox(game) == [PIDGEY, RATTATA] and mailbox_state(game) == MAILBOX_LIST_AGAIN)
        press_all(game, "A UP A B")
        check("B keeps it too", mailbox(game) == [PIDGEY, RATTATA] and mailbox_state(game) == MAILBOX_LIST_AGAIN)
        press_all(game, "A UP A UP A")
        check(f"Yes deletes that job and no other ({mailbox(game)})", mailbox(game) == [RATTATA])
        check("and goes back to the list", mailbox_state(game) == MAILBOX_LIST_AGAIN)
        check("no job was accepted", not any(job_states(game)))
        press_all(game, "A UP A UP A")
        check("deleting the last one goes back to the mailbox's own menu", mailbox(game) == [] and mailbox_state(game) == MAILBOX_MAIN)

    fill_mailbox(game, PIDGEY)
    with in_place_of_others(game, MAILBOX_FUNCTIONS):
        press_all(game, "A A UP UP A")
        check(f"a job can still be accepted ({job_states(game)})", mailbox(game) == [] and sum(map(bool, job_states(game))) == 1)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(FIRST_FLOOR_STATE))
    check_stairs(game)
    check_leaving(game)
    game.emulator.memory.register_exec(DISPLAY_YES_NO, None)
    game.emulator.savestate.load_file(str(FIRST_FLOOR_STATE))
    game.clear_dungeon()
    game.walk_to_team_base()
    check("the game was saved", game.save_at_bed())
    continue_on_map(game, TEAM_BASE_MAP, lambda: finish_base(game))
    game.emulator.savestate.save_file(str(TOWN_STATE))
    check_mailbox(game)
    finish()


if __name__ == "__main__":
    main()
