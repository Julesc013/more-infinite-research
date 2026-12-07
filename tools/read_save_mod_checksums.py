"""Read the saved mod roster or check it against a matching Factorio witness.

Treat saved data checksums as configuration evidence. Archive custody still
requires SHA-256 verification against the original input inventory.
"""

import argparse
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path
import re
import struct
import zipfile
import zlib


# Map revision and settings-file encoding are separate. The supported 2.1
# builds read the existing 2.1.23 scalar startup settings format.
SETTINGS_FORMAT_BY_MAP_VERSION = {
    (2, 0, 77, 0): "2.0.77",
    (2, 1, 23, 2): "2.1.23",
    (2, 1, 24, 1): "2.1.23",
    (2, 1, 25, 10): "2.1.23",
    (2, 1, 26, 9): "2.1.23",
}
MAP_VERSION_HEADER = struct.Struct("<4H")
HEADER_LIMIT = 128 * 1024
PREPARATION_MOD = "mir-worker-storage-preparation"
LOG_ENGINE = re.compile(rb"^\s*\d+\.\d+ [^;\r\n]+; Factorio (\d+\.\d+\.\d+) \(")
LOG_VERSION = re.compile(rb"^\s*\d+\.\d+ Loading mod (?:settings )?(.+) (\d+\.\d+\.\d+) \([^)]+\)\s*$")
LOG_CHECKSUM = re.compile(rb"^\s*\d+\.\d+ Checksum of (.+): (\d+)\s*$")


def verify_zip_members(archive, label):
    for member in archive.infolist():
        try:
            with archive.open(member) as contents:
                while contents.read(1024 * 1024):
                    pass
        except zipfile.BadZipFile as error:
            raise ValueError(f"{label} ZIP failed its CRC check for {member.filename!r}") from error


def verify_archive(path):
    with path.open("rb") as stream:
        before = file_digest(stream, "sha256").hexdigest()
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            verify_zip_members(archive, "Archive")
        stream.seek(0)
        after = file_digest(stream, "sha256").hexdigest()
        if before != after:
            raise ValueError("Archive changed during ZIP verification")
        return {"evidence": "archive-zip-crc", "archive_sha256": after}


def read_prefix(save, *, verify_zip=False):
    with zipfile.ZipFile(save) as archive:
        members = archive.infolist()
        chunks = [item for item in members
                  if item.filename.count("/") == 1 and item.filename.endswith("/level.dat0")]
        if len(chunks) != 1:
            raise ValueError("expected one root level.dat0 map chunk")
        if verify_zip:
            script_path = chunks[0].filename.rsplit("/", 1)[0] + "/script.dat"
            scripts = [item for item in members if item.filename == script_path]
            if len(scripts) != 1 or scripts[0].file_size == 0:
                raise ValueError(f"Prepared save ZIP requires one nonempty {script_path!r}")
        decoder = zlib.decompressobj()
        header = bytearray()
        with archive.open(chunks[0]) as compressed:
            while len(header) < HEADER_LIMIT and not decoder.eof:
                block = compressed.read(4096)
                if not block:
                    break
                header.extend(decoder.decompress(block, HEADER_LIMIT - len(header)))
        if verify_zip:
            verify_zip_members(archive, "Prepared save")
        return bytes(header)


def take(stream, width):
    result = stream.read(width)
    if len(result) != width:
        raise ValueError("truncated saved mod table")
    return result


def read_version(stream):
    components = []
    for _ in range(3):
        value = take(stream, 1)[0]
        if value == 255:
            value = int.from_bytes(take(stream, 2), "little")
        components.append(str(value))
    return ".".join(components)


