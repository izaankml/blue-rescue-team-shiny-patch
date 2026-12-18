"""Builds the patched ROM: compiles src/, links it against the game's symbols, and applies the hooks."""

import hashlib
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

import ndspy.code
import ndspy.rom

PROJECT = Path(__file__).resolve().parent.parent
BUILD = PROJECT / "build"
BASE_ROM = PROJECT / "roms" / "baserom.nds"
PATCHED_ROM = BUILD / "blue_shiny.nds"
BASE_SHA1 = "503edef4fe6088bca00616efcac3b13da90cd105"
PATCH_ADDRESS = 0x021C3000
PORTRAITS = PROJECT / "assets" / "portraits.bin"
PORTRAIT_ARCHIVE = "monster.sbin"
PATCHED_OVERLAYS = (0, 1, 62)  # Town, dungeon, and Frigid Cavern's map
ITCM_ADDRESS = 0x01FF8000  # Fast instruction memory, filled from the main program at boot

COMPILER_FLAGS = [
    "-std=gnu11", "-Os", "-marm", "-mcpu=arm946e-s", "-mfloat-abi=soft",
    "-ffreestanding", "-fno-builtin", "-fno-tree-loop-distribute-patterns", "-fshort-enums", "-fno-common",
    "-Wall", "-Wextra", "-Werror", "-I", str(PROJECT / "include"),
]


def run(*arguments: str | Path) -> str:
    result = subprocess.run([str(argument) for argument in arguments], capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"{arguments[0]} failed:\n{result.stdout}{result.stderr}")
    return result.stdout


def compile_patch() -> tuple[bytes, int, dict[str, int]]:
    objects = []
    for source in sorted((PROJECT / "src").rglob("*.[cs]")):
        object_path = BUILD / f"{source.stem}.o"
        run("arm-none-eabi-gcc", *COMPILER_FLAGS, "-c", source, "-o", object_path)
        objects.append(object_path)
    elf_path = BUILD / "patch.elf"
    binary_path = BUILD / "patch.bin"
    division_library = run("arm-none-eabi-gcc", *COMPILER_FLAGS, "-print-libgcc-file-name").strip()
    run(
        "arm-none-eabi-ld", "-T", PROJECT / "src" / "patch.ld", PROJECT / "symbols" / "blue_us.ld",
        PROJECT / "symbols" / "blue_us_from_red.ld",
        *objects, division_library, "-Map", BUILD / "patch.map", "-o", elf_path,
    )
    run("arm-none-eabi-objcopy", "-O", "binary", "-j", ".text", elf_path, binary_path)
    symbols = {}
    for line in run("arm-none-eabi-nm", elf_path).splitlines():
        address, _, name = line.split(maxsplit=2)
        symbols[name] = int(address, 16)
    return binary_path.read_bytes(), symbols["patch_bss_end"] - symbols["patch_bss_start"], symbols


def branch(source: int, target: int, link: bool) -> int:
    offset = (target - source - 8) >> 2
    if not -0x800000 <= offset < 0x800000:
        sys.exit(f"Hook at {source:#x} cannot reach {target:#x}")
    return (0xEB000000 if link else 0xEA000000) | (offset & 0xFFFFFF)


def apply_hooks(modules: dict[str, tuple[int, bytearray]], symbols: dict[str, int]) -> int:
    hooks = [
        hook
        for hook_file in sorted((PROJECT / "symbols").glob("hooks*.toml"))
        for hook in tomllib.loads(hook_file.read_text())["hook"]
    ]
    for hook in hooks:
        ram_address, code = modules[hook["module"]]
        offset = hook["address"] - ram_address
        original = struct.unpack_from("<I", code, offset)[0]
        if original != hook["expect"]:
            sys.exit(f"{hook['purpose']}: expected {hook['expect']:#010x} at {hook['address']:#x}, found {original:#010x}")
        if hook["kind"] in ("call", "branch"):
            replacement = branch(hook["address"], symbols[hook["target"]], link=hook["kind"] == "call")
        else:
            value = hook["value"]
            replacement = symbols[value] if isinstance(value, str) else value
        struct.pack_into("<I", code, offset, replacement)
    return len(hooks)


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    base = BASE_ROM.read_bytes()
    if hashlib.sha1(base).hexdigest() != BASE_SHA1:
        sys.exit(f"{BASE_ROM} is not the USA/Australia version of Blue Rescue Team")

    patch_code, bss_size, symbols = compile_patch()
    rom = ndspy.rom.NintendoDSRom(base)
    main_code = rom.loadArm9()
    overlays = rom.loadArm9Overlays()
    static_section = main_code.sections[0]
    static_code = bytearray(static_section.data)
    itcm_section = next(section for section in main_code.sections if section.ramAddress == ITCM_ADDRESS)
    itcm_code = bytearray(itcm_section.data)
    overlay_code = {number: bytearray(overlays[number].data) for number in PATCHED_OVERLAYS}

    hook_count = apply_hooks(
        {
            "arm9": (static_section.ramAddress, static_code),
            "itcm": (itcm_section.ramAddress, itcm_code),
            **{f"overlay{number}": (overlays[number].ramAddress, code) for number, code in overlay_code.items()},
        },
        symbols,
    )

    static_section.data = bytes(static_code)
    itcm_section.data = bytes(itcm_code)
    main_code.sections.append(ndspy.code.MainCodeFile.Section(patch_code, PATCH_ADDRESS, bss_size))
    rom.arm9 = bytes(main_code.save())
    for number, code in overlay_code.items():
        rom.files[overlays[number].fileID] = bytes(code)
    # The archive's own index stays as it is. src/portraits.c finds what lies after the original files.
    rom.setFileByName(PORTRAIT_ARCHIVE, rom.getFileByName(PORTRAIT_ARCHIVE) + PORTRAITS.read_bytes())
    PATCHED_ROM.write_bytes(rom.save())
    print(f"{PATCHED_ROM.name}: {len(patch_code)} bytes of code, {bss_size} bytes of variables, {hook_count} hooks")


if __name__ == "__main__":
    main()
