from __future__ import annotations

import copy
from pathlib import Path

from .semantic_merge import hash40


def clone_config_slot(config: dict[str, object], fighter: str, template: int, target: int) -> dict[str, object]:
    result = copy.deepcopy(config)
    old, new = f"c{template:02d}", f"c{target:02d}"
    infos = result.setdefault("new-dir-infos", [])
    for value in list(infos):
        if f"/{old}" in value:
            cloned = value.replace(f"/{old}", f"/{new}")
            if cloned not in infos:
                infos.append(cloned)
    for section in ("new-dir-infos-base", "new-dir-files"):
        values = result.setdefault(section, {})
        for key, value in list(values.items()):
            if f"/{old}" not in key:
                continue
            new_key = key.replace(f"/{old}", f"/{new}")
            new_value = copy.deepcopy(value)
            if isinstance(new_value, list):
                new_value = [item.replace(f"/{old}/", f"/{new}/") for item in new_value]
            values[new_key] = new_value
    for section in ("share-to-vanilla", "share-to-added"):
        values = result.setdefault(section, {})
        for key, destinations in list(values.items()):
            additions = [destination.replace(f"/{old}/", f"/{new}/") for destination in destinations if f"/{old}/" in destination]
            for addition in additions:
                if addition not in destinations:
                    destinations.append(addition)
    return result


def remove_vanilla_source_file_group(config: dict[str, object], fighter: str, source_slot: int) -> bool:
    """Remove a stale vanilla-slot file bucket after its payload is reslotted.

    FighterSort retains an input config's ``new-dir-files`` bucket. When a
    c00-c07 replacement is rewritten to an added slot, leaving that bucket in
    the generated config can continue registering overrides against the
    original vanilla costume even though the physical files were moved.
    """
    if not 0 <= source_slot <= 7:
        raise ValueError(f"Expected a vanilla source slot, got c{source_slot:02d}")
    groups = config.setdefault("new-dir-files", {})
    return groups.pop(f"fighter/{fighter}/c{source_slot:02d}", None) is not None


def update_fighter_slot_count(xml_source: Path, fighter: str, color_num: int, added_slot: int, xml_output: Path) -> None:
    import xml.etree.ElementTree as ET

    tree = ET.parse(xml_source)
    root = tree.getroot()
    color_hash = hash40("color_num")
    record = None
    for candidate in root.find("list").findall("struct"):
        if any(node.tag == "string" and (node.text or "").strip() == fighter for node in candidate):
            record = candidate
            break
    if record is None:
        raise ValueError(f"Fighter not found in database: {fighter}")
    color = next((node for node in record if node.attrib.get("hash") == color_hash), None)
    if color is None:
        raise ValueError(f"color_num missing for fighter: {fighter}")
    color.text = str(color_num)
    for field in (f"c{added_slot:02d}_index", f"c{added_slot:02d}_group"):
        field_hash = hash40(field)
        node = next((candidate for candidate in record if candidate.attrib.get("hash") == field_hash), None)
        if node is None:
            node = ET.SubElement(record, "byte", {"hash": field_hash})
        node.text = "0"
    ET.indent(root, space="  ")
    xml_output.parent.mkdir(parents=True, exist_ok=True)
    tree.write(xml_output, encoding="utf-8", xml_declaration=True)


def ensure_fighter_slots(xml_source: Path, fighter: str, color_num: int, slots: list[int], xml_output: Path) -> None:
    """Raise a fighter's count and add the index/group metadata required by added slots."""
    import xml.etree.ElementTree as ET

    tree = ET.parse(xml_source)
    root = tree.getroot()
    record = next(
        (candidate for candidate in root.find("list").findall("struct")
         if any(node.tag == "string" and (node.text or "").strip() == fighter for node in candidate)),
        None,
    )
    if record is None:
        raise ValueError(f"Fighter not found in database: {fighter}")
    color = next((node for node in record if node.attrib.get("hash") == hash40("color_num")), None)
    if color is None:
        raise ValueError(f"color_num missing for fighter: {fighter}")
    color.text = str(max(int(color.text or 0), color_num))
    for slot_number in slots:
        for field in (f"c{slot_number:02d}_index", f"c{slot_number:02d}_group"):
            field_hash = hash40(field)
            if not any(node.attrib.get("hash") == field_hash for node in record):
                node = ET.SubElement(record, "byte", {"hash": field_hash})
                node.text = "0"
    ET.indent(root, space="  ")
    xml_output.parent.mkdir(parents=True, exist_ok=True)
    tree.write(xml_output, encoding="utf-8", xml_declaration=True)