def read_rows(header, count, base_row_prefix):
    opening = header[:4096]
    if count is None:
        marker = opening.find(base_row_prefix)
        if marker <= MAP_VERSION_HEADER.size or opening.count(base_row_prefix) != 1:
            raise ValueError("saved mod table is missing or ambiguous")
        # In these layouts the Base row begins the one-byte-count table.
        count = opening[marker - 1]
        if not 1 <= count < 255:
            raise ValueError("saved mod table row count is outside the supported range")
    else:
        signature = bytes((count,)) + base_row_prefix
        if opening.count(signature) != 1:
            raise ValueError("saved mod table is missing, ambiguous, or has a different row count")
        marker = opening.index(signature) + 1
    rows = {}
    stream = io.BytesIO(header)
    stream.seek(marker)
    for _ in range(count):
        name_length = take(stream, 1)[0]
        name = take(stream, name_length).decode("utf-8")
        if not name or name in rows:
            raise ValueError("empty or duplicate mod name in saved mod table")
        rows[name] = {
            "version": read_version(stream),
            "data_checksum": int.from_bytes(take(stream, 4), "little"),
        }
    return rows, stream.tell()


def read_configuration(path, witness, *, include_startup=False, expected_engine=None, verify_zip=False):
    count = None if witness is None else len(witness)
    if count is not None and not 1 <= count < 255:
        raise ValueError("expected a witnessed roster with 1 to 254 mods")
    with path.open("rb") as save:
        header = read_prefix(save, verify_zip=verify_zip)
        if len(header) < MAP_VERSION_HEADER.size:
            raise ValueError("truncated Factorio map version")
        map_version = MAP_VERSION_HEADER.unpack_from(header)
        settings_format = SETTINGS_FORMAT_BY_MAP_VERSION.get(map_version)
        if settings_format is None:
            raise ValueError("unsupported Factorio map version: " + ".".join(map(str, map_version)))
        engine = ".".join(map(str, map_version[:3]))
        if expected_engine is not None and engine != expected_engine:
            raise ValueError(f"save requires Factorio {engine} but witness used {expected_engine}")
        rows, roster_end = read_rows(header, count, b"\x04base" + bytes(map_version[:3]))
        if witness is not None:
            different = rows.keys() ^ witness.keys()
            for name in rows.keys() & witness.keys():
                row, observed = rows[name], witness[name]
                if (row["data_checksum"] != observed["data_checksum"]
                        or observed["version"] is not None and row["version"] != observed["version"]):
                    different.add(name)
            if different:
                raise ValueError("saved configuration differs from witness for " + ", ".join(sorted(different)))
        settings = {}
        if include_startup:
            from read_mod_settings_dat import Reader, startup_values

            # The supported maps store four bytes after the roster, then the
            # startup property tree. Some saved empty strings use size zero.
            reader = Reader(header, allow_length_zero=True)
            reader.pos = roster_end + 4
            settings["startup"] = startup_values(reader.tree())
            settings["settings_format"] = settings_format
        save.seek(0)
        return {"engine": engine, "save_sha256": file_digest(save, "sha256").hexdigest(), "mods": rows, **settings}


def inspect_save(path):
    return {"evidence": "saved-mod-roster-only", **read_configuration(path, None)}


def read_saved_startup(path, output=None, *, verify_zip=False):
    from write_mod_settings_dat import encode

    record = read_configuration(path, None, include_startup=True, verify_zip=verify_zip)
    startup = record.pop("startup")
    settings_format = record.pop("settings_format")
    data = encode(settings_format, startup)
    if settings_format != record["engine"]:
        record["settings_format"] = settings_format
    if output is not None:
        with output.open("xb") as stream:
            stream.write(data)
    evidence = "prepared-save-zip-and-startup-settings" if verify_zip else "saved-startup-settings-only"
    return {"evidence": evidence, **record,
            "startup_count": len(startup), "settings_sha256": sha256(data).hexdigest()}


def verify_save(path, witness):
    if not isinstance(witness, dict) or not 1 <= len(witness) < 255:
        raise ValueError("expected a witnessed roster with 1 to 254 mods")
    for row in witness.values():
        if (not isinstance(row, dict) or set(row) != {"version", "data_checksum"}
                or not isinstance(row["version"], str) or type(row["data_checksum"]) is not int
                or not 0 <= row["data_checksum"] < 2**32):
            raise ValueError("witness rows require a version and an unsigned 32-bit data checksum")
    if "base" not in witness:
        raise ValueError("witness must record Base")
    return read_configuration(path, witness, expected_engine=witness["base"]["version"])


