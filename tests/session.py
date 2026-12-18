"""Headless DS session for automated checks: boot, press buttons, tap, read memory, screenshot."""

import os
import tempfile
from pathlib import Path

# The checks show no window. Without a video driver, macOS gives the process no Dock icon.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from desmume.controls import Keys, keymask  # noqa: E402
from desmume.emulator import DeSmuME  # noqa: E402

SAVE_SIZE = 256 * 1024


class Session:
    def __init__(self, rom_path: Path) -> None:
        self.rom_path = rom_path
        self.emulator = DeSmuME()
        self.emulator.open(str(rom_path))
        self.emulator.volume_set(0)
        self.frame = 0

    def erase_save(self) -> None:
        """Replaces the cartridge save, which the emulator keeps between runs, with a blank one and restarts."""
        with tempfile.NamedTemporaryFile(suffix=".sav") as blank:
            blank.write(b"\xff" * SAVE_SIZE)
            blank.flush()
            if not self.emulator.backup.import_file(blank.name, SAVE_SIZE):
                raise RuntimeError("the emulator did not accept a blank save")
        self.emulator.reset()

    def run(self, frames: int) -> None:
        for _ in range(frames):
            self.emulator.cycle(False)
            self.frame += 1

    def press(self, *key_names: str, hold: int = 6, settle: int = 14) -> None:
        mask = 0
        for key_name in key_names:
            mask |= keymask(getattr(Keys, f"KEY_{key_name}"))
        self.emulator.input.keypad_add_key(mask)
        self.run(hold)
        self.emulator.input.keypad_rm_key(mask)
        self.run(settle)

    def tap(self, x: int, y: int, hold: int = 6, settle: int = 14) -> None:
        self.emulator.input.touch_set_pos(x, y)
        self.run(hold)
        self.emulator.input.touch_release()
        self.run(settle)

    def screenshot(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.emulator.screenshot().save(path)

    def write_u8(self, address: int, value: int) -> None:
        self.emulator.memory.write_byte(address, value)

    def write_u16(self, address: int, value: int) -> None:
        self.emulator.memory.write_short(address, value)

    def write_u32(self, address: int, value: int) -> None:
        self.emulator.memory.write_long(address, value)

    def read_u8(self, address: int) -> int:
        return self.emulator.memory.unsigned.read_byte(address)

    def read_u16(self, address: int) -> int:
        return self.emulator.memory.unsigned.read_short(address)

    def read_u32(self, address: int) -> int:
        return self.emulator.memory.unsigned.read_long(address)
