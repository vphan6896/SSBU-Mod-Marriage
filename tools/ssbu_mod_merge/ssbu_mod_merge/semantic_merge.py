from __future__ import annotations

import copy
import json
import re
import subprocess
import xml.etree.ElementTree as ET
import zlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .scanner import decode_xml, digest, xmsbt_entries


DUMMY_VALUES = {"dummy", "0x054ff4f23f"}


def hash40(value: str) -> str:
    encoded = value.encode("utf-8")
    number = (len(encoded) << 32) | (zlib.crc32(encoded) & 0xFFFFFFFF)
    return f"0x{number:010X}"


def normalize_hash(value: str) -> str:
    if value.lower().startswith("0x"):
        return f"0x{int(value, 16):010X}"
    return hash40(value)


def node_identity(node: ET.Element) -> str:
    if "hash" in node.attrib:
        identity = normalize_hash(node.attrib["hash"])
    elif "index" in node.attrib:
        identity = node.attrib["index"]
    else:
        identity = ""
    return f"{node.tag}[{identity}]"


def leaf_nodes(root: ET.Element) -> dict[str, ET.Element]:
    result: dict[str, ET.Element] = {}

    def walk(node: ET.Element, parent: str = "") -> None:
        path = f"{parent}/{node_identity(node)}"
        if not list(node):
            text = (node.text or "").strip()
            if text.lower() not in DUMMY_VALUES:
                result[path] = node
        for child in node:
            walk(child, path)

    walk(root)
    return result


def all_nodes(root: ET.Element) -> dict[str, ET.Element]:
    result: dict[str, ET.Element] = {}

    def walk(node: ET.Element, parent: str = "") -> None:
        path = f"{parent}/{node_identity(node)}"
        result[path] = node
        for child in node:
            walk(child, path)

    walk(root)
    return result


def xml_values(root: ET.Element) -> dict[str, str]:
    integer_tags = {"byte", "sbyte", "short", "ushort", "int", "uint", "long", "ulong"}
    result: dict[str, str] = {}
    for path, node in leaf_nodes(root).items():
        value = (node.text or "").strip()
        if node.tag in integer_tags:
            value = str(int(value, 10))
        elif node.tag == "bool":
            value = value.lower()
        result[path] = value
    return result


def binary_delta(base: ET.Element, modified: ET.Element) -> dict[str, str]:
    base_values = xml_values(base)
    return {path: value for path, value in xml_values(modified).items() if base_values.get(path) != value}


def merge_assignments(assignments: list[tuple[str, dict[str, str]]]) -> tuple[dict[str, str], dict[str, list[dict[str, str]]]]:
    grouped: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for source, values in assignments:
        for key, value in values.items():
            grouped[key].append((source, value))
    merged: dict[str, str] = {}
    conflicts: dict[str, list[dict[str, str]]] = {}
    for key, edits in grouped.items():
        distinct = {value for _, value in edits}
        if len(distinct) == 1:
            merged[key] = edits[-1][1]
        else:
            conflicts[key] = [{"source": source, "value": value} for source, value in edits]
    return merged, conflicts


