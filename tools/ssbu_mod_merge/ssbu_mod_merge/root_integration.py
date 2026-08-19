from __future__ import annotations

import copy
import json
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import Any

from .mod_roots import effective_mod_root


RUNTIME_SUFFIXES = {".nro", ".nrs", ".lua"}
SHARED_PREFIXES = ("ui/message/", "ui/param/database/", "sound/bank/narration/")


def load_manifest(path: Path) -> dict[str, Any]:
    manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    required = {"source_character", "root_fighter", "mappings", "runtime_gate"}
    missing = sorted(required - manifest.keys())
    if missing:
        raise ValueError(f"Manifest is missing: {', '.join(missing)}")
    mappings = manifest["mappings"]
    if not mappings:
        raise ValueError("Manifest must contain at least one slot mapping")
    source_slots = [item["source_slot"] for item in mappings]
    target_slots = [item["target_slot"] for item in mappings]
    if len(source_slots) != len(set(source_slots)) or len(target_slots) != len(set(target_slots)):
        raise ValueError("Source and target slots must each be one-to-one")
    return manifest


def _replace_token(value: str, source: str, target: str) -> str:
    return re.sub(rf"(?<![A-Za-z0-9]){re.escape(source)}(?![A-Za-z0-9])", target, value)


def transform_string(value: str, manifest: dict[str, Any]) -> str:
    source_character = manifest["source_character"]
    root_fighter = manifest["root_fighter"]
    for mapping in manifest["mappings"]:
        value = _replace_token(value, f"c{mapping['source_slot']:02d}", f"c{mapping['target_slot']:02d}")
        source_ui = mapping.get("source_ui_index", mapping["source_slot"])
        target_ui = mapping.get("target_ui_index", mapping["target_slot"])
        value = _replace_token(
            value,
            f"{source_character}_{source_ui:02d}",
            f"{root_fighter}_{target_ui:02d}",
        )
    return value


def transform_json(value: Any, manifest: dict[str, Any]) -> Any:
    if isinstance(value, str):
        return transform_string(value, manifest)
    if isinstance(value, list):
        return [transform_json(item, manifest) for item in value]
    if isinstance(value, dict):
        return {
            transform_string(str(key), manifest): transform_json(item, manifest)
            for key, item in value.items()
        }
    return value


def _gate_path(pattern: str, manifest: dict[str, Any], mapping: dict[str, int]) -> str:
    return pattern.format(
        root_fighter=manifest["root_fighter"],
        source_character=manifest["source_character"],
        source_slot=mapping["source_slot"],
        target_slot=mapping["target_slot"],
        source_ui_index=mapping.get("source_ui_index", mapping["source_slot"]),
        target_ui_index=mapping.get("target_ui_index", mapping["target_slot"]),
    ).replace("\\", "/")


def _portrait_path(pattern: str, manifest: dict[str, Any], mapping: dict[str, int], portrait_class: int) -> str:
    return pattern.format(
        source_character=manifest["source_character"],
        root_fighter=manifest["root_fighter"],
        source_slot=mapping["source_slot"],
        target_slot=mapping["target_slot"],
        source_ui_index=mapping.get("source_ui_index", mapping["source_slot"]),
        target_ui_index=mapping.get("target_ui_index", mapping["target_slot"]),
        portrait_class=portrait_class,
    ).replace("\\", "/")


