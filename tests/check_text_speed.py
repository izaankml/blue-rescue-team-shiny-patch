"""Checks the text speeds, and that messages about levels and tactics each need their own button press."""

from collections.abc import Callable

from desmume.controls import Keys, keymask

from checks import check, finish
from dungeon import STUB_DATA, begin_call_in_dungeon, call_in_dungeon, remove_enemies
from game import DEFAULT_SETTINGS, DUNGEON_POINTER, PATCHED_ROM, PROJECT, TEXT_SPEED_OFFSET, Game, patch_symbols

STATE = PROJECT / "build" / "check_text_speed.dst"
SHOTS = PROJECT / "build" / "shots"

NORMAL, FAST, INSTANT = range(3)
SPEED_NAMES = {NORMAL: "Normal", FAST: "Fast", INSTANT: "Instant"}

OPEN_MESSAGE = 0x0201D700
DISPLAY_DUNGEON_MESSAGE = 0x0215CD54
GRANT_GAINED_EXP = 0x0218B150
GET_LEVEL_EXP = 0x0205A8B0

# The state of the open message
MESSAGE_STATE = 0x02134244
PRINTING = (1, 2)
WAITING = (7, 8, 9)
FLAG_TIMED = 2

PAGE = ("This is a line of text\n" * 3).rstrip("\n").encode()
PAGE_LETTERS = 66
MESSAGE = b"#P".join((PAGE, PAGE, PAGE))
TEXT = STUB_DATA + 0x20
# A place in the message on the touch screen
MESSAGE_X, MESSAGE_Y = 100, 160

EXP_GAINED_OFFSET = 13
LEVEL_OFFSET, EXP_OFFSET, EXP_IN_TURN_OFFSET = 9, 0x18, 0x1C8
HAS_BAG_OFFSET = 0x64C
TOOLBOX_POINTER = 0x020EAF98
ITEM_EXISTS, JOY_SEED = 1, 74
# Each tactic comes at its own level. One of them comes at 10.
TACTIC_LEVEL = 10


