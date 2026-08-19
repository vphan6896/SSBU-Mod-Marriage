from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .mod_roots import effective_mod_root


def build_remap_plan(audit: dict[str, object], mods_root: Path) -> dict[str, object]:
    by_fighter: dict[str, list[dict[str, object]]] = defaultdict(list)
    for entry in audit["entries"]:
        by_fighter[entry["fighter"]].append(entry)

    fighter_plans: list[dict[str, object]] = []
    for fighter, entries in sorted(by_fighter.items()):
        occupied = {slot for entry in entries for slot in entry["extra_slots"]}
        mappings: list[dict[str, object]] = []
        current_color = max((entry["installed_color_num"] or 8 for entry in entries), default=8)
        for entry in sorted(entries, key=lambda item: item["mod"].lower()):
            if entry.get("classification") == "auxiliary_only":
                continue
            mod_dir, _ = effective_mod_root(mods_root / entry["mod"])
            has_config = (mod_dir / "config.json").is_file()
            for source_slot in entry["vanilla_replacements"]:
                target_slot = 8
                while target_slot in occupied:
                    target_slot += 1
                occupied.add(target_slot)
                mappings.append(
                    {
                        "mod": entry["mod"],
                        "source_slot": source_slot,
                        "target_slot": target_slot,
                        "config_action": "rewrite" if has_config else "create",
                    }
                )
        if not mappings:
            continue
        required_color = max(current_color, max(occupied) + 1)
        fighter_plans.append(
            {
                "fighter": fighter,
                "current_color_num": current_color,
                "required_color_num": required_color,
                "preexisting_extra_slots": sorted({slot for entry in entries for slot in entry["extra_slots"]}),
                "mappings": mappings,
            }
        )

    return {
        "mode": "dry-remap-plan",
        "source_writes": 0,
        "allocation_policy": "lowest free slot at or above c08, preserving every preexisting high slot",
        "fighters": fighter_plans,
        "summary": {
            "fighters_requiring_remap": len(fighter_plans),
            "slot_mappings": sum(len(plan["mappings"]) for plan in fighter_plans),
            "mods_requiring_config_rewrite": len({mapping["mod"] for plan in fighter_plans for mapping in plan["mappings"] if mapping["config_action"] == "rewrite"}),
            "mods_requiring_config_creation": len({mapping["mod"] for plan in fighter_plans for mapping in plan["mappings"] if mapping["config_action"] == "create"}),
        },
    }


def render_markdown(plan: dict[str, object]) -> str:
    summary = plan["summary"]
    lines = [
        "# Vanilla-slot remapping plan",
        "",
        "This is a dry plan. No source files were moved or edited.",
        "",
        f"- Fighters requiring remapping: {summary['fighters_requiring_remap']}",
        f"- Slot mappings: {summary['slot_mappings']}",
        f"- Mods with `config.json` requiring path rewrites: {summary['mods_requiring_config_rewrite']}",
        f"- Mods requiring a new extra-slot `config.json`: {summary['mods_requiring_config_creation']}",
        "",
        "| Fighter | Mod | Current | Proposed | color_num | Config action |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for fighter in plan["fighters"]:
        for mapping in fighter["mappings"]:
            lines.append(
                f"| `{fighter['fighter']}` | {mapping['mod']} | c{mapping['source_slot']:02d} | c{mapping['target_slot']:02d} | {fighter['current_color_num']} -> {fighter['required_color_num']} | {mapping['config_action'].title()} |"
            )
    lines.extend(
        [
            "",
            "## Application requirements",
            "",
            "Each mapping must update physical slot directories, slot-numbered UI and sound filenames, every matching `config.json` path, relevant per-slot XMSBT labels, and the fighter's `ui_chara_db` index fields plus `color_num`. Binary model and animation files are copied byte-for-byte unless a validation step proves an internal slot reference must change.",
            "",
            "Moveset-wide files outside costume directories remain shared by the base fighter and are not made independent merely by remapping costumes.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_plan(audit_path: Path, mods_root: Path, json_path: Path, markdown_path: Path) -> dict[str, object]:
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    plan = build_remap_plan(audit, mods_root)
    json_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    markdown_path.write_text(render_markdown(plan), encoding="utf-8")
    return plan