def build_root_integration_plan(mod_dir: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    root, wrapper = effective_mod_root(mod_dir)
    files = sorted(path for path in root.rglob("*") if path.is_file())
    blockers: list[str] = []
    warnings: list[str] = []
    operations: list[dict[str, str]] = []
    destinations: dict[str, str] = {}

    if not (root / "config.json").is_file():
        blockers.append("Missing config.json; added-slot paths cannot be registered safely")

    required_runtime = manifest.get("required_runtime_files", [])
    for relative in required_runtime:
        if not (root / PurePosixPath(relative)).is_file():
            blockers.append(f"Missing required runtime file: {relative}")

    gate = manifest["runtime_gate"]
    if gate.get("type") != "marker" or not gate.get("relative_pattern"):
        blockers.append("runtime_gate must declare a marker relative_pattern")
    else:
        for mapping in manifest["mappings"]:
            relative = _gate_path(gate["relative_pattern"], manifest, mapping)
            if not (root / PurePosixPath(relative)).is_file():
                blockers.append(f"Missing slot-gate marker: {relative}")

    root_wide: list[str] = []
    runtime_files: list[str] = []
    css_registering_runtime_files: list[str] = []
    shared_files: list[str] = []
    source_slot_tokens = {f"c{item['source_slot']:02d}" for item in manifest["mappings"]}
    for source in files:
        relative = source.relative_to(root).as_posix()
        destination = transform_string(relative, manifest)
        if destination in destinations:
            blockers.append(
                f"Destination collision: {destinations[destination]} and {relative} -> {destination}"
            )
        else:
            destinations[destination] = relative
        operations.append({"source": relative, "destination": destination, "action": "rewrite-json" if relative == "config.json" else "copy"})
        if source.suffix.lower() in RUNTIME_SUFFIXES:
            runtime_files.append(relative)
            runtime_bytes = source.read_bytes()
            css_registration_signatures = (
                f"ui_chara_{manifest['source_character']}".encode("ascii"),
                b"original_ui_chara_hash",
                b"color_start_index",
            )
            if all(signature in runtime_bytes for signature in css_registration_signatures):
                css_registering_runtime_files.append(relative)
        if relative.startswith(SHARED_PREFIXES):
            shared_files.append(relative)
        if any(part.endswith(";") for part in PurePosixPath(relative).parts):
            warnings.append(f"Suspicious path component ending in a semicolon: {relative}")
        normalized_parts = set(PurePosixPath(relative).parts)
        if manifest["root_fighter"] in normalized_parts and not normalized_parts.intersection(source_slot_tokens):
            root_wide.append(relative)

    portrait = manifest.get("portraits", {})
    pattern = portrait.get(
        "relative_pattern",
        "ui/replace/chara/chara_{portrait_class}/chara_{portrait_class}_{source_character}_{source_ui_index:02d}.bntx",
    )
    for mapping in manifest["mappings"]:
        for portrait_class in portrait.get("required_classes", []):
            relative = _portrait_path(pattern, manifest, mapping, portrait_class)
            path = root / PurePosixPath(relative)
            if not path.is_file():
                blockers.append(f"Missing required portrait: {relative}")
            elif b"BNTX" not in path.read_bytes()[:32]:
                warnings.append(f"Portrait does not expose a BNTX header in its first 32 bytes: {relative}")

    if not runtime_files:
        warnings.append("No .nro, .nrs, or .lua runtime file was found; confirm where the moveset logic is supplied")
    if css_registering_runtime_files:
        blockers.append(
            "Runtime appears to register a dedicated custom CSS entry; moving its assets under the root fighter will not remove the injected roster tile"
        )
    if root_wide:
        warnings.append("Fighter-wide files remain shared with the root fighter; review root_wide_files before staging")
    if shared_files:
        warnings.append("Shared UI, database, or narration files require semantic conflict review before deployment")

    stale_config_groups: list[str] = []
    if (root / "config.json").is_file():
        config = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
        groups = config.get("new-dir-files", {})
        for mapping in manifest["mappings"]:
            key = f"fighter/{manifest['root_fighter']}/c{mapping['source_slot']:02d}"
            if key in groups:
                stale_config_groups.append(key)

    return {
        "mode": "root-integration-dry-run",
        "source_writes": 0,
        "mod": mod_dir.name,
        "nested_package_root": wrapper,
        "source_character": manifest["source_character"],
        "root_fighter": manifest["root_fighter"],
        "mappings": copy.deepcopy(manifest["mappings"]),
        "safe_to_stage": not blockers,
        "blockers": sorted(set(blockers)),
        "warnings": sorted(set(warnings)),
        "runtime_files": runtime_files,
        "css_registering_runtime_files": css_registering_runtime_files,
        "shared_files": shared_files,
        "root_wide_files": root_wide,
        "stale_source_config_groups": stale_config_groups,
        "operations": operations,
        "summary": {
            "files": len(operations),
            "renamed_paths": sum(item["source"] != item["destination"] for item in operations),
            "blockers": len(set(blockers)),
            "warnings": len(set(warnings)),
        },
    }


def stage_root_integration(mod_dir: Path, output: Path, manifest: dict[str, Any], plan: dict[str, Any] | None = None) -> dict[str, Any]:
    plan = plan or build_root_integration_plan(mod_dir, manifest)
    if not plan["safe_to_stage"]:
        raise ValueError("Plan has blockers; refusing to stage")
    if output.exists():
        raise FileExistsError(f"Staging output already exists: {output}")
    root, _ = effective_mod_root(mod_dir)
    output.mkdir(parents=True)
    for operation in plan["operations"]:
        source = root / PurePosixPath(operation["source"])
        destination = output / PurePosixPath(operation["destination"])
        destination.parent.mkdir(parents=True, exist_ok=True)
        if operation["action"] == "rewrite-json":
            config = json.loads(source.read_text(encoding="utf-8-sig"))
            destination.write_text(json.dumps(transform_json(config, manifest), indent=2) + "\n", encoding="utf-8")
        else:
            shutil.copy2(source, destination)
    return {**plan, "mode": "root-integration-staged", "staging_output": output.name}


def render_root_integration_markdown(plan: dict[str, Any]) -> str:
    status = "READY TO STAGE" if plan["safe_to_stage"] else "BLOCKED"
    lines = [
        "# Root-character integration plan", "", f"Status: **{status}**", "",
        f"Custom identity: `{plan['source_character']}`", f"Root fighter: `{plan['root_fighter']}`",
        f"Files inventoried: {plan['summary']['files']}", f"Paths renamed: {plan['summary']['renamed_paths']}", "",
        "This report is a dry run. The source mod was not changed.", "",
        "## Slot mappings", "", "| Source | Target | Source UI | Target UI |", "| ---: | ---: | ---: | ---: |",
    ]
    for item in plan["mappings"]:
        lines.append(f"| c{item['source_slot']:02d} | c{item['target_slot']:02d} | {item.get('source_ui_index', item['source_slot']):02d} | {item.get('target_ui_index', item['target_slot']):02d} |")
    for title, key in (("Blockers", "blockers"), ("Warnings", "warnings"), ("Runtime files", "runtime_files"), ("Runtime files registering a custom CSS entry", "css_registering_runtime_files"), ("Shared files requiring merge review", "shared_files"), ("Root-wide files to review", "root_wide_files")):
        lines.extend(["", f"## {title}", ""])
        lines.extend([f"- `{value}`" for value in plan[key]] or ["- None"])
    lines.extend(["", "## Interpretation", "", "This workflow relocates slot-scoped assets and rewrites path strings in `config.json`. It does not rewrite binary moveset logic. The runtime marker gate must keep the custom moveset limited to the mapped costumes; otherwise the root fighter's vanilla slots may also inherit it."])
    return "\n".join(lines) + "\n"