class TextChecks:
    def __init__(self) -> None:
        self.game = Game(PATCHED_ROM)
        self.opened: list[str] = []
        self.is_timed = False
        self.held_mask = 0
        self.game.emulator.memory.register_exec(OPEN_MESSAGE, self.on_open)

    def on_open(self, _address: int, _size: int) -> None:
        registers = self.game.emulator.memory.register_arm9
        text = bytearray()
        while (byte := self.game.read_u8(registers.r0 + len(text))) and len(text) < 200:
            text.append(byte)
        self.opened.append(text.decode("latin-1"))
        if self.is_timed:
            flags = registers.sp + 16
            self.game.write_u16(flags, self.game.read_u16(flags) | FLAG_TIMED)

    def start(self, speed: int) -> None:
        self.release()
        self.game.emulator.savestate.load_file(str(STATE))
        self.game.run(2)
        remove_enemies(self.game)
        settings = list(DEFAULT_SETTINGS)
        settings[TEXT_SPEED_OFFSET] = speed
        self.game.write_settings(tuple(settings))
        self.opened.clear()

    def hold(self, key_name: str) -> None:
        self.held_mask = keymask(getattr(Keys, f"KEY_{key_name}"))
        self.game.emulator.input.keypad_add_key(self.held_mask)

    def release(self) -> None:
        self.game.emulator.input.keypad_rm_key(self.held_mask)
        self.game.emulator.input.touch_release()

    def state(self) -> int:
        return self.game.read_u32(MESSAGE_STATE)

    def frames_until(self, is_reached: Callable[[], bool], limit: int = 600) -> int:
        for frame in range(limit):
            if is_reached():
                return frame
            self.game.run(1)
        return limit

    def open_message(self, speed: int, waits: bool = True, timed: bool = False, held: str | None = None) -> Callable[[], bool]:
        """Opens a message of three pages, up to its first letters. A button may be held from before it opens."""
        self.start(speed)
        self.is_timed = timed
        if held is not None:
            self.hold(held)
        for offset, byte in enumerate(MESSAGE + b"\0"):
            self.game.write_u8(TEXT + offset, byte)
        has_ended = begin_call_in_dungeon(self.game, DISPLAY_DUNGEON_MESSAGE, 0, TEXT, int(waits))
        self.frames_until(lambda: bool(self.opened))
        return has_ended

    def frames_for_page(self) -> int:
        return self.frames_until(lambda: self.state() not in PRINTING)

    def check_speeds(self) -> None:
        frames = {}
        for speed in (NORMAL, FAST, INSTANT):
            self.open_message(speed)
            frames[speed] = self.frames_for_page()
        print(f"      frames for a page: {frames}")
        check("Normal writes one letter per frame", abs(frames[NORMAL] - PAGE_LETTERS) <= 6)
        check("Fast takes half as long", abs(frames[FAST] - frames[NORMAL] / 2) <= 4)
        check("Instant shows the page at once", frames[INSTANT] <= 2)

        for speed in (NORMAL, FAST, INSTANT):
            has_ended = self.open_message(speed)
            pages = 0
            for _ in range(5):
                if has_ended():
                    break
                self.frames_until(lambda: self.state() in WAITING)
                self.game.run(120)
                stays = self.state() in WAITING
                pages += stays
                self.game.press("A", hold=4, settle=30)
            check(f"{SPEED_NAMES[speed]}: each page waits for a press", pages == 3 and has_ended())

    def check_pages_without_press(self) -> None:
        def frames_to_end(speed: int) -> int:
            has_ended = self.open_message(speed, waits=False)
            return self.frames_until(has_ended, limit=500)

        check("Normal: a message that turns its own pages still does", frames_to_end(NORMAL) < 500)
        for speed in (FAST, INSTANT):
            has_ended = self.open_message(speed, waits=False)
            self.game.run(300)
            waits = self.state() in WAITING and not has_ended()
            for _ in range(2):
                self.game.press("A", hold=4, settle=60)
            check(f"{SPEED_NAMES[speed]}: its pages wait to be read, and the last one ends it", waits and has_ended())

    def check_timed(self) -> None:
        frames = {}
        for speed in (NORMAL, FAST, INSTANT):
            has_ended = self.open_message(speed, timed=True)
            frames[speed] = self.frames_until(has_ended, limit=900)
        self.is_timed = False
        print(f"      frames for a timed message: {frames}")
        check("a timed message in a scene takes as long at every speed", len(set(frames.values())) == 1 and frames[NORMAL] < 900)

    def check_held(self) -> None:
        def frames_waited(speed: int) -> list[int]:
            """How long each page waited while B was held."""
            has_ended = self.open_message(speed, held="B")
            waited = []
            for _ in range(3):
                self.frames_until(lambda: self.state() in WAITING or has_ended())
                waited.append(self.frames_until(lambda: self.state() not in WAITING, limit=200))
            self.release()
            return waited

        normal, fast, instant = (frames_waited(speed) for speed in (NORMAL, FAST, INSTANT))
        print(f"      frames a page waits while B is held: {normal} {fast} {instant}")
        check("Normal: holding B turns the pages at once", max(normal) <= 2)
        check(
            "Fast and Instant: holding B leaves each page up for half a second",
            all(28 <= frames <= 32 for frames in (*fast, *instant)),
        )

    def check_tap(self) -> None:
        for speed in (FAST, INSTANT):
            has_ended = self.open_message(speed)
            pages = 0
            for _ in range(3):
                self.frames_until(lambda: self.state() in WAITING)
                self.game.run(20)
                pages += self.state() in WAITING
                self.game.tap(MESSAGE_X, MESSAGE_Y, settle=10)
            self.game.run(20)
            check(f"{SPEED_NAMES[speed]}: each tap turns one page", pages == 3 and has_ended())

    def prepare_level(self) -> dict:
        """Puts the leader one point below the level that brings a tactic."""
        game = self.game
        leader = next(member for member in game.team() if member["leads"])
        call_in_dungeon(game, GET_LEVEL_EXP, STUB_DATA, leader["species"], TACTIC_LEVEL)
        game.write_u8(leader["info"] + LEVEL_OFFSET, TACTIC_LEVEL - 1)
        game.write_u32(leader["info"] + EXP_OFFSET, game.read_u32(STUB_DATA) - 1)
        self.opened.clear()
        return leader

    def check_held_messages(self, cause: str, has_ended: Callable[[], bool]) -> None:
        """Turns each page with a press of B that goes on into the next page, which has to stay."""
        game = self.game
        shown = []
        skipped = []
        for _ in range(40):
            if self.frames_until(lambda: self.state() in WAITING or has_ended(), limit=240) == 240 or has_ended():
                break
            page = (len(self.opened), self.state())
            game.run(150)
            if (len(self.opened), self.state()) != page:
                skipped.append(self.opened[page[0] - 1])
            if self.opened[-1] not in shown:
                shown.append(self.opened[-1])
            if "usable tactics" in self.opened[-1]:
                game.screenshot(SHOTS / f"check_text_speed_tactic_{cause.replace(' ', '_')}.png")
            self.release()
            game.run(4)
            self.hold("B")
            game.run(4)
        self.release()
        print(f"      messages from {cause}: {shown}")
        check(f"{cause}: the new level is shown", any("grew to Level" in text for text in shown))
        check(f"{cause}: holding B turns none of the messages {skipped or ''}", not skipped)
        check(f"{cause}: the new tactic waits for a press as well", any("usable tactics" in text for text in shown))

    def check_levels(self) -> None:
        game = self.game
        self.start(FAST)
        leader = self.prepare_level()
        game.write_u32(leader["info"] + EXP_IN_TURN_OFFSET, 1)
        game.write_u8(game.read_u32(DUNGEON_POINTER) + EXP_GAINED_OFFSET, 1)
        has_ended = begin_call_in_dungeon(game, GRANT_GAINED_EXP, leader["entity"])
        self.check_held_messages("exp", has_ended)

        self.start(FAST)
        leader = self.prepare_level()
        game.write_u8(game.read_u32(DUNGEON_POINTER) + HAS_BAG_OFFSET, 1)
        for offset, value in enumerate((ITEM_EXISTS, 0, JOY_SEED)):
            game.write_u8(game.read_u32(TOOLBOX_POINTER) + offset, value)
        for key in ("X", "DOWN", "A", "A", "A", "A"):
            game.press(key, hold=4, settle=40)
        self.check_held_messages("a Joy Seed", game.awaiting_move)
        check("the Joy Seed raises one level", game.read_u8(leader["info"] + LEVEL_OFFSET) == TACTIC_LEVEL)

        # Other messages may still be passed by holding B.
        has_ended = self.open_message(FAST, held="B")
        self.game.run(400)
        self.release()
        check("holding B still passes other messages", has_ended())


def main() -> None:
    checks = TextChecks()
    checks.game.start_first_dungeon()
    checks.game.emulator.savestate.save_file(str(STATE))
    checks.check_speeds()
    checks.check_pages_without_press()
    checks.check_timed()
    checks.check_held()
    checks.check_tap()
    checks.check_levels()
    symbols = patch_symbols()
    check("nothing is left waiting for a new press", not checks.game.read_u8(symbols["sNeedsNewPress"]))
    finish()


if __name__ == "__main__":
    main()
