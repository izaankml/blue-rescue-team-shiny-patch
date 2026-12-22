"""Writes the patch file for players, from the original ROM and the last build, and a zip to publish.

    python tools/make_patch.py

The file is in the BPS format, which patchers for ROMs can apply. It holds instructions to copy parts
of the player's own ROM, the bytes the patch adds or changes, and checksums of both ROMs.
The zip holds the patch file with the README and the credits of the portraits' artists.
"""

import hashlib
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path

import ndspy.rom

from build import BASE_ROM, BASE_SHA1, BUILD, PATCHED_ROM, PROJECT

RELEASE = BUILD / "release"
VERSION_HEADER = PROJECT / "include" / "version.h"
# The artists' license asks for their names wherever the portraits are shared.
DOCUMENTS = (PROJECT / "README.md", PROJECT / "assets" / "PORTRAIT_CREDITS.md")

SOURCE_READ, TARGET_READ, SOURCE_COPY, TARGET_COPY = 0, 1, 2, 3
FOOTER_SIZE = 12
COMPARED_AT_ONCE = 1 << 16
# Shorter matches cost more to describe than to store.
SHORTEST_COPY = 8


def patch_version() -> str:
    version = re.search(r'PATCH_VERSION "([^"]+)"', VERSION_HEADER.read_text())
    if version is None:
        sys.exit(f"{VERSION_HEADER} has no version")
    return version[1]


def encode_number(number: int) -> bytes:
    encoded = bytearray()
    while True:
        low_bits = number & 0x7F
        number >>= 7
        if number == 0:
            encoded.append(0x80 | low_bits)
            return bytes(encoded)
        encoded.append(low_bits)
        number -= 1


def decode_number(data: bytes, position: int) -> tuple[int, int]:
    """Gives the number and the position after it."""
    number, place = 0, 1
    while True:
        byte = data[position]
        position += 1
        number += (byte & 0x7F) * place
        if byte & 0x80:
            return number, position
        place <<= 7
        number += place


def encode_offset(offset: int) -> bytes:
    return encode_number(abs(offset) << 1 | (offset < 0))


def file_offsets(rom: bytes) -> list[int]:
    table, size = struct.unpack_from("<II", rom, 0x48)
    return [struct.unpack_from("<I", rom, table + entry)[0] for entry in range(0, size, 8)]


def moves_between(source: bytes, target: bytes) -> list[int]:
    """How far parts of the ROM moved, as differences to add to a position in the target."""
    moves = {0}
    for source_offset, target_offset in zip(file_offsets(source), file_offsets(target)):
        moves.add(source_offset - target_offset)
    return sorted(moves, key=abs)


def match_length(source: bytes, source_position: int, target: bytes, target_position: int) -> int:
    """How many bytes are the same from the two positions on, or 0 if they are too few to copy."""
    if source_position < 0:
        return 0
    start = source[source_position:source_position + SHORTEST_COPY]
    if not target.startswith(start, target_position):
        return 0
    length = 0
    while True:
        source_part = source[source_position + length:source_position + length + COMPARED_AT_ONCE]
        target_part = target[target_position + length:target_position + length + COMPARED_AT_ONCE]
        size = min(len(source_part), len(target_part))
        if size == 0:
            return length
        if source_part[:size] != target_part[:size]:
            differences = int.from_bytes(source_part[:size], "little") ^ int.from_bytes(target_part[:size], "little")
            first_different_bit = (differences & -differences).bit_length() - 1
            return length + first_different_bit // 8
        length += size


def filler_length(target: bytes, position: int) -> int:
    """How often the byte before the position repeats from there on, or 0 if it is too few to copy."""
    previous_byte = target[max(position - 1, 0):position]
    if not previous_byte or not target.startswith(previous_byte * SHORTEST_COPY, position):
        return 0
    length = 0
    filler = previous_byte * COMPARED_AT_ONCE
    while True:
        part = target[position + length:position + length + COMPARED_AT_ONCE]
        if part != filler:
            return length + len(part) - len(part.lstrip(filler[:1]))
        length += len(part)