def verify_save_log(path, log_path, with_preparation=False):
    checksums, versions = {}, {}
    engine = None
    digest = sha256()
    with log_path.open("rb") as log:
        for line in log:
            digest.update(line)
            if match := LOG_ENGINE.match(line):
                if engine is not None:
                    raise ValueError("expected a log from one Factorio startup")
                engine = match[1].decode("ascii")
            elif match := LOG_VERSION.match(line):
                name, version = match[1].decode("utf-8"), match[2].decode("ascii")
                if versions.setdefault(name, version) != version:
                    raise ValueError("conflicting loaded mod versions in log for " + name)
            elif match := LOG_CHECKSUM.match(line):
                name, checksum = match[1].decode("utf-8"), int(match[2])
                if name in checksums or not 0 <= checksum < 2**32:
                    raise ValueError("duplicate or invalid mod checksum in log for " + name)
                checksums[name] = checksum
    if engine is None:
        raise ValueError("expected a Factorio startup log")
    if "base" not in checksums:
        raise ValueError("the log does not contain the native mod checksums")
    # Factorio's built-in core loads data.lua but has no mod checksum row.
    unmatched_versions = versions.keys() - checksums.keys() - {"core"}
    if unmatched_versions:
        raise ValueError("unmatched loaded mod versions: " + ", ".join(sorted(unmatched_versions)))
    if with_preparation:
        if PREPARATION_MOD not in checksums:
            raise ValueError("the log must match the original selection in the requested preparation mode")
        # Only a predecessor run adds a helper absent from the protected save.
        del checksums[PREPARATION_MOD]
    # Asset-only mods can lack a Loading mod row. The save supplies those
    # versions and the preparation mod checks the complete live selection.
    witness = {name: {"version": versions.get(name), "data_checksum": checksum}
               for name, checksum in checksums.items()}
    return {**read_configuration(path, witness, expected_engine=engine), "factorio_log_sha256": digest.hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("save", type=Path, help="Protected original save ZIP")
    evidence = parser.add_mutually_exclusive_group(required=True)
    evidence.add_argument("--witness", type=Path,
                          help="JSON object keyed by mod name with version and data_checksum fields")
    evidence.add_argument("--factorio-log", type=Path, help="Startup log to compare with the saved engine, mod versions and checksums")
    evidence.add_argument("--verify-archive", action="store_true",
                          help="Check every archive member CRC and return its SHA-256")
    evidence.add_argument("--list-saved-mods", action="store_true",
                          help="List the saved versions and data checksums without a live witness")
    evidence.add_argument("--write-saved-startup", type=Path, metavar="FILE",
                          help="Write a fresh startup settings file from the protected save")
    evidence.add_argument("--inspect-saved-startup", action="store_true",
                          help="Report the saved mod roster and startup settings hash without writing a file")
    evidence.add_argument("--verify-prepared-save", action="store_true",
                          help="Require script.dat and check every ZIP member's CRC, then report the configuration")
    parser.add_argument("--with-preparation", action="store_true",
                        help="Check the startup log after enabling only the preparation mod")
    args = parser.parse_args()
    if args.with_preparation and args.factorio_log is None:
        parser.error("--with-preparation requires --factorio-log")
    try:
        if args.verify_archive:
            result = verify_archive(args.save)
        elif args.list_saved_mods:
            result = inspect_save(args.save)
        elif args.verify_prepared_save or args.inspect_saved_startup or args.write_saved_startup is not None:
            result = read_saved_startup(args.save, args.write_saved_startup, verify_zip=args.verify_prepared_save)
        elif args.factorio_log is not None:
            result = verify_save_log(args.save, args.factorio_log, args.with_preparation)
        else:
            witness = json.loads(args.witness.read_text(encoding="utf-8-sig"))
            result = verify_save(args.save, witness)
    except (OSError, ValueError, zipfile.BadZipFile, zlib.error) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
