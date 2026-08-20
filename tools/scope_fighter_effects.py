#!/usr/bin/env python3
"""Convert all-slot fighter effect archives into registered costume effects."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path, PurePosixPath


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest().upper()


def safe_relative(value: str) -> Path:
    parsed = PurePosixPath(value.replace("\\", "/"))
    if parsed.is_absolute() or any(part in ("", ".", "..") for part in parsed.parts):
        raise ValueError(f"Unsafe relative path: {value}")
    return Path(*parsed.parts)


def plan_entry(mods_root: Path, entry: dict) -> dict[str, object]:
    mod = str(entry["mod"])
    fighter = str(entry["fighter"]).lower()
    slots = sorted({int(slot) for slot in entry["slots"]})
    if not slots or any(slot < 0 or slot > 255 for slot in slots):
        raise ValueError(f"Invalid slots for {mod}: {slots}")
    root = mods_root / mod
    source_relative = Path("effect") / "fighter" / fighter / f"ef_{fighter}.eff"
    source = root / source_relative
    if not source.is_file():
        raise FileNotFoundError(source)
    targets = [Path("effect") / "fighter" / fighter / f"ef_{fighter}_c{slot:02d}.eff" for slot in slots]
    existing = [str(path) for path in targets if (root / path).exists()]
    if existing:
        raise FileExistsError(f"Scoped effect target already exists in {mod}: {existing}")
    drop = [safe_relative(value) for value in entry.get("drop_shared", [])]
    for relative in drop:
        if not (root / relative).is_file():
            raise FileNotFoundError(root / relative)
    return {
        "mod": mod,
        "fighter": fighter,
        "slots": slots,
        "source": source_relative.as_posix(),
        "source_sha256": digest(source),
        "targets": [path.as_posix() for path in targets],
        "drop_shared": [path.as_posix() for path in drop],
    }


def backup_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    if digest(source) != digest(destination):
        raise RuntimeError(f"Backup verification failed: {source}")


def apply_entry(mods_root: Path, backup_root: Path, entry: dict[str, object]) -> None:
    root = mods_root / str(entry["mod"])
    backup_mod = backup_root / "mods" / str(entry["mod"])
    source = root / safe_relative(str(entry["source"]))
    config = root / "config.json"
    backup_file(source, backup_mod / safe_relative(str(entry["source"])))
    if config.exists():
        backup_file(config, backup_mod / "config.json")
        config_data = json.loads(config.read_text(encoding="utf-8"))
    else:
        config_data = {}
    for raw in entry["drop_shared"]:
        relative = safe_relative(str(raw))
        backup_file(root / relative, backup_mod / relative)

    groups = config_data.setdefault("new-dir-files", {})
    for slot, raw_target in zip(entry["slots"], entry["targets"]):
        target_relative = safe_relative(str(raw_target))
        target = root / target_relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        group = f"fighter/{entry['fighter']}/c{int(slot):02d}"
        files = groups.setdefault(group, [])
        normalized = target_relative.as_posix()
        if normalized not in files:
            files.append(normalized)
    config.write_text(json.dumps(config_data, indent=2) + "\n", encoding="utf-8")
    source.unlink()
    for raw in entry["drop_shared"]:
        (root / safe_relative(str(raw))).unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mods-root", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--backup-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    mods_root = args.mods_root.resolve()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = [plan_entry(mods_root, item) for item in manifest["conversions"]]
    result: dict[str, object] = {"mods_root": str(mods_root), "conversions": entries, "applied": False}
    if args.apply:
        if args.backup_root is None:
            parser.error("--backup-root is required with --apply")
        backup_root = args.backup_root.resolve()
        if backup_root.exists():
            raise FileExistsError(f"Backup destination already exists: {backup_root}")
        backup_root.mkdir(parents=True)
        for entry in entries:
            apply_entry(mods_root, backup_root, entry)
        result["backup_root"] = str(backup_root)
        result["applied"] = True
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