def create_patch(source: bytes, target: bytes) -> tuple[bytes, int]:
    """Gives the patch and how many of the target's bytes it stores."""
    moves = moves_between(source, target)
    patch = bytearray(b"BPS1" + encode_number(len(source)) + encode_number(len(target)) + encode_number(0))
    stored_bytes = 0
    copy_position = 0  # Where the last copy from the source ended
    filler_position = 0  # Where the last copy within the target ended
    position = 0
    new_bytes_start = 0

    def store_new_bytes() -> None:
        nonlocal stored_bytes
        count = position - new_bytes_start
        if count > 0:
            patch.extend(encode_number((count - 1) << 2 | TARGET_READ))
            patch.extend(target[new_bytes_start:position])
            stored_bytes += count

    while position < len(target):
        length, move = max(
            ((match_length(source, position + move, target, position), move) for move in moves),
            key=lambda match: match[0],
        )
        repeats = filler_length(target, position)
        if max(length, repeats) < SHORTEST_COPY:
            position += 1
            continue
        store_new_bytes()
        if repeats > length:
            patch.extend(encode_number((repeats - 1) << 2 | TARGET_COPY))
            patch.extend(encode_offset(position - 1 - filler_position))
            filler_position = position - 1 + repeats
            length = repeats
        elif move == 0:
            patch.extend(encode_number((length - 1) << 2 | SOURCE_READ))
        else:
            patch.extend(encode_number((length - 1) << 2 | SOURCE_COPY))
            patch.extend(encode_offset(position + move - copy_position))
            copy_position = position + move + length
        position += length
        new_bytes_start = position
    store_new_bytes()

    patch.extend(struct.pack("<II", zlib.crc32(source), zlib.crc32(target)))
    patch.extend(struct.pack("<I", zlib.crc32(patch)))
    return bytes(patch), stored_bytes


def apply_patch(source: bytes, patch: bytes) -> bytes:
    _, position = decode_number(patch, 4)
    target_size, position = decode_number(patch, position)
    metadata_size, position = decode_number(patch, position)
    position += metadata_size
    target = bytearray()
    copy_position = 0
    filler_position = 0
    while position < len(patch) - FOOTER_SIZE:
        instruction, position = decode_number(patch, position)
        kind, length = instruction & 3, (instruction >> 2) + 1
        if kind == SOURCE_READ:
            target += source[len(target):len(target) + length]
        elif kind == TARGET_READ:
            target += patch[position:position + length]
            position += length
        else:
            encoded_offset, position = decode_number(patch, position)
            offset = -(encoded_offset >> 1) if encoded_offset & 1 else encoded_offset >> 1
            if kind == SOURCE_COPY:
                copy_position += offset
                target += source[copy_position:copy_position + length]
                copy_position += length
            else:
                filler_position += offset
                # One byte at a time, because a copy may reach into what it has just written.
                for index in range(filler_position, filler_position + length):
                    target.append(target[index])
                filler_position += length
    if len(target) != target_size:
        sys.exit(f"The patch gives {len(target)} bytes in place of {target_size}")
    return bytes(target)


def check_rom(rom: bytes) -> None:
    """Confirms that the header and every file of the ROM can be read."""
    files = ndspy.rom.NintendoDSRom(rom).files
    if not files:
        sys.exit("The patched ROM has no files")


def write_release_zip(patch_file: Path) -> Path:
    """Packs the patch file with its documents, which keep their folders so the links between them work."""
    release_zip = patch_file.with_suffix(".zip")
    with zipfile.ZipFile(release_zip, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(patch_file, patch_file.name)
        for document in DOCUMENTS:
            archive.write(document, document.relative_to(PROJECT))
    return release_zip


def main() -> None:
    source, target = BASE_ROM.read_bytes(), PATCHED_ROM.read_bytes()
    if hashlib.sha1(source).hexdigest() != BASE_SHA1:
        sys.exit(f"{BASE_ROM} is not the USA/Australia version of Blue Rescue Team")
    patch, stored_bytes = create_patch(source, target)
    result = apply_patch(source, patch)
    if result != target:
        sys.exit("Applying the patch does not give the built ROM")
    check_rom(result)

    RELEASE.mkdir(parents=True, exist_ok=True)
    patch_file = RELEASE / f"shiny-patch-plus-blue-v{patch_version()}.bps"
    patch_file.write_bytes(patch)
    release_zip = write_release_zip(patch_file)
    print(f"{patch_file.relative_to(PROJECT)}: {len(patch)} bytes, {stored_bytes} of them new or changed ROM contents")
    print(f"{release_zip.relative_to(PROJECT)}: the patch file, the README, and the portrait credits, to publish")
    print(f"Original ROM: CRC32 {zlib.crc32(source):08X}, SHA-1 {hashlib.sha1(source).hexdigest()}")
    print(f"Patched ROM:  CRC32 {zlib.crc32(target):08X}, SHA-1 {hashlib.sha1(target).hexdigest()}")


if __name__ == "__main__":
    main()
