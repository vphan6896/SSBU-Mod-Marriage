import tempfile
import unittest
from pathlib import Path

from ssbu_mod_merge.scanner import build_report, prcxml_assignments, xmsbt_entries
from ssbu_mod_merge.semantic_merge import binary_delta, hash40, leaf_nodes, merge_assignments, remove_xmsbt_labels, write_full_prc_xml
from ssbu_mod_merge.slot_audit import audit_slots
from ssbu_mod_merge.slot_remap_plan import build_remap_plan
from ssbu_mod_merge.slot_remap_apply import clone_config_slot, update_fighter_slot_count
import xml.etree.ElementTree as ET


class ScannerTests(unittest.TestCase):
    def test_xmsbt_utf16(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "msg_name.xmsbt"
            path.write_text('<xmsbt><entry label="hero"><text>Hero</text></entry></xmsbt>', encoding="utf-16")
            self.assertEqual({"hero": "Hero"}, xmsbt_entries(path))

    def test_xmsbt_uses_bom_when_declaration_is_wrong(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "msg_name.xmsbt"
            payload = '<?xml version="1.0" encoding="utf-8"?><xmsbt><entry label="hero"><text>Hero</text></entry></xmsbt>'
            path.write_text(payload, encoding="utf-16")
            self.assertEqual({"hero": "Hero"}, xmsbt_entries(path))

    def test_prcxml_ignores_dummy_placeholders(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ui_chara_db.prcxml"
            path.write_text(
                '<struct><list hash="db_root"><hash40 index="0">dummy</hash40>'
                '<struct index="20"><byte hash="n11_index">3</byte></struct></list></struct>',
                encoding="utf-8",
            )
            values = prcxml_assignments(path)
            self.assertEqual(1, len(values))
            self.assertEqual("3", next(iter(values.values())))

    def test_report_detects_binary_collision_and_never_writes_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mods = root / "mods"
            base = root / "base"
            for name, payload in (("A", b"one"), ("B", b"two")):
                target = mods / name / "ui/message/msg_name.msbt"
                target.parent.mkdir(parents=True)
                target.write_bytes(payload)
            base.mkdir()
            (base / "msg_name.msbt").write_bytes(b"base")
            before = [(p, p.read_bytes()) for p in mods.rglob("*") if p.is_file()]
            report = build_report(mods, base)
            after = [(p, p.read_bytes()) for p in mods.rglob("*") if p.is_file()]
            self.assertEqual(before, after)
            self.assertEqual(0, report["write_operations"])
            self.assertEqual("full_replacement_collision", report["collisions"][0]["classification"])

    def test_semantic_xmsbt_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mods = root / "mods"
            base = root / "base"
            base.mkdir()
            for name, value in (("A", "Alpha"), ("B", "Beta")):
                target = mods / name / "ui/message/msg_name.xmsbt"
                target.parent.mkdir(parents=True)
                target.write_text(
                    f'<xmsbt><entry label="same"><text>{value}</text></entry></xmsbt>', encoding="utf-16"
                )
            report = build_report(mods, base)
            self.assertEqual(1, len(report["semantic_patch_conflicts"]))

    def test_hash40_normalizes_symbolic_prc_hashes(self):
        self.assertEqual("0x072A5A6784", hash40("db_root"))

    def test_prc_symbolic_and_numeric_paths_match(self):
        symbolic = ET.fromstring('<struct><list hash="db_root"><byte hash="color_num">12</byte></list></struct>')
        numeric = ET.fromstring('<struct><list hash="0x072A5A6784"><byte hash="0x090CE65AE1">8</byte></list></struct>')
        self.assertEqual(set(leaf_nodes(symbolic)), set(leaf_nodes(numeric)))
        self.assertEqual(1, len(binary_delta(numeric, symbolic)))

    def test_merge_assignments_reports_only_competing_values(self):
        merged, conflicts = merge_assignments([("A", {"x": "1", "y": "2"}), ("B", {"x": "1", "y": "3"})])
        self.assertEqual({"x": "1"}, merged)
        self.assertEqual(["y"], list(conflicts))

    def test_full_prc_writer_inserts_patch_only_field(self):
        base = ET.fromstring('<struct><list hash="db_root"><struct index="1"><byte hash="color_num">8</byte></struct></list></struct>')
        patch = ET.fromstring('<struct><list hash="db_root"><struct index="1"><byte hash="n08_index">0</byte></struct></list></struct>')
        patch_nodes = leaf_nodes(patch)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "merged.xml"
            write_full_prc_xml(base, {key: node.text for key, node in patch_nodes.items()}, patch_nodes, output)
            merged = output.read_text(encoding="utf-8")
            self.assertIn('hash="0x09D760DCEE"', merged)

    def test_slot_audit_distinguishes_vanilla_and_extra_slots(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "mods/A/fighter/mario/model/body/c01").mkdir(parents=True)
            (root / "mods/A/fighter/mario/model/body/c01/model.numdlb").write_bytes(b"x")
            (root / "mods/B").mkdir(parents=True)
            (root / "mods/B/config.json").write_text('{"new-dir-infos":["fighter/mario/c11"]}', encoding="utf-8")
            xml = root / "db.xml"
            xml.write_text('<struct><list><struct><string hash="0x0771179CD6">mario</string><byte hash="0x090CE65AE1">12</byte></struct></list></struct>', encoding="utf-8")
            report = audit_slots(root / "mods", xml)
            by_mod = {entry["mod"]: entry for entry in report["entries"]}
            self.assertFalse(by_mod["A"]["preserves_all_original_slots"])
            self.assertTrue(by_mod["B"]["preserves_all_original_slots"])
            self.assertEqual([], by_mod["B"]["potentially_unreachable_slots"])

    def test_remove_xmsbt_labels_preserves_other_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.xmsbt"
            output = Path(temp) / "output.xmsbt"
            source.write_text('<xmsbt><entry label="hero"><text>Custom Hero</text></entry><entry label="rival"><text>Custom Rival</text></entry></xmsbt>', encoding="utf-16")
            self.assertEqual(1, remove_xmsbt_labels(source, output, {"hero"}))
            self.assertEqual({"rival": "Custom Rival"}, xmsbt_entries(output))

    def test_remap_plan_avoids_preexisting_extra_slots(self):
        audit = {"entries": [
            {"mod": "A", "fighter": "mario", "vanilla_replacements": [0, 1], "extra_slots": [], "installed_color_num": 8},
            {"mod": "B", "fighter": "mario", "vanilla_replacements": [], "extra_slots": [8, 10], "installed_color_num": 11},
        ]}
        with tempfile.TemporaryDirectory() as temp:
            plan = build_remap_plan(audit, Path(temp))
        mappings = plan["fighters"][0]["mappings"]
        self.assertEqual([(0, 9), (1, 11)], [(m["source_slot"], m["target_slot"]) for m in mappings])
        self.assertEqual(12, plan["fighters"][0]["required_color_num"])

    def test_clone_config_slot_adds_target_without_removing_template(self):
        config = {"new-dir-infos": ["fighter/dolly/c11"], "new-dir-infos-base": {}, "share-to-vanilla": {"fighter/dolly/model/body/c00/a": ["fighter/dolly/model/body/c11/a"]}, "share-to-added": {}, "new-dir-files": {"fighter/dolly/c11": ["fighter/dolly/model/body/c11/a"]}}
        result = clone_config_slot(config, "dolly", 11, 18)
        self.assertIn("fighter/dolly/c18", result["new-dir-infos"])
        self.assertIn("fighter/dolly/c11", result["new-dir-infos"])
        self.assertIn("fighter/dolly/model/body/c18/a", result["share-to-vanilla"]["fighter/dolly/model/body/c00/a"])

    def test_update_fighter_slot_count(self):
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / "in.xml", Path(temp) / "out.xml"
            source.write_text('<struct><list><struct><string hash="0x0771179CD6">dolly</string><byte hash="0x090CE65AE1">18</byte></struct></list></struct>', encoding="utf-8")
            update_fighter_slot_count(source, "dolly", 19, 18, output)
            text = output.read_text(encoding="utf-8")
            self.assertIn(">19</byte>", text)
            self.assertIn(hash40("n18_index"), text)


if __name__ == "__main__":
    unittest.main()
