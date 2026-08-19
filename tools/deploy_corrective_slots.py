"""Dry-run-first, journaled deployment of reviewed mod overlays."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def contained(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mods", required=True, type=Path)
    parser.add_argument("--overlay", required=True, type=Path, help="Tree whose first path component is a mod directory")
    parser.add_argument("--backup", required=True, type=Path)
    parser.add_argument("--apply", action="store_true", help="Perform the reviewed operations; default is dry run")
    args = parser.parse_args()
    mods, overlay, backup = args.mods.resolve(), args.overlay.resolve(), args.backup.resolve()
    if not mods.is_dir() or not overlay.is_dir() or contained(backup, mods):
        raise SystemExit("Invalid roots or backup is inside the active mods directory")
    files = [path for path in overlay.rglob("*") if path.is_file()]
    plan = []
    for path in files:
        target = mods / path.relative_to(overlay)
        source_hash = digest(path)
        target_hash = digest(target) if target.is_file() else None
        plan.append({
            "source": str(path), "target": str(target), "sha256": source_hash,
            "action": "unchanged" if target_hash == source_hash else "install",
            "original_sha256": target_hash, "status": "pending",
        })
    if not args.apply:
        print(json.dumps({"mode": "dry-run", "writes": len(plan), "operations": plan}, indent=2))
        return 0

    backup.mkdir(parents=True, exist_ok=True)
    journal_path = backup / "deployment-journal.json"
    if journal_path.is_file():
        journal = json.loads(journal_path.read_text(encoding="utf-8"))
        if Path(journal["mods_root"]).resolve() != mods or Path(journal["overlay_root"]).resolve() != overlay:
            raise SystemExit("Existing journal belongs to different roots")
    else:
        journal = {"status": "running", "mods_root": str(mods), "overlay_root": str(overlay), "operations": plan}
        journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
    for operation in journal["operations"]:
        source, target = Path(operation["source"]), Path(operation["target"])
        if not contained(target, mods):
            raise RuntimeError(f"Target escaped mods root: {target}")
        if digest(source) != operation["sha256"]:
            raise RuntimeError(f"Overlay changed after review: {source}")
        if operation["status"] in {"installed", "unchanged"}:
            continue
        if operation["action"] == "unchanged":
            operation["status"] = "unchanged"
        else:
            if operation["original_sha256"] is not None:
                saved = backup / "originals" / target.relative_to(mods)
                saved.parent.mkdir(parents=True, exist_ok=True)
                if not saved.exists():
                    if not target.is_file() or digest(target) != operation["original_sha256"]:
                        raise RuntimeError(f"Original changed before backup: {target}")
                    shutil.copy2(target, saved)
                operation["status"] = "backup_saved"
                journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            operation["status"] = "installed"
        journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
    journal["status"] = "complete"
    journal_path.write_text(json.dumps(journal, indent=2), encoding="utf-8")
    print(journal_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
