#!/usr/bin/env python3
"""Back up and remove explicitly reviewed base-fighter-wide mod files."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path, PurePosixPath


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def validate_relative_path(value: str) -> PurePosixPath:
    path = PurePosixPath(value.replace("\\", "/"))
    if path.is_absolute() or not path.parts or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError(f"Unsafe relative path: {value}")
    return path


def classify(relative: PurePosixPath, fighter: str) -> str | None:
    parts = tuple(part.lower() for part in relative.parts)
    fighter = fighter.lower()
    if parts == ("effect", "fighter", fighter, f"ef_{fighter}.eff"):
        return "unscoped_effect_archive"
    if parts[:4] == ("effect", "fighter", fighter, "trail"):
        return "shared_trail_asset"
    if len(parts) >= 4 and parts[:2] == ("fighter", fighter) and parts[2] in ("motion", "param"):
        if not any(part.startswith("c") and part[1:].isdigit() for part in parts[3:]):
            return "fighter_wide_motion_or_param"
    return None


def build_plan(mods_root: Path, manifest: dict) -> list[dict[str, object]]:
    fighter = str(manifest["fighter"]).lower()
    plan = []
    for entry in manifest.get("remove", []):
        mod = str(entry["mod"])
        for raw_path in entry.get("paths", []):
            relative = validate_relative_path(str(raw_path))
            classification = classify(relative, fighter)
            if classification is None:
                raise ValueError(f"Path is not a recognized {fighter} base-wide override: {mod}/{relative}")
            source = mods_root / mod / Path(*relative.parts)
            if not source.is_file():
                raise FileNotFoundError(source)
            plan.append(
                {
                    "mod": mod,
                    "path": relative.as_posix(),
                    "classification": classification,
                    "bytes": source.stat().st_size,
                    "sha256": sha256(source),
                }
            )
    return plan


def apply_plan(mods_root: Path, backup_root: Path, plan: list[dict[str, object]]) -> None:
    if backup_root.exists():
        raise FileExistsError(f"Backup destination already exists: {backup_root}")
    backup_root.mkdir(parents=True)
    for entry in plan:
        relative = Path(*PurePosixPath(str(entry["path"])).parts)
        source = mods_root / str(entry["mod"]) / relative
        destination = backup_root / "mods" / str(entry["mod"]) / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        if sha256(destination) != entry["sha256"]:
            raise RuntimeError(f"Backup verification failed: {destination}")
    for entry in plan:
        relative = Path(*PurePosixPath(str(entry["path"])).parts)
        (mods_root / str(entry["mod"]) / relative).unlink()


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
    plan = build_plan(mods_root, manifest)
    result: dict[str, object] = {
        "fighter": str(manifest["fighter"]).lower(),
        "mods_root": str(mods_root),
        "files": plan,
        "total_bytes": sum(int(entry["bytes"]) for entry in plan),
        "applied": False,
    }
    if args.apply:
        if args.backup_root is None:
            parser.error("--backup-root is required with --apply")
        apply_plan(mods_root, args.backup_root.resolve(), plan)
        result["backup_root"] = str(args.backup_root.resolve())
        result["applied"] = True
    rendered = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
