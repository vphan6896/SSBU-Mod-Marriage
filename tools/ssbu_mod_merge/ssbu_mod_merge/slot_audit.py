from __future__ import annotations

import copy
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from .mod_roots import effective_mod_root


SLOT_PATTERNS = [
    (re.compile(r"(?:^|/)fighter/([^/]+)/(?:model/body|motion/body)/c(\d{2})(?:/|$)", re.I), "costume"),
    (re.compile(r"(?:^|/)fighter/([^/]+)/c(\d{2})(?:/|$)", re.I), "auxiliary"),
    (re.compile(r"(?:^|/)ui/(?:replace|replace_patch)/chara/chara_(\d+)/chara_\d+_([^/_]+)_(\d{2})\.bntx$", re.I), "portrait"),
    (re.compile(r"(?:^|/)sound/bank/fighter_voice/vc_([^/_]+)_c(\d{2})\.", re.I), "costume"),
]


def database_color_counts(xml_path: Path) -> dict[str, int]:
    root = ET.parse(xml_path).getroot()
    result: dict[str, int] = {}
    for record in root.find("list").findall("struct"):
        fighter = next(
            ((node.text or "").strip() for node in record if node.tag == "string" and node.attrib.get("hash") == "0x0771179CD6"),
            None,
        )
        color = next(
            ((node.text or "").strip() for node in record if node.attrib.get("hash") == "0x090CE65AE1"),
            None,
        )
        if fighter and color:
            result[fighter.lower()] = int(color)
    return result


def _collect_path(groups: dict[tuple[str, str], dict[str, object]], mod: str, value: str, origin: str, physical_path: Path | None = None) -> None:
    normalized = value.replace("\\", "/")
    for pattern, evidence in SLOT_PATTERNS:
        match = pattern.search(normalized)
        if match:
            if evidence == "portrait":
                portrait_class, fighter, slot = int(match.group(1)), match.group(2).lower(), int(match.group(3))
            else:
                portrait_class, fighter, slot = None, match.group(1).lower(), int(match.group(2))
            # Extra-slot configs commonly cite c00-c07 as source templates for
            # generated high-slot files. A low slot is a replacement only when
            # the mod actually ships a physical file at that slot path.
            if origin == "config" and slot < 8:
                return
            item = groups[(mod, fighter)]
            item["slots"].add(slot)
            item["origins"].add(origin)
            if evidence in {"costume", "portrait"}:
                item["costume_evidence"].add(slot)
            if portrait_class == 1:
                item["css_portraits"].add(slot)
                if physical_path is not None:
                    try:
                        with physical_path.open("rb") as stream:
                            header = stream.read(4)
                        if header != b"BNTX":
                            item["invalid_css_portraits"].add(slot)
                    except OSError:
                        item["invalid_css_portraits"].add(slot)
            return


