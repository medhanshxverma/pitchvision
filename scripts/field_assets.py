"""Build release packs from the preserved edition, or install verified packs offline."""
import argparse
import hashlib
import json
import os
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PARENT = "pitchvision-soccer-analytics/"
LIMIT = 48 * 1024**2
CREDITS = ("THIRD_PARTY_NOTICES.md", "docs/field/sources.md", "data/teamtrack/LICENSE.txt",
           "data/external/SKILLCORNER-LICENSE.txt")
EXPECTED = json.loads((ROOT / "configs/field-assets.json").read_text())


def groups():
    batches = [[]]
    size = 0
    for name, info in sorted(EXPECTED.items()):
        if size + info["bytes"] > LIMIT and batches[-1]:
            batches.append([])
            size = 0
        batches[-1].append(name)
        size += info["bytes"]
    return {f"pitchvision-v2.0.0-assets-{i:02d}.zip": names
            for i, names in enumerate(batches, 1)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verified(name, data):
    if len(data) != EXPECTED[name]["bytes"] or digest(data) != EXPECTED[name]["sha256"]:
        raise ValueError(f"Incorrect asset: {name}")
    return data


def archive_sources(source, stack):
    if source.is_dir():
        for directory in (source, source / PARENT):
            if (directory / "outputs").is_dir():
                return lambda name: (directory / name).read_bytes()
    files = [source] if source.is_file() else sorted(source.glob("PitchVision-*.zip"))
    locations = {}
    for archive in files:
        z = stack.enter_context(ZipFile(archive))
        for member in z.namelist():
            if member.startswith(PARENT) and member[len(PARENT):] in EXPECTED:
                locations[member[len(PARENT):]] = (z, member)
    missing = EXPECTED.keys() - locations.keys()
    if missing:
        raise ValueError(f"Missing {len(missing)} assets. Supply the full ZIP, all nine ZIPs, or the extracted directory.")
    return lambda name: locations[name][0].read(locations[name][1])


def write_member(z, path, data):
    info = ZipInfo(path, (2026, 12, 2, 0, 0, 0))
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    z.writestr(info, data, compress_type=ZIP_STORED)


def build(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack, TemporaryDirectory(dir=dest) as temp:
        stage = Path(temp)
        read = archive_sources(source, stack)
        sums = []
        for filename, members in groups().items():
            target = stage / filename
            with ZipFile(target, "w") as z:
                for name in members:
                    write_member(z, name, verified(name, read(name)))
                for name in CREDITS:
                    write_member(z, "credits/" + name, (ROOT / name).read_bytes())
            sums.append(f"{digest(target.read_bytes())}  {filename}")
        (stage / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n")
        for target in stage.iterdir():
            existing = dest / target.name
            if existing.exists() and digest(existing.read_bytes()) != digest(target.read_bytes()):
                raise ValueError(f"Conflicting existing release file: {existing}")
        for target in stage.iterdir():
            os.replace(target, dest / target.name)


def install(source):
    # The repository manifest supplies both names and checksums. ZIP member names
    # never choose a destination. Refuse symlinked paths and preserve edited files.
    with TemporaryDirectory(dir=ROOT) as temp:
        stage = Path(temp)
        for filename, members in groups().items():
            with ZipFile(source / filename) as z:
                allowed = members + ["credits/" + p for p in CREDITS]
                if sorted(z.namelist()) != sorted(allowed):
                    raise ValueError(f"Unexpected or missing members: {filename}")
                for name in members:
                    target = ROOT / name
                    if target.resolve() != target:
                        raise ValueError(f"Symlink in target: {name}")
                    if z.getinfo(name).file_size != EXPECTED[name]["bytes"]:
                        raise ValueError(f"Size mismatch: {name}")
                    value = verified(name, z.read(name))
                    if target.is_file():
                        verified(name, target.read_bytes())
                    else:
                        dest = stage / name
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(value)
        optional = ROOT / "web/data/metrica.external.js"
        optional.parent.mkdir(parents=True, exist_ok=True)
        if not optional.exists():
            with optional.open("x") as f:
                f.write("// Optional local Metrica import.\n")
        # Publish the catalog last so an interrupted first install stays in preview mode.
        for name in sorted(EXPECTED, key=lambda n: n == "web/data/index.js"):
            if (stage / name).is_file():
                target = ROOT / name
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage / name, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("original", type=Path)
    make.add_argument("destination", type=Path)
    load = commands.add_parser("install")
    load.add_argument("packs", type=Path)
    args = parser.parse_args()
    if args.command == "build":
        build(args.original, args.destination)
    else:
        install(args.packs)
    print(f"Verified {len(EXPECTED)} assets in {len(groups())} release packs.")
