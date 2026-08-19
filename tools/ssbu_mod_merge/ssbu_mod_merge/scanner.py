from __future__ import annotations

import copy
import hashlib
import json
import re
import shutil
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from .mod_roots import effective_mod_root


KNOWN_FILES = {
    "ui/param/database/ui_chara_db.prc": "prc_binary",
    "ui/param/database/ui_chara_db.prcxml": "prcxml_patch",
    "ui/param/database/ui_chara_db.prcx": "prcx_patch",
    "ui/message/msg_name.msbt": "msbt_binary",
    "ui/message/msg_name.xmsbt": "xmsbt_patch",
    "sound/bank/narration/vc_narration_characall.nus3audio": "nus3audio",
    "sound/bank/narration/vc_narration_characall+us_en.nus3audio": "nus3audio",
}

BASE_NAMES = {
    "ui_chara_db.prc",
    "msg_name.msbt",
    "vc_narration_characall.nus3audio",
    "vc_narration_characall+us_en.nus3audio",
}


@dataclass(frozen=True)
class ModFile:
    mod: str
    path: str
    kind: str
    size: int
    sha256: str
    source: str


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def normalized_relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix().lower()


def scan_mods(mods_root: Path) -> list[ModFile]:
    found: list[ModFile] = []
    for mod_dir in sorted((p for p in mods_root.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
        asset_root, _ = effective_mod_root(mod_dir)
        for path in asset_root.rglob("*"):
            if not path.is_file():
                continue
            relative = normalized_relative(path, asset_root)
            kind = KNOWN_FILES.get(relative)
            if kind is None:
                continue
            found.append(
                ModFile(
                    mod=mod_dir.name,
                    path=relative,
                    kind=kind,
                    size=path.stat().st_size,
                    sha256=digest(path),
                    source=str(path),
                )
            )
    return found


def scan_base(base_root: Path) -> dict[str, dict[str, object]]:
    result: dict[str, dict[str, object]] = {}
    for path in base_root.rglob("*"):
        if path.is_file() and path.name in BASE_NAMES:
            result[path.name] = {
                "source": str(path),
                "size": path.stat().st_size,
                "sha256": digest(path),
            }
    return result


def decode_xml(path: Path) -> ET.Element:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16")
    elif data.startswith(b"\xef\xbb\xbf"):
        text = data.decode("utf-8-sig")
    elif data[:64].count(b"\x00") > 8:
        text = data.decode("utf-16")
    else:
        text = data.decode("utf-8-sig")
    # Several released mods have an XML declaration that disagrees with the
    # actual BOM. Once decoded, the declaration is metadata we no longer need.
    text = re.sub(r"^\s*<\?xml[^?]*\?>", "", text, count=1, flags=re.IGNORECASE)
    return ET.fromstring(text)


def xmsbt_entries(path: Path) -> dict[str, str]:
    root = decode_xml(path)
    entries: dict[str, str] = {}
    for entry in root.findall(".//entry"):
        label = entry.attrib.get("label")
        if not label:
            continue
        text_node = entry.find("text")
        entries[label] = "" if text_node is None else "".join(text_node.itertext())
    return entries


def _semantic_xml_walk(node: ET.Element, prefix: str = "") -> Iterable[tuple[str, str]]:
    identity = node.attrib.get("hash") or node.attrib.get("index") or ""
    here = f"{prefix}/{node.tag}[{identity}]"
    children = list(node)
    text = (node.text or "").strip()
    if not children and text and text.lower() != "dummy":
        yield here, text
    for child in children:
        yield from _semantic_xml_walk(child, here)


def prcxml_assignments(path: Path) -> dict[str, str]:
    return dict(_semantic_xml_walk(decode_xml(path)))


def semantic_patch_analysis(files: list[ModFile]) -> tuple[list[dict[str, object]], list[dict[str, str]]]:
    assignments: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    errors: list[dict[str, str]] = []
    for item in files:
        source = Path(item.source)
        try:
            if item.kind == "xmsbt_patch":
                values = xmsbt_entries(source)
            elif item.kind == "prcxml_patch":
                values = prcxml_assignments(source)
            else:
                continue
        except (ET.ParseError, UnicodeError, OSError) as error:
            errors.append({"mod": item.mod, "path": item.path, "error": str(error)})
            continue
        for key, value in values.items():
            assignments[(item.kind, key)].append((item.mod, value))

    conflicts: list[dict[str, object]] = []
    for (kind, key), edits in sorted(assignments.items()):
        distinct_values = {value for _, value in edits}
        if len(distinct_values) > 1:
            conflicts.append(
                {
                    "kind": kind,
                    "key": key,
                    "edits": [{"mod": mod, "value": value} for mod, value in edits],
                }
            )
    return conflicts, errors


def available_tools() -> dict[str, str | None]:
    names = ["nus3audio", "nus3audio.exe", "MSBTEditorCli", "MSBTEditorCli.exe", "paracobNET", "paracobNET.exe"]
    return {name: shutil.which(name) for name in names}


def build_report(mods_root: Path, base_root: Path) -> dict[str, object]:
    files = scan_mods(mods_root)
    grouped: dict[str, list[ModFile]] = defaultdict(list)
    for item in files:
        grouped[item.path].append(item)

    collisions: list[dict[str, object]] = []
    for path, items in sorted(grouped.items()):
        if len(items) < 2:
            continue
        identical = len({item.sha256 for item in items}) == 1
        patch_only = all(item.kind in {"prcxml_patch", "prcx_patch", "xmsbt_patch"} for item in items)
        collisions.append(
            {
                "path": path,
                "classification": (
                    "identical_duplicate" if identical else "mergeable_patch_set" if patch_only else "full_replacement_collision"
                ),
                "mods": [item.mod for item in items],
            }
        )

    base_files = scan_base(base_root)
    missing_base = sorted(BASE_NAMES - set(base_files))
    semantic_conflicts, parse_errors = semantic_patch_analysis(files)
    return {
        "mode": "dry-run",
        "write_operations": 0,
        "mods_root": str(mods_root),
        "base_root": str(base_root),
        "base_files": base_files,
        "missing_base_files": missing_base,
        "files": [asdict(item) for item in files],
        "collisions": collisions,
        "semantic_patch_conflicts": semantic_conflicts,
        "parse_errors": parse_errors,
        "external_tools": available_tools(),
        "summary": {
            "relevant_files": len(files),
            "file_level_collisions": len(collisions),
            "semantic_patch_conflicts": len(semantic_conflicts),
            "parse_errors": len(parse_errors),
            "full_binary_replacements": sum(item.kind in {"prc_binary", "msbt_binary", "nus3audio"} for item in files),
        },
    }


def write_json(report: dict[str, object], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def redact_report_paths(report: dict[str, object]) -> dict[str, object]:
    """Return a shareable report without host filesystem or executable paths."""
    result = copy.deepcopy(report)
    result["mods_root"] = "$MODS_ROOT"
    result["base_root"] = "$CLEAN_BASE_ROOT"
    for name, item in result["base_files"].items():
        item["source"] = f"$CLEAN_BASE_ROOT/{name}"
    for item in result["files"]:
        item["source"] = f"$MODS_ROOT/{item['mod']}/{item['path']}"
    result["external_tools"] = {name: bool(path) for name, path in result["external_tools"].items()}
    return result


def render_markdown(report: dict[str, object]) -> str:
    summary = report["summary"]
    lines = [
        "# SSBU Mod Merge Dry Run",
        "",
        f"- Relevant files: {summary['relevant_files']}",
        f"- File-level collisions: {summary['file_level_collisions']}",
        f"- Semantic XML conflicts: {summary['semantic_patch_conflicts']}",
        f"- Full binary replacements: {summary['full_binary_replacements']}",
        f"- Patch parse errors: {summary['parse_errors']}",
        f"- Write operations against source data: {report['write_operations']}",
        "",
        "## Missing clean base files",
        "",
    ]
    missing = report["missing_base_files"]
    lines.extend([f"- `{name}`" for name in missing] or ["- None"])
    lines.extend(["", "## File-level collisions", ""])
    for collision in report["collisions"]:
        lines.append(f"- `{collision['path']}` — **{collision['classification']}**")
        lines.append(f"  - {', '.join(collision['mods'])}")
    if not report["collisions"]:
        lines.append("- None")
    lines.extend(["", "## Semantic XML conflicts", ""])
    for conflict in report["semantic_patch_conflicts"]:
        lines.append(f"- `{conflict['kind']}:{conflict['key']}`")
        for edit in conflict["edits"]:
            lines.append(f"  - {edit['mod']}: `{edit['value']}`")
    if not report["semantic_patch_conflicts"]:
        lines.append("- None detected")
    lines.extend(["", "## Patch parse errors", ""])
    for error in report["parse_errors"]:
        lines.append(f"- `{error['mod']}/{error['path']}`: {error['error']}")
    if not report["parse_errors"]:
        lines.append("- None")
    return "\n".join(lines) + "\n"
