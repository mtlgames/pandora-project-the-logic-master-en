"""Build the English disc from work/tree (tools/insert.py), or test a clean unpack/repack with --identity."""

import argparse
import hashlib
import shutil
import struct
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
KIT = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
CUE = ROOT / "rom/Pandora Project - The Logic Master (Japan).cue"
TRACK1 = CUE.with_name(f"{CUE.stem} (Track 01).bin")
EXE = "SLPS_003.47"
MOVIE = "STR/MOVIE000.STR"
BASE = 0x80139800
TABLE = range(0x80180958 - BASE, 0x801844B8 - BASE, 16)
RAW = 2352
BLOCK = 2048


def unpack(stage):
    # Relative paths in layout.xml let the whole project move together.
    subprocess.run([KIT / "dumpsxiso.exe", "-q", "-x", "tree", "-s", "layout.xml", CUE],
                   cwd=stage, check=True)


def read_data(stream, lba, size):
    """Read contiguous Mode 2 Form 1 payloads, skipping sync, headers and ECC."""
    data = bytearray()
    while len(data) < size:
        stream.seek(lba * RAW + 24)
        block = stream.read(BLOCK)
        if len(block) != BLOCK:
            raise ValueError(f"short sector at LBA {lba}")
        data.extend(block)
        lba += 1
    return data[:size]


def disc_files(image):
    """Map ISO paths to (LBA, byte count) from the actual Track 01 directory records."""
    files = {}

    def extent(record):
        return struct.unpack_from("<I", record, 2)[0], struct.unpack_from("<I", record, 10)[0]

    def visit(prefix, lba, size):
        data = read_data(stream, lba, size)
        pos = 0
        while pos < size:
            length = data[pos]
            if not length:  # directory records never cross a block boundary
                pos += BLOCK - pos % BLOCK
                continue
            record = data[pos:pos + length]
            pos += length
            name = record[33:33 + record[32]]
            if name in (b"\0", b"\1"):
                continue
            path = prefix + name.decode("ascii").split(";")[0]
            if record[25] & 2:
                visit(path + "/", *extent(record))
            else:
                files[path] = extent(record)

    with image.open("rb") as stream:
        pvd = read_data(stream, 16, BLOCK)
        if pvd[:7] != b"\x01CD001\x01":
            raise ValueError(f"{image}: missing ISO9660 primary volume descriptor")
        visit("", *extent(pvd[156:]))
    return files


def msf(lba):
    """CdlLOC uses three BCD bytes including the two-second lead-in."""
    minutes, tail = divmod(lba + 150, 60 * 75)
    seconds, frames = divmod(tail, 75)
    return bytes.fromhex(f"{minutes:02}{seconds:02}{frames:02}")