def write_xmsbt(values: dict[str, str], path: Path) -> None:
    root = ET.Element("xmsbt")
    for label, value in sorted(values.items()):
        entry = ET.SubElement(root, "entry", {"label": label})
        ET.SubElement(entry, "text").text = value
    ET.indent(root, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(path, encoding="utf-16", xml_declaration=True)


def remove_xmsbt_labels(source: Path, output: Path, labels: set[str]) -> int:
    root = decode_xml(source)
    removed = 0
    for entry in list(root.findall("entry")):
        if entry.attrib.get("label") in labels:
            root.remove(entry)
            removed += 1
    ET.indent(root, space="  ")
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(output, encoding="utf-16", xml_declaration=True)
    return removed


def write_full_prc_xml(
    base: ET.Element, values: dict[str, str], templates: dict[str, ET.Element], path: Path
) -> None:
    result = copy.deepcopy(base)
    nodes = leaf_nodes(result)
    missing = sorted(set(values) - set(nodes))
    parents = all_nodes(result)
    for key in missing:
        parent_path = key.rsplit("/", 1)[0]
        if key not in templates or parent_path not in parents:
            raise ValueError(f"Patch address cannot be inserted into clean PRC: {key}")
        inserted = copy.deepcopy(templates[key])
        if "hash" in inserted.attrib:
            inserted.attrib["hash"] = normalize_hash(inserted.attrib["hash"])
        parents[parent_path].append(inserted)
    nodes = leaf_nodes(result)
    for key, value in values.items():
        node = nodes[key]
        node.text = normalize_hash(value) if node.tag == "hash40" and not value.lower().startswith("0x") else value
    ET.indent(result, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(result).write(path, encoding="utf-8", xml_declaration=True)


def run_checked(command: list[str]) -> None:
    completed = subprocess.run(command, check=False)
    if completed.returncode:
        raise RuntimeError(f"Command failed ({completed.returncode}): {command}")


def safe_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


@dataclass
class ToolPaths:
    dotnet: str
    msbt_dll: Path
    paramxml: Path


def convert_msbt(tool: ToolPaths, source: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.unlink(missing_ok=True)
    run_checked([tool.dotnet, str(tool.msbt_dll), str(source), str(output)])
    if not output.is_file():
        raise RuntimeError(f"MSBT converter did not create output: {output}")


def convert_prc(tool: ToolPaths, source: Path, output: Path, assemble: bool = False) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.unlink(missing_ok=True)
    run_checked([str(tool.paramxml), str(source), "-a" if assemble else "-d", "-o", str(output)])
    if not output.is_file():
        raise RuntimeError(f"ParamXML did not create output: {output}")


def build_semantic_outputs(mods_root: Path, base_root: Path, output_root: Path, tools: ToolPaths) -> dict[str, object]:
    work = output_root / "conversion"
    merged_root = output_root / "merged"
    base_msbt = next(base_root.rglob("msg_name.msbt"))
    base_prc = next(base_root.rglob("ui_chara_db.prc"))

    base_msbt_json = work / "msbt" / "clean.json"
    convert_msbt(tools, base_msbt, base_msbt_json)
    base_strings = {e["label"]: e["value"] for e in json.loads(base_msbt_json.read_text(encoding="utf-8"))["strings"]}

    msbt_inputs: list[tuple[str, dict[str, str]]] = []
    msbt_sources: list[dict[str, str]] = []
    for mod in sorted((p for p in mods_root.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
        for patch in mod.rglob("msg_name.xmsbt"):
            values = xmsbt_entries(patch)
            msbt_inputs.append((mod.name, values))
            msbt_sources.append({"mod": mod.name, "path": str(patch), "sha256": digest(patch), "kind": "xmsbt"})
        for binary in mod.rglob("msg_name.msbt"):
            converted = work / "msbt" / f"{safe_name(mod.name)}.json"
            convert_msbt(tools, binary, converted)
            strings = {e["label"]: e["value"] for e in json.loads(converted.read_text(encoding="utf-8"))["strings"]}
            delta = {key: value for key, value in strings.items() if base_strings.get(key) != value}
            msbt_inputs.append((mod.name, delta))
            msbt_sources.append({"mod": mod.name, "path": str(binary), "sha256": digest(binary), "kind": "msbt_delta"})
    msbt_merged, msbt_conflicts = merge_assignments(msbt_inputs)
    if not msbt_conflicts:
        write_xmsbt(msbt_merged, merged_root / "ui" / "message" / "msg_name.xmsbt")

    base_prc_xml = work / "prc" / "clean.xml"
    convert_prc(tools, base_prc, base_prc_xml)
    base_tree = decode_xml(base_prc_xml)
    prc_inputs: list[tuple[str, dict[str, str]]] = []
    prc_sources: list[dict[str, str]] = []
    prc_templates: dict[str, ET.Element] = {}
    for mod in sorted((p for p in mods_root.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
        for extension in ("prcxml", "prcx", "prc"):
            for source in mod.rglob(f"ui_chara_db.{extension}"):
                if extension == "prcxml":
                    tree = decode_xml(source)
                    values = xml_values(tree)
                    kind = "prcxml"
                else:
                    converted = work / "prc" / f"{safe_name(mod.name)}_{extension}.xml"
                    convert_prc(tools, source, converted)
                    tree = decode_xml(converted)
                    values = binary_delta(base_tree, tree) if extension == "prc" else xml_values(tree)
                    kind = f"{extension}_decoded"
                prc_inputs.append((mod.name, values))
                prc_templates.update({key: copy.deepcopy(node) for key, node in leaf_nodes(tree).items()})
                prc_sources.append({"mod": mod.name, "path": str(source), "sha256": digest(source), "kind": kind})
    prc_merged, prc_conflicts = merge_assignments(prc_inputs)

    prc_outputs: list[dict[str, object]] = []
    if not prc_conflicts:
        variants = [("ui_chara_db.prc", prc_merged, None)]
    else:
        conflict_sources = sorted({edit["source"] for edits in prc_conflicts.values() for edit in edits})
        variants = []
        for selected in conflict_sources:
            values = dict(prc_merged)
            valid = True
            for key, edits in prc_conflicts.items():
                candidates = [edit["value"] for edit in edits if edit["source"] == selected]
                if not candidates:
                    valid = False
                    break
                values[key] = candidates[-1]
            if valid:
                variants.append((f"ui_chara_db__prefer_{safe_name(selected)}.prc", values, selected))
    for filename, values, selected in variants:
        xml_path = work / "prc" / filename.replace(".prc", ".merged.xml")
        binary_path = merged_root / "ui" / "param" / "database" / filename
        write_full_prc_xml(base_tree, values, prc_templates, xml_path)
        convert_prc(tools, xml_path, binary_path, assemble=True)
        reopened = work / "prc" / filename.replace(".prc", ".verified.xml")
        convert_prc(tools, binary_path, reopened)
        expected = xml_values(decode_xml(xml_path))
        actual = xml_values(decode_xml(reopened))
        if expected != actual:
            raise RuntimeError(f"PRC round-trip validation failed: {filename}")
        prc_outputs.append({"path": str(binary_path), "sha256": digest(binary_path), "preferred_conflict_source": selected, "verified": True})

    report = {
        "mode": "staged-generation",
        "source_writes": 0,
        "msbt": {
            "sources": msbt_sources,
            "assignment_count": len(msbt_merged),
            "conflicts": msbt_conflicts,
            "output": None if msbt_conflicts else str(merged_root / "ui" / "message" / "msg_name.xmsbt"),
        },
        "prc": {"sources": prc_sources, "conflicts": prc_conflicts, "outputs": prc_outputs},
    }
    report_path = output_root / "semantic-merge.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
