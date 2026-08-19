from __future__ import annotations

from pathlib import Path


ASSET_DIRECTORIES = {"fighter", "ui", "sound", "effect", "stream", "camera", "stage", "param"}


def effective_mod_root(mod_dir: Path) -> tuple[Path, str | None]:
    """Return a likely asset root and its wrapper name without changing the package."""
    if not mod_dir.is_dir():
        return mod_dir, None
    if any((mod_dir / name).is_dir() for name in ASSET_DIRECTORIES):
        return mod_dir, None
    children = [path for path in mod_dir.iterdir() if path.is_dir()]
    if len(children) != 1:
        return mod_dir, None
    child = children[0]
    if not any((child / name).is_dir() for name in ASSET_DIRECTORIES):
        return mod_dir, None
    return child, child.name