def cd_table(exe, original, rebuilt):
    """Retarget the 927 mode-3 entries by original MSF. See docs/re/exe-cd.md."""
    paths = {msf(lba): path for path, (lba, _) in original.items()}
    result = bytearray(exe)
    seen = set()
    for off in TABLE:
        if struct.unpack_from("<I", exe, off)[0] != 3:
            continue
        path = paths[exe[off + 12:off + 15]]
        seen.add(path)
        lba, size = rebuilt[path]
        # MOVIE000.STR counts video frames, not bytes. Keep the track byte too.
        if path != MOVIE:
            struct.pack_into("<I", result, off + 8, (size + BLOCK - 1) // BLOCK * BLOCK)
        result[off + 12:off + 15] = msf(lba)
    if len(seen) != 927 or MOVIE not in seen:
        raise ValueError(f"unexpected CD table in {EXE} ({len(seen)} distinct files)")
    return result


def pack(stage):
    image = stage / "pandora_en.bin"
    command = [KIT / "mkpsxiso.exe", "-q", "-y", "-o", image.name,
               "-c", "pandora_en.cue", "layout.xml"]
    subprocess.run(command, cwd=stage, check=True)
    original = disc_files(TRACK1)
    layout = disc_files(image)
    exe = stage / "tree" / EXE
    source = exe.read_bytes()
    updated = cd_table(source, original, layout)
    if updated != source:
        # Repack to let mkpsxiso regenerate the EXE sectors' EDC/ECC.
        exe.write_bytes(updated)
        subprocess.run(command, cwd=stage, check=True)
        if disc_files(image) != layout:
            raise ValueError("disc layout changed during CD table update")
    with image.open("rb") as stream:
        if read_data(stream, *layout[EXE]) != updated:
            raise ValueError("packed executable differs from the staged executable")
    return image


def verify_identity(image):
    """Compare every raw byte and translate split-file cue indexes to absolute frames."""
    expected = [f'FILE "{image.name}" BINARY']
    offset = tracks = 0
    digest = hashlib.sha1()
    with image.open("rb") as stream:
        for line in CUE.read_text(encoding="ascii").splitlines():
            line = line.strip()
            if line.startswith("FILE "):
                offset = stream.tell() // RAW
                track = CUE.parent / line.split('"')[1]
                tracks += 1
                with track.open("rb") as src:
                    while chunk := src.read(1024 * 1024):
                        if stream.read(len(chunk)) != chunk:
                            raise ValueError(f"repack differs from {track.name} near byte {src.tell() - len(chunk)}")
                        digest.update(chunk)
            elif line.startswith("INDEX "):
                _, number, time = line.split()
                m, s, f = map(int, time.split(":"))
                minute, tail = divmod(offset + (60 * m + s) * 75 + f, 60 * 75)
                second, frame = divmod(tail, 75)
                expected.append(f"INDEX {number} {minute:02}:{second:02}:{frame:02}")
            elif line:
                expected.append(line)
        if tracks != 14 or stream.read(1):
            raise ValueError("expected exactly 14 tracks with no trailing data")
    actual = image.with_suffix(".cue").read_text(encoding="ascii").splitlines()
    if [line.strip() for line in actual if line.strip()] != expected:
        raise ValueError("rebuilt cue differs from the original track layout")
    print(f"Identical: {tracks} tracks, {image.stat().st_size} bytes, cue indexes verified. SHA-1 {digest.hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", help="test in isolation without changing build/ or work/tree/")
    parser.add_argument("--check", action="store_true", help="read the built disc back (tools/verify.py)")
    args = parser.parse_args()
    check_rom.check()
    if args.identity:
        with staged(clean=True) as stage:
            verify_identity(pack(stage))
        return
    build_english(ROOT / "build")
    print("Built build/pandora_en.cue + .bin")
    if args.check:
        import verify
        verify.check()


@contextmanager
def staged(clean=False):
    """A temporary unpacked disc: a copy of work/tree where present, else (or if clean) a fresh unpack."""
    WORK.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        stage = Path(tmp)
        if clean or not (WORK / "tree").exists():
            unpack(stage)
        else:
            shutil.copytree(WORK / "tree", stage / "tree")
            shutil.copy2(WORK / "layout.xml", stage)
        yield stage


def write_exports(out):
    """Write strings.tsv (id<TAB>hex id for textcover.py) and text.tsv (id<TAB>group<TAB>jp<TAB>en for qa_gate/boxes)."""
    import insert
    import windows

    out.mkdir(exist_ok=True)
    strings_lines = ["# id\taddr"]
    text_lines = ["id\tgroup\tjp\ten"]
    idx = 0
    for doc in insert.script_docs():
        for e in doc["entries"]:
            if windows.is_data(e):
                continue
            idx += 1
            strings_lines.append(f"{e['id']}\t{idx:06X}")
            jp = e["jp"].replace("\n", "\\n").replace("\t", " ")
            en = (e.get("en") or "").replace("\n", "\\n").replace("\t", " ")
            for alias, grp in windows.assignments(e):
                text_lines.append(f"{alias}\t{grp}\t{jp}\t{en}")
    (out / "strings.tsv").write_text("\n".join(strings_lines) + "\n", encoding="utf8", newline="\n")
    (out / "text.tsv").write_text("\n".join(text_lines) + "\n", encoding="utf8", newline="\n")


def build_english(out):
    """Write pandora_en.cue + .bin (plus strings.tsv and text.tsv) into out and return the image's path."""
    import insert  # insert imports this module
    with staged() as stage:
        insert.insert(stage / "tree")
        image = pack(stage)
        out.mkdir(exist_ok=True)
        for path in (image, image.with_suffix(".cue")):
            path.replace(out / path.name)
    write_exports(out)
    return out / image.name


if __name__ == "__main__":
    main()