def audit_slots(mods_root: Path, database_xml: Path) -> dict[str, object]:
    colors = database_color_counts(database_xml)
    groups: dict[tuple[str, str], dict[str, object]] = defaultdict(
        lambda: {"slots": set(), "origins": set(), "costume_evidence": set(), "css_portraits": set(), "invalid_css_portraits": set(), "wrapper": None}
    )
    for mod_dir in sorted((p for p in mods_root.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
        asset_root, wrapper = effective_mod_root(mod_dir)
        for path in asset_root.rglob("*"):
            if path.is_file():
                _collect_path(groups, mod_dir.name, path.relative_to(asset_root).as_posix(), "physical", path)
        config = asset_root / "config.json"
        if config.is_file():
            try:
                payload = json.loads(config.read_text(encoding="utf-8-sig"))
            except (json.JSONDecodeError, UnicodeError):
                continue

            def walk(value: object) -> None:
                if isinstance(value, str):
                    _collect_path(groups, mod_dir.name, value, "config")
                elif isinstance(value, list):
                    for child in value:
                        walk(child)
                elif isinstance(value, dict):
                    for key, child in value.items():
                        walk(key)
                        walk(child)

            walk(payload)
        for (group_mod, _), data in groups.items():
            if group_mod == mod_dir.name:
                data["wrapper"] = wrapper

    entries = []
    for (mod, fighter), data in sorted(groups.items(), key=lambda pair: (pair[0][1], pair[0][0].lower())):
        slots = sorted(data["slots"])
        vanilla = [slot for slot in slots if slot < 8]
        extra = [slot for slot in slots if slot >= 8]
        color_num = colors.get(fighter)
        unreachable = [slot for slot in slots if color_num is not None and slot >= color_num]
        costume_slots = sorted(data["costume_evidence"])
        missing_portraits = [slot for slot in costume_slots if slot not in data["css_portraits"]]
        entries.append(
            {
                "mod": mod,
                "fighter": fighter,
                "slots": slots,
                "vanilla_replacements": vanilla,
                "extra_slots": extra,
                "preserves_all_original_slots": not vanilla,
                "installed_color_num": color_num,
                "potentially_unreachable_slots": unreachable,
                "origins": sorted(data["origins"]),
                "classification": "costume" if costume_slots else "auxiliary_only",
                "nested_package_root": data["wrapper"],
                "css_portrait_slots": sorted(data["css_portraits"]),
                "missing_css_portrait_slots": missing_portraits,
                "invalid_css_portrait_slots": sorted(data["invalid_css_portraits"]),
            }
        )
    return {
        "mods_root": str(mods_root),
        "database_xml": str(database_xml),
        "vanilla_slot_range": [0, 7],
        "entries": entries,
        "summary": {
            "fighter_mod_groups": len(entries),
            "preserve_all_originals": sum(e["preserves_all_original_slots"] for e in entries),
            "replace_vanilla_slots": sum(not e["preserves_all_original_slots"] for e in entries),
            "groups_with_potentially_unreachable_slots": sum(bool(e["potentially_unreachable_slots"]) for e in entries),
            "groups_with_nested_package_roots": sum(bool(e["nested_package_root"]) for e in entries),
            "costume_groups_missing_css_portraits": sum(bool(e["missing_css_portrait_slots"]) for e in entries if e["classification"] == "costume"),
            "auxiliary_only_groups": sum(e["classification"] == "auxiliary_only" for e in entries),
        },
    }


def redact_audit_paths(report: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(report)
    result["mods_root"] = "$MODS_ROOT"
    result["database_xml"] = "$DATABASE_XML"
    return result


def render_markdown(report: dict[str, object]) -> str:
    summary = report["summary"]
    lines = [
        "# Fighter costume-slot audit",
        "",
        f"- Fighter/mod groups: {summary['fighter_mod_groups']}",
        f"- Preserve all vanilla c00-c07 slots: {summary['preserve_all_originals']}",
        f"- Replace at least one vanilla slot: {summary['replace_vanilla_slots']}",
        f"- Potentially unreachable high-slot groups: {summary['groups_with_potentially_unreachable_slots']}",
        f"- Nested package roots detected: {summary['groups_with_nested_package_roots']}",
        f"- Costume groups missing chara_1 portraits: {summary['costume_groups_missing_css_portraits']}",
        f"- Auxiliary-only groups excluded from remap planning: {summary['auxiliary_only_groups']}",
        "",
        "| Fighter | Mod | Slots | Type | CSS preview | Original skins | Installed color_num | Reachability |",
        "| --- | --- | --- | --- | --- | --- | ---: | --- |",
    ]
    for entry in report["entries"]:
        slots = ", ".join(f"c{s:02d}" for s in entry["slots"])
        original = "Preserved" if entry["preserves_all_original_slots"] else "Replaces " + ", ".join(f"c{s:02d}" for s in entry["vanilla_replacements"])
        unreachable = entry["potentially_unreachable_slots"]
        reachability = "OK" if not unreachable else "Check " + ", ".join(f"c{s:02d}" for s in unreachable)
        missing = entry["missing_css_portrait_slots"]
        preview = "OK" if not missing else "Missing " + ", ".join(f"c{s:02d}" for s in missing)
        if entry["nested_package_root"]:
            preview += f"; wrapper `{entry['nested_package_root']}`"
        lines.append(f"| `{entry['fighter']}` | {entry['mod']} | {slots} | {entry['classification']} | {preview} | {original} | {entry['installed_color_num']} | {reachability} |")
    lines.extend([
        "",
        "A slot is conservatively flagged as potentially unreachable when its numeric index is not below the installed `color_num`. Runtime plugins may add their own behavior, so flagged entries require an in-game or plugin-specific check.",
        "A CSS preview is considered present only when a slot-numbered `chara_1` file begins with the BNTX container signature. Nested package roots are reported because tools must operate relative to the effective asset root, not the outer download wrapper.",
        "Auxiliary-only groups have slot-like paths but no model, voice, or portrait evidence; they are excluded from automatic costume-remap plans.",
    ])
    return "\n".join(lines) + "\n"
