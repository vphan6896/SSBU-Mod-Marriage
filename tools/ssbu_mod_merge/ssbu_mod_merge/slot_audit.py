from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


SLOT_PATTERNS = [
    re.compile(r"(?:^|/)fighter/([^/]+)/(?:model/body|motion/body)/c(\d{2})(?:/|$)", re.I),
    re.compile(r"(?:^|/)fighter/([^/]+)/c(\d{2})(?:/|$)", re.I),
    re.compile(r"(?:^|/)ui/replace_patch/chara/chara_\d+/chara_\d+_([^/_]+)_(\d{2})\.bntx$", re.I),
    re.compile(r"(?:^|/)sound/bank/fighter_voice/vc_([^/_]+)_c(\d{2})\.", re.I),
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


def _collect_path(groups: dict[tuple[str, str], dict[str, object]], mod: str, value: str, origin: str) -> None:
    normalized = value.replace("\\", "/")
    for pattern in SLOT_PATTERNS:
        match = pattern.search(normalized)
        if match:
            fighter, slot = match.group(1).lower(), int(match.group(2))
            # Extra-slot configs commonly cite c00-c07 as source templates for
            # generated high-slot files. A low slot is a replacement only when
            # the mod actually ships a physical file at that slot path.
            if origin == "config" and slot < 8:
                return
            item = groups[(mod, fighter)]
            item["slots"].add(slot)
            item["origins"].add(origin)
            return


def audit_slots(mods_root: Path, database_xml: Path) -> dict[str, object]:
    colors = database_color_counts(database_xml)
    groups: dict[tuple[str, str], dict[str, object]] = defaultdict(lambda: {"slots": set(), "origins": set()})
    for mod_dir in sorted((p for p in mods_root.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
        for path in mod_dir.rglob("*"):
            if path.is_file():
                _collect_path(groups, mod_dir.name, path.relative_to(mod_dir).as_posix(), "physical")
        config = mod_dir / "config.json"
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

    entries = []
    for (mod, fighter), data in sorted(groups.items(), key=lambda pair: (pair[0][1], pair[0][0].lower())):
        slots = sorted(data["slots"])
        vanilla = [slot for slot in slots if slot < 8]
        extra = [slot for slot in slots if slot >= 8]
        color_num = colors.get(fighter)
        unreachable = [slot for slot in slots if color_num is not None and slot >= color_num]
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
        },
    }


def render_markdown(report: dict[str, object]) -> str:
    summary = report["summary"]
    lines = [
        "# Fighter costume-slot audit",
        "",
        f"- Fighter/mod groups: {summary['fighter_mod_groups']}",
        f"- Preserve all vanilla c00-c07 slots: {summary['preserve_all_originals']}",
        f"- Replace at least one vanilla slot: {summary['replace_vanilla_slots']}",
        f"- Potentially unreachable high-slot groups: {summary['groups_with_potentially_unreachable_slots']}",
        "",
        "| Fighter | Mod | Slots | Original skins | Installed color_num | Reachability |",
        "| --- | --- | --- | --- | ---: | --- |",
    ]
    for entry in report["entries"]:
        slots = ", ".join(f"c{s:02d}" for s in entry["slots"])
        original = "Preserved" if entry["preserves_all_original_slots"] else "Replaces " + ", ".join(f"c{s:02d}" for s in entry["vanilla_replacements"])
        unreachable = entry["potentially_unreachable_slots"]
        reachability = "OK" if not unreachable else "Check " + ", ".join(f"c{s:02d}" for s in unreachable)
        lines.append(f"| `{entry['fighter']}` | {entry['mod']} | {slots} | {original} | {entry['installed_color_num']} | {reachability} |")
    lines.extend([
        "",
        "A slot is conservatively flagged as potentially unreachable when its numeric index is not below the installed `color_num`. Runtime plugins may add their own behavior, so flagged entries require an in-game or plugin-specific check.",
    ])
    return "\n".join(lines) + "\n"
