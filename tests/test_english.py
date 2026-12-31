"""A temporary English build from the dump: readback, write audit, box coverage and polish list, then broken copies
of it that the readback must refuse, and the game's own name copy run on long names."""
import io
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build
import insert
import name_entry
import verify
from windows import assignments


@pytest.fixture(scope="module")
def english(tmp_path_factory):
    if not build.CUE.exists() or not (build.KIT / "mkpsxiso.exe").exists():
        pytest.skip("original disc and mkpsxiso required")
    with tempfile.TemporaryDirectory(dir=tmp_path_factory.mktemp("english")) as tmp:  # a disc: don't keep it
        image = build.build_english(Path(tmp))
        verify.check(image)  # readback, write audit, required patches, Japanese cells, movie, audio, polish
        listing, built_listing = build.disc_files(build.TRACK1), build.disc_files(image)
        original = verify.read_files(build.TRACK1, listing)
        yield {"image": image, "listing": listing, "built_listing": built_listing, "original": original,
               "built": verify.read_files(image, built_listing), "plan": insert.plan(original.__getitem__)}


def refused(english, path, data, match, plan=None):
    with pytest.raises(ValueError, match=match):
        verify.check_files(english["original"], {**english["built"], path: bytes(data)}, english["listing"],
                           english["built_listing"], plan or english["plan"])


def flipped(english, path, offset):
    data = bytearray(english["built"][path])
    data[offset] ^= 1
    return data


def reverted(english, path, spans):
    data, old = bytearray(english["built"][path]), english["original"][path]
    for off, n in spans:
        data[off:off + n] = old[off:off + n]
    return data


def test_omitted_name_entry_patch_is_refused(english):
    path = "DAT/SC06.DAT"
    refused(english, path, reverted(english, path, name_entry.spans(english["original"][path])), "required patch")


def test_reverted_default_unit_name_is_refused(english):
    for path, off in (("MDL/U000/ANM000.DAT", insert.ANM_DEFAULT_OP + 3), ("DAT/SC16.DAT", 0x09FD)):
        refused(english, path, reverted(english, path, [(off, 2)]), "differing bytes|wrote|default|starter")


def test_omitted_packet_counts_are_refused(english):
    path = "DAT/SC11.DAT"
    spans = [(off + 1, 4) for off, _, _ in insert.PACKETS["SC11"]]
    refused(english, path, reverted(english, path, spans), "required patch")


def test_omitted_register_patch_is_refused(english):
    data = reverted(english, build.EXE, [(min(insert.STRING_SHIFTS) - build.BASE, 4)])
    refused(english, build.EXE, data, "required patch")


@pytest.mark.parametrize("path, offset", [
    ("DAT/SC03.DAT", 0x3948),  # the third word of the packet command that stays
    ("EVE/RANK00/EVE00.DAT", 0x2D),  # the tail of a name slot, after its NUL
    (build.EXE, 0x47158),  # the mode of the first CD record
    (build.EXE, 0x1000),
])
def test_an_adjacent_byte_is_refused(english, path, offset):
    refused(english, path, flipped(english, path, offset), "differing bytes|wrote")


def test_a_japanese_cell_is_refused():
    """In a record or a name: caught by their own check even where the write audit agrees."""
    u, v, w, h, page = next(iter(verify.japanese_cells()))
    with pytest.raises(ValueError, match="Japanese"):
        verify.check_cells("record", bytes((1, 0, u, v, w, h, page, 17, 0, 3)))
    with pytest.raises(ValueError, match="Japanese"):
        verify.check_name("name", verify.NAMES.encode("あ{end}"))


def test_a_changed_movie_sector_is_refused(english):
    lba = english["built_listing"][build.MOVIE][0]
    with build.TRACK1.open("rb") as before, english["image"].open("rb") as after:
        sectors = bytearray(after.read((lba + 1) * build.RAW))  # up to the movie's first sector
        sectors[lba * build.RAW + 100] ^= 1
        with pytest.raises(ValueError, match="sector 0"):
            verify.check_movie(before, io.BytesIO(sectors), english["listing"], english["built_listing"])


def test_every_translated_string_has_a_box(tmp_path):
    lines = ["id\tgroup\tjp\ten"]
    for doc in insert.script_docs():
        for e in doc["entries"]:
            if e["en"]:
                found = assignments(e)
                assert found, f"{e['id']} has no window"
                lines += [f"{key}\t{name}\t{e['jp']}\t{e['en']}" for key, name in found]
    (tmp_path / "text.tsv").write_text("\n".join(lines) + "\n", encoding="utf8")
    boxes = {line.split("\t")[0] for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()}
    assert {line.split("\t")[1] for line in lines[1:]} <= boxes


def run_name_copy(exe, name):
    """The game's own code for the opcode that copies a unit's 20-byte name slot into a string register (8015906c's
    handler), with the next register holding a live value. Returns both registers."""
    unicorn = pytest.importorskip("unicorn")
    from unicorn import mips_const as mips
    uc = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 + unicorn.UC_MODE_LITTLE_ENDIAN)
    uc.mem_map(0, 0x200000)  # kseg0 addresses reach physical memory
    uc.mem_write(0x13A000, exe[0x800:])
    patched = exe[0x80158F40 - build.BASE:][:2] == b"\x14\x80"
    base, stride = (insert.STRINGS, insert.STRING_STRIDE) if patched else (0x801D6EF0, 16)
    at = lambda address: address & 0x1FFFFF
    task, code, stack, stop = 0x801E0000, 0x801E0100, 0x801FF000, 0x801E0200
    vm = 0x801D71F0
    uc.mem_write(at(code), bytes((2, 0, 0, 1)))  # VM operands: destination register number in r0, source index in r1
    uc.mem_write(at(vm), struct.pack("<hh", 5, 0))
    uc.mem_write(at(0x801D8362), name + b"\0")  # source slot 0
    uc.mem_write(at(base + 6 * stride), b"NEIGHBOR\0")

    def strcpy(uc, address, size, data):
        dst, src = uc.reg_read(mips.UC_MIPS_REG_A0), uc.reg_read(mips.UC_MIPS_REG_A1)
        raw = bytes(uc.mem_read(at(src), 64)).split(b"\0")[0]
        uc.mem_write(at(dst), raw + b"\0")
        uc.reg_write(mips.UC_MIPS_REG_PC, uc.reg_read(mips.UC_MIPS_REG_RA))

    uc.hook_add(unicorn.UC_HOOK_CODE, strcpy, begin=0x80166A14, end=0x80166A14)
    for reg, value in ((mips.UC_MIPS_REG_A0, task), (mips.UC_MIPS_REG_A1, code), (mips.UC_MIPS_REG_SP, stack),
                       (mips.UC_MIPS_REG_RA, stop)):
        uc.reg_write(reg, value)
    uc.emu_start(0x80158EEC, stop, count=200)
    read = lambda n: bytes(uc.mem_read(at(base + n * stride), 32)).split(b"\0")[0]
    return read(5), read(6)


@pytest.mark.parametrize("length", [15, 16, 19])
def test_a_long_name_leaves_the_next_register_alone(english, length):
    name = bytes(range(0xA3, 0xA3 + length))
    assert run_name_copy(english["built"][build.EXE], name) == (name, b"NEIGHBOR")
    old = run_name_copy(english["original"][build.EXE], name)
    assert (old[1] == b"NEIGHBOR") == (length < 16)  # what the unpatched 16-byte registers do
