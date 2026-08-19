"""Append one CSS character and its layout/name data to staged merged files."""

from __future__ import annotations

import argparse
import copy
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from ssbu_mod_merge.scanner import xmsbt_entries
from ssbu_mod_merge.semantic_merge import hash40, write_xmsbt


def append_record(current: Path, donor: Path, identity_hash: str, output: Path) -> int:
    tree = ET.parse(current)
    donor_tree = ET.parse(donor)
    target_list = tree.getroot().find("list")
    donor_list = donor_tree.getroot().find("list")
    if target_list is None or donor_list is None:
        raise ValueError("Expected a root list in both PRCXML files")
    matches = [
        record
        for record in donor_list.findall("struct")
        if any(node.tag == "hash40" and (node.text or "").strip().upper() == identity_hash for node in record)
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one donor record for {identity_hash}, found {len(matches)}")
    records = target_list.findall("struct")
    if any(
        any(node.tag == "hash40" and (node.text or "").strip().upper() == identity_hash for node in record)
        for record in records
    ):
        raise ValueError(f"Target already contains {identity_hash}")
    appended = copy.deepcopy(matches[0])
    appended.attrib["index"] = str(len(records))
    target_list.append(appended)
    if "size" in target_list.attrib:
        target_list.attrib["size"] = str(len(records) + 1)
    ET.indent(tree.getroot(), space="  ")
    output.parent.mkdir(parents=True, exist_ok=True)
    tree.write(output, encoding="utf-8", xml_declaration=True)
    return len(records)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--identity", required=True, help="Identity without the ui_chara_ prefix")
    parser.add_argument("--chara-current", required=True, type=Path)
    parser.add_argument("--chara-donor", required=True, type=Path)
    parser.add_argument("--chara-output", required=True, type=Path)
    parser.add_argument("--layout-current", required=True, type=Path)
    parser.add_argument("--layout-donor", required=True, type=Path)
    parser.add_argument("--layout-output", required=True, type=Path)
    parser.add_argument("--names-current", required=True, type=Path)
    parser.add_argument("--names-donor-json", required=True, type=Path)
    parser.add_argument("--names-output", required=True, type=Path)
    args = parser.parse_args()

    identity_hash = hash40(f"ui_chara_{args.identity}").upper()
    chara_index = append_record(args.chara_current, args.chara_donor, identity_hash, args.chara_output)
    layout_index = append_record(args.layout_current, args.layout_donor, identity_hash, args.layout_output)

    names = xmsbt_entries(args.names_current)
    donor = json.loads(args.names_donor_json.read_text(encoding="utf-8"))
    pattern = re.compile(rf"_{re.escape(args.identity)}$", re.IGNORECASE)
    additions = {item["label"]: item["value"] for item in donor["strings"] if pattern.search(item["label"])}
    if not additions:
        raise ValueError(f"No name labels ended in _{args.identity}")
    names.update(additions)
    write_xmsbt(names, args.names_output)
    print(json.dumps({"chara_index": chara_index, "layout_index": layout_index, "name_labels": len(additions)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
